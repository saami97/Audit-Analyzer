"""Generates synthetic, fully fictional demo documents for AuditLens.

None of the companies, nor the regulation ("Synthetic Data Protection Act"),
are real -- this sidesteps handling real corporate policy content for the
hackathon demo, per the brief's data considerations.

Three policies are generated, each written against the same regulation so a
demo can show the full severity range Gap Analysis can produce:

  northwind_data_retention_policy.docx  -- MIXED:    a realistic policy with
        a few genuine conflicts and gaps (the default demo document).
  meridian_data_protection_policy.docx  -- PASSES:   written to satisfy every
        article, so findings come back aligned.
  apex_customer_data_standard.docx      -- FAILS:    violates every article in
        a different way, so findings come back as conflicts.

Each policy also contains a contact detail so the PII-redaction pass has
something to catch at ingestion time.
"""

from pathlib import Path

from docx import Document
from docx.shared import Pt

OUT_DIR = Path(__file__).resolve().parent

SYNTHETIC_NOTE = (
    "This is a synthetic, fictional document created for demonstration purposes only. "
    "It does not describe any real organisation and must not be relied on for compliance advice."
)


def _write(doc: Document, sections: list[tuple[str, list[tuple[str, str]]]]) -> None:
    """Render sections as: numbered Heading 2, then '<n.m> Title' + body paragraphs.

    The '<n.m> Title' lines are plain paragraphs on purpose -- ingestion.py detects
    them as sub-headings from their numbering, which is what produces citation paths
    like "8. Data Subject Rights > 8.3 Right to Erasure".
    """
    for heading, subsections in sections:
        doc.add_heading(heading, level=2)
        for sub_title, body in subsections:
            if sub_title:
                doc.add_paragraph(sub_title)
            doc.add_paragraph(body)
    for para in doc.paragraphs:
        for run in para.runs:
            run.font.size = Pt(11)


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


