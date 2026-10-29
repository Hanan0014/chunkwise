import hashlib
import math
import random

from app.adapters.embedder import DIMENSIONS


class FakeEmbedder:
    """Stand-in for the real model: same text, same unit-length vector; no download."""

    def __init__(self) -> None:
        self.calls: list[list[str]] = []

    def embed(self, texts: list[str]) -> list[list[float]]:
        self.calls.append(texts)
        return [_vector(text) for text in texts]


class BrokenEmbedder:
    def embed(self, texts: list[str]) -> list[list[float]]:
        raise RuntimeError("model download failed")


def _vector(text: str) -> list[float]:
    seed = int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], "big")
    generator = random.Random(seed)
    values = [generator.gauss(0, 1) for _ in range(DIMENSIONS)]
    length = math.sqrt(sum(v * v for v in values))
    return [v / length for v in values]
