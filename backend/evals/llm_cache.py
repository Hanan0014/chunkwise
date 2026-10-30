"""Replays model replies already seen, so re-running the eval on unchanged inputs is nearly free."""

import hashlib
import json
from pathlib import Path

from app.adapters.llm import LLMClient, LLMReply


class CachingLLM:
    """Wraps a real client. A reply is keyed by model and both prompts, saved to a JSON file and
    returned again for the same key without calling the model. Errors are never cached.
    """

    def __init__(self, llm: LLMClient, path: Path) -> None:
        self.model = llm.model
        self._llm = llm
        self._path = path
        self._replies = json.loads(path.read_text()) if path.exists() else {}
        self.spent_tokens = 0  # tokens really sent to the model in this run
        self.hits = 0

    def complete_json(self, system: str, user: str) -> LLMReply:
        key = hashlib.sha256(f"{self.model}\0{system}\0{user}".encode()).hexdigest()
        if key in self._replies:
            self.hits += 1
            return LLMReply(**self._replies[key])
        reply = self._llm.complete_json(system, user)
        self.spent_tokens += reply.prompt_tokens + reply.completion_tokens
        self._replies[key] = reply.__dict__
        self._path.parent.mkdir(parents=True, exist_ok=True)
        # Saved after every call, so a run that stops halfway keeps what it paid for.
        self._path.write_text(json.dumps(self._replies))
        return reply
