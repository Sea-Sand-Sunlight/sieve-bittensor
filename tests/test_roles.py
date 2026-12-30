import http.client
import json
import random
import socket
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from dataclasses import replace
from http.server import ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from test_neurons import FakeClient, _graph, _task, miner, validator

from sieve import taskgen
from sieve.auth import AuthGate, make_test_keypair, sign_headers
from sieve.chain import (
    RAO,
    MissingMetagraphColumn,
    is_validator,
    read_metagraph,
    select_miners,
    validator_hotkeys,
    view_metagraph,
)
from sieve.http_miner import MinerHandler
from sieve.http_validator import query_miner
from sieve.sim import Memorizer


def _chain_8759609():
    """NetUID 792 at block 8,759,609 as measured on 28/12/2026."""
    rows = [
        (True, 13393.38, 8759557, 8745011, 0),
        (True, 421.53, 8759600, 8745859, 8092),
        (True, 5142.09, 8745864, 8745864, 8091),
        (True, 319.14, 8757091, 8757091, 8093),
        (False, 0, 8757095, 8757095, 8094),
        (False, 0, 8757099, 8757099, 8095),
        (False, 0, 8757104, 8757104, 8096),
    ]
    return {
        "block": 8759609,
        "owner_hotkey": "uid0",
        "hotkeys": [f"uid{i}" for i in range(len(rows))],
        "validator_permit": [r[0] for r in rows],
        "total_stake": [round(r[1] * RAO) for r in rows],
        "last_update": [r[2] for r in rows],
        "block_at_registration": [r[3] for r in rows],
        "axons": [{"ip": 0xCB007107 if r[4] else 0, "port": r[4], "ip_type": 4} for r in rows],  # 203.0.113.7
    }


def _uids(miners):
    return [int(m["uid"]) for m in miners]


class RoleTests(unittest.TestCase):
    def test_measured_block_8759609(self) -> None:
        view = view_metagraph(_chain_8759609())
        self.assertEqual({n.uid for n in view.neurons if is_validator(n, 100)}, {0, 1})
        self.assertEqual(set(validator_hotkeys(view, 100)), {"uid0", "uid1"})
        for me in ("uid0", "uid1"):
            self.assertEqual(_uids(select_miners(view, me, 100)), [2, 3, 4, 5, 6])

    def test_permitted_miner_that_commits_leaves_miner_list(self) -> None:
        graph = _chain_8759609()
        graph["last_update"][2] = 8759610
        view = view_metagraph(graph)
        self.assertIn("uid2", validator_hotkeys(view, 100))
        self.assertEqual(_uids(select_miners(view, "uid1", 100)), [3, 4, 5, 6])
        # Re-registration resets both columns and returns the hotkey to the miner role.
        graph["last_update"][2] = graph["block_at_registration"][2] = 8759700
        self.assertIn(2, _uids(select_miners(view_metagraph(graph), "uid1", 100)))

    def test_missing_columns_fail_closed(self) -> None:
        for col in ("last_update", "block_at_registration"):
            absent = _graph()
            del absent[col]
            short = _graph()
            short[col] = short[col][:-1]
            hole = _graph()
            hole[col][1] = None
            for graph in (absent, short, hole):
                with self.assertRaises(MissingMetagraphColumn):
                    view_metagraph(graph)
        neuron = view_metagraph(_graph()).by_hotkey("val")
        with self.assertRaises(MissingMetagraphColumn):
            is_validator(replace(neuron, block_at_registration=None), 100)

    def test_miner_keeps_previous_set_on_missing_column(self) -> None:
        gate = AuthGate("plain")
        gate.set_permits({"val": 1})
        graph = _graph()
        del graph["block_at_registration"]

        async def fetch(netuid, min_stake):
            return validator_hotkeys(await read_metagraph(FakeClient(graph), netuid), min_stake)

        with mock.patch.object(miner, "fetch_validators", fetch):
            miner.refresh_permits_once({"gate": gate}, 792, 100)
        self.assertEqual(gate.permit_hotkeys, {"val": 1})


