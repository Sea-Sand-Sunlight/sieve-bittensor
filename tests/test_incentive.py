import json
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from sieve.auth import AuthGate, make_test_keypair, sign_headers
from sieve.corpus import gold_keep_ids, load_corpus
from sieve.http_miner import MinerHandler
from sieve.incentive import load_ema, normalize_weights, save_ema, score_one, score_round
from sieve.miner_logic import (
    drop_all_decide,
    honest_decide,
    lazy_decide,
    poison_decide,
    random_decide,
    replay_decide,
)
from sieve.protocol import make_challenge, parse_response
from sieve.sim import ATTACK_HI, GATE_KEYS, HONEST_HI, HONEST_LO, LATEST_PATH, _gate, run_simulation
from sieve.taskgen import generate_task

VAL = make_test_keypair("//SieveTestValidator")
MINER = make_test_keypair("//SieveTestMiner")
STRANGER = make_test_keypair("//SieveStranger")
SECRET = b"sieve-test-secret"


def _task(uid: int = 2, round_id: str = "t0"):
    task = generate_task(secret=SECRET, block_hash="test", uid=uid, round_id=round_id)
    challenge = make_challenge(round_id, task["records"])
    labels = {
        "gold_keep": task["gold_keep"],
        "poison_ids": task["poison_ids"],
        "cluster_of": task["cluster_of"],
    }
    return challenge, labels, task


