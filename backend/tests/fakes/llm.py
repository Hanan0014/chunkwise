import json
import re

from app.adapters.llm import LLMReply


class FakeLLM:
    """Plays back scripted replies; a reply may be an exception to raise. No network, no quota.

    With no script it answers every request correctly: it reads the pages and the number of
    questions from the prompt and writes valid questions about them.
    """

    model = "fake"

    def __init__(self, script: list | None = None) -> None:
        self.script = list(script or [])
        self.prompts: list[str] = []

    def complete_json(self, system: str, user: str) -> LLMReply:
        self.prompts.append(user)
        reply = self.script.pop(0) if self.script else valid_reply_for(user, len(self.prompts))
        if isinstance(reply, Exception):
            raise reply
        return LLMReply(text=reply, prompt_tokens=len(user) // 4, completion_tokens=len(reply) // 4)


def valid_reply_for(prompt: str, call: int) -> str:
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
