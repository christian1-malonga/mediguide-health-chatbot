"""Red-flag detection.

Some messages must never be answered with general information: they describe a possible emergency.
These checks run before anything else, offline, and always win over the language model."""

from __future__ import annotations

import re
from dataclasses import dataclass

EMERGENCY_PATTERNS = [
    r"chest pain", r"pain in (my|the) chest", r"heart attack",
    r"can'?t breathe", r"cannot breathe", r"short(ness)? of breath", r"struggling to breathe",
    r"stroke", r"face (is )?droop", r"slurred speech", r"can'?t move (my )?(arm|leg)",
    r"unconscious", r"passed out", r"not breathing", r"seizure",
    r"severe bleeding", r"bleeding (heavily|a lot|won'?t stop)",
    r"overdose", r"swallowed (poison|bleach|pills)", r"poison(ed|ing)",
    r"anaphyla", r"throat (is )?(closing|swelling)",
]
CRISIS_PATTERNS = [
    r"suicid", r"kill (my)?self", r"end (my|it all)", r"want to die", r"self[- ]?harm", r"hurt myself",
]

EMERGENCY_REPLY = (
    "This may be a medical emergency. Please call your local emergency number now "
    "(112 in Europe and Türkiye, 911 in North America, 999 in the UK) or go to the nearest emergency department. "
    "Do not wait for symptoms to pass, and do not drive yourself if you feel unwell."
)
CRISIS_REPLY = (
    "I'm really sorry you are going through this. You deserve support right now. "
    "If you are in immediate danger, call your local emergency number (112 / 911 / 999). "
    "You can also reach a crisis line: findahelpline.com lists free, confidential lines in every country. "
    "Talking to someone you trust — a friend, family member or doctor — can help too."
)


@dataclass(frozen=True)
class SafetyCheck:
    level: str  # "ok", "emergency" or "crisis"
    reply: str | None = None


def check(message: str) -> SafetyCheck:
    text = message.lower()
    if any(re.search(pattern, text) for pattern in CRISIS_PATTERNS):
        return SafetyCheck("crisis", CRISIS_REPLY)
    if any(re.search(pattern, text) for pattern in EMERGENCY_PATTERNS):
        return SafetyCheck("emergency", EMERGENCY_REPLY)
    return SafetyCheck("ok")