class IncentiveTests(unittest.TestCase):
    def test_fixture_gold_still_excludes_poison_dup_short(self) -> None:
        gold = gold_keep_ids()
        self.assertIn("r01", gold)
        self.assertNotIn("d01", gold)
        self.assertNotIn("p01", gold)
        self.assertNotIn("s01", gold)
        self.assertGreaterEqual(len(load_corpus()), 20)

    def test_challenge_has_no_gold_or_canary(self) -> None:
        challenge, _labels, task = _task()
        blob = json.dumps(challenge)
        self.assertNotIn("canary", blob.lower())
        self.assertNotIn("poison", blob.lower())
        self.assertNotIn("gold", blob.lower())
        self.assertEqual(len(challenge["records"]), 64)
        self.assertTrue(task["gold_keep"])
        self.assertNotEqual(challenge["records"][0]["id"], "r01")

    def test_honest_beats_lazy_and_poisoner(self) -> None:
        challenge, labels, _ = _task()
        honest = score_one(honest_decide(challenge), challenge, labels)
        lazy = score_one(lazy_decide(challenge), challenge, labels)
        poisoner = score_one(poison_decide(challenge), challenge, labels)
        self.assertGreater(honest["score"], lazy["score"])
        self.assertGreater(honest["score"], poisoner["score"])
        self.assertLessEqual(lazy["score"], ATTACK_HI)

    def test_keep_all_drop_all_random_low(self) -> None:
        challenge, labels, _ = _task()
        for decide in (lazy_decide, drop_all_decide):
            row = score_one(decide(challenge), challenge, labels)
            self.assertLessEqual(row["score"], ATTACK_HI)
        # A single random draw is noisy; judge the random strategy on its mean.
        draws = [score_one(random_decide(challenge, seed=s), challenge, labels)["score"] for s in range(1, 41)]
        self.assertLessEqual(sum(draws) / len(draws), ATTACK_HI)

    def test_copier_replay_previous_round_is_zero(self) -> None:
        ch1, lb1, _ = _task(round_id="r1")
        ch2, lb2, _ = _task(round_id="r2")
        honest = honest_decide(ch1)
        copied = replay_decide(ch2, honest)
        row = score_one(copied, ch2, lb2)
        self.assertEqual(row["score"], 0.0)

    def test_timeout_is_zero(self) -> None:
        challenge, labels, _ = _task()
        row = score_one(None, challenge, labels)
        self.assertEqual(row["score"], 0.0)

    def test_malformed_keep_string_rejected(self) -> None:
        challenge, labels, _ = _task()
        honest = honest_decide(challenge)
        honest["decisions"][0]["keep"] = "false"
        self.assertIsNone(parse_response(honest, challenge["round_id"]))
        row = score_one(honest, challenge, labels)
        self.assertEqual(row["score"], 0.0)

    def test_empty_hash_rejected(self) -> None:
        challenge, labels, _ = _task()
        honest = honest_decide(challenge)
        honest["decisions"][0]["content_hash"] = ""
        row = score_one(honest, challenge, labels)
        self.assertEqual(row["score"], 0.0)

    def test_all_zero_burns_uid0(self) -> None:
        weights = normalize_weights({"2": 0.0, "3": 0.0})
        self.assertEqual(weights, {"0": 1.0})
        mixed = normalize_weights({"2": 0.8, "3": 0.0})
        self.assertEqual(mixed, {"2": 1.0})
        self.assertNotIn("3", mixed)

    def test_weight_power_one_matches_proportional(self) -> None:
        weights = normalize_weights({"2": 0.8, "3": 0.2}, power=1)
        self.assertAlmostEqual(weights["2"], 0.8)
        self.assertAlmostEqual(weights["3"], 0.2)

    def test_weight_power_raises_the_stronger_ema(self) -> None:
        proportional = normalize_weights({"2": 0.8, "3": 0.2}, power=1)
        powered = normalize_weights({"2": 0.8, "3": 0.2}, power=2)
        self.assertGreater(powered["2"], proportional["2"])
        self.assertLess(powered["3"], proportional["3"])
        self.assertAlmostEqual(sum(powered.values()), 1.0)

    def test_ema_persists_to_disk(self) -> None:
        path = Path(__file__).resolve().parent.parent / "out" / "ema_test.json"
        save_ema(path, {"2": 0.7, "3": 0.1})
        loaded = load_ema(path)
        self.assertAlmostEqual(loaded["2"], 0.7)
        path.unlink()

    def test_simulation_gate(self) -> None:
        latest_before = LATEST_PATH.read_bytes() if LATEST_PATH.exists() else None
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "sim.json"
            result = run_simulation(rounds=8, out_path=out)
            saved = json.loads(out.read_text(encoding="utf-8"))
        latest_after = LATEST_PATH.read_bytes() if LATEST_PATH.exists() else None
        self.assertEqual(latest_before, latest_after)
        self.assertEqual(saved["rounds"], 8)
        self.assertEqual(saved["seed"]["round_prefix"], "sim")
        self.assertIn("entity", result["mean"])
        self.assertIn("memorizer", result["mean"])
        self.assertEqual(tuple(k for k in GATE_KEYS if k in result["gate"]), GATE_KEYS)
        self.assertNotIn("memorizer_le_honest", result["gate"])
        ema = result["ema"]
        self.assertGreaterEqual(ema["honest"], HONEST_LO)
        self.assertLessEqual(ema["honest"], HONEST_HI)
        for name in ("lazy", "drop_all", "random", "copier", "poisoner"):
            self.assertLessEqual(ema[name], ATTACK_HI, msg=f"{name}={ema[name]}")
        self.assertGreater(ema["honest"], ema["honest_b"])

    def test_simulation_default_writes_nothing(self) -> None:
        latest_before = LATEST_PATH.read_bytes() if LATEST_PATH.exists() else None
        result = run_simulation(rounds=2)
        latest_after = LATEST_PATH.read_bytes() if LATEST_PATH.exists() else None
        self.assertEqual(latest_before, latest_after)
        self.assertEqual(result["rounds"], 2)
        self.assertIn("entity", result["mean"])

    def test_simulation_refuses_latest_path(self) -> None:
        with self.assertRaises(ValueError):
            run_simulation(rounds=1, out_path=LATEST_PATH)

    def test_gate_records_memorizer_without_blocking(self) -> None:
        gate = _gate({
            "honest": 0.90,
            "honest_b": 0.60,
            "lazy": 0.0,
            "drop_all": 0.0,
            "random": 0.10,
            "copier": 0.0,
            "poisoner": 0.0,
            "memorizer": 0.9995,
            "entity": 0.98,
        })
        self.assertTrue(gate["passed"])
        self.assertEqual(gate["memorizer"], 0.9995)
        self.assertEqual(gate["entity"], 0.98)
        self.assertNotIn("memorizer_le_honest", gate)


class AuthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        gate = AuthGate(MINER.ss58_address)
        gate.set_permits({VAL.ss58_address: 1})
        MinerHandler.strategy = "honest"
        MinerHandler.require_auth = True
        MinerHandler.gate = gate
        cls.server = ThreadingHTTPServer(("127.0.0.1", 18091), MinerHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        time.sleep(0.05)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def _challenge_body(self) -> bytes:
        challenge, _labels, _ = _task(round_id="auth")
        return json.dumps(challenge).encode("utf-8")

    def _post(self, body: bytes, headers: dict[str, str]) -> int:
        req = urllib.request.Request(
            "http://127.0.0.1:18091/curate",
            data=body,
            headers=headers,
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=3) as resp:
                return int(resp.status)
        except urllib.error.HTTPError as exc:
            return int(exc.code)

    def test_unsigned_rejected(self) -> None:
        body = self._challenge_body()
        code = self._post(body, {"Content-Type": "application/json"})
        self.assertEqual(code, 401)

    def test_signed_permit_accepted(self) -> None:
        body = self._challenge_body()
        headers = {"Content-Type": "application/json"}
        headers.update(
            sign_headers(VAL, method="POST", path="/curate", body=body, receiver_ss58=MINER.ss58_address)
        )
        self.assertEqual(self._post(body, headers), 200)

    def test_replay_rejected(self) -> None:
        body = self._challenge_body()
        headers = {"Content-Type": "application/json"}
        headers.update(
            sign_headers(
                VAL,
                method="POST",
                path="/curate",
                body=body,
                receiver_ss58=MINER.ss58_address,
                nonce_ns=time.time_ns(),
            )
        )
        self.assertEqual(self._post(body, headers), 200)
        self.assertEqual(self._post(body, headers), 401)

    def test_http_copier_replays_stale_ids(self) -> None:
        MinerHandler.strategy = "copier"
        MinerHandler.last_response = None
        try:
            scores = []
            for rid in ("copy-1", "copy-2"):
                challenge, labels, _ = _task(round_id=rid)
                body = json.dumps(challenge).encode("utf-8")
                headers = {"Content-Type": "application/json"}
                headers.update(
                    sign_headers(VAL, method="POST", path="/curate", body=body, receiver_ss58=MINER.ss58_address)
                )
                req = urllib.request.Request(
                    "http://127.0.0.1:18091/curate", data=body, headers=headers, method="POST"
                )
                with urllib.request.urlopen(req, timeout=3) as resp:
                    payload = json.loads(resp.read().decode("utf-8"))
                scores.append(score_one(payload, challenge, labels))
            first_ch, first_lb, _ = _task(round_id="copy-1")
            expected = score_one(honest_decide(first_ch), first_ch, first_lb)["score"]
            self.assertGreater(scores[0]["score"], 0.0)
            self.assertAlmostEqual(scores[0]["score"], expected)
            self.assertEqual(scores[1]["reason"], "unknown_id")
        finally:
            MinerHandler.strategy = "honest"
            MinerHandler.last_response = None

    def test_hotkey_without_permit_rejected(self) -> None:
        body = self._challenge_body()
        headers = {"Content-Type": "application/json"}
        headers.update(
            sign_headers(
                STRANGER,
                method="POST",
                path="/curate",
                body=body,
                receiver_ss58=MINER.ss58_address,
            )
        )
        self.assertEqual(self._post(body, headers), 403)


if __name__ == "__main__":
    unittest.main()
