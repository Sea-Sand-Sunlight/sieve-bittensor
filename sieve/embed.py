"""CPU sentence embeddings for honest-ml. Public BGE-small model, MIT license."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

MODEL_NAME = "BAAI/bge-small-en-v1.5"
MODEL_LICENSE = "MIT"
MODEL_FILE = "bge-small-en-v1.5-q8_0.gguf"
SEP = "<#sieve#>"
_CACHE: dict[str, list[float]] = {}


def model_path() -> Path:
    override = os.environ.get("SIEVE_EMBED_MODEL")
    if override:
        return Path(override)
    return Path.home() / ".sieve" / "models" / MODEL_FILE


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    missing = [t for t in texts if t not in _CACHE]
    if missing:
        path = model_path()
        if not path.exists():
            raise FileNotFoundError(f"embedding model missing: {path}")
        prompt = f"\n{SEP}\n".join(missing)
        out = subprocess.check_output(
            [
                "llama-embedding",
                "-m",
                str(path),
                "-p",
                prompt,
                "--embd-separator",
                SEP,
                "--embd-output-format",
                "json",
                "--embd-normalize",
                "2",
            ],
            stderr=subprocess.DEVNULL,
        )
        payload = json.loads(out)
        rows = payload["data"]
        if len(rows) != len(missing):
            raise RuntimeError(f"embedding count {len(rows)} != {len(missing)}")
        for text, row in zip(missing, rows):
            _CACHE[text] = [float(x) for x in row["embedding"]]
    return [_CACHE[t] for t in texts]


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))
