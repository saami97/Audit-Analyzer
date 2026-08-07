AuditLens — Live Demo Script
⚠️ Pre-flight (do these before you present)
Check	Why it matters
Fix the API key	The key in .env returned 401 invalid_api_key on the last live test. Chat and Gap Analysis will both fail until it's replaced. This is the one thing that breaks the whole demo.
Warm up the models	The first question loads MiniLM + the cross-encoder — 30–60 s on a cold start. Ask one throwaway question before the judges are watching, or your opener looks broken.
Check the header pill	Top-right should read openai/gpt-4o in green. Amber = key not picked up.
Confirm both docs are loaded	Sidebar should show the policy (blue POLICY badge) and the regulation (purple REGULATION badge). Gap Analysis needs both, correctly typed.
Click 👍 on one answer during warm-up	The Metrics "Answer accuracy" tile shows — until at least one rating exists.
Do not delete audit_log.sqlite3 to reset the metrics. The document registry lives in that same file — you'd wipe both documents from the UI while their vectors stay orphaned. If you want a clean dashboard, clear only the Q&A table:


C:\avenv\Scripts\python.exe -c "import sqlite3;c=sqlite3.connect(r'backend\data\audit_log.sqlite3');c.execute('DELETE FROM qa_log');c.commit()"
The flow (~3 minutes)
1 · Set the scene — 15 s
Point at the sidebar. Both documents are already indexed.

"We've uploaded a corporate data-retention policy and a regulation. Note the tag under the policy — one PII pattern was automatically redacted before anything was indexed. Nothing sensitive reaches the model or the vector store."

2 · A grounded, cited answer — 45 s
Ask: How long do we retain customer marketing data?

While it runs: "It's searching both by keyword and by meaning, then reranking — compliance text depends on exact defined terms, so pure semantic search isn't enough."

When the answer lands — click the citation chip. The right-hand panel scrolls to and highlights §4.3.

"Every claim carries a citation, and one click takes you to the exact clause it came from. An auditor never has to take the model's word for it. And look at what it found — marketing data is retained indefinitely, and opting out doesn't delete the underlying profile. Hold that thought."

Point at the confidence bar and the green Grounded check.

3 · The refusal — 20 s
Ask: How often must we run penetration tests?

"This is the important one. The policy does have a security section, so retrieval finds a plausible near-match — but that section says nothing about penetration testing. Instead of filling the gap from general knowledge, it tells you the document doesn't address it. Refusal is a first-class output here, not a failure."

4 · Gap Analysis — the payoff — 60 s
Switch to the Gap Analysis tab. Policy and regulation are pre-selected. Leave the focus question empty and hit Run Gap Analysis.

While it runs: "Nobody asked it a question here. It's walking every clause of the regulation and checking our policy against each one."

When cards appear, walk the severities:

"Red — a direct conflict. Our policy promises breach notification in 30 to 45 days; the regulation requires 72 hours. Orange — a gap: the policy grants access and correction rights but has no right to erasure at all. And green — aligned: our encryption standards already satisfy Article 32. It isn't crying wolf; it's telling you where to look."

Tie back: "Remember the marketing data retained indefinitely? The regulation explicitly says marketing data isn't exempt from erasure. That's the kind of cross-document conflict that takes an auditor hours to find manually."

5 · Conversation memory — 20 s
Back to Chat. Ask: What about transaction records?

"No context restated — it remembers what we were discussing."

6 · Close: audit trail + metrics — 25 s
Click Export transcript → a PDF with every question, answer, citation and grounding verdict.

"The tool produces the same evidence trail an audit team needs to defend its own findings."

Switch to Metrics.

"Accuracy from thumbs feedback, response time, escalation rate, estimated time saved — the three success metrics from the brief, tracked live."

Questions, ready to copy-paste
#	Question	What it demonstrates
1	How long do we retain customer marketing data?	Citation-anchored answer, source highlighting
2	How often must we run penetration tests?	Honest refusal despite a near-miss retrieval
3	What about transaction records?	Multi-turn memory
4	Where does our policy fall short of the right to erasure?	Cross-document reasoning in chat
5	What are our breach notification timelines?	Sets up the 72-hour conflict manually
Backups if something misfires: What encryption do we use for customer data? (reliably hits §6, clean citation) · Who owns this policy? (short, fast, safe).

If a judge probes — answer honestly
"How is the confidence score calculated?"
40% retrieval quality, 60% the grounding verifier's own confidence. It's a heuristic blend, not a calibrated probability — it's there to trigger escalation, not to be quoted as a statistic.

"Where does '6 minutes saved' come from?"
It's a configured assumption, not a measurement. In a pilot you'd calibrate it against an observed manual baseline. Say this plainly — claiming it's measured is the fastest way to lose credibility.

"Does it re-try when verification fails?"
No. It flags the answer for compliance-officer review rather than silently regenerating. A human decides.

"Would it catch this on a real 200-page regulation?"
Gap analysis currently caps at 20 clauses per run to bound latency and cost. Production would map-reduce across batches — a known, scoped limitation, not an unknown.

One rehearsal note: LLM output is non-deterministic. The exact severity labels can shift between runs — the 72-hour breach conflict is the most reliable finding, but don't promise the jury a specific card before it renders. Run it once beforehand so you know what this particular session produces.

