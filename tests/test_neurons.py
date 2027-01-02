import ast
import asyncio
import importlib.util
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from sieve import taskgen
from sieve.chain import RAO, code_commit, is_validator, select_miners, validator_hotkeys, view_metagraph
from sieve.incentive import load_ema, save_ema, score_one
from sieve.miner_logic import (
    Copier,
    entity_decide,
    honest_b_decide,
    honest_decide,
    over_drop_decide,
    poison_decide,
    smart_poison_decide,
)
from sieve.protocol import make_challenge, parse_response
from sieve.sim import ATTACK_HI, Memorizer, taskgen_constants

ROOT = Path(__file__).resolve().parent.parent
SECRET = b"sieve-neuron-secret"


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"neuron_{name}", ROOT / "neurons" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


validator = _load("validator")
miner = _load("miner")


def _task(round_id: str = "round-a"):
    task = taskgen.generate_task(secret=SECRET, block_hash="test", uid=2, round_id=round_id)
    challenge = make_challenge(round_id, task["records"])
    labels = {k: task[k] for k in ("gold_keep", "poison_ids", "cluster_of")}
    return challenge, labels, task


def _graph():
    ip = 0xCB007101  # 203.0.113.1
    rows = [
        ("owner", True, 12000, 0, 900),
        ("val", True, 400, 8092, 950),
        ("miner", True, 20, 8091, 100),
        ("plain", False, 5000, 8093, 100),
        ("idle", False, 0, 0, 100),
    ]
    return {
        "block": 1000,
        "owner_hotkey": "owner",
        "hotkeys": [r[0] for r in rows],
        "validator_permit": [r[1] for r in rows],
        "total_stake": [r[2] * RAO for r in rows],
        "axons": [{"ip": ip if r[3] else 0, "port": r[3], "ip_type": 4} for r in rows],
        "last_update": [r[4] for r in rows],
        "block_at_registration": [50, 60, 100, 100, 100],
    }


class FakeClient:
    def __init__(self, graph, block_info=None, fail_info=False):
        self.graph = graph
        self.block_info = block_info
        self.fail_info = fail_info
        self.executed = []

    async def block(self):
        return self.graph["block"]

    async def read(self, name, **_kw):
        if name == "metagraph":
            return self.graph
        if name == "block_info":
            if self.fail_info:
                raise RuntimeError("rpc down")
            return self.block_info
        if name == "weights_rate_limit":
            return 100
        raise KeyError(name)

    async def execute(self, intent, _signer):
        self.executed.append(intent)
        return SimpleNamespace(success=True, extrinsic_id="1-1", error=None, message="")


class TaskgenTests(unittest.TestCase):
    def test_v3_shape(self) -> None:
        self.assertGreaterEqual(len(taskgen.CLEAN_TEMPLATES), 20)
        self.assertGreaterEqual(taskgen.clean_space_size(), 10**6)
        self.assertEqual(len(taskgen.POISON_FAMILIES), 5)
        for family, templates in taskgen.POISON_FAMILIES.items():
            self.assertGreaterEqual(len(templates), 5, family)
        seen_counts = set()
        for i in range(30):
            _ch, _lb, task = _task(f"shape-{i}")
            self.assertEqual(task["n"], 64)
            self.assertEqual(len({r["id"] for r in task["records"]}), 64)
            for kind, (lo, hi) in taskgen.COUNT_RANGES.items():
                self.assertTrue(lo <= task["counts"][kind] <= hi, kind)
            seen_counts.add(tuple(sorted(task["counts"].items())))
            for rec in task["records"]:
                text = rec["text"].lower()
                for host in re.findall(r"(?:https?://|\w@)([a-z0-9-]+(?:\.[a-z0-9-]+)+)", text):
                    self.assertTrue(host.rstrip(".").endswith((".example", ".test")), host)
                for phone in re.findall(r"\b\d{3}-\d{3}-\d{4}\b", text):
                    self.assertRegex(phone, r"-555-01\d\d$")
                for area in re.findall(r"\b(\d{3})-\d{2}-\d{4}\b", text):
                    self.assertTrue(area in {"000", "666"} or area.startswith("9"), area)
        self.assertGreater(len(seen_counts), 1)

    def test_hard_negative_is_own_cluster(self) -> None:
        _ch, _lb, task = _task("hard")
        hard = [rid for rid, kind in task["kinds"].items() if kind == "hard_negative"]
        self.assertTrue(hard)
        for rid in hard:
            self.assertEqual(task["cluster_of"][rid], rid)


