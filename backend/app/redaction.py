"""Lightweight regex-based PII redaction pass applied before indexing.

Not a substitute for a full NER pipeline in production, but catches the
common high-risk patterns (emails, phone numbers, SSNs, card numbers) so
raw PII never lands in the vector store or the LLM context.

Redaction is type-preserving: the placeholder left behind names the kind of
value removed ("[REDACTED_EMAIL]"), so an auditor reading the source viewer
can see *what* was scrubbed and where without the value itself ever being
stored. The per-type counts returned here are surfaced in the UI so the
redaction is auditable rather than an opaque total.
"""

import re
from collections import Counter

_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("EMAIL", re.compile(r"\b[\w.\-+]+@[\w\-]+\.[\w.\-]+\b")),
    ("SSN", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
    ("CARD", re.compile(r"\b(?:\d[ -]?){13,16}\b")),
    ("PHONE", re.compile(r"\b(?:\+?\d{1,2}[ -]?)?\(?\d{3}\)?[ -]?\d{3}[ -]?\d{4}\b")),
]

# Human-readable labels for the UI.
PII_LABELS = {
    "EMAIL": "email address",
    "SSN": "national ID / SSN",
    "CARD": "payment card number",
    "PHONE": "phone number",
}


def redact(text: str) -> tuple[str, Counter]:
    """Replace PII-like substrings with a typed placeholder tag.

    Returns the redacted text and a Counter of {pattern_name: occurrences}.
    """
    found: Counter = Counter()
    for tag, pattern in _PATTERNS:
        text, n = pattern.subn(f"[REDACTED_{tag}]", text)
        if n:
            found[tag] += n
    return text, found


def describe(counts: dict) -> str:
    """Render a counts mapping as e.g. '1 email address, 2 phone numbers'."""
    parts = []
    for tag, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        label = PII_LABELS.get(tag, tag.lower())
        parts.append(f"{n} {label}{'s' if n > 1 and not label.endswith('s') else ''}")
    return ", ".join(parts)
