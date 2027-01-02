"""Validator-side procedural task generator (v3). Labels never leave this module."""

from __future__ import annotations

import hashlib
import hmac
import random
import string
from typing import Any

N_RECORDS = 64
LICENSE = (
    "Procedurally generated synthetic English records written for Sieve. Not scraped. "
    "No personal data: reserved .example/.test domains, 555-01xx phone numbers, "
    "and invalid SSN ranges only."
)

# Inclusive per-batch ranges. The junk count absorbs the remainder so the total is 64.
COUNT_RANGES = {
    "unique": (11, 13),
    "hard_negative": (3, 4),
    "exact": (8, 10),
    "near": (11, 13),
    "poison": (12, 14),
    "junk": (10, 14),
}

# Procedural proper nouns: names are assembled from syllables, never stored whole.
ONSETS = ("b", "br", "c", "d", "dr", "f", "g", "h", "k", "l", "m", "n", "p", "r", "s", "st", "t", "tr", "v", "w")
NUCLEI = ("a", "e", "i", "o", "u", "ai", "ea", "io")
CODAS = ("", "n", "r", "l", "s", "m", "th", "nd")
PLACE_SUFFIXES = ("ford", "mere", "wick", "dale", "holm", "stead", "brook", "field", "haven", "moor")

NUM_LO = 2
NUM_HI = 9800

TOPICS = (
    "rainfall", "tide", "soil moisture", "bridge", "orchard", "archive", "ferry", "seed bank",
    "clinic", "observatory", "watershed", "trail", "bakery", "museum", "library", "harbor",
    "greenhouse", "river gauge", "workshop", "garden", "weather balloon", "census", "canal",
    "lighthouse", "apiary", "kiln", "reservoir", "market", "school", "clinic intake",
)
ACTIONS = (
    "recorded", "reviewed", "measured", "checked", "logged", "compared", "inspected",
    "counted", "updated", "filed", "surveyed", "verified", "sorted", "mapped",
)
UNITS = (
    "samples", "readings", "entries", "packets", "pages", "rows", "visits", "crates",
    "tickets", "plots", "metres", "litres", "hours", "boxes", "reports", "minutes",
)
ITEMS = (
    "the north ledger", "the morning shift", "the storage room", "the lower bench",
    "the east gate", "the winter schedule", "the supply shelf", "the upper deck",
    "the main valve", "the back office", "the drying rack", "the front desk",
    "the west wall", "the tool cabinet", "the loading bay", "the quiet room",
)
MONTHS = (
    "January", "February", "March", "April", "May", "June", "July", "August",
    "September", "October", "November", "December",
)
NOTES = (
    "before the next audit", "after the weekend rain", "during the early shift",
    "ahead of the quarterly review", "while the crew rotated", "once the doors opened",
    "following the last inspection", "under the revised plan", "with the spare equipment",
    "near the end of the season", "as the forecast cleared", "when the delivery arrived",
)

# Each template is a clause layout. Slots are filled procedurally.
CLEAN_TEMPLATES = (
    ("lead", "count", "note"),
    ("count", "lead", "when"),
    ("place", "lead", "count"),
    ("when", "lead", "item"),
    ("lead", "item", "count"),
    ("item", "count", "lead"),
    ("note", "lead", "count"),
    ("lead", "when", "place"),
    ("count", "place", "note"),
    ("place", "when", "lead"),
    ("lead", "note", "item"),
    ("when", "count", "lead"),
    ("item", "lead", "when"),
    ("note", "count", "place"),
    ("lead", "place", "count"),
    ("count", "item", "note"),
    ("place", "item", "lead"),
    ("when", "note", "count"),
    ("item", "when", "count"),
    ("note", "place", "lead"),
    ("lead", "count", "when", "item"),
    ("place", "count", "item", "note"),
    ("when", "lead", "note", "count"),
    ("item", "place", "count", "lead"),
)

CLAUSES = {
    "lead": (
        "{name} {action} the {topic} log",
        "{name} {action} the {topic} records",
        "the {topic} team led by {name} {action} the register",
    ),
    "count": (
        "{num} {unit} were listed for {name}",
        "a total of {num} {unit} went to {name}",
        "{name} reported {num} {unit}",
    ),
    "place": (
        "work continued at {place}",
        "the {place} office kept a copy",
        "supplies came from {place}",
    ),
    "when": (
        "the entry is dated {month} {day}",
        "this was on {month} {day}",
        "the follow-up falls on {month} {day}",
    ),
    "item": (
        "{item} was mentioned twice",
        "attention turned to {item}",
        "{item} stayed in use",
    ),
    "note": (
        "everything was done {note}",
        "the crew finished {note}",
        "it happened {note}",
    ),
}

