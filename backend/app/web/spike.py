"""T05 spike: temporary endpoints to measure the embedder on Render. Never merge to main."""

import time
from pathlib import Path

from fastapi import APIRouter

router = APIRouter(prefix="/spike")
_model = None


def _memory_mb() -> dict[str, int]:
    fields = dict(line.split(":", 1) for line in Path("/proc/self/status").read_text().splitlines())
    return {
        "rss_mb": int(fields["VmRSS"].split()[0]) // 1024,
        "peak_mb": int(fields["VmHWM"].split()[0]) // 1024,
    }


@router.get("/memory")
def memory() -> dict:
    return {"model_loaded": _model is not None, **_memory_mb()}


@router.post("/embed")
def embed(texts: list[str]) -> dict:
    global _model
    load_s = 0.0
    if _model is None:
        from fastembed import TextEmbedding

        t0 = time.perf_counter()
        _model = TextEmbedding("BAAI/bge-small-en-v1.5")  # downloads on first use
        load_s = time.perf_counter() - t0
    t0 = time.perf_counter()
    vectors = list(_model.embed(texts, batch_size=1))
    return {
        "load_s": round(load_s, 2),
        "embed_s": round(time.perf_counter() - t0, 2),
        "count": len(vectors),
        "dim": len(vectors[0]),
        **_memory_mb(),
    }
