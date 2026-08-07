"""Lightweight regex-based PII redaction pass applied before indexing.

Not a substitute for a full NER pipeline in production, but catches the
common high-risk patterns (emails, phone numbers, SSNs, card numbers) so
raw PII never lands in the vector store or the LLM context.
"""

import re

_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("EMAIL", re.compile(r"\b[\w.\-+]+@[\w\-]+\.[\w.\-]+\b")),
    ("SSN", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
    ("CARD", re.compile(r"\b(?:\d[ -]?){13,16}\b")),
    ("PHONE", re.compile(r"\b(?:\+?\d{1,2}[ -]?)?\(?\d{3}\)?[ -]?\d{3}[ -]?\d{4}\b")),
]


def redact(text: str) -> tuple[str, int]:
    """Replace PII-like substrings with a typed placeholder tag.

    Returns the redacted text and a count of redactions made.
    """
    count = 0
    for tag, pattern in _PATTERNS:
        text, n = pattern.subn(f"[REDACTED_{tag}]", text)
        count += n
    return text, count