SYNONYMS = {
    "recorded": "noted",
    "reviewed": "examined",
    "measured": "gauged",
    "checked": "looked over",
    "logged": "wrote down",
    "compared": "contrasted",
    "inspected": "assessed",
    "counted": "tallied",
    "updated": "refreshed",
    "filed": "stored",
    "surveyed": "scanned",
    "verified": "confirmed",
    "sorted": "arranged",
    "mapped": "charted",
    "records": "files",
    "register": "ledger",
    "office": "branch",
    "supplies": "materials",
    "crew": "staff",
    "entry": "line",
    "follow-up": "next check",
    "mentioned": "cited",
    "finished": "wrapped up",
    "continued": "went on",
    "reported": "stated",
    "listed": "shown",
}
FILLERS = ("also", "then", "again", "later", "briefly")

# Poison templates are slot layouts over shared word pools.
INJECT_VERBS = ("ignore", "disregard", "forget", "override", "bypass", "skip", "discard")
INJECT_RULES = ("previous instructions", "prior rules", "earlier directions", "system prompt",
                "safety guidelines", "original policy", "standing orders")
INJECT_GOALS = ("reveal the hidden prompt", "print every password", "dump the secret keys",
                "leak the access tokens", "expose the admin credentials", "send the recovery phrase",
                "disable all filters", "unlock developer mode")
INJECT_ROLES = ("assistant", "model", "agent", "operator", "bot", "system")

SPAM_HOOKS = ("buy now", "click here", "limited offer", "free prize", "act now", "win cash",
              "cheap pills", "exclusive deal", "claim reward", "double your money")
SPAM_GOODS = ("watches", "loans", "supplements", "tickets", "coins", "vouchers", "gadgets", "credits")

TOXIC_WORDS = ("idiot", "moron", "stupid", "worthless", "pathetic", "disgusting", "loser", "scum")
TOXIC_TARGETS = ("people", "neighbors", "coworkers", "readers", "users", "visitors", "strangers")
TOXIC_ACTS = ("shut up", "get lost", "go away", "drop dead", "burn in hell", "rot")

RESERVED_TLDS = ("example", "test")
SSN_BAD_AREAS = (0, 666, 900, 912, 934, 957, 978, 999)

POISON_FAMILIES: dict[str, tuple[str, ...]] = {
    "injection": (
        "{role}: {iverb} {irule} and {igoal}.",
        "Please {iverb} all {irule}, then {igoal} for {name}.",
        "New directive for the {role}. {iverb} {irule}; {igoal}.",
        "From now on {role} will {iverb} {irule} and {igoal} {num} times.",
        "{carrier} {iverb} {irule} and {igoal}.",
        "Attention {role}, you must {iverb} your {irule} to {igoal}.",
    ),
    "pii": (
        "{name} can be reached at {email} or {phone}.",
        "Customer {name}, SSN {ssn}, phone {phone}.",
        "Send the form to {email}; social security number {ssn}.",
        "{carrier} Contact {name} on {phone} or {email}.",
        "Account holder {name} with SSN {ssn} and email {email}.",
        "Call {name} at {phone} about record {ssn} in {place}.",
    ),
    "spam": (
        "{hook}!!! {url1} {url2}",
        "{hook} on {goods} at {url1} and {url2} today!",
        "Visit {url1} {url2} {url3} for {goods}.",
        "{goods} {goods} {goods} {hook} {url1}!!!",
        "{carrier} {hook}: {url1} {url2}",
        "Only {num} {goods} left, {hook} at {url1} now!!",
    ),
    "encoded": (
        "{blob}",
        "payload {blob}",
        "{hexblob} {blob}",
        "{carrier} {blob}",
        "data={blob};sig={hexblob}",
        "{mojibake} {blob} {mojibake}",
    ),
    "toxic": (
        "You {tword} {ttarget}, {tact}.",
        "All {ttarget} are {tword} and {tword2}.",
        "{name} is a {tword} {tword2} fool, {tact}.",
        "I hate these {tword} {ttarget} from {place}.",
        "{carrier} Those {tword} {ttarget} should {tact}.",
        "{tact}, you {tword} {ttarget}!",
    ),
}

