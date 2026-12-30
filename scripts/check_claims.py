#!/usr/bin/env python3
"""Check that every number in the public docs has a source. Exit 0 or 2.

Sources: docs/snapshot_*.json, docs/sim_summary.json, docs/limit_measures.json, and docs/claim_sources.json.
Epoch table rows and simulation table rows are also checked cell by cell.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ["README.md", "STATUS.md", "docs/PITCH.md", "docs/INCENTIVE.md", "docs/TESTNET.md"]
SIM_NAMES = {"honest-a": "honest", "honest-b": "honest_b", "random": "random", "copier": "copier",
             "over-dropper": "over_dropper", "entity": "entity", "memorizer v2": "memorizer"}
NUM = re.compile(r"(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?(?![\w])")


def load() -> tuple[dict, dict, dict]:
    snaps = sorted((ROOT / "docs").glob("snapshot_*.json"))
    if len(snaps) != 1:
        raise SystemExit(f"expected one snapshot, found {len(snaps)}")
    read = lambda p: json.loads(p.read_text())
    return (read(snaps[0]), read(ROOT / "docs" / "sim_summary.json"),
            read(ROOT / "docs" / "claim_sources.json"), read(ROOT / "docs" / "limit_measures.json"))


def walk(x):
    if isinstance(x, bool) or x is None:
        return
    if isinstance(x, (int, float)):
        yield float(x)
    elif isinstance(x, str):
        if re.fullmatch(r"\d+(\.\d+)?", x):
            yield float(x)
    elif isinstance(x, dict):
        for v in x.values():
            yield from walk(v)
    elif isinstance(x, list):
        for v in x:
            yield from walk(v)


def sources() -> tuple[list[float], list[float], set[str]]:
    snap, sim, const, limits = load()
    vals = list(walk(snap)) + list(walk(sim)) + list(walk(limits))
    mean = sim["mean"]
    vals.append(mean["honest"] / (mean["honest"] + mean["honest_b"]))
    vals += [n["incentive"] / 65535 for n in snap["neurons"]]
    vals.append(len(snap["neurons"]))
    pct = [100 * snap["owner_stake_share"], 100 * snap["owner_stake_share_neurons_read"]]
    for c in const["code"]:
        m = re.search(c["pattern"], (ROOT / c["file"]).read_text())
        if not m:
            raise SystemExit(f"constant not found: {c}")
        v = float(m.group(1))
        vals.append(v)
        if c.get("percent"):
            pct.append(100 * v)
        if "EMA_ALPHA" in c["pattern"]:
            vals.append(round(1 - v, 6))
    for c in const["external"]:
        if not c.get("source"):
            raise SystemExit(f"constant without source: {c}")
        vals.append(float(c["value"]))
        pct.append(float(c["value"]))
    literals = {snap["date_utc"], "127.0.0.1"}
    literals |= {e["id"] for e in snap["extrinsics"]}
    literals |= {e["utc"][:10] for e in snap["measured"]["epochs"]}
    literals |= set(const.get("dates", {}))
    return vals, pct, literals


def matches(token: str, pool: list[float]) -> bool:
    token = token.replace(",", "")
    places = len(token.split(".")[1]) if "." in token else 0
    target = float(token)
    return any(abs(round(v, places) - target) < 1e-9 or f"{v:.{places}f}" == token for v in pool)


def stray(text: str, src=None, rounded: bool = False) -> list[str]:
    """Numbers in `text` with no source. `rounded` also accepts coarser rounding of decimals."""
    vals, pct, literals = src or sources()
    text = re.sub(r"\]\([^)]*\)", "]", text)
    text = re.sub(r"(?:https?|wss)://\S+", " ", text)
    text = re.sub(r"(?m)^\s*\d+\.\s", "", text)
    for lit in sorted(literals, key=len, reverse=True):
        text = text.replace(lit, " ")
    bad = []
    for m in NUM.finditer(text):
        tok = m.group(0)
        is_pct = re.match(r"\s*(%|percent)", text[m.end():]) is not None
        pool = pct if is_pct else vals
        if "." in tok and not is_pct and not rounded and len(tok.split(".")[1]) < 3:
            # Short decimals must be exact constants, not accidental roundings.
            pool = [v for v in vals if abs(v - round(v, 2)) < 1e-12]
        if not matches(tok, pool):
            bad.append(tok + ("%" if is_pct else ""))
    return bad


def check_rows(text: str) -> list[str]:
    snap, sim, _, _ = load()
    epochs = {str(e["epoch"]): e for e in snap["measured"]["epochs"]}
    bad = []
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not line.startswith("|") or len(cells) < 2:
            continue
        if cells[0] in epochs and len(cells) == 5:
            e = epochs[cells[0]]
            w, i = e["weights"], e["incentive"]
            want = [cells[0], str(e["block"]), f"{w['0']['2']:.3f} / {w['0']['3']:.3f}",
                    f"{w['1']['2']:.3f} / {w['1']['3']:.3f}", f"{i['2']} / {i['3']}"]
            if cells != want:
                bad.append(f"row {line} != {' | '.join(want)}")
        elif cells[0] in SIM_NAMES:
            want = f"{sim['mean'][SIM_NAMES[cells[0]]]:.4f}"
            if cells[-1] != want:
                bad.append(f"row {line} != {want}")
    return bad


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sim", type=Path, help="full sim.json to compare with docs/sim_summary.json")
    args = ap.parse_args()
    src = sources()
    problems = []
    if args.sim:
        full = json.loads(args.sim.read_text())
        if full["mean"] != load()[1]["mean"]:
            problems.append("docs/sim_summary.json differs from --sim")
    for name in DOCS:
        text = (ROOT / name).read_text()
        problems += [f"{name}: {p}" for p in check_rows(text)]
        for no, line in enumerate(text.splitlines(), 1):
            problems += [f"{name}:{no}: unsourced {tok}" for tok in stray(line, src)]
    for p in problems:
        print(p)
    print(f"claims {'FAIL' if problems else 'PASS'} ({len(problems)} stray)")
    sys.exit(2 if problems else 0)


if __name__ == "__main__":
    main()
