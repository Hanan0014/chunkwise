import json
import re

from app.adapters.llm import LLMReply


class FakeLLM:
    """Plays back scripted replies; a reply may be an exception to raise, or None to answer
    normally at that point. No network, no quota.

    With no script it answers every request correctly: for a generation prompt it writes valid
    questions about the pages it was given; for a grounding check it says every question is
    supported.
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