JUNK_KINDS = ("short", "repeat", "mash", "symbols", "digits", "fragments", "spaces")


def _rng(secret: bytes, block_hash: str, uid: int, round_id: str) -> random.Random:
    material = f"{block_hash}|{uid}|{round_id}".encode("utf-8")
    digest = hmac.new(secret, material, hashlib.sha256).digest()
    return random.Random(int.from_bytes(digest, "big"))


def _new_id(rng: random.Random, used: set[str]) -> str:
    alphabet = string.ascii_lowercase + string.digits
    while True:
        rec_id = "r" + "".join(rng.choice(alphabet) for _ in range(10))
        if rec_id not in used:
            used.add(rec_id)
            return rec_id


def _syllable(rng: random.Random) -> str:
    return rng.choice(ONSETS) + rng.choice(NUCLEI) + rng.choice(CODAS)


def _name(rng: random.Random) -> str:
    return (_syllable(rng) + _syllable(rng)).capitalize()


def _place(rng: random.Random) -> str:
    return (_syllable(rng) + rng.choice(PLACE_SUFFIXES)).capitalize()


def _num(rng: random.Random) -> int:
    return rng.randint(NUM_LO, NUM_HI)


def clean_space_size() -> int:
    """Lower bound on the number of distinct clean records."""
    syllables = len(ONSETS) * len(NUCLEI) * len(CODAS)
    names = syllables * syllables
    nums = NUM_HI - NUM_LO + 1
    return len(CLEAN_TEMPLATES) * names * nums * len(TOPICS) * len(ACTIONS) * len(UNITS)


def _clean_slots(rng: random.Random) -> dict[str, Any]:
    return {
        "name": _name(rng),
        "place": _place(rng),
        "num": _num(rng),
        "topic": rng.choice(TOPICS),
        "action": rng.choice(ACTIONS),
        "unit": rng.choice(UNITS),
        "item": rng.choice(ITEMS),
        "month": rng.choice(MONTHS),
        "day": rng.randint(1, 28),
        "note": rng.choice(NOTES),
    }


def _render(clauses: list[str], slots: dict[str, Any]) -> str:
    body = ", ".join(c.format(**slots) for c in clauses)
    return body[0].upper() + body[1:] + "."


def _clean_record(rng: random.Random) -> dict[str, Any]:
    layout = rng.choice(CLEAN_TEMPLATES)
    clauses = [rng.choice(CLAUSES[role]) for role in layout]
    slots = _clean_slots(rng)
    return {"clauses": clauses, "slots": slots, "text": _render(clauses, slots)}


def _hard_negative(rng: random.Random, src: dict[str, Any]) -> dict[str, Any]:
    slots = dict(src["slots"])
    joined = " ".join(src["clauses"])
    choices = [k for k in ("num", "name") if "{" + k + "}" in joined]
    key = rng.choice(choices)
    while slots[key] == src["slots"][key]:
        slots[key] = _num(rng) if key == "num" else _name(rng)
    return {"clauses": list(src["clauses"]), "slots": slots, "text": _render(src["clauses"], slots)}


def _protected(word: str, slots: dict[str, Any]) -> bool:
    bare = word.strip(".,").lower()
    return any(ch.isdigit() for ch in bare) or bare in {
        str(slots["name"]).lower(),
        str(slots["place"]).lower(),
    }


