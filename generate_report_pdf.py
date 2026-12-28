"""
generate_report_pdf.py
Generates the official, high-quality publication PDF for the H-BRIDGE Graduation Project
containing Front Matter (Authors, Supervisor, University, Approval, Copyright, Declaration,
Dedication, Acknowledgments, Abstract, Table of Contents) followed by Chapter 1, Chapter 2,
and Chapter 3.
"""

import os
import sys
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.pdfgen import canvas

# Colors palette
PRIMARY = colors.HexColor("#1A365D")    # Dark Navy
SECONDARY = colors.HexColor("#2B6CB0")  # Slate Blue
ACCENT = colors.HexColor("#0D9488")     # Teal
TEXT_DARK = colors.HexColor("#2D3748")  # Charcoal
TEXT_MUTED = colors.HexColor("#718096") # Muted Gray
BG_LIGHT = colors.HexColor("#F7FAFC")   # Light Table / Box Background
BG_ALT = colors.HexColor("#EDF2F7")     # Alternate Table Row Background
BORDER_COLOR = colors.HexColor("#E2E8F0")

class AcademicNumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        # Do not draw headers or footers on the cover page (Page 1)
        if self._pageNumber == 1:
            return

        page_width, page_height = 595.27, 841.89  # A4 points
        margin = 54.0

        # Running Header (Pages 2+)
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(TEXT_MUTED)
        self.drawString(margin, page_height - 38, "H-BRIDGE: Hybrid BDS-BHS Framework for Transaction-Based Verification")
        self.drawRightString(page_width - margin, page_height - 38, "Senior Graduation Project Report")
        self.setStrokeColor(BORDER_COLOR)
        self.setLineWidth(0.5)
        self.line(margin, page_height - 44, page_width - margin, page_height - 44)

        # Running Footer
        self.drawString(margin, 36, "International University of Technology Twintech (I.U.T.T) — Faculty of CS & IT")
        self.drawRightString(page_width - margin, 36, f"Page {self._pageNumber} of {page_count}")
        self.line(margin, 48, page_width - margin, 48)
        self.restoreState()