def build_compliant_policy_docx():
    """Written to ALIGN with every SDPA article -- the 'passes' demo document."""
    doc = Document()
    doc.add_heading("Meridian Trust Bank", level=0)
    doc.add_heading("Global Data Protection Policy", level=1)
    doc.add_paragraph(f"Document Owner: Data Protection Office | Version: 6.0 | {SYNTHETIC_NOTE}")

    _write(doc, [
        ("1. Purpose", [(
            "",
            "This policy governs how Meridian Trust Bank collects, processes, secures, retains and "
            "erases personal data, and how it upholds the rights of data subjects."
        )]),
        ("2. Scope", [(
            "",
            "This policy applies to all personal data processed by Meridian and by any third-party "
            "processor acting on Meridian's behalf, in every jurisdiction in which Meridian operates."
        )]),
        # --- SDPA Article 6: lawful basis -------------------------------------------------
        ("3. Lawful Basis for Processing", [
            (
                "3.1 Basis Register",
                "Every processing activity is recorded in the Processing Register together with its "
                "specific lawful basis: performance of a contract, compliance with a legal obligation, "
                "consent, or a legitimate interest. No processing may begin until a lawful basis has "
                "been identified, documented and approved by the Data Protection Office."
            ),
            (
                "3.2 Legitimate Interest Assessments",
                "Where processing relies on legitimate interest, a documented balancing assessment must "
                "demonstrate that the interest does not override the rights and freedoms of the data "
                "subject. Assessments are reviewed annually."
            ),
            (
                "3.3 Consent Management",
                "Where consent is the basis, it is obtained through a freely given, specific, informed "
                "and unambiguous affirmative action. Consent is never bundled with terms of service. A "
                "data subject may withdraw consent at any time through the same channel used to give it, "
                "and withdrawal is as easy as granting it. Processing based on that consent ceases "
                "immediately upon withdrawal."
            ),
        ]),
        # --- SDPA Article 12: transparency ------------------------------------------------
        ("4. Transparency and Privacy Notice", [
            (
                "4.1 Layered Privacy Notice",
                "Meridian publishes a layered privacy notice written in clear and plain language, free of "
                "legal or technical jargon. It is publicly accessible without requiring an account or "
                "login, and is linked from every page on which personal data is collected."
            ),
            (
                "4.2 Content and Review",
                "The notice sets out what data is collected, the purposes and lawful basis for each "
                "processing activity, retention periods, the identity of recipients, and how to exercise "
                "data subject rights. It is reviewed at least annually and re-tested for plain-language "
                "readability after every material change."
            ),
        ]),
        # --- SDPA Article 5: minimisation and purpose limitation --------------------------
        ("5. Purpose Limitation and Data Minimisation", [
            (
                "5.1 Specified Purposes",
                "Personal data is collected only for the specified, explicit and legitimate purposes "
                "recorded in the Processing Register. Processing for any purpose incompatible with the "
                "original purpose is prohibited unless a new lawful basis is established and the data "
                "subject is informed beforehand."
            ),
            (
                "5.2 Minimisation and Time Limitation",
                "Only the minimum personal data necessary for each purpose is collected. Personal data is "
                "kept in a form permitting identification of the data subject only for as long as is "
                "necessary for that purpose. Once the purpose is fulfilled the data is irreversibly "
                "deleted or anonymised, and anonymised data is not re-identifiable."
            ),
        ]),
        ("6. Retention Schedule", [
            (
                "6.1 Know Your Customer Records",
                "KYC identity verification records are retained for five (5) years following account "
                "closure. The lawful basis is a legal obligation under financial recordkeeping law, and "
                "the specific statutory reference and retention period are documented in the Retention "
                "Schedule."
            ),
            (
                "6.2 Transaction Records",
                "Transaction records are retained for five (5) years from the transaction date under the "
                "same documented legal obligation, then securely destroyed."
            ),
            (
                "6.3 Marketing and Profiling Data",
                "Marketing data, including any inferred preferences or profiling output, is retained for "
                "no more than twenty-four (24) months from the customer's last engagement and is deleted "
                "automatically thereafter. Marketing and profiling data carries no retention exemption and "
                "is erased in full on request."
            ),
            (
                "6.4 Schedule Governance",
                "The Retention Schedule is reviewed annually. Automated deletion jobs enforce each period, "
                "and their execution is logged and audited."
            ),
        ]),
        # --- SDPA Article 17: right to erasure --------------------------------------------
        ("7. Data Subject Rights", [
            (
                "7.1 Right of Access",
                "A data subject may obtain a copy of their personal data. Meridian responds within thirty "
                "(30) calendar days at no charge."
            ),
            (
                "7.2 Right to Correction",
                "Inaccurate personal data is corrected within thirty (30) calendar days of verification, "
                "and recipients of the data are notified of the correction."
            ),
            (
                "7.3 Right to Erasure",
                "A data subject may request erasure of their personal data where the data is no longer "
                "necessary for the purpose for which it was collected, or where they withdraw the consent "
                "on which processing relied. Meridian completes erasure without undue delay and in any "
                "event within thirty (30) calendar days of receipt. Where an overriding legal obligation "
                "requires continued retention of a specific record, Meridian erases everything not covered "
                "by that obligation, and informs the data subject in writing of the precise legal basis "
                "relied upon and the exact retention period that applies. Marketing and profiling data is "
                "never treated as exempt from erasure on the grounds that it serves a business purpose."
            ),
            (
                "7.4 Withdrawal of Consent",
                "Withdrawal of consent is actioned immediately and, unless another lawful basis applies, "
                "triggers erasure under section 7.3."
            ),
        ]),
        # --- SDPA Article 32: security of processing ---------------------------------------
        ("8. Security of Processing", [
            (
                "8.1 Encryption",
                "All personal data is encrypted at rest using AES-256 and in transit using TLS 1.3. "
                "Encryption keys are managed in a hardware security module and rotated annually."
            ),
            (
                "8.2 Access Control",
                "Access to production personal data is restricted by role-based access control, requires "
                "multi-factor authentication, is granted on a least-privilege basis, is recertified "
                "quarterly, and is logged immutably for audit."
            ),
            (
                "8.3 Resilience and Restoration",
                "Encrypted backups are taken every four hours and replicated to a geographically separate "
                "region. Meridian maintains the ability to restore the availability of and access to "
                "personal data in a timely manner following a physical or technical incident: the recovery "
                "time objective is four (4) hours and the recovery point objective is one (1) hour. "
                "Restoration is tested quarterly and the results are reported to the Audit Committee."
            ),
        ]),
        # --- SDPA Article 33: breach notification -------------------------------------------
        ("9. Personal Data Breach Notification", [
            (
                "9.1 Notification to the Supervisory Authority",
                "In the event of a personal data breach, Meridian notifies the competent supervisory "
                "authority without undue delay and in any case not later than seventy-two (72) hours after "
                "becoming aware of the breach. Where notification is made after 72 hours it is accompanied "
                "by a documented explanation of the delay."
            ),
            (
                "9.2 Communication to Data Subjects",
                "Where a breach is likely to result in a high risk to the rights and freedoms of natural "
                "persons, Meridian communicates the breach to the affected data subjects without undue "
                "delay, in clear and plain language, describing the likely consequences and the measures "
                "taken."
            ),
            (
                "9.3 Breach Register",
                "All breaches are recorded in a breach register regardless of whether they are notifiable, "
                "including the facts, effects and remedial action taken."
            ),
        ]),
        ("10. Contact", [(
            "",
            "Questions about this policy may be directed to the Data Protection Officer at "
            "dpo@meridian-example.test or on +1 (555) 013-8800 (synthetic contact details)."
        )]),
    ])

    out_path = OUT_DIR / "meridian_data_protection_policy.docx"
    doc.save(str(out_path))
    return out_path


