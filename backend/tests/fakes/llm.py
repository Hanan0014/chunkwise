import json
import re

from app.adapters.llm import LLMReply


class FakeLLM:
    """Plays back scripted replies; a reply may be an exception to raise, or None to answer
    normally at that point. No network, no quota.

    With no script it answers every request correctly: for a generation prompt it writes valid
    questions about the pages it was given; for a grounding check it says every question is
    supported; for a summary it writes sections citing the pages it was given.
    """

    model = "fake"

    def __init__(self, script: list | None = None) -> None:
        self.script = list(script or [])
        self.prompts: list[str] = []

    def complete_json(self, system: str, user: str) -> LLMReply:
        self.prompts.append(user)
        reply = self.script.pop(0) if self.script else None
        if reply is None:
            reply = valid_reply_for(user, len(self.prompts))
        if isinstance(reply, Exception):
            raise reply
        return LLMReply(text=reply, prompt_tokens=len(user) // 4, completion_tokens=len(reply) // 4)


def valid_reply_for(prompt: str, call: int) -> str:
    if prompt.startswith(("Summarise", "Merge")):
        return summary_reply_for(prompt)
    if not prompt.startswith("Write "):  # a grounding check (lecture text may say "Write")
        return verdicts_json([True] * len(re.findall(r"^Question \d+", prompt, re.M)))
    count = int(re.search(r"Write (\d+) multiple-choice", prompt).group(1))
    pages = [int(p) for p in re.findall(r"\[Page (\d+)\]", prompt)]
    return questions_json([pages[i % len(pages)] for i in range(count)], call=call)


def questions_json(pages: list[int], call: int = 0, **overrides) -> str:
    questions = [
        {
            "question": f"Which statement about page {page} is true (call {call}, question {i})?",
            "options": [f"Right answer {i}", f"Wrong A {i}", f"Wrong B {i}", f"Wrong C {i}"],
            "correct_option": 0,
            "explanation": f"Page {page} says so.",
            "source_page": page,
            **overrides,
        }
        for i, page in enumerate(pages)
    ]
    return json.dumps({"questions": questions})


def verdicts_json(supported: list[bool]) -> str:
    verdicts = [
        {"question": number, "supported": ok, "reason": "checked"}
        for number, ok in enumerate(supported, start=1)
    ]
    return json.dumps({"verdicts": verdicts})


def summary_reply_for(prompt: str) -> str:
    """A valid summary: one section per few pages named in the prompt (slides or part summaries)."""
    pages = sorted({int(p) for p in re.findall(r"\[Page (\d+)\]", prompt)})
    if not pages:  # a merge prompt: the part summaries list their pages as JSON
        parts = prompt.split("Part summaries:")[-1]
        found = re.findall(r'"pages": \[([\d, ]+)\]', parts)
        pages = sorted({int(p) for group in found for p in group.split(",")})
    return summary_json([pages[i : i + 3] for i in range(0, len(pages), 3)][:6])


def summary_json(page_groups: list[list[int]]) -> str:
    sections = [
        {
            "title": f"Section on pages {group[0]} to {group[-1]}",
            "points": [f"Key point from page {page}." for page in group],
            "pages": group,
        }
        for group in page_groups
    ]
    return json.dumps({"sections": sections})
