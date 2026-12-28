"""Stdlib HTTP miner. POST /curate requires btauth/1 from a permitted validator."""

from __future__ import annotations

import argparse
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable

from sieve.auth import AuthGate
from sieve.miner_logic import (
    honest_b_decide,
    honest_decide,
    lazy_decide,
    poison_decide,
    replay_decide,
)
from sieve.protocol import MAX_BODY_BYTES, challenge_records, parse_response

STRATEGIES: dict[str, Callable[..., dict[str, Any]]] = {
    "honest": honest_decide,
    "honest-b": honest_b_decide,
    "lazy": lazy_decide,
    "poisoner": poison_decide,
    "copier": replay_decide,
}


class MinerHandler(BaseHTTPRequestHandler):
    strategy = "honest"
    gate: AuthGate | None = None
    require_auth = True
    last_response: dict[str, Any] | None = None
    copier_lock = threading.Lock()

    def log_message(self, fmt: str, *args: Any) -> None:
        return

    def _read_raw(self) -> bytes | None:
        length = int(self.headers.get("Content-Length") or "0")
        if length < 0 or length > MAX_BODY_BYTES:
            return None
        return self.rfile.read(length) if length else b"{}"

    def do_GET(self) -> None:  # noqa: N802
        if self.path != "/health":
            self.send_error(404)
            return
        body = json.dumps({"ok": True, "strategy": self.strategy, "auth": "btauth/1"}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/curate":
            self.send_error(404)
            return
        raw = self._read_raw()
        if raw is None:
            self.send_error(413, "body too large")
            return
        if self.require_auth:
            if self.gate is None:
                self.send_error(503, "auth gate missing")
                return
            lowered = {str(k).lower(): str(v) for k, v in self.headers.items()}
            if "x-bittensor-signature" not in lowered or "x-bittensor-hotkey" not in lowered:
                self.send_error(401, "unsigned_or_bad_auth")
                return
            try:
                self.gate.verify(self.headers, raw, method="POST", path="/curate")
            except PermissionError:
                self.send_error(403, "hotkey without permit")
                return
            except Exception:
                self.send_error(401, "unsigned_or_bad_auth")
                return
        try:
            challenge = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            self.send_error(400, "bad json")
            return
        if not isinstance(challenge, dict) or "round_id" not in challenge:
            self.send_error(400, "bad challenge")
            return
        if not challenge_records(challenge):
            self.send_error(400, "bad challenge")
            return
        if self.strategy == "copier":
            with self.copier_lock:
                response = replay_decide(challenge, self.last_response)
                if parse_response(response, challenge["round_id"]) is None:
                    # First round has nothing to replay; emit a well-formed keep-all
                    # so the next round can replay stale ids and score 0.
                    response = lazy_decide(challenge)
                MinerHandler.last_response = response
        else:
            decide = STRATEGIES.get(self.strategy, honest_decide)
            response = decide(challenge)
        if parse_response(response, challenge["round_id"]) is None:
            self.send_error(500, "miner produced invalid response")
            return
        body = json.dumps(response).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def serve(
    host: str,
    port: int,
    strategy: str,
    *,
    self_hotkey_ss58: str,
    permits: dict[str, int],
    require_auth: bool = True,
) -> None:
    MinerHandler.strategy = strategy
    MinerHandler.require_auth = require_auth
    gate = AuthGate(self_hotkey_ss58)
    gate.set_permits(permits)
    MinerHandler.gate = gate
    server = ThreadingHTTPServer((host, port), MinerHandler)
    print(f"miner {strategy} on http://{host}:{port} auth={require_auth}", flush=True)
    server.serve_forever()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8091)
    parser.add_argument("--strategy", default="honest", choices=sorted(STRATEGIES))
    parser.add_argument("--hotkey-ss58", required=True)
    parser.add_argument("--permit", action="append", default=[], help="validator ss58:crypto_type")
    parser.add_argument("--no-auth", action="store_true")
    args = parser.parse_args()
    permits = {}
    for item in args.permit:
        ss58, _, crypto = item.partition(":")
        permits[ss58] = int(crypto or "1")
    serve(
        args.host,
        args.port,
        args.strategy,
        self_hotkey_ss58=args.hotkey_ss58,
        permits=permits,
        require_auth=not args.no_auth,
    )


if __name__ == "__main__":
    main()
