"""Shared metagraph view and startup helpers for neurons. No task generation here."""

from __future__ import annotations

import ipaddress
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
RAO = 1_000_000_000
DEFAULT_MIN_VALIDATOR_STAKE = 100.0


@dataclass(frozen=True)
class NeuronView:
    uid: int
    hotkey: str
    permit: bool
    stake: float
    last_update: int
    axon: str | None
    block_at_registration: int


class MissingMetagraphColumn(RuntimeError):
    """A metagraph column needed to classify neurons is absent or incomplete."""


@dataclass(frozen=True)
class MetagraphView:
    block: int
    owner_hotkey: str
    neurons: tuple[NeuronView, ...]

    def by_hotkey(self, hotkey: str) -> NeuronView | None:
        return next((n for n in self.neurons if n.hotkey == hotkey), None)


def axon_url(axon: Any) -> str | None:
    if not isinstance(axon, dict):
        return None
    ip = axon.get("ip")
    port = int(axon.get("port") or 0)
    if not ip or not port:
        return None
    if isinstance(ip, int):
        if int(axon.get("ip_type") or 4) == 6:
            return f"http://[{ipaddress.IPv6Address(ip)}]:{port}"
        ip = str(ipaddress.IPv4Address(ip))
    if ip in {"0.0.0.0", "0"}:
        return None
    return f"http://{ip}:{port}"


def _required_column(graph: dict[str, Any], name: str, size: int) -> list[int]:
    """Read an integer column that must cover every neuron. Never defaults to 0."""
    col = graph.get(name)
    if col is None or isinstance(col, (str, bytes)):
        raise MissingMetagraphColumn(f"metagraph column {name} missing")
    try:
        values = list(col)
        if len(values) < size or any(v is None or isinstance(v, bool) for v in values[:size]):
            raise MissingMetagraphColumn(f"metagraph column {name} incomplete")
        return [int(v) for v in values[:size]]
    except (TypeError, ValueError) as exc:
        raise MissingMetagraphColumn(f"metagraph column {name} invalid") from exc


def view_metagraph(graph: dict[str, Any]) -> MetagraphView:
    """Build a view from the raw metagraph record. Stake is total_stake in whole units."""
    hotkeys = list(graph.get("hotkeys") or [])
    permits = list(graph.get("validator_permit") or [])
    stakes = list(graph.get("total_stake") or [])
    updates = _required_column(graph, "last_update", len(hotkeys))
    registered = _required_column(graph, "block_at_registration", len(hotkeys))
    axons = list(graph.get("axons") or [])

    def at(col: list[Any], i: int, default: Any) -> Any:
        return col[i] if i < len(col) and col[i] is not None else default

    neurons = tuple(
        NeuronView(
            uid=uid,
            hotkey=str(hk),
            permit=bool(at(permits, uid, False)),
            stake=int(at(stakes, uid, 0)) / RAO,
            last_update=updates[uid],
            axon=axon_url(at(axons, uid, None)),
            block_at_registration=registered[uid],
        )
        for uid, hk in enumerate(hotkeys)
    )
    return MetagraphView(block=int(graph.get("block") or 0), owner_hotkey=str(graph.get("owner_hotkey") or ""),
                         neurons=neurons)


def can_validate(neuron: NeuronView, min_stake: float) -> bool:
    """Permit and stake prerequisites shared by is_validator and the bootstrap burn."""
    if neuron.last_update is None or neuron.block_at_registration is None:
        raise MissingMetagraphColumn(f"uid {neuron.uid} lacks last_update or block_at_registration")
    return neuron.permit and neuron.stake >= min_stake


def is_validator(neuron: NeuronView, min_stake: float) -> bool:
    """Single role definition for both sides: permit, enough stake, and weights set since registration."""
    return can_validate(neuron, min_stake) and neuron.last_update > neuron.block_at_registration


def validator_hotkeys(view: MetagraphView, min_stake: float) -> dict[str, int]:
    return {n.hotkey: 1 for n in view.neurons if is_validator(n, min_stake)}


def select_miners(view: MetagraphView, self_hotkey: str, min_stake: float) -> list[dict[str, str]]:
    miners = []
    for n in view.neurons:
        if n.hotkey == self_hotkey or n.hotkey == view.owner_hotkey:
            continue
        if is_validator(n, min_stake):
            continue
        if not n.axon:
            continue
        miners.append({"uid": str(n.uid), "hotkey": n.hotkey, "url": n.axon})
    return miners


async def read_metagraph(client: Any, netuid: int) -> MetagraphView:
    graph = await client.read("metagraph", netuid=netuid)
    if not isinstance(graph, dict) or not graph.get("hotkeys"):
        raise RuntimeError(f"empty metagraph for netuid {netuid}")
    return view_metagraph(graph)


def code_commit(root: Path = ROOT) -> str:
    """Git commit of the running code, suffixed with -dirty when the tree has changes."""
    env = os.environ.get("SIEVE_COMMIT", "").strip()
    if env:
        return env
    try:
        sha = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True,
                                      stderr=subprocess.DEVNULL, timeout=5).strip()
        dirty = subprocess.check_output(["git", "-C", str(root), "status", "--porcelain", "--", "."],
                                        text=True, stderr=subprocess.DEVNULL, timeout=5).strip()
    except (OSError, subprocess.SubprocessError):
        return "unknown"
    return f"{sha}-dirty" if dirty else sha


_RETRY_RE = re.compile(r"retry in ~?(\d+) blocks?", re.I)


def is_rate_limited(err: Any) -> bool:
    code = getattr(err, "code", None)
    if str(getattr(code, "value", code) or "").lower() == "rate_limited":
        return True
    text = str(err or "").lower()
    return "rate limit" in text or "rate-limit" in text or "rate_limit" in text or "settingweightstoofast" in text


def rate_limit_backoff(err: Any, default: int) -> int:
    match = _RETRY_RE.search(str(err or ""))
    if match:
        return max(1, int(match.group(1)))
    return max(1, default)