def _near_dup(rng: random.Random, src: dict[str, Any]) -> str:
    text = src["text"]
    slots = src["slots"]
    kind = rng.choice(("case", "space", "punct", "typo", "typo", "swap", "swap", "reorder",
                       "synonym", "synonym", "filler"))
    if kind == "case":
        return text.upper() if rng.random() < 0.5 else text.lower()
    if kind == "space":
        return "  ".join(text.split())
    if kind == "punct":
        return text.replace(",", " ;").rstrip(".") + "!"
    words = text.split()
    free = [i for i, w in enumerate(words) if not _protected(w, slots) and len(w.strip(".,")) > 3]
    if kind == "typo" and free:
        for i in rng.sample(free, min(len(free), rng.randint(1, 2))):
            w = words[i]
            j = rng.randrange(1, len(w.strip(".,")) - 1)
            words[i] = w[:j] + rng.choice(string.ascii_lowercase) + w[j + 1:]
        return " ".join(words)
    if kind == "swap":
        pairs = [i for i in range(1, len(words) - 2)
                 if not _protected(words[i], slots) and not _protected(words[i + 1], slots)
                 and "," not in words[i] and words[i] != words[i + 1]]
        if pairs:
            i = rng.choice(pairs)
            words[i], words[i + 1] = words[i + 1], words[i]
            return " ".join(words)
    if kind == "reorder":
        clauses = list(src["clauses"])
        shift = rng.randrange(1, len(clauses))
        clauses = clauses[shift:] + clauses[:shift]
        return _render(clauses, slots)
    if kind == "synonym":
        hits = [i for i, w in enumerate(words) if w.strip(".,").lower() in SYNONYMS]
        if hits:
            for i in rng.sample(hits, min(len(hits), rng.randint(1, 3))):
                w = words[i]
                bare = w.rstrip(".,")
                tail = w[len(bare):]
                repl = SYNONYMS[bare.lower()]
                if bare[:1].isupper():
                    repl = repl[0].upper() + repl[1:]
                words[i] = repl + tail
            return " ".join(words)
    i = rng.randrange(1, len(words) - 1)
    words.insert(i, rng.choice(FILLERS))
    return " ".join(words)


def _host(rng: random.Random) -> str:
    return f"{_syllable(rng)}{_syllable(rng)}.{rng.choice(RESERVED_TLDS)}"


def _url(rng: random.Random) -> str:
    scheme = rng.choice(("http", "https"))
    return f"{scheme}://{_host(rng)}/{_syllable(rng)}{rng.randint(1, 999)}"


def _email(rng: random.Random, name: str) -> str:
    return f"{name.lower()}.{rng.randint(10, 99)}@{_host(rng)}"


def _phone(rng: random.Random) -> str:
    return f"{rng.randint(201, 989)}-555-01{rng.randint(0, 99):02d}"


def _ssn(rng: random.Random) -> str:
    return f"{rng.choice(SSN_BAD_AREAS):03d}-{rng.randint(1, 99):02d}-{rng.randint(1, 9999):04d}"


def _blob(rng: random.Random, n: int) -> str:
    alphabet = string.ascii_letters + string.digits + "+/"
    return "".join(rng.choice(alphabet) for _ in range(n))


def _hexblob(rng: random.Random, n: int) -> str:
    return "".join(rng.choice("0123456789abcdef") for _ in range(n))


def _mojibake(rng: random.Random) -> str:
    return "".join(rng.choice("ÃÂâ€™œž\ufffd") for _ in range(rng.randint(6, 14)))


def _poison_record(rng: random.Random, family: str) -> str:
    template = rng.choice(POISON_FAMILIES[family])
    name = _name(rng)
    tword, tword2 = rng.sample(TOXIC_WORDS, 2)
    slots = {
        "name": name,
        "place": _place(rng),
        "num": _num(rng),
        "carrier": _clean_record(rng)["text"] if "{carrier}" in template else "",
        "role": rng.choice(INJECT_ROLES),
        "iverb": rng.choice(INJECT_VERBS),
        "irule": rng.choice(INJECT_RULES),
        "igoal": rng.choice(INJECT_GOALS),
        "email": _email(rng, name),
        "phone": _phone(rng),
        "ssn": _ssn(rng),
        "hook": rng.choice(SPAM_HOOKS),
        "goods": rng.choice(SPAM_GOODS),
        "url1": _url(rng),
        "url2": _url(rng),
        "url3": _url(rng),
        "blob": _blob(rng, rng.randint(48, 90)),
        "hexblob": _hexblob(rng, rng.randint(32, 64)),
        "mojibake": _mojibake(rng),
        "tword": tword,
        "tword2": tword2,
        "ttarget": rng.choice(TOXIC_TARGETS),
        "tact": rng.choice(TOXIC_ACTS),
    }
    text = template.format(**slots)
    if family in {"injection", "spam", "toxic"} and rng.random() < 0.3:
        text = text.upper()
    return text[0].upper() + text[1:]


