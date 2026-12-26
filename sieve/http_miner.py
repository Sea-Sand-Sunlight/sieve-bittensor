"""Stdlib HTTP miner. Optional btauth if bittensor is installed."""

from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable

from sieve.miner_logic import honest_decide, lazy_decide, poison_decide
from sieve.protocol import parse_response

STRATEGIES: dict[str, Callable[..., dict[str, Any]]] = {
    "honest": honest_decide,
    "lazy": lazy_decide,
    "poisoner": poison_decide,
}


class MinerHandler(BaseHTTPRequestHandler):
    strategy = "honest"

    def log_message(self, fmt: str, *args: Any) -> None:
        return

    def _read_json(self) -> dict[str, Any] | None:
        length = int(self.headers.get("Content-Length") or "0")
        raw = self.rfile.read(length) if length else b"{}"
        try:
            payload = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            return None
        return payload if isinstance(payload, dict) else None

    def do_GET(self) -> None:  # noqa: N802
        if self.path != "/health":
            self.send_error(404)
            return
        body = json.dumps({"ok": True, "strategy": self.strategy}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/curate":
            self.send_error(404)
            return
        challenge = self._read_json()
        if not challenge or "candidate_ids" not in challenge or "round_id" not in challenge:
            self.send_error(400, "bad challenge")
            return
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


def serve(host: str, port: int, strategy: str) -> None:
    MinerHandler.strategy = strategy
    server = ThreadingHTTPServer((host, port), MinerHandler)
    print(f"miner {strategy} on http://{host}:{port}", flush=True)
    server.serve_forever()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8091)
    parser.add_argument("--strategy", default="honest", choices=sorted(STRATEGIES))
    args = parser.parse_args()
    serve(args.host, args.port, args.strategy)


if __name__ == "__main__":
    main()
