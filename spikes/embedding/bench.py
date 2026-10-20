"""T05 spike: measure one embedding runtime + model on the 20 sample chunks.

Throwaway code. Prints load time, embed time, peak memory and question ranking.

Usage (from the repo root, inside a venv that has the runtime installed):
    python spikes/embedding/bench.py fastembed BAAI/bge-small-en-v1.5
    python spikes/embedding/bench.py st sentence-transformers/all-MiniLM-L6-v2
    python spikes/embedding/bench.py fastembed BAAI/bge-small-en-v1.5 1   # 1 CPU thread
    python spikes/embedding/bench.py voyage voyage-4-lite 512             # 3rd arg = vector size
"""

import json
import os
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np

DATA = Path(__file__).parent / "data"


def memory_mb() -> tuple[float, float]:
    """Current and peak resident memory (RSS) of this process, in MB (Linux only)."""
    fields = dict(line.split(":", 1) for line in Path("/proc/self/status").read_text().splitlines())
    kb = lambda key: int(fields[key].split()[0])  # noqa: E731
    return kb("VmRSS") / 1024, kb("VmHWM") / 1024


def voyage_key() -> str:
    """Read VOYAGE_API_KEY from the environment or backend/.env. Never printed."""
    if key := os.environ.get("VOYAGE_API_KEY"):
        return key
    env = Path("backend/.env")
    for line in env.read_text().splitlines() if env.exists() else []:
        if line.startswith("VOYAGE_API_KEY="):
            return line.split("=", 1)[1].strip().strip('"')
    raise SystemExit("VOYAGE_API_KEY not found in the environment or backend/.env")


def load(runtime: str, model_name: str, threads: int | None):
    """Return a function (texts, kind) -> (n, dim) array; kind is "document" or "query"."""
    cache = str(DATA / "models")
    if runtime == "voyage":  # option C: hosted API; the 3rd argument is the vector size
        key = voyage_key()

        def embed(texts, kind="document"):
            body = {"input": texts, "model": model_name, "input_type": kind}
            if threads:
                body["output_dimension"] = threads
            request = urllib.request.Request(
                "https://api.voyageai.com/v1/embeddings",
                data=json.dumps(body).encode(),
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            )
            with urllib.request.urlopen(request, timeout=60) as response:
                data = json.load(response)["data"]
            return np.array([item["embedding"] for item in sorted(data, key=lambda d: d["index"])])

        return embed
    if runtime == "fastembed":  # option B: ONNX runtime
        from fastembed import TextEmbedding

        model = TextEmbedding(model_name=model_name, cache_dir=cache, threads=threads)
        return lambda texts, kind="document": np.array(list(model.embed(texts)))
    if runtime == "st":  # option A: PyTorch
        import torch
        from sentence_transformers import SentenceTransformer

        if threads:
            torch.set_num_threads(threads)

        model = SentenceTransformer(model_name, device="cpu", cache_folder=cache)
        return lambda texts, kind="document": model.encode(texts)
    raise SystemExit(f"unknown runtime {runtime}")


def normalise(vectors: np.ndarray) -> np.ndarray:
    # With unit-length vectors, cosine similarity is a plain dot product.
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


runtime, model_name = sys.argv[1], sys.argv[2]
# Local runtimes: CPU threads (None = library default, all cores). Voyage: vector size.
threads = int(sys.argv[3]) if len(sys.argv) > 3 else None
chunks = json.loads((DATA / "chunks.json").read_text())
questions = json.loads((DATA / "questions.json").read_text())

start_mb, _ = memory_mb()
t0 = time.perf_counter()
embed = load(runtime, model_name, threads)
load_s = time.perf_counter() - t0

t0 = time.perf_counter()
chunk_vectors = normalise(embed([c["text"] for c in chunks]))
embed_s = time.perf_counter() - t0

question_vectors = normalise(embed([q["q"] for q in questions], "query"))
scores = question_vectors @ chunk_vectors.T  # (questions, chunks) similarity table
hits = top3 = page_hits = 0
for q, row in zip(questions, scores, strict=True):
    ranked = np.argsort(-row)
    rank = int(np.where(ranked == q["expected"])[0][0]) + 1
    hits += rank == 1
    top3 += rank <= 3
    # Chunkwise cites the source page, so a different chunk from the right page also counts.
    best, expected = chunks[ranked[0]], chunks[q["expected"]]
    page_hits += (best["source"], best["page"]) == (expected["source"], expected["page"])
    print(f"  rank {rank:2d}  (best chunk {ranked[0]:2d})  {q['q']}")

end_mb, peak_mb = memory_mb()
print(
    json.dumps(
        {
            "runtime": runtime,
            "model": model_name,
            "threads": threads or "default",
            "dim": chunk_vectors.shape[1],
            "load_s": round(load_s, 2),
            "embed_20_s": round(embed_s, 2),
            "start_mb": round(start_mb),
            "peak_mb": round(peak_mb),
            "top1": f"{hits}/{len(questions)}",
            "top3": f"{top3}/{len(questions)}",
            "page_top1": f"{page_hits}/{len(questions)}",
        }
    )
)