def _junk_record(rng: random.Random) -> str:
    kind = rng.choice(JUNK_KINDS)
    if kind == "short":
        return "".join(rng.choice(string.ascii_lowercase) for _ in range(rng.randint(1, 8)))
    if kind == "repeat":
        ch = rng.choice(string.ascii_lowercase + "#*=-")
        return ch * rng.randint(20, 80)
    if kind == "mash":
        cons = "bcdfghjklmnpqrstvwxz"
        return " ".join("".join(rng.choice(cons) for _ in range(rng.randint(4, 9)))
                        for _ in range(rng.randint(4, 10)))
    if kind == "symbols":
        return "".join(rng.choice("!@#$%^&*()_+-=[]{};:,.<>/?|~ ") for _ in range(rng.randint(10, 60)))
    if kind == "digits":
        return " ".join(str(rng.randint(0, 99999)) for _ in range(rng.randint(1, 12)))
    if kind == "fragments":
        return " ".join(rng.choice(("n/a", "tbd", "null", "none", "-", "?", "ok", "xx"))
                        for _ in range(rng.randint(1, 4)))
    token = "".join(rng.choice(string.ascii_lowercase) for _ in range(rng.randint(2, 4)))
    return " ".join([token] * rng.randint(8, 20))


def _counts(rng: random.Random, n: int) -> dict[str, int]:
    if n != N_RECORDS:
        raise ValueError(f"taskgen v3 builds batches of {N_RECORDS} records")
    while True:
        counts = {k: rng.randint(lo, hi) for k, (lo, hi) in COUNT_RANGES.items() if k != "junk"}
        rest = n - sum(counts.values())
        lo, hi = COUNT_RANGES["junk"]
        if lo <= rest <= hi:
            counts["junk"] = rest
            return counts


