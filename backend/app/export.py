"""Exportable Q&A transcripts (Markdown and PDF) -- an explicit deliverable
in the problem statement so an auditor can attach a session's evidence
trail to their workpapers."""

import io
import json
from datetime import datetime, timezone

from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from . import audit_log


def build_markdown(session_id: str) -> str:
    rows = audit_log.get_session_transcript(session_id)
    lines = [f"# AuditLens Q&A Transcript", f"Session: `{session_id}`", ""]
    for row in rows:
        ts = datetime.fromtimestamp(row["created_at"], tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        citations = json.loads(row["citations_json"])
        lines.append(f"## Q: {row['question']}")
        lines.append(f"*{ts} | confidence {row['confidence']:.2f} | "
                      f"{'grounded' if row['grounded'] else 'NOT grounded'}"
                      f"{' | ESCALATED: ' + row['escalate_reason'] if row['escalate'] else ''}*")
        lines.append("")
        lines.append(row["answer"])
        if citations:
            lines.append("")
            lines.append("**Sources:**")
            for c in citations:
                page = f", p.{c['page']}" if c.get("page") else ""
                lines.append(f"- {c['filename']} > {c['heading_path']}{page}")
        lines.append("")
        lines.append("---")
        lines.append("")
    if not rows:
        lines.append("_No questions were asked in this session._")
    return "\n".join(lines)


def build_pdf(session_id: str) -> bytes:
    rows = audit_log.get_session_transcript(session_id)
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=LETTER, topMargin=0.75 * inch, bottomMargin=0.75 * inch)
    styles = getSampleStyleSheet()
    story = [Paragraph("AuditLens Q&A Transcript", styles["Title"]),
             Paragraph(f"Session: {session_id}", styles["Normal"]),
             Spacer(1, 0.25 * inch)]

    for row in rows:
        ts = datetime.fromtimestamp(row["created_at"], tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        citations = json.loads(row["citations_json"])
        story.append(Paragraph(f"Q: {row['question']}", styles["Heading3"]))
        meta = f"{ts} | confidence {row['confidence']:.2f} | {'grounded' if row['grounded'] else 'NOT grounded'}"
        if row["escalate"]:
            meta += f" | ESCALATED: {row['escalate_reason']}"
        story.append(Paragraph(meta, styles["Italic"]))
        story.append(Spacer(1, 0.08 * inch))
        story.append(Paragraph(row["answer"].replace("\n", "<br/>"), styles["BodyText"]))
        if citations:
            story.append(Spacer(1, 0.05 * inch))
            src_lines = "<br/>".join(
                f"- {c['filename']} &gt; {c['heading_path']}" + (f", p.{c['page']}" if c.get("page") else "")
                for c in citations
            )
            story.append(Paragraph(f"<b>Sources:</b><br/>{src_lines}", styles["BodyText"]))
        story.append(Spacer(1, 0.2 * inch))

    if not rows:
        story.append(Paragraph("No questions were asked in this session.", styles["Normal"]))

    doc.build(story)
    return buffer.getvalue()
