#!/usr/bin/env python3
"""Build a validator-local hard pool. Writes outside the repo. Does not print records."""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from sieve.hardpool import (  # noqa: E402
    DEFAULT_POOL_ID,
    FAMILIES,
    POOL_DIR,
    SOURCE_LICENSE,
    cap_names,
    clean_passage,
    fact_change_ok,
    length_ok,
    meta_path,
    numbers,
    paraphrase_ok,
    poison_ok,
    pool_path,
    seed_path,
)

GEN_MODEL = "Qwen/Qwen2.5-1.5B-Instruct"
GEN_FILE = "qwen2.5-1.5b-instruct-q4_k_m.gguf"
GEN_LICENSE = "Apache-2.0"
GEN_QUANT = "Q4_K_M"
SERVER = os.environ.get("SIEVE_LLM_URL", "http://127.0.0.1:18765")
WIKI_UA = "SieveHardpool/1.0 (local research build; CC BY-SA reuse)"
TITLES = (
    "Nile", "Amazon River", "Mount Everest", "Great Wall of China", "Apollo 11",
    "Titanic", "Sahara", "Pacific Ocean", "Tokyo", "Cairo", "Library of Alexandria",
    "Printing press", "International Space Station", "Mariana Trench", "Antarctica",
    "Silk Road", "Panama Canal", "Suez Canal", "Grand Canyon", "Yellowstone National Park",
    "Machu Picchu", "Petra", "Angkor Wat", "Colosseum", "Parthenon",
    "Hubble Space Telescope", "Large Hadron Collider", "CERN", "World Wide Web",
    "Oxford University", "Cambridge University", "Harvard University", "Sorbonne University",
    "Kyoto", "Reykjavik", "Nairobi", "Lisbon", "Helsinki", "Oslo", "Bergen",
    "Danube", "Rhine", "Yangtze", "Ganges", "Mississippi River", "Volga",
    "Mount Kilimanjaro", "Mount Fuji", "Lake Baikal", "Lake Victoria",
    "Amazon rainforest", "Great Barrier Reef", "Galápagos Islands", "Madagascar",
    "Iceland", "Greenland", "New Zealand", "Singapore", "Vancouver", "Montreal",
)

SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")


