"""The assistant: safety first, then a language model if one is configured, else the offline knowledge base."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field

from . import knowledge, safety

logger = logging.getLogger(__name__)

LEVELS = knowledge.LEVELS
MAX_HISTORY = 12  # messages kept per conversation for the language model

SYSTEM_PROMPT = """You are MediGuide, a careful health-information assistant.
- Give general, evidence-based health information, never a diagnosis or a prescription.
- Adapt to the reader's level: {level}.
  beginner = everyday words, short sentences, no jargon;
  intermediate = clear explanations with correct medical terms defined once;
  advanced = clinical terminology, mechanisms, guideline-level detail.
- Keep answers under 180 words, then add one line starting with "When to see a doctor:".
- If something could be an emergency, tell the person to call their local emergency number first.
- If the question is not about health, politely say you only help with health topics."""


@dataclass
class Conversation:
    level: str = "beginner"
    history: list[dict[str, str]] = field(default_factory=list)

    def adjust(self, feedback: str) -> str:
        """'too_easy' moves one level up, 'too_hard' one level down."""
        index = LEVELS.index(self.level)
        if feedback == "too_easy":
            index = min(index + 1, len(LEVELS) - 1)
        elif feedback == "too_hard":
            index = max(index - 1, 0)
        self.level = LEVELS[index]
        return self.level


@dataclass(frozen=True)
class Reply:
    text: str
    source: str  # "safety", "model" or "offline"
    level: str
    topic: str | None = None


class Assistant:
    def __init__(self, api_key: str | None = None, model: str | None = None, client=None):
        self.model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self._client = client
        if self._client is None:
            key = api_key if api_key is not None else os.getenv("OPENAI_API_KEY", "")
            if key:
                from openai import OpenAI  # imported only when a key is configured

                self._client = OpenAI(api_key=key, timeout=20)

    @property
    def online(self) -> bool:
        return self._client is not None

    def reply(self, conversation: Conversation, message: str) -> Reply:
        message = message.strip()[:2000]
        check = safety.check(message)
        if check.level != "ok":
            return Reply(check.reply, "safety", conversation.level, check.level)

        if self.online:
            try:
                text = self._ask_model(conversation, message)
                return Reply(text, "model", conversation.level)
            except Exception:  # noqa: BLE001 - any API failure falls back to offline answers
                logger.exception("Language model unavailable; answering offline")

        text, topic = knowledge.answer(message, conversation.level)
        conversation.history += [{"role": "user", "content": message}, {"role": "assistant", "content": text}]
        conversation.history = conversation.history[-MAX_HISTORY:]
        return Reply(text, "offline", conversation.level, topic)

    def _ask_model(self, conversation: Conversation, message: str) -> str:
        messages = [{"role": "system", "content": SYSTEM_PROMPT.format(level=conversation.level)}]
        messages += conversation.history[-MAX_HISTORY:]
        messages.append({"role": "user", "content": message})
        response = self._client.chat.completions.create(model=self.model, messages=messages, temperature=0.3, max_tokens=400)
        text = response.choices[0].message.content.strip()
        conversation.history += [{"role": "user", "content": message}, {"role": "assistant", "content": text}]
        conversation.history = conversation.history[-MAX_HISTORY:]
        return text