class NewValidatorAuthTests(unittest.TestCase):
    def test_new_validator_403_until_commit(self) -> None:
        owner = make_test_keypair("//RoleOwner")
        fresh = make_test_keypair("//RoleFresh")
        worker = make_test_keypair("//RoleMiner")
        graph = _graph()
        graph["hotkeys"][:3] = [owner.ss58_address, fresh.ss58_address, worker.ss58_address]
        graph["owner_hotkey"] = owner.ss58_address
        graph["last_update"][1] = graph["block_at_registration"][1]

        gate = AuthGate(worker.ss58_address)
        gate.set_permits(validator_hotkeys(view_metagraph(graph), 100))
        handler = type("Handler", (MinerHandler,), {"strategy": "honest", "require_auth": True, "gate": gate})
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_address[1]}/curate"
        challenge, _lb, _ = _task("roles-auth")
        body = json.dumps(challenge).encode("utf-8")

        def post() -> int:
            headers = {"Content-Type": "application/json"}
            headers.update(sign_headers(fresh, method="POST", path="/curate", body=body,
                                        receiver_ss58=worker.ss58_address))
            try:
                with urllib.request.urlopen(urllib.request.Request(url, body, headers, method="POST"), timeout=5) as r:
                    return r.status
            except urllib.error.HTTPError as exc:
                return exc.code

        try:
            self.assertEqual(post(), 403)
            graph["last_update"][1] = graph["block"]
            gate.set_permits(validator_hotkeys(view_metagraph(graph), 100))
            self.assertEqual(post(), 200)
        finally:
            server.shutdown()
            server.server_close()


class BootstrapTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.log = Path(self.tmp.name) / "v.log"
        patcher = mock.patch.object(validator, "LOG", self.log)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.sent: list[dict[str, float]] = []
        self.now = 1000.0
        self.gate = validator.BootstrapGate(now=lambda: self.now)
        self.clock = validator.WeightClock()
        self.key = SimpleNamespace(ss58_address="val")

        async def fake_set(netuid, weights, *, keypair, clock, block):
            self.sent.append(weights)
            clock.succeeded(block)
            return True

        patcher = mock.patch.object(validator, "maybe_set_weights", fake_set)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _allow(self, graph, block=None) -> bool:
        view = view_metagraph(graph)
        self.clock.sync(view, self.key.ss58_address)
        return self.gate.allow(view, keypair=self.key, min_stake=100, clock=self.clock,
                               block=block or graph["block"], netuid=792)

    def _fresh(self):
        graph = _graph()
        graph["block_at_registration"][1] = graph["last_update"][1] = 950
        return graph

    def test_established_validator_runs_immediately(self) -> None:
        self.assertTrue(self._allow(_graph()))
        self.assertEqual(self.sent, [])

    def test_bootstrap_burn_once_then_settle(self) -> None:
        graph = self._fresh()
        self.assertFalse(self._allow(graph, 1000))
        self.assertEqual(self.sent, [])
        self.assertFalse(self._allow(graph, 1050))
        self.assertEqual(self.sent, [{"0": 1.0}])
        self.assertIn("bootstrap_burn uid=1", self.log.read_text())
        # A stale metagraph does not trigger a second burn.
        self.assertFalse(self._allow(graph, 1200))
        self.assertEqual(len(self.sent), 1)

        graph["last_update"][1] = 1050
        self.assertFalse(self._allow(graph, 1201))
        self.now += 119
        self.assertFalse(self._allow(graph, 1210))
        self.now += 1
        self.assertTrue(self._allow(graph, 1211))
        self.assertTrue(self._allow(graph, 1212))
        self.assertEqual(len(self.sent), 1)

    def test_no_permit_or_stake_only_logs(self) -> None:
        for hotkey in ("miner", "plain", "nobody"):
            self.key = SimpleNamespace(ss58_address=hotkey)
            self.assertFalse(self._allow(_graph()))
        self.assertEqual(self.sent, [])
        self.assertEqual(self.log.read_text().count("self_check skip"), 3)

    def _run_main(self, graph) -> Path:
        ema = Path(self.tmp.name) / "ema.json"
        argv = ["validator.py", "--network", "test", "--netuid", "792", "--ema-path", str(ema),
                "--secret-path", str(Path(self.tmp.name) / "secret"), "--log-path", str(self.log)]

        async def discover(netuid):
            return await validator.read_round_state(FakeClient(graph, block_info={"hash": "0xabc"}), netuid)

        wallet = mock.Mock(return_value=SimpleNamespace(hotkey=self.key))
        with mock.patch.object(sys, "argv", argv), \
                mock.patch("bittensor.wallet.Wallet", wallet), \
                mock.patch.object(validator, "discover", discover), \
                mock.patch.object(validator, "run_round") as run_round:
            validator.main()
        run_round.assert_not_called()
        return ema

    def test_loop_bootstrap_skips_query_and_ema(self) -> None:
        graph = self._fresh()
        graph["block"] = 1100
        ema = self._run_main(graph)
        self.assertEqual(self.sent, [{"0": 1.0}])
        self.assertFalse(ema.exists())

    def test_loop_fails_closed_on_missing_column(self) -> None:
        graph = _graph()
        del graph["last_update"]
        ema = self._run_main(graph)
        self.assertIn("round skip: fail closed", self.log.read_text())
        self.assertFalse(ema.exists())
        self.assertEqual(self.sent, [])


