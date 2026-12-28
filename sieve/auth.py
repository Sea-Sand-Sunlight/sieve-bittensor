"""btauth/1 helpers. Local tests use ephemeral sr25519 keypairs, never wallet files."""

from __future__ import annotations

import time
from typing import Any, Mapping

MAX_AGE_S = 30.0
ALLOWED_SKEW_S = 2.0


def _bt():
    import bittensor as bt

    return bt


def make_test_keypair(uri: str = "//SieveTestValidator"):
    from bittensor.keyfiles import Keypair

    return Keypair.create_from_uri(uri)


def sign_headers(
    keypair: Any,
    *,
    method: str,
    path: str,
    body: bytes,
    receiver_ss58: str | None,
    nonce_ns: int | None = None,
) -> dict[str, str]:
    bt = _bt()
    return bt.http_auth.sign(
        keypair,
        method=method,
        path=path,
        body=body,
        receiver_ss58=receiver_ss58,
        nonce_ns=nonce_ns,
    )


class AuthGate:
    """Verify btauth/1, freshness, replay, and validator permit."""

    def __init__(self, self_hotkey_ss58: str) -> None:
        self.self_hotkey_ss58 = self_hotkey_ss58
        self.permit_hotkeys: dict[str, int] = {}
        self._nonce_store = None

    def set_permits(self, permits: Mapping[str, int]) -> None:
        self.permit_hotkeys = {str(k): int(v) for k, v in permits.items()}

    def verify(
        self,
        headers: Mapping[str, str],
        body: bytes,
        *,
        method: str,
        path: str,
        now_ns: int | None = None,
    ) -> str:
        bt = _bt()
        lowered = {str(k).lower(): str(v) for k, v in headers.items()}
        sender = lowered.get(bt.http_auth.HEADER_HOTKEY.lower(), "")
        if sender not in self.permit_hotkeys:
            raise PermissionError("hotkey_without_permit")
        crypto_type = self.permit_hotkeys[sender]
        if self._nonce_store is None:
            self._nonce_store = bt.http_auth.InMemoryNonceStore()
        caller = bt.http_auth.verify(
            headers,
            body,
            method=method,
            path=path,
            self_hotkey_ss58=self.self_hotkey_ss58,
            expected_crypto_type=crypto_type,
            max_age=MAX_AGE_S,
            allowed_skew=ALLOWED_SKEW_S,
            require_receiver=True,
            nonce_store=self._nonce_store,
            now_ns=now_ns if now_ns is not None else time.time_ns(),
        )
        return caller.hotkey_ss58