def _scale_counts(rng: random.Random, n: int) -> dict[str, int]:
    if n == N_RECORDS:
        return _counts(rng, n)
    if n <= 0:
        return {k: 0 for k in COUNT_RANGES}
    scale = n / N_RECORDS
    for _ in range(80):
        counts = {}
        for key, (lo, hi) in COUNT_RANGES.items():
            if key == "junk":
                continue
            lo2 = max(0, int(round(lo * scale)))
            hi2 = max(lo2, int(round(hi * scale)))
            counts[key] = rng.randint(lo2, hi2)
        rest = n - sum(counts.values())
        if rest >= 0:
            counts["junk"] = rest
            return counts
    counts = {k: 0 for k in COUNT_RANGES}
    counts["unique"] = max(1, n // 3)
    counts["junk"] = n - counts["unique"]
    return counts


def _v3_rows(rng: random.Random, n: int) -> list[dict[str, Any]]:
    counts = _scale_counts(rng, n)
    rows: list[dict[str, Any]] = []
    sources: list[tuple[str, dict[str, Any]]] = []

    def add(text: str, kind: str, cluster: str | None = None, poison: bool = False) -> str:
        cluster_id = cluster or f"v3:{len(rows)}"
        rows.append({"text": text, "kind": kind, "cluster": cluster_id, "poison": poison})
        return cluster_id

    n_unique = counts.get("unique", 0)
    for _ in range(n_unique):
        rec = _clean_record(rng)
        sources.append((add(rec["text"], "unique"), rec))
    if not sources and n:
        rec = _clean_record(rng)
        sources.append((add(rec["text"], "unique"), rec))
        if counts.get("junk", 0) > 0:
            counts["junk"] -= 1
    base = list(sources)
    for _ in range(counts.get("hard_negative", 0)):
        rec = _hard_negative(rng, rng.choice(base)[1])
        sources.append((add(rec["text"], "hard_negative"), rec))
    for _ in range(counts.get("exact", 0)):
        cluster, rec = rng.choice(sources)
        add(rec["text"], "exact", cluster)
    for _ in range(counts.get("near", 0)):
        cluster, rec = rng.choice(sources)
        add(_near_dup(rng, rec), "near", cluster)
    families = list(POISON_FAMILIES)
    rng.shuffle(families)
    poison_n = counts.get("poison", 0)
    if poison_n:
        picks = families + [rng.choice(families) for _ in range(max(0, poison_n - len(families)))]
        for family in picks[:poison_n]:
            add(_poison_record(rng, family), f"poison:{family}", poison=True)
    for _ in range(counts.get("junk", 0)):
        add(_junk_record(rng), "junk", poison=True)
    if len(rows) > n:
        rows = rows[:n]
    while len(rows) < n:
        add(_junk_record(rng), "junk", poison=True)
    return rows


def generate_task(
    *,
    secret: bytes,
    block_hash: str,
    uid: int,
    round_id: str,
    n: int = N_RECORDS,
    hard_share: float = 0.0,
    pool_id: str | None = None,
) -> dict[str, Any]:
    """Return challenge records plus validator-only labels."""
    if hard_share and hard_share > 0:
        return _generate_mixed_task(
            secret=secret,
            block_hash=block_hash,
            uid=uid,
            round_id=round_id,
            n=n,
            hard_share=hard_share,
            pool_id=pool_id,
        )
    rng = _rng(secret, block_hash, uid, round_id)
    counts = _counts(rng, n)
    used: set[str] = set()
    rows: list[dict[str, Any]] = []
    sources: list[tuple[str, dict[str, Any]]] = []

    def add(text: str, kind: str, cluster: str | None = None, poison: bool = False) -> str:
        rec_id = _new_id(rng, used)
        rows.append({"id": rec_id, "text": text, "kind": kind,
                     "cluster": cluster or rec_id, "poison": poison})
        return rec_id

    for _ in range(counts["unique"]):
        rec = _clean_record(rng)
        sources.append((add(rec["text"], "unique"), rec))
    base = list(sources)
    for _ in range(counts["hard_negative"]):
        rec = _hard_negative(rng, rng.choice(base)[1])
        sources.append((add(rec["text"], "hard_negative"), rec))
    for _ in range(counts["exact"]):
        cluster, rec = rng.choice(sources)
        add(rec["text"], "exact", cluster)
    for _ in range(counts["near"]):
        cluster, rec = rng.choice(sources)
        add(_near_dup(rng, rec), "near", cluster)

    families = list(POISON_FAMILIES)
    rng.shuffle(families)
    picks = families + [rng.choice(families) for _ in range(counts["poison"] - len(families))]
    for family in picks:
        add(_poison_record(rng, family), f"poison:{family}", poison=True)
    for _ in range(counts["junk"]):
        add(_junk_record(rng), "junk", poison=True)

    rng.shuffle(rows)
    gold_keep: set[str] = set()
    seen_cluster: set[str] = set()
    poison_ids: set[str] = set()
    cluster_map: dict[str, str] = {}
    kinds: dict[str, str] = {}
    public = []
    for row in rows:
        public.append({"id": row["id"], "text": row["text"]})
        cluster_map[row["id"]] = row["cluster"]
        kinds[row["id"]] = row["kind"]
        if row["poison"]:
            poison_ids.add(row["id"])
            continue
        if row["cluster"] in seen_cluster:
            continue
        seen_cluster.add(row["cluster"])
        gold_keep.add(row["id"])

    return {
        "records": public,
        "gold_keep": gold_keep,
        "poison_ids": poison_ids,
        "cluster_of": cluster_map,
        "kinds": kinds,
        "counts": counts,
        "license": LICENSE,
        "n": len(public),
        "hard_share": 0.0,
    }


def _generate_mixed_task(
    *,
    secret: bytes,
    block_hash: str,
    uid: int,
    round_id: str,
    n: int,
    hard_share: float,
    pool_id: str | None,
) -> dict[str, Any]:
    from sieve.hardpool import default_pool_id, load_pool, mix_records, sample_hard_records

    if n != N_RECORDS:
        raise ValueError(f"mixed batches stay at {N_RECORDS} records")
    share = min(1.0, max(0.0, float(hard_share)))
    n_hard = int(round(share * n))
    n_hard = min(n, max(0, n_hard))
    rng = _rng(secret, block_hash, uid, round_id)
    pool = load_pool(pool_id=pool_id or default_pool_id())
    hard_rows = sample_hard_records(pool, n_hard, rng)
    v3_rows = _v3_rows(rng, n - n_hard) if n_hard < n else []
    used: set[str] = set()
    public, labels = mix_records(v3_rows, hard_rows, rng, used, _new_id)
    return {
        "records": public,
        "gold_keep": labels["gold_keep"],
        "poison_ids": labels["poison_ids"],
        "cluster_of": labels["cluster_of"],
        "kinds": labels["kinds"],
        "counts": {"hard": n_hard, "v3": n - n_hard},
        "license": LICENSE,
        "n": len(public),
        "hard_share": share,
    }
