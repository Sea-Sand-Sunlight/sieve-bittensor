#!/usr/bin/env python3
"""Public read of Sieve testnet NetUID 792. No wallet unlock."""

from __future__ import annotations

import asyncio
import json
import os

NETUID = 792


async def main() -> None:
    os.environ.setdefault("SSL_CERT_FILE", "/etc/ssl/cert.pem")
    import bittensor as bt

    async with bt.Subtensor("test") as client:
        block = int(await client.block())
        state = str(await client.read("subnet_state", netuid=NETUID))
        owner = await client._substrate.query("SubtensorModule", "SubnetOwner", [NETUID])
        registered = await client._substrate.query(
            "SubtensorModule", "NetworkRegisteredAt", [NETUID]
        )
        emission = await client._substrate.query(
            "SubtensorModule", "FirstEmissionBlockNumber", [NETUID]
        )
        neurons = await client.read("neurons", netuid=NETUID)
        weights = await client.read("weights", netuid=NETUID)
        graph = await client.read("metagraph", netuid=NETUID)
        payload = {
            "network": "test",
            "netuid": NETUID,
            "block": block,
            "state": state,
            "owner": str(owner),
            "registered_at": int(registered or 0),
            "first_emission_block": int(emission or 0),
            "neurons": [
                {
                    "uid": int(n.uid),
                    "hotkey": n.hotkey,
                    "active": bool(n.active),
                    "validator_permit": bool(n.validator_permit),
                    "stake": str(n.total_stake),
                    "metagraph_total_stake": int(graph["total_stake"][int(n.uid)]) / 1e9,
                    "incentive": int((n.raw or {}).get("incentive") or 0),
                }
                for n in neurons
            ],
            "weights": weights,
        }
        print(json.dumps(payload, indent=2, sort_keys=True))


if __name__ == "__main__":
    asyncio.run(main())
