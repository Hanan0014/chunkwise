"""T05 spike: cut sample PDFs into 20 page-aware chunks for the embedding benchmark.

Throwaway code. The real chunker is ticket 08.

Usage (from the repo root):
    uv run --no-project --python 3.12 --with pypdf python spikes/embedding/make_chunks.py
"""

import json
from pathlib import Path

from pypdf import PdfReader

PDFS = [
    "backend/evals/golden/is2205-companion.pdf",
    "backend/evals/golden/is2205-questions.pdf",
]
WORDS_PER_CHUNK = 110
WANTED = 20
OUT = Path("spikes/embedding/data/chunks.json")

chunks = []
for pdf in PDFS:
    for page_number, page in enumerate(PdfReader(pdf).pages, start=1):
        words = (page.extract_text() or "").split()
        # Page-aware: a chunk never crosses a page, so it always has one source page.
        for start in range(0, len(words), WORDS_PER_CHUNK):
            piece = words[start : start + WORDS_PER_CHUNK]
            if len(piece) < 30:  # skip tiny page tails
                continue
            chunks.append({"source": Path(pdf).name, "page": page_number, "text": " ".join(piece)})

# Spread the 20 picks across all chunks instead of taking only the first pages.
step = len(chunks) / WANTED
sample = [chunks[int(i * step)] for i in range(min(WANTED, len(chunks)))]
for i, chunk in enumerate(sample):
    chunk["id"] = i

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(sample, indent=2))
print(f"{len(chunks)} chunks available, wrote {len(sample)} to {OUT}")
