"""Embedder seam: turns texts into vectors. Adapters: fastembed (here) and a fake for tests.

Settings come from the T05 spike: bge-small-en-v1.5, 1 thread, batch size 1 (Render's 512 MB).
"""

import threading
from typing import Protocol

DIMENSIONS = 384
MODEL = "BAAI/bge-small-en-v1.5"


class Embedder(Protocol):
    def embed(self, texts: list[str]) -> list[list[float]]: ...


class FastembedEmbedder:
    def __init__(self) -> None:
        self._model = None
        self._loading = threading.Lock()

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [vector.tolist() for vector in self._loaded().embed(texts, batch_size=1)]

    def _loaded(self):
        # Loaded on first use, not at startup, so a cold start does not wait for the download.
        with self._loading:
            if self._model is None:
                from fastembed import TextEmbedding

                self._model = TextEmbedding(MODEL, threads=1)
            return self._model