def build_noncompliant_policy_docx():
    """Written to CONFLICT with every SDPA article -- the 'fails' demo document."""
    doc = Document()
    doc.add_heading("Apex Retail Holdings", level=0)
    doc.add_heading("Customer Information Handling Standard", level=1)
    doc.add_paragraph(f"Document Owner: Commercial Operations | Version: 1.4 | {SYNTHETIC_NOTE}")

    _write(doc, [
        ("1. Purpose", [(
            "",
            "This standard describes how Apex Retail Holdings captures and exploits customer information "
            "to maximise commercial value across its retail and loyalty businesses."
        )]),
        ("2. Scope", [(
            "",
            "This standard applies to customer information held in Apex systems. Information shared with "
            "commercial partners is governed by the relevant partner agreement and falls outside this "
            "standard."
        )]),
        # --- conflicts with SDPA Articles 5 and 6 -------------------------------------------
        ("3. Data Collection", [
            (
                "3.1 Collection Principle",
                "Apex collects any customer information that may prove useful to current or future "
                "business activities. Business teams are encouraged to capture additional data points "
                "wherever technically possible, as the future analytical value of information cannot be "
                "predicted in advance. Purposes are therefore not fixed at the point of collection."
            ),
            (
                "3.2 Customer Agreement",
                "By creating an account or using any Apex service, the customer agrees to all processing "
                "of their information by Apex and its partners, whether or not that processing is "
                "described at the time of collection. Agreement is a condition of service and cannot be "
                "withdrawn while the account remains open."
            ),
            (
                "3.3 Secondary Use",
                "Information collected for one purpose may be reused for any other Apex business purpose, "
                "including resale to commercial partners, without further reference to the customer."
            ),
        ]),
        # --- conflicts with SDPA Article 5.2 -------------------------------------------------
        ("4. Retention", [
            (
                "4.1 Retention Principle",
                "All customer records are retained permanently. Customer information is a strategic asset "
                "of Apex and its long-term analytical value increases with the length of history held."
            ),
            (
                "4.2 Deletion",
                "There is no scheduled deletion of customer information. Records may be purged only where "
                "storage costs make retention uneconomic, at the discretion of the Commercial Operations "
                "team."
            ),
        ]),
        # --- conflicts with SDPA Articles 12 and 17 -------------------------------------------
        ("5. Customer Requests", [
            (
                "5.1 Access Requests",
                "Requests for a copy of held information must be submitted in writing to head office. Apex "
                "aims to respond within ninety (90) days and reserves the right to decline requests it "
                "considers commercially burdensome or excessive in scope."
            ),
            (
                "5.2 Deletion Requests",
                "Apex does not delete customer records. Closing an account removes the customer from "
                "operational views, but the underlying record is retained permanently in the data "
                "warehouse for analytical and commercial purposes."
            ),
            (
                "5.3 Marketing Profiles",
                "Marketing profiles, propensity scores and other derived analytical attributes are the "
                "proprietary intellectual property of Apex. They are generated by Apex rather than "
                "supplied by the customer and are therefore excluded from the scope of any customer "
                "deletion or correction request."
            ),
        ]),
        ("6. Transparency", [(
            "6.1 Privacy Statement",
            "The Apex privacy statement is maintained by the Legal department and is provided to "
            "customers on written request. It is drafted to protect the commercial position of Apex and "
            "is not published on the public website."
        )]),
        # --- conflicts with SDPA Article 32 ---------------------------------------------------
        ("7. Information Security", [
            (
                "7.1 Storage",
                "Customer information is held on internal file servers and in departmental spreadsheets. "
                "Encryption is applied to payment card fields only; all other customer information, "
                "including names, addresses and purchase history, is stored in plain text to preserve "
                "reporting performance."
            ),
            (
                "7.2 Access",
                "All staff in commercial and marketing functions are granted access to the customer "
                "database. Access is provisioned on joining and is not routinely reviewed thereafter."
            ),
            (
                "7.3 Backups",
                "Backups are performed by the infrastructure team when operationally convenient. There is "
                "no defined backup frequency, no recovery time objective, and restoration from backup has "
                "not been tested."
            ),
        ]),
        # --- conflicts with SDPA Article 33 ----------------------------------------------------
        ("8. Incident Handling", [
            (
                "8.1 Regulator Notification",
                "Where a security incident involving customer information occurs, the Commercial "
                "Operations team assesses whether the incident is material to Apex. Incidents assessed as "
                "material are reported to the relevant regulator within ninety (90) days of that "
                "assessment being concluded."
            ),
            (
                "8.2 Customer Notification",
                "Affected customers are notified only where Apex is legally compelled to do so, or where "
                "the Communications team judges that notification is in the commercial interest of Apex. "
                "Notification is otherwise avoided to limit reputational impact."
            ),
        ]),
        ("9. Contact", [(
            "",
            "Queries regarding this standard should be sent to dataops@apex-example.test "
            "(synthetic contact detail)."
        )]),
    ])

    out_path = OUT_DIR / "apex_customer_data_standard.docx"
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
    outputs = [
        ("regulation", build_regulation_txt()),
        ("policy (mixed)", build_policy_docx()),
        ("policy (passes)", build_compliant_policy_docx()),
        ("policy (fails)", build_noncompliant_policy_docx()),
    ]
    for label, path in outputs:
        print(f"{label:<18} {path.name}")
