import sys
from pathlib import Path

import pytest
from fakes.embedder import FakeEmbedder
from fakes.llm import FakeLLM
from sqlalchemy import Engine

sys.path.insert(0, str(Path(__file__).parents[2] / "evals"))
from harness import compare, run_eval  # noqa: E402
from llm_cache import CachingLLM  # noqa: E402


def _page(i: int) -> str:
    return f"Topic {i} " + " ".join(f"idea{i}w{n}" for n in range(40))


@pytest.fixture
def pdfs(make_pdf) -> dict[str, bytes]:
    return {
        "one.pdf": make_pdf([_page(i) for i in range(1, 13)]),
        "two.pdf": make_pdf([_page(i) for i in range(1, 9)]),
    }


def test_fake_run_reports_every_metric(postgres: Engine, pdfs) -> None:
    pairs = [{"pdf": "one.pdf", "question": _page(3), "pages": [3]}]

    report = run_eval(postgres, pdfs, pairs, FakeLLM(), FakeEmbedder())

    metrics = report["metrics"]
    assert metrics["retrieval_hit_at_1"] == 1.0  # the fake embeds identical text identically
    assert metrics["retrieval_hit_at_5"] == 1.0
    assert (metrics["valid_rate"], metrics["grounded_rate"], metrics["level_tag_rate"]) == (
        1.0,
        1.0,
        1.0,
    )
    assert (metrics["questions_per_quiz"], metrics["quizzes_failed"]) == (10, 0)
    assert [row["level"] for row in report["per_pdf"]] == ["easy", "medium"]  # levels rotate
    assert report["tokens"]["total"] > 0


def test_a_repeated_prompt_is_answered_from_the_cache(tmp_path: Path) -> None:
    inner = FakeLLM()
    cache = CachingLLM(inner, tmp_path / "cache.json")
    prompt = "Write 1 multiple-choice questions\n[Page 1]\nsome text"

    first = cache.complete_json("system", prompt)
    second = CachingLLM(inner, tmp_path / "cache.json").complete_json("system", prompt)

    assert first == second  # same reply and token counts, read back from the file
    assert len(inner.prompts) == 1  # the second time nothing reached the model
    assert cache.spent_tokens == first.prompt_tokens + first.completion_tokens


def test_compare_fails_a_drop_beyond_tolerance_and_a_run_over_budget() -> None:
    baseline = {
        "metrics": {"valid_rate": 0.95, "grounded_rate": 0.9, "quizzes_failed": 0},
        "tolerance": 0.05,
        "max_tokens": 60000,
    }
    fine = {"valid_rate": 0.91, "grounded_rate": 0.9, "quizzes_failed": 0}
    worse = {"valid_rate": 0.80, "grounded_rate": 0.9, "quizzes_failed": 1}

    assert compare(fine, 50000, baseline) == []
    failures = compare(worse, 70000, baseline)
    assert any("valid_rate" in f for f in failures)
    assert any("quizzes_failed" in f for f in failures)
    assert any("tokens" in f for f in failures)