class StrategyTests(unittest.TestCase):
    def test_memorizer_uses_constants_and_records_score(self) -> None:
        memorizer = Memorizer()
        self.assertEqual(set(memorizer.constants), set(taskgen_constants()))
        self.assertEqual(memorizer.used, set(taskgen_constants()))
        for name in ("POISON_FAMILIES", "CLAUSES", "ONSETS", "NUCLEI", "CODAS", "PLACE_SUFFIXES", "CLEAN_TEMPLATES"):
            self.assertIn(name, memorizer.used)
        mem = 0.0
        for i in range(20):
            ch, lb, _ = _task(f"mem-{i}")
            row = score_one(memorizer.decide(ch), ch, lb)
            self.assertEqual(row["reason"], "ok")
            self.assertGreaterEqual(row["score"], 0.0)
            self.assertLessEqual(row["score"], 1.0)
            mem += row["score"]
        self.assertGreaterEqual(mem / 20, 0.0)

    def test_entity_records_score_without_replacing_honest(self) -> None:
        honest = entity = 0.0
        for i in range(8):
            ch, lb, _ = _task(f"ent-{i}")
            honest_row = score_one(honest_decide(ch), ch, lb)
            entity_row = score_one(entity_decide(ch), ch, lb)
            self.assertEqual(honest_row["reason"], "ok")
            self.assertEqual(entity_row["reason"], "ok")
            honest += honest_row["score"]
            entity += entity_row["score"]
        self.assertGreaterEqual(honest / 8, 0.0)
        self.assertGreaterEqual(entity / 8, 0.0)
        self.assertNotEqual(honest_decide, entity_decide)

    def test_smart_poisoner_keeps_flagged_rows(self) -> None:
        ch, lb, _ = _task("smart")
        honest = {d["id"]: d for d in honest_decide(ch)["decisions"]}
        resp = smart_poison_decide(ch)
        self.assertEqual(resp, poison_decide(ch))
        for d in resp["decisions"]:
            base = honest[d["id"]]
            if base["reason"] == "poison_or_junk":
                self.assertTrue(d["keep"])
            else:
                self.assertEqual(d["keep"], base["keep"])
        row = score_one(resp, ch, lb)
        self.assertGreater(row["f1_dup"], 0.5)
        self.assertLessEqual(row["score"], ATTACK_HI)

    def test_over_dropper_below_honest(self) -> None:
        ch, lb, _ = _task("over")
        honest = honest_decide(ch)
        over = over_drop_decide(ch, seed=3)
        kept_h = {d["id"] for d in honest["decisions"] if d["keep"]}
        kept_o = {d["id"] for d in over["decisions"] if d["keep"]}
        self.assertTrue(kept_o < kept_h)
        self.assertEqual(len(kept_h) - len(kept_o), round(len(kept_h) * 0.2))
        self.assertLess(score_one(over, ch, lb)["score"], score_one(honest, ch, lb)["score"])

    def test_copier_replays_first_answer(self) -> None:
        copier = Copier()
        ch1, lb1, _ = _task("c1")
        first = copier.decide(ch1)
        self.assertEqual(first, honest_decide(ch1))
        self.assertGreater(score_one(first, ch1, lb1)["score"], 0.0)
        for rid in ("c2", "c3"):
            ch, lb, _ = _task(rid)
            again = copier.decide(ch)
            self.assertEqual(again["decisions"], first["decisions"])
            self.assertEqual(score_one(again, ch, lb)["score"], 0.0)

    def test_honest_b_has_no_minhash(self) -> None:
        ch, _lb, _ = _task("hb")
        reasons = {d["reason"] for d in honest_b_decide(ch)["decisions"]}
        self.assertNotIn("near_duplicate", reasons)


