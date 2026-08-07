"""Structure-aware document ingestion.

Naive fixed-size chunking breaks clause/section numbering in legal and
policy text, which destroys citation accuracy (the core UX promise of the
assistant). This module parses PDFs, DOCX, and plain text into a hierarchy
of headings/clauses first, then splits only within a section when it
exceeds the target chunk size -- so a citation always points at a whole
clause, never a mid-sentence fragment.
"""

import re
import uuid
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from docx import Document as DocxDocument
from pypdf import PdfReader

from .redaction import redact

_HEADING_PATTERNS = [
    re.compile(r"^\s*(Section|Article|Clause|Part|Schedule|Appendix)\s+[\dIVXLCivxlc]+[.:]?\s*.*$", re.IGNORECASE),
    re.compile(r"^\s*(\d+(?:\.\d+){0,4})[.\)]?\s+\S.*$"),
    re.compile(r"^\s*§+\s*\d+(?:\.\d+)*.*$"),
]
_ALLCAPS_HEADING = re.compile(r"^[A-Z][A-Z0-9 ,\-&/]{4,80}$")
_NUMBERED_PREFIX = re.compile(r"^\s*(\d+(?:\.\d+){0,4})")

Line = tuple[str, Optional[int], Optional[bool]]  # (text, page, forced_is_heading)


@dataclass
class RawSection:
    heading_path: str
    text: str
    page: Optional[int]


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    text: str
    heading_path: str
    page: Optional[int]
    order: int


def _is_heading(line: str, forced: Optional[bool]) -> bool:
    if forced is not None:
        return forced
    line = line.strip()
    if not line or len(line) > 120:
        return False
    if any(pat.match(line) for pat in _HEADING_PATTERNS):
        return True
    if _ALLCAPS_HEADING.match(line) and len(line.split()) <= 12:
        return True
    return False


def _heading_depth(line: str) -> int:
    m = _NUMBERED_PREFIX.match(line.strip())
    if m:
        return m.group(1).count(".") + 1
    return 1


def _extract_pdf(path: Path) -> list[Line]:
    reader = PdfReader(str(path))
    lines: list[Line] = []
    for page_num, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        for raw_line in text.splitlines():
            if raw_line.strip():
                lines.append((raw_line, page_num, None))
    return lines


def _extract_docx(path: Path) -> list[Line]:
    doc = DocxDocument(str(path))
    lines: list[Line] = []
    for para in doc.paragraphs:
        text = para.text
        if not text.strip():
            continue
        style_name = (para.style.name if para.style is not None else "") or ""
        forced = True if style_name.lower().startswith("heading") else None
        lines.append((text, None, forced))
    return lines


def _extract_txt(path: Path) -> list[Line]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    return [(line, None, None) for line in text.splitlines() if line.strip()]


def _build_sections(lines: list[Line]) -> list[RawSection]:
    sections: list[RawSection] = []
    stack: list[str] = []
    current_lines: list[str] = []
    current_page: Optional[int] = None

    def flush():
        if current_lines:
            sections.append(
                RawSection(
                    heading_path=" > ".join(stack) if stack else "Document",
                    text="\n".join(current_lines).strip(),
                    page=current_page,
                )
            )

    for text, page, forced in lines:
        if _is_heading(text, forced):
            flush()
            current_lines = []
            depth = _heading_depth(text)
            stack = stack[: depth - 1]
            stack.append(text.strip())
            current_page = page
        else:
            if current_page is None:
                current_page = page
            current_lines.append(text.strip())
    flush()
    return [s for s in sections if s.text]


def _split_long_section(text: str, target_tokens: int, overlap_tokens: int) -> list[str]:
    words = text.split()
    if len(words) <= target_tokens:
        return [text]
    pieces = []
    start = 0
    while start < len(words):
        end = min(start + target_tokens, len(words))
        pieces.append(" ".join(words[start:end]))
        if end == len(words):
            break
        start = end - overlap_tokens
    return pieces


def parse_and_chunk(
    path: Path,
    doc_id: str,
    target_tokens: int = 350,
    overlap_tokens: int = 50,
) -> tuple[list[Chunk], Optional[int], int]:
    """Parse a PDF/DOCX/TXT file into structure-aware, PII-redacted chunks.

    Returns (chunks, num_pages, redaction_counts) where redaction_counts maps
    each PII pattern name to how many values of that kind were scrubbed.
    """
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        lines = _extract_pdf(path)
        pages = [p for _, p, _ in lines if p is not None]
        num_pages = max(pages) if pages else None
    elif suffix == ".docx":
        lines = _extract_docx(path)
        num_pages = None
    elif suffix in (".txt", ".md"):
        lines = _extract_txt(path)
        num_pages = None
    else:
        raise ValueError(f"Unsupported file type: {suffix}")

    sections = _build_sections(lines)

    chunks: list[Chunk] = []
    redacted_total: Counter = Counter()
    order = 0
    for section in sections:
        for piece in _split_long_section(section.text, target_tokens, overlap_tokens):
            clean_text, redacted_counts = redact(piece)
            redacted_total.update(redacted_counts)
            chunks.append(
                Chunk(
                    chunk_id=f"{doc_id}::{order}::{uuid.uuid4().hex[:8]}",
                    doc_id=doc_id,
                    text=clean_text,
                    heading_path=section.heading_path,
                    page=section.page,
                    order=order,
                )
            )
            order += 1

    return chunks, num_pages, redacted_total
