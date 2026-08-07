"""Generates synthetic, fully fictional demo documents for AuditLens.

Neither the company ("Northwind Financial Services") nor the regulation
("Synthetic Data Protection Act") are real -- this sidesteps handling real
corporate policy content for the hackathon demo, per the brief's data
considerations. The policy is deliberately written with a few gaps and one
direct conflict against the regulation so the Gap Analysis feature has
something real to find.
"""

from pathlib import Path

from docx import Document
from docx.shared import Pt

OUT_DIR = Path(__file__).resolve().parent


def build_policy_docx():
    doc = Document()
    doc.add_heading("Northwind Financial Services", level=0)
    doc.add_heading("Customer Data Retention & Privacy Policy", level=1)
    doc.add_paragraph("Document Owner: Chief Compliance Office | Version: 3.2 | This is a synthetic, fictional document for demo purposes only.")

    doc.add_heading("1. Purpose", level=2)
    doc.add_paragraph(
        "This policy establishes how Northwind Financial Services collects, retains, secures, "
        "and disposes of customer personal data in connection with its retail banking and "
        "brokerage services."
    )

    doc.add_heading("2. Scope", level=2)
    doc.add_paragraph(
        "This policy applies to all customer personal data processed by Northwind, including "
        "data held by third-party processors acting on Northwind's behalf."
    )

    doc.add_heading("3. Definitions", level=2)
    doc.add_paragraph("3.1 \"Customer Data\" means any information relating to an identified or identifiable customer.")
    doc.add_paragraph("3.2 \"KYC Records\" means Know Your Customer identity verification documents collected at onboarding.")

    doc.add_heading("4. Data Retention Periods", level=2)
    doc.add_paragraph("4.1 KYC Records")
    doc.add_paragraph(
        "KYC identity verification records are retained for seven (7) years following account "
        "closure, in line with applicable financial recordkeeping requirements."
    )
    doc.add_paragraph("4.2 Transaction Records")
    doc.add_paragraph(
        "Transaction records are retained for seven (7) years from the date of the transaction."
    )
    doc.add_paragraph("4.3 Marketing Data")
    doc.add_paragraph(
        "Customer data collected for marketing purposes, including inferred product preferences, "
        "is retained indefinitely unless the customer contacts the call center to opt out of "
        "marketing communications. Opt-out requests remove the customer from active campaigns "
        "but underlying profile data is not deleted."
    )
    doc.add_paragraph("4.4 Employee Records")
    doc.add_paragraph("Employee personnel records are retained for the duration of employment plus six (6) years.")

    doc.add_heading("5. Data Subject Rights", level=2)
    doc.add_paragraph("5.1 Right of Access")
    doc.add_paragraph(
        "Customers may request a copy of the personal data Northwind holds about them by submitting "
        "a written request to the Compliance Office. Northwind will respond within thirty (30) days."
    )
    doc.add_paragraph("5.2 Right to Correction")
    doc.add_paragraph(
        "Customers may request correction of inaccurate personal data. Verified corrections are "
        "applied within fifteen (15) business days."
    )

    doc.add_heading("6. Security Measures", level=2)
    doc.add_paragraph(
        "Customer data is encrypted at rest using AES-256 and in transit using TLS 1.2 or higher. "
        "Access to production customer data is restricted to authorized personnel via role-based "
        "access controls and is logged for audit purposes."
    )

    doc.add_heading("7. Breach Notification", level=2)
    doc.add_paragraph(
        "In the event of a confirmed data breach involving customer personal data, the Compliance "
        "Office will assess the scope of the breach and notify affected customers within thirty (30) "
        "days of confirmation, and will notify the primary financial services regulator within "
        "forty-five (45) days."
    )

    doc.add_heading("8. Contact", level=2)
    doc.add_paragraph("Questions about this policy may be directed to compliance@northwind-example.test (synthetic address).")

    for p in doc.paragraphs:
        for run in p.runs:
            run.font.size = Pt(11)

    out_path = OUT_DIR / "northwind_data_retention_policy.docx"
    doc.save(str(out_path))
    return out_path


REGULATION_TEXT = """Synthetic Data Protection Act (SDPA)
A fictional model regulation created for demonstration purposes only. Any resemblance to a \
real statute is coincidental; do not rely on this text for actual compliance decisions.

Article 5. Data Minimization and Purpose Limitation
5.1 Personal data shall be collected only for specified, explicit, and legitimate purposes \
and not further processed in a manner incompatible with those purposes.
5.2 Personal data shall be kept in a form which permits identification of data subjects for \
no longer than is necessary for the purposes for which it is processed.

Article 6. Lawful Basis for Processing
6.1 Processing of personal data is lawful only where the data subject has given consent, or \
processing is necessary for performance of a contract, compliance with a legal obligation, or \
a legitimate interest of the controller that does not override the data subject's rights.
6.2 Consent must be freely given, specific, informed, and unambiguous, and may be withdrawn \
at any time.

Article 12. Transparency of Communication
12.1 Controllers must provide data subjects with concise, transparent, and easily accessible \
information about how their personal data is processed, using clear and plain language.

Article 17. Right to Erasure
17.1 The data subject has the right to obtain from the controller the erasure of personal data \
concerning them without undue delay where the data is no longer necessary for the purposes for \
which it was collected, or where the data subject withdraws consent.
17.2 The controller shall complete an erasure request within thirty (30) calendar days of \
receipt, except where retention is required by an overriding legal obligation (e.g. financial \
recordkeeping law), in which case the controller must clearly document the legal basis for \
continued retention and the specific retention period that applies.
17.3 Marketing and profiling data derived from customer activity is not exempt from erasure \
under this Article merely because it is used for the controller's business purposes.

Article 32. Security of Processing
32.1 The controller shall implement appropriate technical and organizational measures to ensure \
a level of security appropriate to the risk, including encryption of personal data at rest and \
in transit.
32.2 The controller shall ensure the ability to restore availability and access to personal data \
in a timely manner in the event of a physical or technical incident.

Article 33. Notification of a Personal Data Breach
33.1 In the case of a personal data breach, the controller shall notify the competent supervisory \
authority without undue delay and, where feasible, not later than seventy-two (72) hours after \
having become aware of it.
33.2 Where the breach is likely to result in a high risk to the rights and freedoms of natural \
persons, the controller shall communicate the breach to the affected data subjects without undue \
delay.
"""


def build_regulation_txt():
    out_path = OUT_DIR / "synthetic_data_protection_regulation.txt"
    out_path.write_text(REGULATION_TEXT, encoding="utf-8")
    return out_path


if __name__ == "__main__":
    p1 = build_policy_docx()
    p2 = build_regulation_txt()
    print(f"Wrote {p1}")
    print(f"Wrote {p2}")