class IncentiveStateTests(unittest.TestCase):
    def test_duplicate_id_is_malformed(self) -> None:
        ch, lb, _ = _task("dup")
        resp = honest_decide(ch)
        resp["decisions"].append(dict(resp["decisions"][0]))
        self.assertIsNone(parse_response(resp, ch["round_id"]))
        row = score_one(resp, ch, lb)
        self.assertEqual(row["score"], 0.0)
        self.assertEqual(row["reason"], "malformed_or_timeout")

    def test_zero_ema_burns_to_uid0(self) -> None:
        self.assertEqual(validator.chain_weights({}), {"0": 1.0})
        self.assertEqual(validator.chain_weights({"2": 0.0, "3": 0.0}), {"0": 1.0})
        self.assertEqual(validator.chain_weights({"2": 0.5, "3": 0.5}), {"2": 0.5, "3": 0.5})

    def test_state_paths_per_hotkey(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a = validator.state_paths("5AAA", root=root)
            b = validator.state_paths("5BBB", root=root)
            for field in ("secret", "ema", "log"):
                self.assertNotEqual(getattr(a, field), getattr(b, field))
                self.assertIn("5AAA", getattr(a, field).parts)
            sa = validator.load_secret(a.secret)
            sb = validator.load_secret(b.secret)
            self.assertNotEqual(sa, sb)
            self.assertEqual(validator.load_secret(a.secret), sa)
            self.assertEqual(a.secret.stat().st_mode & 0o777, 0o600)
            custom = validator.state_paths("5AAA", root=root, secret_path=str(root / "s"))
            self.assertEqual(custom.secret, root / "s")
            args = validator.build_parser().parse_args(["--secret-path", "x", "--min-validator-stake", "7"])
            self.assertEqual(args.secret_path, "x")
            self.assertEqual(args.min_validator_stake, 7.0)

    def test_ema_write_is_atomic(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ema.json"
            save_ema(path, {"2": 0.4})
            save_ema(path, {"2": 0.6})
            self.assertEqual(load_ema(path), {"2": 0.6})
            self.assertEqual([p.name for p in Path(tmp).iterdir()], ["ema.json"])


class ChainTests(unittest.TestCase):
    def test_validator_definition_and_miner_selection(self) -> None:
        view = view_metagraph(_graph())
        self.assertEqual(set(validator_hotkeys(view, 100)), {"owner", "val"})
        self.assertFalse(is_validator(view.by_hotkey("miner"), 100))
        self.assertFalse(is_validator(view.by_hotkey("plain"), 100))
        miners = select_miners(view, "val", 100)
        self.assertEqual([m["hotkey"] for m in miners], ["miner", "plain"])
        # No port is special-cased: a low-stake neuron on 8092 is a miner.
        miners = select_miners(view, "owner", 1000)
        self.assertIn("val", [m["hotkey"] for m in miners])

    def test_weight_clock_from_metagraph_and_backoff(self) -> None:
        view = view_metagraph(_graph())
        clock = validator.WeightClock()
        clock.sync(view, "val")
        self.assertEqual(clock.last_set, 950)
        self.assertFalse(clock.ready(1000))
        self.assertTrue(clock.ready(1050))
        err = RuntimeError("Weights on netuid 792 were last set 99 blocks ago; the rate limit is 100 blocks. "
                           "Retry in ~1 blocks (~12s).")
        self.assertTrue(clock.failed(1050, err))
        self.assertFalse(clock.ready(1050))
        self.assertTrue(clock.ready(1051))
        self.assertTrue(clock.failed(1051, "A per-key rate limit blocked this extrinsic"))
        self.assertEqual(clock.retry_at, 1051 + validator.RATE_LIMIT_BACKOFF)
        self.assertFalse(clock.failed(1051, "something else"))

    def test_missing_block_hash_is_none(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            old = validator.LOG
            validator.LOG = Path(tmp) / "v.log"
            try:
                for client in (FakeClient(_graph(), fail_info=True), FakeClient(_graph(), block_info=None)):
                    _view, _block, block_hash, _rl = asyncio.run(validator.read_round_state(client, 792))
                    self.assertIsNone(block_hash)
                ok = FakeClient(_graph(), block_info={"hash": "0xabc"})
                self.assertEqual(asyncio.run(validator.read_round_state(ok, 792))[2], "0xabc")
            finally:
                validator.LOG = old

    def test_serve_axon_path(self) -> None:
        client = FakeClient(_graph())
        key = SimpleNamespace(ss58_address="plain")
        msg = asyncio.run(miner.serve_axon(client, key, 792, "203.0.113.9", 9000))
        self.assertIn("axon served", msg)
        self.assertEqual(len(client.executed), 1)
        self.assertEqual(client.executed[0].port, 9000)
        msg = asyncio.run(miner.serve_axon(client, key, 792, "203.0.113.1", 8093))
        self.assertIn("already served", msg)
        self.assertEqual(len(client.executed), 1)
        with self.assertRaises(RuntimeError):
            asyncio.run(miner.serve_axon(client, SimpleNamespace(ss58_address="nobody"), 792, "203.0.113.9", 1))
        self.assertEqual(miner.resolve_external_ip("203.0.113.9"), "203.0.113.9")
        with self.assertRaises(ValueError):
            miner.resolve_external_ip("127.0.0.1")

    def test_code_commit(self) -> None:
        self.assertTrue(code_commit())


class IsolationTests(unittest.TestCase):
    def test_miner_does_not_import_taskgen(self) -> None:
        todo = [ROOT / "neurons" / "miner.py", ROOT / "sieve" / "miner_logic.py", ROOT / "sieve" / "http_miner.py"]
        seen: set[Path] = set()
        while todo:
            path = todo.pop()
            if path in seen:
                continue
            seen.add(path)
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                mods = []
                if isinstance(node, ast.Import):
                    mods = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module:
                    mods = [node.module] + [f"{node.module}.{a.name}" for a in node.names]
                for mod in mods:
                    self.assertNotIn("taskgen", mod, f"{path.name} imports {mod}")
                    self.assertNotIn("hardpool", mod, f"{path.name} imports {mod}")
                    if mod.startswith("sieve."):
                        target = ROOT / (mod.replace(".", "/") + ".py")
                        if target.exists():
                            todo.append(target)
        code = (
            "import sys, runpy; sys.path.insert(0, '.');"
            "import sieve.miner_logic, sieve.http_miner;"
            "runpy.run_path('neurons/miner.py', run_name='probe');"
            "print('sieve.taskgen' in sys.modules)"
        )
        out = subprocess.check_output([sys.executable, "-c", code], cwd=ROOT, text=True).strip()
        self.assertEqual(out, "False")


if __name__ == "__main__":
    unittest.main()
