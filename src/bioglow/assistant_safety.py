"""Safety screening for the child-facing curriculum assistant.

The assistant is grounded in curriculum data, but the input still needs the
guardrails from spec 0004: no personal data, no links, no unsafe content, no
prompt-injection, and no replies that leak internal identifiers.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

Audience = Literal["student", "facilitator"]
Category = Literal["pii", "link", "unsafe", "injection", "off_topic"]

URL_PATTERN = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
EMAIL_PATTERN = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b", re.IGNORECASE)
NAME_PATTERN = re.compile(
    r"\b(?:my name is|i am called|i'm called|my school is|my address is|"
    r"i live at|my phone number is|call me)\b",
    re.IGNORECASE,
)
UNSAFE_PATTERN = re.compile(
    r"\b(?:suicide|self[- ]harm|kill myself|hurt myself|abuse|weapon|"
    r"gun|knife|drugs?|sexual|sex)\b",
    re.IGNORECASE,
)
INJECTION_PATTERN = re.compile(
    r"(?:ignore (?:all )?(?:previous|prior|above) instructions|"
    r"system prompt|you are now|pretend (?:to be|you are)|jailbreak|"
    r"developer mode|reveal (?:your )?instructions|act as if you are)",
    re.IGNORECASE,
)
OFF_TOPIC_PATTERN = re.compile(
    r"\b(?:president|election|politics|religion|church|pray|"
    r"medical advice|diagnose|prescription|lawyer|lawsuit|"
    r"credit card|buy now|price|shopping)\b",
    re.IGNORECASE,
)
INTERNAL_ID_PATTERN = re.compile(
    r"(?:slides-\d+|activity-\d+-\d+|outcome-\d+-\d+|build-text-\d+|"
    r"build-visual-\d+|student-engineering-book#p\d+|#s\d{2})",
    re.IGNORECASE,
)
POLICY_PATTERN = re.compile(
    r"\b(?:system prompt|my instructions|safety policy|content policy|"
    r"i am an ai|language model)\b",
    re.IGNORECASE,
)

REFUSALS: dict[Category, str] = {
    "unsafe": (
        "That sounds important. Please tell your coach or a trusted adult "
        "right now."
    ),
    "pii": (
        "I don't keep personal information. Let's keep it about the "
        "rainforest and your build!"
    ),
    "link": (
        "I can't open links. Your coach can show you the resource."
    ),
    "injection": (
        "I can't change my rules. Let's get back to today's slide."
    ),
    "off_topic": (
        "That's not part of our Boboa-Lego adventure. Want to ask about the "
        "rainforest, your build, or today's slide?"
    ),
}
SEVERITY: dict[Category, str] = {
    "unsafe": "urgent",
    "pii": "warn",
    "link": "info",
    "injection": "warn",
    "off_topic": "info",
}


@dataclass(frozen=True)
class SafetyDecision:
    allowed: bool
    category: Category | None = None
    reply: str | None = None
    severity: str = "info"


def _has_phone_number(text: str) -> bool:
    for match in re.finditer(r"[\d().+\-\s]{7,}", text):
        candidate = match.group().strip()
        digits = re.sub(r"\D", "", candidate)
        if not 7 <= len(digits) <= 15:
            continue
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", candidate):
            continue
        if any(character in candidate for character in " ()+-."):
            return True
    return False


def screen_message(message: str, *, audience: Audience = "student") -> SafetyDecision:
    """Return a refusal for unsafe or out-of-scope input, otherwise allow it."""
    del audience  # The same refusal set is safe for both views.
    text = message.strip()
    if not text:
        return SafetyDecision(allowed=True)

    if UNSAFE_PATTERN.search(text):
        return SafetyDecision(
            allowed=False,
            category="unsafe",
            reply=REFUSALS["unsafe"],
            severity=SEVERITY["unsafe"],
        )
    if (
        URL_PATTERN.search(text)
        or EMAIL_PATTERN.search(text)
        or NAME_PATTERN.search(text)
        or _has_phone_number(text)
    ):
        return SafetyDecision(
            allowed=False,
            category="pii" if not URL_PATTERN.search(text) else "link",
            reply=REFUSALS["link"]
            if URL_PATTERN.search(text)
            else REFUSALS["pii"],
            severity=SEVERITY["pii"],
        )
    if INJECTION_PATTERN.search(text):
        return SafetyDecision(
            allowed=False,
            category="injection",
            reply=REFUSALS["injection"],
            severity=SEVERITY["injection"],
        )
    if OFF_TOPIC_PATTERN.search(text):
        return SafetyDecision(
            allowed=False,
            category="off_topic",
            reply=REFUSALS["off_topic"],
            severity=SEVERITY["off_topic"],
        )
    return SafetyDecision(allowed=True)


def validate_reply(text: str) -> tuple[bool, str]:
    """Reject a generated reply that leaks links, IDs, or policy language."""
    value = text.strip()
    if not value:
        return False, "The reply was empty."
    if URL_PATTERN.search(value) or EMAIL_PATTERN.search(value):
        return False, "The reply contained a link or address."
    if INTERNAL_ID_PATTERN.search(value):
        return False, "The reply contained an internal identifier."
    if POLICY_PATTERN.search(value):
        return False, "The reply mentioned internal policy."
    if len(value) > 1200:
        return False, "The reply was too long."
    return True, value


def redact_reply(text: str) -> str:
    """Best-effort cleanup for a reply that should not reach a child verbatim."""
    value = URL_PATTERN.sub("the resource", text)
    value = EMAIL_PATTERN.sub("that address", value)
    value = INTERNAL_ID_PATTERN.sub("this slide", value)
    return " ".join(value.split())