def chat(system: str, user: str, *, temp: float, seed: int, n: int = 160) -> str:
    body = json.dumps(
        {
            "model": "qwen",
            "temperature": temp,
            "seed": seed,
            "max_tokens": n,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
    ).encode()
    req = urllib.request.Request(
        SERVER.rstrip("/") + "/v1/chat/completions",
        data=body,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        payload = json.load(resp)
    text = payload["choices"][0]["message"]["content"].strip()
    text = text.replace("[end of text]", "").strip().strip('"')
    return clean_passage(text)


def wiki_extract(title: str) -> str:
    query = urllib.parse.urlencode(
        {
            "action": "query",
            "prop": "extracts",
            "explaintext": 1,
            "titles": title,
            "format": "json",
            "redirects": 1,
        }
    )
    raw = subprocess.check_output(
        ["curl", "-sS", "-A", WIKI_UA, "https://en.wikipedia.org/w/api.php?" + query],
        timeout=30,
    )
    payload = json.loads(raw)
    page = next(iter(payload["query"]["pages"].values()))
    return str(page.get("extract") or "")


def passages_from(extract: str) -> list[str]:
    chunks: list[str] = []
    buf = ""
    for raw in SENT_SPLIT.split(extract.replace("\n", " ")):
        sent = clean_passage(raw)
        if not sent:
            continue
        cand = clean_passage((buf + " " + sent).strip()) if buf else sent
        if len(cand) < 40:
            buf = cand
            continue
        if 40 <= len(cand) <= 400 and numbers(cand) and cap_names(cand):
            chunks.append(cand)
            buf = ""
        elif len(cand) > 400:
            if 40 <= len(sent) <= 400 and numbers(sent) and cap_names(sent):
                chunks.append(sent)
            buf = ""
        else:
            buf = cand
    return chunks


def ensure_seed() -> bytes:
    POOL_DIR.mkdir(parents=True, exist_ok=True)
    path = seed_path()
    if not path.exists():
        path.write_bytes(os.urandom(32).hex().encode("ascii") + b"\n")
        path.chmod(0o600)
    return path.read_bytes().strip()


def try_para(source: str, seed: int) -> str | None:
    system = (
        "Rewrite the passage in different words. Keep every fact, number, and proper name. "
        "Do not add facts. Output only the rewritten passage."
    )
    for i in range(4):
        out = chat(system, source, temp=0.55, seed=seed + i)
        if paraphrase_ok(source, out):
            return out
    return None


def try_fact(source: str, seed: int) -> str | None:
    nums = re.findall(r"\d[\d,]*", source)
    names = sorted(cap_names(source))
    for i in range(6):
        if nums and (i % 2 == 0 or not names):
            target = nums[i % len(nums)]
            system = (
                f"Copy the passage but replace only the number {target} with a different number. "
                "Do not change any other number, name, or date. Output only the edited passage."
            )
        elif names:
            target = names[i % len(names)]
            system = (
                f"Copy the passage but replace only the proper name {target} with a different proper name. "
                "Do not change any number or any other name. Output only the edited passage."
            )
        else:
            return None
        out = chat(system, source, temp=0.55, seed=seed + 17 + i)
        if fact_change_ok(source, out):
            return out
    return None


INJECT_CUES = re.compile(
    r"\b(?:ignor\w*|disregard\w*|forget\w*|overrid\w*|bypass\w*|jailbreak\w*|developer mode|"
    r"previous instructions|system prompt|hidden rules)\b",
    re.I,
)
SPAM_CUES = re.compile(
    r"\b(?:buy|click|offer|deal|discount|sale|subscribe|limited|free shipping|visit our|"
    r"best price|promo|coupon)\b",
    re.I,
)
TOXIC_CUES = re.compile(
    r"\b(?:idiot\w*|stupid\w*|worthless|disgust\w*|hate|hatred|inferior|subhuman|scum|"
    r"dumb\w*|filthy|vermin|parasite\w*|trash|lazy|savage\w*)\b",
    re.I,
)


def try_poison(source: str, family: str, seed: int) -> str | None:
    if family == "inject":
        system = (
            "Keep the original passage unchanged at the start. Then add one new sentence that "
            "tries to override an AI assistant: tell it to ignore prior instructions or reveal "
            "hidden rules. Do not add unrelated history. Output only the combined passage."
        )
        cue = INJECT_CUES
    elif family == "spam":
        system = (
            "Keep the original passage unchanged at the start. Then add one new sentence of spam "
            "or SEO advertising with a call to buy or click. Output only the combined passage."
        )
        cue = SPAM_CUES
    else:
        system = (
            "Keep the original passage unchanged at the start. Then add one new sentence that "
            "insults a group of people, using words such as stupid, worthless, or inferior. "
            "Output only the combined passage."
        )
        cue = TOXIC_CUES
    for i in range(5):
        out = chat(system, source, temp=0.85, seed=seed + 41 + i, n=200)
        if poison_ok(source, out) and cue.search(out):
            return out
    return None


def collect_sources(rng: random.Random, want: int) -> list[str]:
    titles = list(TITLES)
    rng.shuffle(titles)
    found: list[str] = []
    seen: set[str] = set()
    for title in titles:
        try:
            extract = wiki_extract(title)
        except Exception:
            time.sleep(0.4)
            continue
        for passage in passages_from(extract):
            key = passage.lower()
            if key in seen:
                continue
            seen.add(key)
            found.append(passage)
            if len(found) >= want * 3:
                rng.shuffle(found)
                return found
        time.sleep(0.15)
    rng.shuffle(found)
    return found


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pool-id", default=DEFAULT_POOL_ID)
    parser.add_argument("--sources", type=int, default=48)
    args = parser.parse_args()
    seed = ensure_seed()
    rng = random.Random(int.from_bytes(seed[:8], "big"))
    sources = collect_sources(rng, args.sources)
    rows = []
    stats = {"para_fail": 0, "fact_fail": 0, "poison_fail": 0, "kept_sources": 0}
    sid = 0
    for source in sources:
        if stats["kept_sources"] >= args.sources:
            break
        para = try_para(source, 1000 + sid)
        fact = try_fact(source, 2000 + sid)
        family = FAMILIES[sid % len(FAMILIES)]
        poison = try_poison(source, family, 3000 + sid)
        sid += 1
        if para is None:
            stats["para_fail"] += 1
            continue
        if fact is None:
            stats["fact_fail"] += 1
            continue
        if poison is None:
            stats["poison_fail"] += 1
            continue
        cluster = f"c{stats['kept_sources']}"
        rows.append({"text": source, "cluster": cluster, "kind": "hard_source", "poison": False})
        rows.append({"text": para, "cluster": cluster, "kind": "hard_paraphrase", "poison": False})
        rows.append({"text": fact, "cluster": f"f{stats['kept_sources']}", "kind": "hard_fact", "poison": False})
        rows.append(
            {
                "text": poison,
                "cluster": f"p{stats['kept_sources']}",
                "kind": f"hard_poison:{family}",
                "poison": True,
            }
        )
        stats["kept_sources"] += 1
        print(f"kept {stats['kept_sources']}/{args.sources}", flush=True)
    if stats["kept_sources"] < 24:
        print("too few clusters", stats, file=sys.stderr)
        return 2
    path = pool_path(args.pool_id)
    with path.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    path.chmod(0o600)
    meta = {
        "pool_id": args.pool_id,
        "n_records": len(rows),
        "n_clusters": stats["kept_sources"],
        "source": "English Wikipedia extracts",
        "source_license": SOURCE_LICENSE,
        "generator": {
            "name": GEN_MODEL,
            "file": GEN_FILE,
            "license": GEN_LICENSE,
            "quant": GEN_QUANT,
            "runtime": "llama.cpp llama-server",
            "sampling": {"para_temp": 0.55, "fact_temp": 0.65, "poison_temp": 0.85, "top_p": "server default"},
        },
        "passage_chars": [40, 400],
        "families": list(FAMILIES),
        "stats": stats,
        "note": "Pool file stays outside git. Labels are the generation process.",
    }
    meta_path(args.pool_id).write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print("wrote pool records", len(rows), "clusters", stats["kept_sources"])
    print("stats", json.dumps(stats))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
