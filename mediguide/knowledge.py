"""Offline knowledge base.

Used when no language-model key is configured (or the model is unreachable), so the assistant always works.
Each topic has keywords and one answer per reading level."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

DATA_FILE = Path(__file__).with_name("data") / "topics.json"
LEVELS = ("beginner", "intermediate", "advanced")


@dataclass(frozen=True)
class Topic:
    tag: str
    title: str
    keywords: tuple[str, ...]
    answers: dict[str, str]
    see_doctor: str


@lru_cache(maxsize=1)
def topics() -> tuple[Topic, ...]:
    raw = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    return tuple(
        Topic(item["tag"], item["title"], tuple(item["keywords"]), item["answers"], item["see_doctor"])
        for item in raw["topics"]
    )


def _words(text: str) -> set[str]:
    return set(re.findall(r"[a-z']+", text.lower()))


def best_topic(message: str) -> Topic | None:
    """The topic whose keywords match the message best (multi-word keywords count double)."""
    text = message.lower()
    words = _words(message)
    best, best_score = None, 0
    for topic in topics():
        score = 0
        for keyword in topic.keywords:
            if " " in keyword:
                score += 2 if keyword in text else 0
            elif keyword in words or (len(keyword) > 4 and any(w.startswith(keyword) for w in words)):
                score += 1
        if score > best_score:
            best, best_score = topic, score
    return best


def answer(message: str, level: str) -> tuple[str, str | None]:
    """(reply, topic tag).  Falls back to a helpful default when nothing matches."""
    level = level if level in LEVELS else "beginner"
    topic = best_topic(message)
    if topic is None:
        names = ", ".join(t.title.lower() for t in topics()[:8])
        return (
            "I can explain common health topics such as " + names + ". "
            "Try asking, for example, “What are the symptoms of the flu?” or “How can I lower my blood pressure?”",
            None,
        )
    return f"{topic.answers[level]}\n\nWhen to see a doctor: {topic.see_doctor}", topic.tag