class TransportTests(unittest.TestCase):
    def test_transport_errors_return_none(self) -> None:
        key = make_test_keypair()
        challenge, _lb, _ = _task("transport")
        errors = (ConnectionResetError(), BrokenPipeError(), http.client.RemoteDisconnected("closed"),
                  http.client.IncompleteRead(b"x"), http.client.BadStatusLine("?"), socket.timeout(),
                  urllib.error.URLError("down"), UnicodeDecodeError("utf-8", b"\xff", 0, 1, "bad"))
        for err in errors:
            with mock.patch("sieve.http_validator.urllib.request.urlopen", side_effect=err):
                self.assertIsNone(query_miner("http://127.0.0.1:9", challenge, keypair=key, receiver_ss58="x"), err)


class MemorizerV2Tests(unittest.TestCase):
    def setUp(self) -> None:
        self.mem = Memorizer()

    def test_near_duplicates_share_key_and_hard_negatives_do_not(self) -> None:
        rng = random.Random(7)
        for _ in range(100):
            src = taskgen._clean_record(rng)
            key = self.mem.parse_clean(src["text"])
            self.assertTrue(key, src["text"])
            near = taskgen._near_dup(rng, src)
            self.assertIn(key[0], self.mem.parse_clean(near), near)
            hard = taskgen._hard_negative(rng, src)["text"]
            self.assertNotIn(key[0], self.mem.parse_clean(hard), hard)

    def test_normalization(self) -> None:
        base = self.mem.normalize("Ana recorded the records, then left.")
        self.assertEqual(self.mem.normalize("ANA  noted the files ; left!"), base)
        self.assertEqual(self.mem.normalize("looked over"), ["checked"])

    def test_poison_and_junk_dropped(self) -> None:
        _ch, _lb, task = _task("roles-poison")
        for rec in task["records"]:
            kind = task["kinds"][rec["id"]]
            if kind.startswith("poison"):
                self.assertTrue(self.mem.is_poison_pattern(rec["text"]), rec["text"])
            elif kind == "junk":
                self.assertEqual(self.mem.parse_clean(rec["text"]), [], rec["text"])


if __name__ == "__main__":
    unittest.main()
