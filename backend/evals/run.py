"""The eval (T14): one command over the five golden PDFs.

uv run python evals/run.py                     # real models; fails if worse than the baseline
uv run python evals/run.py --fake              # fake LLM and embedder: checks the plumbing only
uv run python evals/run.py --update-baseline   # real run, then record it as the new baseline

Needs TEST_DATABASE_URL (a throwaway schema is used), the PDFs listed in golden_manifest.json in
evals/golden/, and for real runs GROQ_API_KEY. Model replies are cached in evals/output/, so an
unchanged re-run is nearly free. Each report is saved to evals/output/reports/.
"""

import argparse
import hashlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

from harness import RATES, compare, run_eval
from llm_cache import CachingLLM
from throwaway_db import throwaway_schema

from app.adapters.embedder import FastembedEmbedder
from app.adapters.llm import GroqClient
from app.config import get_settings

EVALS = Path(__file__).parent
BASELINE = EVALS / "baseline.json"
TOLERANCE = 0.05  # a rate may fall this much below the baseline before the run fails
MAX_TOKENS = 60_000  # a full run must fit twice in Groq's 200k-token daily cap, with room left


def main() -> None:
    parser = argparse.ArgumentParser(prog="evals/run.py")
    parser.add_argument("--fake", action="store_true", help="fake LLM and embedder")
    parser.add_argument("--update-baseline", action="store_true", help="record this run")
    args = parser.parse_args()

    pdfs = _golden_pdfs()
    pairs = json.loads((EVALS / "retrieval_questions.json").read_text())
    llm, embedder = _fakes() if args.fake else _real()

    with throwaway_schema() as engine:
        report = run_eval(engine, pdfs, pairs, llm, embedder)
    spent = getattr(llm, "spent_tokens", report["tokens"]["total"])
    report["tokens"]["spent"] = spent
    report["mode"] = "fake" if args.fake else f"real ({llm.model})"
    _print(report)
    _save(report)
    if args.fake:
        return
    if args.update_baseline:
        BASELINE.write_text(
            json.dumps(
                {"metrics": report["metrics"], "tolerance": TOLERANCE, "max_tokens": MAX_TOKENS},
                indent=2,
            )
            + "\n"
        )
        print(f"\nbaseline recorded in {BASELINE}")
        return
    failures = compare(
        report["metrics"], report["tokens"]["total"], json.loads(BASELINE.read_text())
    )
    if failures:
        print("\nFAILED against the baseline:\n- " + "\n- ".join(failures))
        sys.exit(1)
    print("\nPASSED: no metric below the baseline, within the token budget")


def _golden_pdfs() -> dict[str, bytes]:
    pdfs = {}
    for entry in json.loads((EVALS / "golden_manifest.json").read_text()):
        path = EVALS / "golden" / entry["pdf"]
        if not path.exists():
            sys.exit(f"missing golden PDF: {path}")
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != entry["sha256"]:
            sys.exit(f"{entry['pdf']} differs from golden_manifest.json; results would not compare")
        pdfs[entry["pdf"]] = data
    return pdfs


def _real():
    settings = get_settings()
    if not settings.groq_api_key:
        sys.exit("Set GROQ_API_KEY in backend/.env")
    groq = GroqClient(
        settings.groq_api_key, settings.groq_model, reasoning_effort=settings.groq_reasoning_effort
    )
    return CachingLLM(groq, EVALS / "output" / "llm_cache.json"), FastembedEmbedder()


def _fakes():
    sys.path.insert(0, str(EVALS.parent / "tests"))
    from fakes.embedder import FakeEmbedder
    from fakes.llm import FakeLLM

    return FakeLLM(), FakeEmbedder()


def _print(report: dict) -> None:
    print(f"\nEval report, {report['mode']}")
    for name, value in report["metrics"].items():
        shown = f"{value:.0%}" if name in RATES else value
        print(f"  {name:<20} {shown}")
    tokens = report["tokens"]
    print(f"  {'tokens (full run)':<20} {tokens['total']}")
    print(f"  {'tokens spent now':<20} {tokens['spent']}  (the rest came from the cache)")
    print("\n  per PDF:")
    for row in report["per_pdf"]:
        if "failed" in row:
            print(f"    {row['pdf']:<42} {row['level']:<6} FAILED: {row['failed']}")
        else:
            print(
                f"    {row['pdf']:<42} {row['level']:<6} {row['questions']} questions, "
                f"{row['supported']}/{row['checked']} grounded, {row['pages_cited']} pages, "
                f"{row['llm_calls']} calls, {row['tokens']} tokens"
            )


def _save(report: dict) -> None:
    folder = EVALS / "output" / "reports"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{datetime.now(UTC):%Y%m%d-%H%M%S}.json"
    path.write_text(json.dumps(report, indent=2) + "\n")
    print(f"\nreport saved to {path}")


if __name__ == "__main__":
    main()
