"""Quality gate (T15): tally the hand verdicts in a review sheet.

uv run python evals/quality_score.py round1

Reads evals/output/quality_<round>.md, where each question ends with
"Verdict: correct=y answerable=y level=n note=...". A question passes when correct and
answerable are both y (decisions log). Prints the pass rate, the rate per level and every failure
with its causes and note, for grouping.
"""

import json
import re
import sys
from collections import Counter
from pathlib import Path

OUTPUT = Path(__file__).parent / "output"
VERDICT = re.compile(r"^Verdict: correct=(\S+) answerable=(\S+) level=(\S+) note=(.*)$", re.M)
TARGET = 0.85


def main(round_name: str) -> None:
    items = json.loads((OUTPUT / f"quality_{round_name}.json").read_text())
    verdicts = VERDICT.findall((OUTPUT / f"quality_{round_name}.md").read_text())
    if len(verdicts) != len(items):
        sys.exit(f"found {len(verdicts)} verdict lines for {len(items)} questions")
    unjudged = [n for n, v in enumerate(verdicts, start=1) if "?" in v[:3]]
    if unjudged:
        sys.exit(f"questions still to judge: {unjudged}")

    passed = Counter()
    total = Counter()
    causes = Counter()
    failures = []
    for number, (item, (correct, answerable, level, note)) in enumerate(
        zip(items, verdicts, strict=True), start=1
    ):
        ok = correct == "y" and answerable == "y"
        total[item["level"]] += 1
        passed[item["level"]] += ok
        why = [
            name
            for name, v in (
                ("wrong answer", correct),
                ("not answerable", answerable),
                ("wrong level", level),
            )
            if v != "y"
        ]
        causes.update(why)
        if why:
            failures.append(f"{number:>2}. {item['level']:<6} {', '.join(why):<40} {note.strip()}")

    rate = sum(passed.values()) / len(items)
    print(
        f"{round_name}: {sum(passed.values())}/{len(items)} pass = {rate:.0%} "
        f"(target {TARGET:.0%}: {'MET' if rate >= TARGET else 'NOT MET'})"
    )
    for level in ("easy", "medium", "hard"):
        if total[level]:
            print(f"  {level:<6} {passed[level]}/{total[level]}")
    print("\ncauses (a question can have more than one):")
    for cause, count in causes.most_common():
        print(f"  {count:>2}  {cause}")
    print("\nquestions with a problem:")
    print("\n".join(failures) or "  none")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "round1")