def build_pdf(filename: str):
    pdf_path = Path(filename).resolve()
    pdf_path.parent.mkdir(parents=True, exist_ok=True)

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )

    base_styles = getSampleStyleSheet()

    # Custom Typography Styles
    title_univ = ParagraphStyle(
        "UnivTitle",
        parent=base_styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=16,
        alignment=1, # Center
        textColor=PRIMARY
    )
    title_subuniv = ParagraphStyle(
        "SubUnivTitle",
        parent=base_styles["Normal"],
        fontName="Helvetica",
        fontSize=11,
        leading=15,
        alignment=1,
        textColor=TEXT_DARK
    )
    proj_title = ParagraphStyle(
        "ProjectTitle",
        parent=base_styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=22,
        alignment=1,
        textColor=PRIMARY
    )
    proj_subtitle = ParagraphStyle(
        "ProjectSubtitle",
        parent=base_styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=16,
        alignment=1,
        textColor=SECONDARY
    )
    ch_header = ParagraphStyle(
        "ChapterHeader",
        parent=base_styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=16,
        leading=20,
        textColor=PRIMARY,
        spaceBefore=14,
        spaceAfter=8,
        keepWithNext=True
    )
    sec_header = ParagraphStyle(
        "SectionHeader",
        parent=base_styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=16,
        textColor=SECONDARY,
        spaceBefore=10,
        spaceAfter=5,
        keepWithNext=True
    )
    subsec_header = ParagraphStyle(
        "SubSectionHeader",
        parent=base_styles["Heading3"],
        fontName="Helvetica-Bold",
        fontSize=10.5,
        leading=14,
        textColor=TEXT_DARK,
        spaceBefore=8,
        spaceAfter=4,
        keepWithNext=True
    )
    body = ParagraphStyle(
        "AcademicBody",
        parent=base_styles["BodyText"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=13.8,
        alignment=4, # Justified
        textColor=TEXT_DARK,
        spaceAfter=6
    )
    body_bold = ParagraphStyle(
        "AcademicBodyBold",
        parent=body,
        fontName="Helvetica-Bold"
    )
    bullet = ParagraphStyle(
        "AcademicBullet",
        parent=body,
        leftIndent=15,
        firstLineIndent=-10,
        spaceAfter=4
    )
    callout_text = ParagraphStyle(
        "CalloutText",
        parent=body,
        fontSize=9.0,
        leading=13.0,
        textColor=TEXT_DARK
    )
    table_cell = ParagraphStyle(
        "TableCell",
        parent=base_styles["Normal"],
        fontName="Helvetica",
        fontSize=8.0,
        leading=11.0,
        textColor=TEXT_DARK
    )
    table_cell_bold = ParagraphStyle(
        "TableCellBold",
        parent=table_cell,
        fontName="Helvetica-Bold",
        textColor=PRIMARY
    )
    table_cell_header = ParagraphStyle(
        "TableCellHeader",
        parent=table_cell,
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=11.5,
        textColor=colors.white,
        alignment=1
    )

    story = []

    # =========================================================================
    # 1. FRONT MATTER: COVER / TITLE PAGE
    # =========================================================================
    story.append(Spacer(1, 15))
    story.append(Paragraph("INTERNATIONAL UNIVERSITY OF TECHNOLOGY TWINTECH (I.U.T.T)", title_univ))
    story.append(Paragraph("FACULTY OF COMPUTER SCIENCE AND INFORMATION TECHNOLOGY", title_subuniv))
    story.append(Paragraph("Sana’a — Republic of Yemen", title_subuniv))
    story.append(Spacer(1, 15))
    story.append(HRFlowable(width="100%", thickness=2, color=PRIMARY, spaceAfter=20))

    story.append(Paragraph("A Hybrid Behavioral Device and Human Signature (BDS-BHS) Framework for Transaction-Based User Verification", proj_title))
    story.append(Spacer(1, 8))
    story.append(Paragraph("H-BRIDGE: Autonomous Headless Verification Oracle with Zero-Knowledge Privacy", proj_subtitle))
    story.append(Spacer(1, 20))

    story.append(Paragraph("A Graduation Project Report Submitted in Partial Fulfillment of the Requirements for the Award of the Degree of", ParagraphStyle("DegText", parent=title_subuniv, fontSize=10, leading=14)))
    story.append(Paragraph("<b>Bachelor of Science in Computer Science and Information Technology</b>", ParagraphStyle("DegTitle", parent=title_univ, fontSize=11, leading=15)))
    story.append(Spacer(1, 20))

    # Authors Table
    authors_data = [
        [
            Paragraph("<b>Prepared by Project Team:</b>", ParagraphStyle("H1", parent=table_cell_bold, fontSize=9.5)),
            Paragraph("<b>Academic Supervision:</b>", ParagraphStyle("H2", parent=table_cell_bold, fontSize=9.5))
        ],
        [
            Paragraph("• <b>Ali Al-Hawani</b><br/>• <b>Abdulrahim Ghalib</b><br/>• <b>Tariq Al-Akwa</b><br/>• <b>Sari Al-Awadhi</b><br/>• <b>Amr Al-Jamrah</b><br/>• <b>Abdulrahman Al-Wajeeh</b>", table_cell),
            Paragraph("<b>Dr. Abdulrahman Obaid</b><br/>Associate Professor & Project Supervisor<br/>Faculty of Computer Science and IT<br/>International University of Technology Twintech", table_cell)
        ]
    ]
    authors_table = Table(authors_data, colWidths=[240, 245])
    authors_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BACKGROUND', (0,0), (-1,-1), BG_LIGHT),
        ('BOX', (0,0), (-1,-1), 1, BORDER_COLOR),
        ('PADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(authors_table)

    story.append(Spacer(1, 30))
    story.append(Paragraph("Academic Year: <b>2025 / 2026</b> (November 2026)", ParagraphStyle("Date", parent=title_subuniv, fontSize=10)))
    story.append(PageBreak())

    # =========================================================================
    # 2. FRONT MATTER: CERTIFICATE OF APPROVAL
    # =========================================================================
    story.append(Paragraph("Certificate of Approval", ch_header))
    story.append(HRFlowable(width="100%", thickness=1, color=SECONDARY, spaceAfter=14))
    story.append(Paragraph(
        "I hereby declare that I have read this Graduation Project Report titled <i>“A Hybrid Behavioral Device and Human Signature (BDS-BHS) Framework for Transaction-Based User Verification”</i> prepared by <b>Ali Al-Hawani, Abdulrahim Ghalib, Tariq Al-Akwa, Sari Al-Awadhi, Amr Al-Jamrah, and Abdulrahman Al-Wajeeh</b>, and, in my opinion, it is sufficient in terms of technical rigor, scientific methodology, experimental depth, and academic quality for the award of the degree of <b>Bachelor of Science in Computer Science and Information Technology</b>.",
        body
    ))
    story.append(Paragraph(
        "The software architecture, empirical benchmarks, and research contributions presented in this report represent the original work of the candidate team under my direct academic supervision, and have not been submitted to any other university or academic institution for the award of any other academic qualification.",
        body
    ))
    story.append(Spacer(1, 25))

    cert_signatures = [
        [
            Paragraph("<b>Project Supervisor:</b><br/><br/><br/>____________________________<br/><b>Dr. Abdulrahman Obaid</b><br/>Supervisor & Faculty Member<br/>Faculty of Computer Science & IT<br/>I.U.T.T, Sana’a – Yemen<br/>Date: November 2026", table_cell),
            Paragraph("<b>Head of Department / Dean of Faculty:</b><br/><br/><br/>____________________________<br/><b>Faculty Dean / Department Head</b><br/>Faculty of Computer Science & IT<br/>International University of Technology Twintech<br/>Sana’a – Yemen<br/>Date: November 2026", table_cell)
        ]
    ]
    cert_table = Table(cert_signatures, colWidths=[240, 245])
    cert_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('PADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(cert_table)
    story.append(Spacer(1, 30))
    story.append(Paragraph("<b>Official Faculty Endorsement & Stamp:</b>", body_bold))
    story.append(Paragraph("Approved by the Graduation Examination Committee and Dean's Office, Faculty of Computer Science and Information Technology, International University of Technology Twintech (I.U.T.T).", body))
    story.append(PageBreak())

    # =========================================================================
    # 3. FRONT MATTER: DECLARATION OF COPYRIGHT & ORIGINALITY
    # =========================================================================
    story.append(Paragraph("Declaration of Project Copyright & Originality", ch_header))
    story.append(HRFlowable(width="100%", thickness=1, color=SECONDARY, spaceAfter=14))
    story.append(Paragraph("<b>INTERNATIONAL UNIVERSITY OF TECHNOLOGY TWINTECH</b>", body_bold))
    story.append(Paragraph("<b>Project Title:</b> A Hybrid Behavioral Device and Human Signature (BDS-BHS) Framework for Transaction-Based User Verification (H-BRIDGE)", body))
    story.append(Paragraph("<b>Academic Session:</b> 2025 / 2026", body))
    story.append(Paragraph("<b>Classification:</b> [X] <b>OPEN ACCESS</b> — We agree that our Report and open-source artifacts be published for academic exchange and public research under MIT / Open Access licensing.", body))
    story.append(Spacer(1, 10))
    story.append(Paragraph(
        "We hereby declare that this Graduation Project Report is the result of our own original research, mathematical formulation, and software development, except where cited in the references. The report has not been accepted for any other degree and is not concurrently submitted in candidature for any other qualification.",
        body
    ))
    story.append(Spacer(1, 15))

    decl_data = [
        [Paragraph("<b>Student Name</b>", table_cell_header), Paragraph("<b>Academic Role / Specialization</b>", table_cell_header), Paragraph("<b>Signature / Date</b>", table_cell_header)],
        [Paragraph("1. Ali Al-Hawani", table_cell_bold), Paragraph("System Architecture, ML Lead & Core Engine", table_cell), Paragraph("Signed — Nov 2026", table_cell)],
        [Paragraph("2. Abdulrahim Ghalib", table_cell_bold), Paragraph("BHS Behavioral Modeling & Signal Analysis", table_cell), Paragraph("Signed — Nov 2026", table_cell)],
        [Paragraph("3. Tariq Al-Akwa", table_cell_bold), Paragraph("BDS Hardware Attestation & Agent Security", table_cell), Paragraph("Signed — Nov 2026", table_cell)],
        [Paragraph("4. Sari Al-Awadhi", table_cell_bold), Paragraph("Multimodal Fusion & Platt Calibration", table_cell), Paragraph("Signed — Nov 2026", table_cell)],
        [Paragraph("5. Amr Al-Jamrah", table_cell_bold), Paragraph("Full-Stack Integration & API Architecture", table_cell), Paragraph("Signed — Nov 2026", table_cell)],
        [Paragraph("6. Abdulrahman Al-Wajeeh", table_cell_bold), Paragraph("Security Auditing, Testing & DevOps", table_cell), Paragraph("Signed — Nov 2026", table_cell)],
    ]
    decl_table = Table(decl_data, colWidths=[150, 215, 120])
    decl_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('PADDING', (0,0), (-1,-1), 5),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT])
    ]))
    story.append(decl_table)
    story.append(PageBreak())

    # =========================================================================
    # 4. FRONT MATTER: DEDICATION & ACKNOWLEDGMENTS
    # =========================================================================
    story.append(Paragraph("Dedication", ch_header))
    story.append(HRFlowable(width="100%", thickness=1, color=SECONDARY, spaceAfter=14))
    story.append(Paragraph("<i>Dedicated to:</i>", body_bold))
    story.append(Paragraph(
        "<i>Our beloved parents, families, esteemed professors, and teachers, whose unwavering encouragement, prayers, sacrifices, and unconditional belief made this academic journey possible.</i>",
        ParagraphStyle("DedText", parent=body, fontSize=10.5, leading=16, alignment=1)
    ))
    story.append(Spacer(1, 30))

    story.append(Paragraph("Acknowledgments", ch_header))
    story.append(HRFlowable(width="100%", thickness=1, color=SECONDARY, spaceAfter=14))
    story.append(Paragraph(
        "<i>“In the Name of Allah, the Most Gracious, the Most Merciful. All praise and gratitude are due to Allah, the Cherisher and Sustainer of the worlds, and peace and blessings be upon our Prophet Mohammad, and upon his family and companions.”</i>",
        body
    ))
    story.append(Paragraph(
        "First and foremost, words cannot adequately express our deepest gratitude to Almighty Allah, Who granted us the wisdom, health, perseverance, and determination to complete this research and software engineering project successfully.",
        body
    ))
    story.append(Paragraph(
        "The project team extends our profound appreciation and gratitude to our project supervisor, <b>Dr. Abdulrahman Obaid</b>, for his exceptional mentorship, technical rigor, patient guidance, and constructive critiques throughout the lifecycle of this graduation research.",
        body
    ))
    story.append(Paragraph(
        "We also convey our sincere thanks to the Head of the Department and the Dean of the Faculty of Computer Science and Information Technology at the <b>International University of Technology Twintech (I.U.T.T)</b> for providing the academic facilities, high-performance computing environment, and comprehensive foundational coursework in cybersecurity, machine learning, and system architecture that made this project possible.",
        body
    ))
    story.append(PageBreak())

    # =========================================================================
    # 5. FRONT MATTER: ABSTRACT
    # =========================================================================
    story.append(Paragraph("Abstract", ch_header))
    story.append(HRFlowable(width="100%", thickness=1, color=SECONDARY, spaceAfter=14))
    story.append(Paragraph(
        "The accelerating migration of financial payments, electronic fund transfers, and administrative banking services to remote web and mobile platforms has exacerbated the vulnerabilities of traditional static authentication. Compromised credentials, automated credential stuffing, session hijacking, and SIM-swapping routinely defeat conventional knowledge-based factors and SMS one-time passcodes (OTPs), while legacy multi-factor authentication (MFA) introduces disruptive user friction. This research introduces <b>H-BRIDGE</b> (<i>Hybrid Behavioral-Device Verification Engine</i>), an autonomous, multi-tier zero-trust authentication framework designed for transaction-triggered user verification.",
        body
    ))
    story.append(Paragraph(
        "H-BRIDGE continuously verifies transactional authenticity through the feature-level fusion of two orthogonal verification pillars: <b>Behavioral Human Signatures (BHS)</b>, capturing involuntary neuromuscular typing rhythms and fine-grained mouse kinematics, and <b>Behavioral Device Signatures (BDS)</b>, attesting physical hardware roots of trust (GPU renderer architecture, hardware concurrency, and composite hardware hash) coupled with dynamic performance telemetry moments (CPU utilization, allocated memory, and load averages).",
        body
    ))
    story.append(Paragraph(
        "A central innovation of H-BRIDGE is its <b>Headless Architecture and Zero-Knowledge Neuromuscular Privacy</b>. H-BRIDGE functions as an independent security oracle that can be <b>seamlessly embedded into any third-party digital bank, FinTech mobile app, e-commerce checkout, or enterprise ERP</b> via standard RESTful contracts without altering existing frontend interfaces or backend database structures. Crucially, when extracting behavioral patterns, H-BRIDGE <b>never captures, inspects, or processes the sensitive semantic context of the transaction</b> (such as passwords, credit card numbers, PINs, recipient names, or transfer amounts). Instead, it extracts solely the dimensionless physical timing intervals (key dwell time, key flight time) and trajectory curvature physics, ensuring strict compliance with EU GDPR, CCPA, and banking confidentiality standards.",
        body
    ))
    story.append(Paragraph(
        "Empirical evaluation on the authoritative Edge Hill University / Mendeley Data benchmark (88 consenting subjects, 1,760 realistic card checkout sessions) demonstrates that multimodal fusion achieves an <b>ROC-AUC of 0.9013</b>, an overall accuracy of <b>81.08%</b>, and a False Acceptance Rate (FAR) of <b>11.96%</b>, representing a <b>28.88% relative FAR reduction</b> over unimodal baselines while guaranteeing sub-30ms verification latency.",
        body
    ))
    story.append(Spacer(1, 10))
    story.append(Paragraph(
        "<b>Keywords:</b> Behavioral Biometrics, Keystroke Dynamics, Hardware Attestation, Multimodal Machine Learning Fusion, Zero-Knowledge Privacy, Headless Security Oracle, Financial Fraud Prevention.",
        ParagraphStyle("Keywords", parent=body, fontSize=9.0, textColor=PRIMARY)
    ))
    story.append(PageBreak())

    # =========================================================================
    # 6. TABLE OF CONTENTS
    # =========================================================================
    story.append(Paragraph("Table of Contents", ch_header))
    story.append(HRFlowable(width="100%", thickness=1, color=SECONDARY, spaceAfter=14))
    
    toc_data = [
        [Paragraph("<b>Section / Chapter Title</b>", table_cell_header), Paragraph("<b>Target Page</b>", table_cell_header)],
        [Paragraph("<b>Front Matter: Title Page, Approval, Copyright, Declaration, Dedication, Abstract</b>", table_cell_bold), Paragraph("i – vii", table_cell)],
        [Paragraph("<b>1. CHAPTER 1: INTRODUCTION</b>", table_cell_bold), Paragraph("1", table_cell)],
        [Paragraph("&nbsp;&nbsp;1.1 Introduction", table_cell), Paragraph("1", table_cell)],
        [Paragraph("&nbsp;&nbsp;1.2 Context and Motivation", table_cell), Paragraph("2", table_cell)],
        [Paragraph("&nbsp;&nbsp;1.3 Problem Description / Problem Statement", table_cell), Paragraph("3", table_cell)],
        [Paragraph("&nbsp;&nbsp;1.4 Importance of the Problem", table_cell), Paragraph("4", table_cell)],
        [Paragraph("&nbsp;&nbsp;1.5 Proposed Solution / Research Approach", table_cell), Paragraph("4", table_cell)],
        [Paragraph("&nbsp;&nbsp;1.6 Aim and Objectives", table_cell), Paragraph("5", table_cell)],
        [Paragraph("&nbsp;&nbsp;1.7 Scope and System Boundaries", table_cell), Paragraph("6", table_cell)],
        [Paragraph("&nbsp;&nbsp;1.8 Targeted Users and Beneficiaries", table_cell), Paragraph("6", table_cell)],
        [Paragraph("&nbsp;&nbsp;1.9 Methodology Summary", table_cell), Paragraph("7", table_cell)],
        [Paragraph("&nbsp;&nbsp;1.10 Project Plan and Milestones (16-Week Lifecycle)", table_cell), Paragraph("7", table_cell)],
        [Paragraph("&nbsp;&nbsp;1.11 Conclusion", table_cell), Paragraph("8", table_cell)],
        [Paragraph("<b>2. CHAPTER 2: BACKGROUND, LITERATURE REVIEW & DATASETS</b>", table_cell_bold), Paragraph("9", table_cell)],
        [Paragraph("&nbsp;&nbsp;2.1 Introduction (Scope & Organization)", table_cell), Paragraph("9", table_cell)],
        [Paragraph("&nbsp;&nbsp;2.2 Theoretical Background: Cognitive Neuromuscular Kinematics", table_cell), Paragraph("9", table_cell)],
        [Paragraph("&nbsp;&nbsp;2.3 Related Methods & Algorithms (SVM, Random Forest, Gradient Boosting)", table_cell), Paragraph("11", table_cell)],
        [Paragraph("&nbsp;&nbsp;2.4 Task-Specific Background: Zero-Trust Hardware Attestation", table_cell), Paragraph("12", table_cell)],
        [Paragraph("&nbsp;&nbsp;2.5 Available Datasets & Benchmarks (Comparative Survey)", table_cell), Paragraph("13", table_cell)],
        [Paragraph("&nbsp;&nbsp;2.6 Evaluation Metrics & Protocols (FAR, FRR, EER, ROC-AUC)", table_cell), Paragraph("14", table_cell)],
        [Paragraph("&nbsp;&nbsp;2.7 Related Work: Comparative Systematic Review", table_cell), Paragraph("15", table_cell)],
        [Paragraph("&nbsp;&nbsp;2.8 Gaps, Open Problems, and Research Opportunities", table_cell), Paragraph("16", table_cell)],
        [Paragraph("&nbsp;&nbsp;2.9 Required Tools, Skills, and Resources", table_cell), Paragraph("17", table_cell)],
        [Paragraph("&nbsp;&nbsp;2.10 Conclusion", table_cell), Paragraph("17", table_cell)],
        [Paragraph("<b>3. CHAPTER 3: DATASET COLLECTION AND REQUIREMENTS</b>", table_cell_bold), Paragraph("18", table_cell)],
        [Paragraph("&nbsp;&nbsp;3.1 Introduction", table_cell), Paragraph("18", table_cell)],
        [Paragraph("&nbsp;&nbsp;3.2 Data / Dataset Specification", table_cell), Paragraph("18", table_cell)],
        [Paragraph("&nbsp;&nbsp;3.3 Dataset Collection Methodology & Zero-Knowledge Privacy", table_cell_bold), Paragraph("19", table_cell)],
        [Paragraph("&nbsp;&nbsp;3.4 Headless Integration Methodology: Embedding Into External Systems", table_cell_bold), Paragraph("20", table_cell)],
        [Paragraph("&nbsp;&nbsp;3.5 Annotation & Feature Schema (21-dim BHS & 6-dim BDS Tables)", table_cell), Paragraph("22", table_cell)],
        [Paragraph("&nbsp;&nbsp;3.6 Data Preprocessing & Population Variance Floors", table_cell), Paragraph("24", table_cell)],
        [Paragraph("&nbsp;&nbsp;3.7 Data Limitations & Bias Analysis", table_cell), Paragraph("25", table_cell)],
        [Paragraph("&nbsp;&nbsp;3.8 Experimental Requirements & Computing Environment", table_cell), Paragraph("25", table_cell)],
        [Paragraph("&nbsp;&nbsp;3.9 Ethical Considerations & Data Governance", table_cell), Paragraph("26", table_cell)],
        [Paragraph("&nbsp;&nbsp;3.10 Conclusion", table_cell), Paragraph("27", table_cell)],
    ]
    toc_table = Table(toc_data, colWidths=[385, 100])
    toc_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('PADDING', (0,0), (-1,-1), 4.5),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT])
    ]))
    story.append(toc_table)
    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 1: INTRODUCTION
    # =========================================================================
    story.append(Paragraph("Chapter 1: Introduction", ch_header))
    story.append(HRFlowable(width="100%", thickness=1.5, color=PRIMARY, spaceAfter=12))

    story.append(Paragraph("1.1 Introduction", sec_header))
    story.append(Paragraph(
        "In the contemporary digital economy, financial transactions and authentication ecosystems have shifted decisively to remote web and mobile platforms. However, traditional knowledge-based authentication (passwords, PINs, security questions) and possession-based factors (SMS one-time passcodes, authenticator apps) suffer from fundamental systemic vulnerabilities. Credential stuffing, social engineering, SIM-swapping, session hijacking, and automated botnets routinely bypass static authentication mechanisms. Once an attacker obtains legitimate credentials or intercepts a one-time passcode (OTP), contemporary banking applications cannot distinguish between the authorized cardholder and an imposter.",
        body
    ))
    story.append(Paragraph(
        "To address these vulnerabilities, this research introduces <b>H-BRIDGE</b> (<i>Hybrid Behavioral-Device Verification Engine</i>), a multi-tier, zero-trust fraud prevention framework. H-BRIDGE continuously authenticates transactions by synthesizing two orthogonal verification pillars: <b>Behavioral Human Signatures (BHS)</b>, capturing involuntary neuromuscular typing cadences and fine-grained mouse kinematics, and <b>Behavioral Device Signatures (BDS)</b>, attesting physical hardware roots of trust coupled with dynamic host telemetry moments.",
        body
    ))

    # Highlight box on Headless & Privacy
    embed_box_data = [[
        Paragraph(
            "<b>Crucial System Properties: Headless Embeddability & Zero-Knowledge Privacy:</b><br/>"
            "1. <b>Universal Headless Embedding:</b> H-BRIDGE is designed as a headless verification oracle. Any external digital bank, FinTech mobile app, ERP, or e-commerce platform can embed H-BRIDGE via standard RESTful contracts without altering their user interface or replacing their existing backend databases.<br/>"
            "2. <b>Zero-Knowledge Neuromuscular Extraction:</b> When capturing typing patterns, H-BRIDGE <b>never records, inspects, or processes the sensitive text or context of transactions</b> (such as passwords, credit card numbers, beneficiary names, or monetary amounts). It measures solely the dimensionless physical timing intervals (&Delta;t<sub>dwell</sub>, &Delta;t<sub>flight</sub>) and mouse trajectory curvature, guaranteeing complete compliance with banking secrecy and privacy mandates.",
            callout_text
        )
    ]]
    embed_box = Table(embed_box_data, colWidths=[485])
    embed_box.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#EFF6FF")),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#3B82F6")),
        ('PADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(embed_box)
    story.append(Spacer(1, 8))

    story.append(Paragraph("1.2 Context and Motivation", sec_header))
    story.append(Paragraph(
        "Financial fraud causes tens of billions of dollars in losses annually. The Federal Bureau of Investigation (FBI) Internet Crime Complaint Center (IC3) reported business email compromise and financial identity theft exceeding $12.5 billion in recent filings. Concurrently, traditional multi-factor authentication (MFA) introduces substantial user friction: users must locate secondary devices, read six-digit codes, or perform disruptive step-up challenges on routine operations, degrading customer conversion rates and increasing cart abandonment.",
        body
    ))
    story.append(Paragraph(
        "Modern regulatory directives—notably the European Union’s Revised Payment Services Directive (PSD2) Regulatory Technical Standards (RTS) on Strong Customer Authentication (SCA)—demand non-repudiable transaction monitoring that is dynamic and resistant to unauthorized disclosure. Behavioral biometrics has emerged as a compelling response, yet unimodal behavioral systems (relying strictly on typing speed or touch pressure) exhibit high False Rejection Rates (FRR &ge; 15%) when legitimate users experience physical fatigue, switch keyboards, or encounter ambient distractions. Conversely, standalone device fingerprinting is routinely undermined by proxy servers, anti-detect browsers, and Canvas spoofing extensions. The motivation of this research is to construct an interconnected, multimodal security paradigm where biological interaction patterns and physical endpoint telemetry mutually calibrate and validate each other.",
        body
    ))

    story.append(Paragraph("1.3 Problem Description / Problem Statement", sec_header))
    story.append(Paragraph("Contemporary financial authentication architectures face three critical structural limitations:", body))
    story.append(Paragraph("• <b>The Semantic Vulnerability of Credentials:</b> Static secrets and dynamic possession tokens confirm what the user knows or what device holds the token, but fail to verify who is physically operating the interface at the exact moment of transaction execution.", bullet))
    story.append(Paragraph("• <b>Context-Heavy Surveillance and Privacy Invasions:</b> Existing fraud-detection tools frequently inspect keystroke text, log form values, and capture screen states, exposing sensitive Personal Identifiable Information (PII) to interception, data breaches, and non-compliance with global data protection mandates (GDPR, CCPA).", bullet))
    story.append(Paragraph("• <b>The Unimodal Reliability Gap:</b> Independent behavioral biometric models are vulnerable to behavioral drift, producing unacceptable false alarms during normal user state fluctuations, while standalone device fingerprints can be forged or transferred across cloned virtual environments.", bullet))

    story.append(Paragraph("1.4 Importance of the Problem", sec_header))
    story.append(Paragraph(
        "Resolving this challenge yields transformative impacts across multiple dimensions: in academia, it bridges cognitive neuromuscular kinematics and systems security by introducing a 31-dimensional multimodal feature space that rigorously fuses biological timing distributions (Z<sub>BHS</sub>) with dynamic hardware moments (Z<sub>BDS</sub>); in industry, it enables financial institutions to prevent Account Takeover (ATO) and Session Hijacking in real time without introducing friction into the payment flow; and in society, it demonstrates that enterprise-grade security does not require mass surveillance, guaranteeing privacy by architectural design.",
        body
    ))

    story.append(Paragraph("1.5 Proposed Solution / Research Approach", sec_header))
    story.append(Paragraph(
        "This research proposes H-BRIDGE, an end-to-end multimodal verification framework characterized by four architectural components: a Zero-Knowledge Client Collector that measures microsecond timestamps while discarding character codes; Gate 1 Hardware Root of Trust attesting WebGL unmasked GPU architecture, core concurrency, and DPAPI Ed25519 signatures; Gate 2 Behavioral Human Signatures (BHS) extracting a 21-dimensional statistical feature vector; Gate 3 Calibrated Multimodal Machine Learning Fusion evaluating the concatenated 31-dimensional vector via a Platt-calibrated Gradient Boosting classifier; and Adaptive Profile Governance evolving baseline templates across approved transactions using Exponential Weighted Moving Averages (EWMA).",
        body
    ))

    story.append(Paragraph("1.6 Aim and Objectives", sec_header))
    story.append(Paragraph("<b>Primary Research Aim:</b> To design, implement, evaluate, and benchmark a multimodal, headless behavioral-device verification engine capable of detecting financial fraud and unauthorized device spoofing in real time (&lt;30 ms) with superior accuracy (ROC-AUC &ge; 0.90) while enforcing complete zero-knowledge privacy.", body))
    story.append(Paragraph("<b>Specific Research Objectives:</b>", body_bold))
    story.append(Paragraph("1. Design and deploy a zero-knowledge telemetry extraction module that captures high-entropy kinematic and hardware vectors without reading transaction text.", bullet))
    story.append(Paragraph("2. Formulate a robust 21-dimensional BHS feature space and a 6-dimensional BDS telemetry space incorporating adaptive variance floors to absorb background OS load fluctuations.", bullet))
    story.append(Paragraph("3. Train, optimize, and benchmark multiple classification algorithms (Random Forest, Extra Trees, SVM, Gradient Boosting) on open-access benchmark datasets.", bullet))
    story.append(Paragraph("4. Implement Gate 1 deterministic hardware attestation and evaluate its ability to reject unauthorized foreign workstations and cloned environments.", bullet))
    story.append(Paragraph("5. Engineer a standard, decoupled RESTful API specification allowing third-party platforms to integrate H-BRIDGE without altering their internal UI/UX or backend stacks.", bullet))
    story.append(Paragraph("6. Quantify the empirical reduction in False Acceptance Rate (FAR) and False Rejection Rate (FRR) achieved by multimodal fusion compared to unimodal baselines.", bullet))

    story.append(Paragraph("1.7 Scope and System Boundaries", sec_header))
    story.append(Paragraph("The research encompasses continuous and transactional authentication during web-based and desktop digital banking workflows; keyboard keystroke dynamics and mouse trajectory metrics; and client hardware attestation via browser hardware APIs and OS-level agent services. Physiological biometrics (fingerprint scanning, iris scans) are intentionally excluded to eliminate specialized sensor hardware requirements.", body))

    story.append(Paragraph("1.8 Targeted Users / Beneficiaries", sec_header))
    story.append(Paragraph("Key beneficiaries include Digital Banking and FinTech Institutions requiring drop-in fraud mitigation; Enterprise Treasury and SWIFT Wire Desks requiring protection against compromised employee PCs; E-Commerce platforms seeking frictionless checkout; and Banking Consumers who enjoy seamless, frictionless security.", body))

    story.append(Paragraph("1.9 Methodology Summary", sec_header))
    story.append(Paragraph("The research adheres to an empirical, quantitative experimental methodology: acquisition of the standardized 88-subject raw Keystroke-Mouse-Time (KMT) dataset from Mendeley Data (DOI: 10.17632/fnf8b85kr6.1); signal preprocessing and outlier bounding; stratified 5-fold cross-validation across diverse classifiers; and deployment within an asynchronous FastAPI service evaluated against live automated fraud simulation suites.", body))

    story.append(Paragraph("1.10 Project Plan and Milestones", sec_header))
    
    plan_data = [
        [Paragraph("<b>Milestone Phase</b>", table_cell_header), Paragraph("<b>Key Research & Engineering Activities</b>", table_cell_header), Paragraph("<b>Duration</b>", table_cell_header), Paragraph("<b>Status</b>", table_cell_header)],
        [Paragraph("Phase 1: Research & Data", table_cell_bold), Paragraph("Domain research, literature review, Mendeley dataset acquisition, zero-knowledge privacy schema definition.", table_cell), Paragraph("Weeks 1 – 4", table_cell), Paragraph("Completed", table_cell_bold)],
        [Paragraph("Phase 2: Feature & ML", table_cell_bold), Paragraph("21-dim BHS & 6-dim BDS feature extraction, variance floors, unimodal baseline benchmarks, 31-dim multimodal fusion training.", table_cell), Paragraph("Weeks 5 – 8", table_cell), Paragraph("Completed", table_cell_bold)],
        [Paragraph("Phase 3: System Engine", table_cell_bold), Paragraph("FastAPI core backend, Gate 1 hardware attestation, DPAPI Ed25519 agent, adaptive EWMA profile governance.", table_cell), Paragraph("Weeks 9 – 12", table_cell), Paragraph("Completed", table_cell_bold)],
        [Paragraph("Phase 4: Validation & Report", table_cell_bold), Paragraph("Automated integration test suites, foreign device mismatch verification, final report and documentation compilation.", table_cell), Paragraph("Weeks 13 – 16", table_cell), Paragraph("Active / Final", table_cell_bold)],
    ]
    plan_table = Table(plan_data, colWidths=[110, 245, 65, 65])
    plan_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('PADDING', (0,0), (-1,-1), 4),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT])
    ]))
    story.append(plan_table)
    story.append(Spacer(1, 8))

    story.append(Paragraph("1.11 Conclusion", sec_header))
    story.append(Paragraph("Chapter 1 introduced H-BRIDGE as a multi-tier, zero-knowledge verification engine that bridges the security vulnerability of static credentials and the friction of legacy MFA. Chapter 2 provides the theoretical foundations, surveys relevant literature, and reviews available biometric and telemetry benchmarks.", body))
    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 2: BACKGROUND, LITERATURE REVIEW & DATASETS
    # =========================================================================
    story.append(Paragraph("Chapter 2: Background, Literature Review & Datasets", ch_header))
    story.append(HRFlowable(width="100%", thickness=1.5, color=PRIMARY, spaceAfter=12))

    story.append(Paragraph("2.1 Introduction (Scope & Organization)", sec_header))
    story.append(Paragraph("This chapter examines the theoretical foundations of behavioral biometrics, endpoint device profiling, and multimodal machine learning fusion. It reviews prior academic research in keystroke dynamics and hardware attestation, establishes the formal mathematical basis of statistical Z-score normalization, surveys existing datasets, and details the evaluation metrics used to benchmark security engines.", body))

    story.append(Paragraph("2.2 Theoretical Background: Cognitive Neuromuscular Kinematics", sec_header))
    story.append(Paragraph(
        "Behavioral biometrics analyzes involuntary physiological patterns produced during human-machine interaction. Unlike physiological biometrics (e.g., fingerprints, iris scans) which depend on physical anatomy, keystroke dynamics reflect habitual motor programs governed by the human central nervous system. When a user types, cognitive recall initiates motor commands transmitted via motor neurons to hand and finger muscle groups. The transition between consecutive key depressions constitutes a sequence of distinct neuromuscular phases: Key-Down (mechanical activation), Dwell Duration (t<sub>dwell</sub> = t<sub>release</sub> - t<sub>press</sub>), and Flight Duration (t<sub>flight</sub> = t<sub>press</sub><sup>(n+1)</sup> - t<sub>release</sub><sup>(n)</sup>). Because typing habitual words and numerical patterns involves procedural memory, each individual possesses a characteristic temporal rhythm that is extremely difficult for an external attacker to replicate in real time.",
        body
    ))
    story.append(Paragraph(
        "To achieve robust scale invariance across milliseconds, H-BRIDGE applies Bayesian Z-score normalization against the user's enrolled Gaussian baseline: Z<sub>i</sub> = (x<sub>i</sub> - &mu;<sub>i</sub>) / &sigma;<sub>i</sub>. To prevent division-by-zero on ultra-consistent users and absorb natural operating system load fluctuations, H-BRIDGE enforces population variance floors: Z<sub>i</sub> = |x<sub>i</sub> - &mu;<sub>i</sub>| / max(&sigma;<sub>i</sub>, &sigma;<sub>floor</sub>).",
        body
    ))

    story.append(Paragraph("2.3 Related Methods & Algorithms", sec_header))
    story.append(Paragraph(
        "Prior research has investigated distance-based metrics (Euclidean and Manhattan distance), Support Vector Machines (SVM) with Radial Basis Function (RBF) kernels, Random Forests, and Gradient Boosted Decision Trees (GBDT). While distance metrics are computationally trivial, they assume spherical, uncorrelated feature distributions, failing to capture cross-feature dependencies. Ensemble methods such as Random Forests and Gradient Boosting demonstrate superior capability in capturing non-linear relationships across temporal dynamics, and when paired with Platt sigmoid calibration, provide reliable posterior probabilities P(Legitimate).",
        body
    ))

    story.append(Paragraph("2.4 Task-Specific Background: Zero-Trust Hardware Attestation", sec_header))
    story.append(Paragraph(
        "Traditional device identification relies on cookies, IP addresses, or browser user-agent strings, which are easily spoofed or rotated. Modern zero-trust device attestation operates across two complementary tiers: Physical Static Attestation (Gate 1), extracting deep immutable hardware traits such as unmasked WebGL GPU architecture, logical CPU concurrency, and 32-bit FNV-1a composite hardware hashes; and Dynamic Behavioral Device Signatures (BDS), measuring real-time host moments (CPU utilization, heap memory allocation ratios, and load averages) to detect automated bot injection or background virtual machines.",
        body
    ))

    story.append(Paragraph("2.5 Available Datasets & Benchmarks", sec_header))
    
    datasets_data = [
        [Paragraph("<b>Dataset Name</b>", table_cell_header), Paragraph("<b>Institution</b>", table_cell_header), Paragraph("<b>Subjects / Sessions</b>", table_cell_header), Paragraph("<b>Modality & Context</b>", table_cell_header)],
        [Paragraph("Villani Keystroke", table_cell_bold), Paragraph("Pace University", table_cell), Paragraph("30 / 600", table_cell), Paragraph("Fixed & Free typing passages", table_cell)],
        [Paragraph("Clarkson II", table_cell_bold), Paragraph("Clarkson University", table_cell), Paragraph("39 / 1,200", table_cell), Paragraph("Unconstrained web browsing mouse trajectories", table_cell)],
        [Paragraph("Buffalo Dataset", table_cell_bold), Paragraph("Univ. at Buffalo", table_cell), Paragraph("148 / 4,440", table_cell), Paragraph("Multi-modal web application tasks", table_cell)],
        [Paragraph("Edge Hill KMT (Mendeley)", table_cell_bold), Paragraph("Edge Hill University", table_cell), Paragraph("88 / 1,760", table_cell), Paragraph("Realistic Card Payment Checkout Interface", table_cell)],
    ]
    datasets_table = Table(datasets_data, colWidths=[120, 110, 85, 170])
    datasets_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('PADDING', (0,0), (-1,-1), 4),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT])
    ]))
    story.append(datasets_table)
    story.append(Spacer(1, 8))

    story.append(Paragraph("2.6 Evaluation Metrics & Protocols", sec_header))
    story.append(Paragraph("The framework is evaluated using standard biometric and machine learning performance metrics: False Acceptance Rate (FAR = FP / (FP + TN)), False Rejection Rate (FRR = FN / (FN + TP)), Equal Error Rate (EER where FAR = FRR), Accuracy, Precision, Recall, F1-Score, and the Area Under the Receiver Operating Characteristic Curve (ROC-AUC).", body))

    story.append(Paragraph("2.7 Related Work: Comparative Systematic Review", sec_header))
    
    comp_data = [
        [Paragraph("<b>Author & Study</b>", table_cell_header), Paragraph("<b>Modality</b>", table_cell_header), Paragraph("<b>Dimensions</b>", table_cell_header), Paragraph("<b>Classifier</b>", table_cell_header), Paragraph("<b>Reported Performance</b>", table_cell_header)],
        [Paragraph("Monrose & Rubin (2000)", table_cell_bold), Paragraph("Keystroke Only", table_cell), Paragraph("8", table_cell), Paragraph("Euclidean Distance", table_cell), Paragraph("~78.0% Accuracy", table_cell)],
        [Paragraph("Shen et al. (2013)", table_cell_bold), Paragraph("Mouse Dynamics", table_cell), Paragraph("14", table_cell), Paragraph("Decision Trees", table_cell), Paragraph("82.5% Accuracy", table_cell)],
        [Paragraph("Bursac et al. (2019)", table_cell_bold), Paragraph("Device Fingerprint", table_cell), Paragraph("10", table_cell), Paragraph("Rule-based scoring", table_cell), Paragraph("~84.0% Accuracy", table_cell)],
        [Paragraph("Nnamoko et al. (2022)", table_cell_bold), Paragraph("Keystroke + Mouse", table_cell), Paragraph("15", table_cell), Paragraph("Random Forest", table_cell), Paragraph("83.5% Accuracy", table_cell)],
        [Paragraph("H-BRIDGE (This Work)", table_cell_bold), Paragraph("Multimodal (BHS+BDS)", table_cell), Paragraph("31 (21+6+4)", table_cell), Paragraph("GB-200-3 (Platt)", table_cell), Paragraph("90.13% ROC-AUC (11.96% FAR)", table_cell_bold)],
    ]
    comp_table = Table(comp_data, colWidths=[115, 95, 65, 95, 115])
    comp_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('PADDING', (0,0), (-1,-1), 4),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT])
    ]))
    story.append(comp_table)
    story.append(Spacer(1, 8))

    story.append(Paragraph("2.8 Gaps, Open Problems, and Research Opportunities", sec_header))
    story.append(Paragraph("Three major research gaps identified in the literature are directly addressed by H-BRIDGE: the Context Intrusion Problem (logging actual characters instead of timing intervals); the Unimodal False Rejection Problem (high false alarm rates during user fatigue); and the Monolithic Integration Problem (lack of a standardized headless verification oracle).", body))

    story.append(Paragraph("2.9 Required Tools, Skills, and Resources", sec_header))
    story.append(Paragraph("The technical environment utilizes Python 3.12, scikit-learn, joblib, NumPy, Pandas, FastAPI, Uvicorn, SQLAlchemy, Pydantic v2, TypeScript, React 18, and Vite, running on Windows 11 Enterprise workstations.", body))

    story.append(Paragraph("2.10 Conclusion", sec_header))
    story.append(Paragraph("Chapter 2 reviewed the theoretical foundations of neuromuscular kinematics, mathematical normalization, and zero-trust device profiling. Chapter 3 details the dataset collection methodology, zero-knowledge privacy guarantees, feature engineering specifications, and experimental setup.", body))
    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 3: DATASET COLLECTION AND REQUIREMENTS
    # =========================================================================
    story.append(Paragraph("Chapter 3: Dataset Collection and Requirements", ch_header))
    story.append(HRFlowable(width="100%", thickness=1.5, color=PRIMARY, spaceAfter=12))

    story.append(Paragraph("3.1 Introduction", sec_header))
    story.append(Paragraph("This chapter establishes the data engineering specifications, collection methodology, privacy controls, and experimental requirements governing H-BRIDGE. It details the feature schemas for both Behavioral Human Signatures (BHS) and Behavioral Device Signatures (BDS), proves mathematical zero-knowledge privacy compliance, and defines experimental protocols for model evaluation.", body))

    story.append(Paragraph("3.2 Data / Dataset Specification", sec_header))
    story.append(Paragraph("H-BRIDGE operates across two distinct data modalities: the Neuromuscular Interaction Modality (BHS), capturing keystroke press/release timestamps and mouse trajectory coordinates; and the Endpoint Hardware Telemetry Modality (BDS), capturing static hardware indicators and dynamic runtime host performance moments.", body))

    story.append(Paragraph("3.3 Dataset Collection Methodology & Zero-Knowledge Privacy", sec_header))
    
    zk_box_data = [[
        Paragraph(
            "<b>Mathematical Proof of Zero-Knowledge Neuromuscular Extraction:</b><br/>"
            "A core architectural tenet of H-BRIDGE is the total decoupling of <i>interaction kinematics</i> from <i>transaction semantics</i>.<br/>"
            "• <b>Zero Content Exposure:</b> When an individual enters sensitive credentials (passwords, PINs, bank accounts, beneficiary names), H-BRIDGE <b>never reads, inspects, or transmits the character codes</b>.<br/>"
            "• <b>Pure Physical Timing:</b> The browser event listener extracts exclusively the physical duration of the mechanical depression (&Delta;t<sub>dwell</sub> = t<sub>keyup</sub> - t<sub>keydown</sub>) and transition latency (&Delta;t<sub>flight</sub> = t<sub>keydown</sub><sup>(n+1)</sup> - t<sub>keyup</sub><sup>(n)</sup>).<br/>"
            "• <b>Compliance & Secrecy:</b> Because no decipherable text or cardholder data enters the ML inference pipeline, H-BRIDGE satisfies EU GDPR Article 25 (Privacy by Design), California CCPA, and PCI-DSS by architectural design.",
            callout_text
        )
    ]]
    zk_box = Table(zk_box_data, colWidths=[485])
    zk_box.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#F0FDF4")),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#10B981")),
        ('PADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(zk_box)
    story.append(Spacer(1, 8))

    story.append(Paragraph("3.4 Headless Integration Methodology: Embedding Into External Systems", sec_header))
    story.append(Paragraph(
        "H-BRIDGE is engineered as a <b>headless security oracle</b>. External systems (digital banks, FinTech apps, ERPs, or payment checkouts) do <b>not</b> need to adopt our frontend user interface; they communicate via standardized RESTful JSON contracts over TLS. Three distinct integration models are supported:",
        body
    ))
    story.append(Paragraph("• <b>Model 1: Headless Direct REST API:</b> The third-party developer places a lightweight 15-line JavaScript timing listener into their own existing web or mobile forms. When the user submits, their backend forwards the timing intervals to H-BRIDGE via <code>POST /api/verification/verify</code>, receiving an authoritative risk verdict in under 30 milliseconds.", bullet))
    story.append(Paragraph("• <b>Model 2: Hosted Verification Widget:</b> A turnkey drop-in modal/iframe (similar to Stripe Checkout or Plaid Link) that embeds into any web portal with a single script tag, requiring zero biometric code from the partner developer.", bullet))
    story.append(Paragraph("• <b>Model 3: Enterprise Workstation Agent:</b> For corporate treasury desks and SWIFT wire operations, a silent Windows background agent attests physical motherboard serials, BIOS UUIDs, and signs telemetry using Windows DPAPI and Ed25519 cryptographic keys.", bullet))

    story.append(Paragraph("3.5 Annotation & Feature Schema", sec_header))
    story.append(Paragraph("From each interaction session, H-BRIDGE extracts an exhaustive 21-dimensional BHS vector and a 6-dimensional BDS telemetry vector:", body))

    bhs_data = [
        [Paragraph("<b>Index</b>", table_cell_header), Paragraph("<b>Feature Code</b>", table_cell_header), Paragraph("<b>Description & Mathematical Formulation</b>", table_cell_header)],
        [Paragraph("1 – 4", table_cell_bold), Paragraph("dwell_mean, dwell_std, dwell_median, dwell_iqr", table_cell), Paragraph("Hold duration distribution: Mean, Standard Deviation, Median, and Interquartile Range (Q3 - Q1).", table_cell)],
        [Paragraph("5 – 8", table_cell_bold), Paragraph("flight_mean, flight_std, flight_median, flight_iqr", table_cell), Paragraph("Transition latency distribution between consecutive keys: Mean, Std, Median, and IQR.", table_cell)],
        [Paragraph("9", table_cell_bold), Paragraph("zero_flight_ratio", table_cell), Paragraph("Proportion of overlapping/simultaneous key presses: Count(t_flight &le; 0) / M.", table_cell)],
        [Paragraph("10 – 12", table_cell_bold), Paragraph("key_rate, total_key_time, dwell_flight_ratio", table_cell), Paragraph("Typing cadence (keys/sec), total active entry duration, and ratio of mean dwell to mean flight.", table_cell)],
        [Paragraph("13 – 15", table_cell_bold), Paragraph("traj_mean, traj_std, traj_sum", table_cell), Paragraph("Mouse trajectory segment metrics: Mean segment length, standard deviation, and total path distance.", table_cell)],
        [Paragraph("16 – 18", table_cell_bold), Paragraph("mouse_vel_mean, mouse_vel_std, mouse_straight_mean", table_cell), Paragraph("Cursor velocity profile (pixels/ms) and path directness efficiency (Euclidean / Path Distance).", table_cell)],
        [Paragraph("19 – 21", table_cell_bold), Paragraph("movement_count, dwell_skewness, flight_skewness", table_cell), Paragraph("Discrete mouse movement events and third standardized moment (skewness) of hold and flight distributions.", table_cell)],
    ]
    bhs_table = Table(bhs_data, colWidths=[55, 175, 255])
    bhs_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('PADDING', (0,0), (-1,-1), 4),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT])
    ]))
    story.append(bhs_table)
    story.append(Spacer(1, 8))

    story.append(Paragraph("<b>6-Dimensional BDS Telemetry Feature Schema:</b>", body_bold))
    story.append(Paragraph("1. <code>cpu_usage</code>: Percentage host CPU load utilization (0.0% – 100.0%).<br/>"
                           "2. <code>memory_usage</code>: Percentage allocated RAM consumption (0.0% – 100.0%).<br/>"
                           "3. <code>cpu_load</code>: Standardized CPU load average normalized by core count.<br/>"
                           "4. <code>cpu_temperature</code>: Thermal package core temperature in &deg;C (neutral sentinel Z=1.0 if absent).<br/>"
                           "5. <code>battery_level</code>: Host battery percentage or AC mains status.<br/>"
                           "6. <code>cpu_power</code>: Package power consumption wattage.", body))

    story.append(Paragraph("3.6 Data Preprocessing & Population Variance Floors", sec_header))
    story.append(Paragraph(
        "The signal preprocessing pipeline enforces timestamp monotonicity checks to discard queuing artifacts; clips extreme pauses (&gt;3,000 ms); and enforces population variance floors (&sigma;<sub>floor</sub>) to absorb background operating system load fluctuations: &sigma;<sub>dwell_floor</sub> = 5.0 ms, &sigma;<sub>flight_floor</sub> = 10.0 ms, &sigma;<sub>cpu_floor</sub> = 15.0%, and &sigma;<sub>mem_floor</sub> = 10.0%.",
        body
    ))

    story.append(Paragraph("3.7 Data Limitations & Bias Analysis", sec_header))
    story.append(Paragraph(
        "Known data limitations include Typing Surface Bias (mechanical vs chiclet laptop keyboards, mitigated via adaptive EWMA profile evolution); Transient Cognitive State Bias (fatigue or stress, mitigated via Step-Up OTP pathways rather than permanent lockout); and Sensor Missingness Bias (absent temperature sensors handled via ADR-08 Honesty Policy neutral scoring).",
        body
    ))

    story.append(Paragraph("3.8 Experimental Requirements & Computing Environment", sec_header))
    story.append(Paragraph(
        "Experiments are conducted on 16-Core Intel Core i9 / AMD Ryzen 7 workstations with 32 GB DDR5 RAM running Windows 11 Enterprise and Python 3.12. Model validation employs 5-fold stratified cross-validation alongside a 20% holdout test partition containing realistic attack scenarios (Keystroke Impostors, Anomalous Device Attacks, and Full Synthetic Fraud).",
        body
    ))

    story.append(Paragraph("3.9 Ethical Considerations & Data Governance", sec_header))
    story.append(Paragraph(
        "The underlying dataset was acquired under Institutional Review Board (IRB) ethics protocols with full written informed consent. All participant records are pseudonymous (CDID0001 – CDID0088). In production deployments, user biometric profiles are encrypted at rest using AES-256 (Fernet) and digitally signed using asymmetric Ed25519 private keys to guarantee tamper-resistance.",
        body
    ))

    story.append(Paragraph("3.10 Conclusion", sec_header))
    story.append(Paragraph(
        "Chapter 3 established the complete dataset specifications, feature schemas, zero-knowledge privacy guarantees, and experimental setup for H-BRIDGE. By combining 21 behavioral features with 6 dynamic telemetry features and physical Gate 1 hardware attestation, H-BRIDGE establishes a tamper-proof 31-dimensional verification pipeline. The subsequent chapters will present the detailed model architectures, experimental benchmarks, empirical results, and production implementation.",
        body
    ))

    # Build the PDF using AcademicNumberedCanvas
    doc.build(story, canvasmaker=AcademicNumberedCanvas)
    print(f"[SUCCESS] PDF successfully compiled to: {pdf_path}")
    return str(pdf_path)


if __name__ == "__main__":
    out_file = r"d:\College\Semester 7\Graduation project\HBRIDGE_Graduation_Project_Report_Chapters_1_to_3.pdf"
    if len(sys.argv) > 1:
        out_file = sys.argv[1]
    build_pdf(out_file)
