"""
report_frontmatter.py
Generates the complete, official Front Matter for the H-BRIDGE Graduation Project Report.
Includes Cover, Certificate of Approval, Declaration of Authorship, Copyright & Dedication,
Acknowledgments, Abstract, Table of Contents, List of Figures, List of Tables, and Abbreviations.
"""

import os
from reportlab.platypus import Paragraph, Spacer, Table, TableStyle, PageBreak, Image, HRFlowable
from reportlab.lib import colors
from report_styles import (
    PRIMARY, SECONDARY, ACCENT, TEXT_DARK, TEXT_MUTED, BORDER_COLOR, BG_LIGHT, BG_ALT,
    BookmarkFlowable
)

def build_frontmatter(styles, page_tracker):
    story = []

    # =========================================================================
    # 1. COVER PAGE
    # =========================================================================
    story.append(Paragraph("INTERNATIONAL UNIVERSITY OF TECHNOLOGY TWINTECH (I.U.T.T.)", styles["CoverUniv"]))
    story.append(Spacer(1, 2))
    story.append(Paragraph("FACULTY OF COMPUTER SCIENCE &amp; INFORMATION TECHNOLOGY", styles["CoverFaculty"]))
    story.append(Spacer(1, 2))
    story.append(Paragraph("DEPARTMENT OF COMPUTER SCIENCE &amp; INFORMATION TECHNOLOGY", styles["CoverDept"]))
    story.append(Spacer(1, 10))

    # University Logo
    logo_path = r"d:\College\Semester 7\Graduation project\extracted_images_doc1\img_p1_0.png"
    if os.path.exists(logo_path):
        story.append(Image(logo_path, width=78, height=92))
    story.append(Spacer(1, 10))

    story.append(HRFlowable(width="100%", thickness=1.5, color=PRIMARY, spaceAfter=12))
    story.append(Paragraph(
        "H-BRIDGE: A HYBRID BEHAVIORAL DEVICE AND HUMAN SIGNATURE (BDS-BHS) FRAMEWORK FOR TRANSACTION-BASED USER VERIFICATION",
        styles["CoverTitle"]
    ))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "Autonomous Headless Multimodal Verification Engine &amp; Zero-Knowledge Dynamic Linking",
        styles["CoverSubtitle"]
    ))
    story.append(HRFlowable(width="100%", thickness=1.0, color=SECONDARY, spaceBefore=10, spaceAfter=12))

    story.append(Paragraph(
        "A Graduation Project Report Submitted in Partial Fulfillment of the Requirements for the Degree of<br/>"
        "<b>Bachelor of Science in Computer Science and Information Technology</b>",
        styles["CoverDegree"]
    ))
    story.append(Spacer(1, 14))

    # Metadata Table: Authors and Supervisor
    authors_data = [
        [
            Paragraph("<b>Submitted by:</b>", styles["TableCellBold"]),
            Paragraph("<b>Supervised by:</b>", styles["TableCellBold"])
        ],
        [
            Paragraph(
                "• Ali Mohammed Al-Hawani<br/>"
                "• Abdulrahim Yahya Ghalib<br/>"
                "• Tariq Khaled Al-Akwa<br/>"
                "• Sari Ameen Al-Awadhi<br/>"
                "• Amr Abdulwali Al-Jamrah<br/>"
                "• Abdulrahman Nabil Al-Wajeeh",
                styles["TableCell"]
            ),
            Paragraph(
                "<b>Dr. Abdulrahman Obaid</b><br/><br/>"
                "<b>Academic Session:</b> 2025 / 2026<br/>"
                "<b>Location:</b> Sana'a, Republic of Yemen",
                styles["TableCell"]
            )
        ]
    ]
    meta_table = Table(authors_data, colWidths=[240, 245])
    meta_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('PADDING', (0,0), (-1,-1), 4),
        ('LINEBELOW', (0,0), (-1,0), 0.5, BORDER_COLOR),
    ]))
    story.append(meta_table)

    story.append(PageBreak())

    # =========================================================================
    # 2. CERTIFICATE OF APPROVAL
    # =========================================================================
    story.append(BookmarkFlowable("approval_page", page_tracker))
    story.append(Paragraph("CERTIFICATE OF APPROVAL", styles["FMTitle"]))
    story.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=14))

    story.append(Paragraph(
        "This is to certify that the graduation project report titled:",
        styles["FMBody"]
    ))
    story.append(Paragraph(
        "<b>“H-BRIDGE: A Hybrid Behavioral Device and Human Signature (BDS-BHS) Framework for Transaction-Based User Verification”</b>",
        styles["CoverSubtitle"]
    ))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "prepared and submitted by the following candidates in partial fulfillment of the requirements for the degree of "
        "<b>Bachelor of Science in Computer Science and Information Technology</b> has been examined, evaluated, and approved "
        "by the Examination Committee:",
        styles["FMBody"]
    ))

    cand_text = (
        "• <b>Ali Mohammed Al-Hawani</b><br/>"
        "• <b>Abdulrahim Yahya Ghalib</b><br/>"
        "• <b>Tariq Khaled Al-Akwa</b><br/>"
        "• <b>Sari Ameen Al-Awadhi</b><br/>"
        "• <b>Amr Abdulwali Al-Jamrah</b><br/>"
        "• <b>Abdulrahman Nabil Al-Wajeeh</b>"
    )
    story.append(Paragraph(cand_text, styles["Body"]))
    story.append(Spacer(1, 14))

    sig_data = [
        [Paragraph("<b>Supervisor:</b> Dr. Abdulrahman Obaid", styles["TableCellBold"]), Paragraph("Signature: _______________________", styles["TableCell"])],
        [Paragraph("<b>Internal Examiner:</b> ____________________", styles["TableCellBold"]), Paragraph("Signature: _______________________", styles["TableCell"])],
        [Paragraph("<b>External Examiner:</b> ____________________", styles["TableCellBold"]), Paragraph("Signature: _______________________", styles["TableCell"])],
        [Paragraph("<b>Dean of Faculty:</b> _______________________", styles["TableCellBold"]), Paragraph("Date: ___________________________", styles["TableCell"])]
    ]
    sig_table = Table(sig_data, colWidths=[240, 245])
    sig_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('PADDING', (0,0), (-1,-1), 7),
        ('LINEBELOW', (0,0), (-1,-1), 0.5, BORDER_COLOR)
    ]))
    story.append(sig_table)

    story.append(PageBreak())

    # =========================================================================
    # 3. DECLARATION OF AUTHORSHIP
    # =========================================================================
    story.append(BookmarkFlowable("declaration_page", page_tracker))
    story.append(Paragraph("DECLARATION OF AUTHORSHIP", styles["FMTitle"]))
    story.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=14))

    story.append(Paragraph(
        "We, the undersigned students of the Faculty of Computer Science &amp; Information Technology at the "
        "International University of Technology Twintech (I.U.T.T.), hereby declare that this graduation project "
        "report titled <b>“H-BRIDGE: A Hybrid Behavioral Device and Human Signature (BDS-BHS) Framework for "
        "Transaction-Based User Verification”</b> is our own original academic and technical work.",
        styles["FMBody"]
    ))
    story.append(Paragraph("We confirm that:", styles["FMBody"]))
    story.append(Paragraph(
        "1. This work has not previously been submitted in whole or in part for any degree, diploma, or other qualification at this or any other academic institution.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "2. All verbatim quotations, algorithms, published datasets, and theoretical contributions from external literature have been explicitly acknowledged and referenced using IEEE citation standards.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "3. All experimental methodologies, empirical results, and software implementations reported herein accurately reflect the actual findings and codebase developed during this research.",
        styles["Bullet"]
    ))
    story.append(Spacer(1, 12))

    dec_sigs = [
        [Paragraph("<b>Name:</b> Ali Mohammed Al-Hawani", styles["TableCellBold"]), Paragraph("Signature: ___________________", styles["TableCell"])],
        [Paragraph("<b>Name:</b> Abdulrahim Yahya Ghalib", styles["TableCellBold"]), Paragraph("Signature: ___________________", styles["TableCell"])],
        [Paragraph("<b>Name:</b> Tariq Khaled Al-Akwa", styles["TableCellBold"]), Paragraph("Signature: ___________________", styles["TableCell"])],
        [Paragraph("<b>Name:</b> Sari Ameen Al-Awadhi", styles["TableCellBold"]), Paragraph("Signature: ___________________", styles["TableCell"])],
        [Paragraph("<b>Name:</b> Amr Abdulwali Al-Jamrah", styles["TableCellBold"]), Paragraph("Signature: ___________________", styles["TableCell"])],
        [Paragraph("<b>Name:</b> Abdulrahman Nabil Al-Wajeeh", styles["TableCellBold"]), Paragraph("Signature: ___________________", styles["TableCell"])]
    ]
    dec_table = Table(dec_sigs, colWidths=[240, 245])
    dec_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('PADDING', (0,0), (-1,-1), 5.5),
        ('LINEBELOW', (0,0), (-1,-1), 0.5, BORDER_COLOR)
    ]))
    story.append(dec_table)

    story.append(PageBreak())

    # =========================================================================
    # 4. COPYRIGHT NOTICE & DEDICATION
    # =========================================================================
    story.append(BookmarkFlowable("copyright_page", page_tracker))
    story.append(Paragraph("PROJECT COPYRIGHT NOTICE", styles["FMTitle"]))
    story.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=14))

    story.append(Paragraph(
        "© Copyright 2026 by International University of Technology Twintech (I.U.T.T.) and the Authors. All rights reserved.",
        styles["FMBody"]
    ))
    story.append(Paragraph(
        "No part of this report, associated software codebases, architectural designs, or experimental artifacts may be "
        "reproduced, distributed, stored in a retrieval system, or transmitted in any form or by any means—electronic, mechanical, "
        "photocopying, recording, or otherwise—without prior written permission from the copyright owners and the Department of "
        "Computer Science &amp; Information Technology, I.U.T.T., Sana'a, Republic of Yemen.",
        styles["FMBody"]
    ))
    story.append(Spacer(1, 20))

    story.append(Paragraph("DEDICATION", styles["FMTitle"]))
    story.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=14))
    story.append(Paragraph(
        "<i>To our beloved parents, whose unconditional love, sacrifices, prayers, and unwavering encouragement have been the guiding beacon of our educational journey;</i>",
        styles["FMBody"]
    ))
    story.append(Paragraph(
        "<i>To our teachers, professors, and mentors, who inspired us to pursue academic excellence, intellectual curiosity, and scientific integrity;</i>",
        styles["FMBody"]
    ))
    story.append(Paragraph(
        "<i>And to the resilient people and aspiring scholars of Yemen, this work is humbly dedicated.</i>",
        styles["FMBody"]
    ))

    story.append(PageBreak())

    # =========================================================================
    # 5. ACKNOWLEDGMENTS
    # =========================================================================
    story.append(BookmarkFlowable("ack_page", page_tracker))
    story.append(Paragraph("ACKNOWLEDGMENTS", styles["FMTitle"]))
    story.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=14))

    story.append(Paragraph(
        "First and foremost, all praise and gratitude are due to Almighty Allah for bestowing upon us the health, wisdom, strength, and perseverance to successfully complete this graduation project.",
        styles["FMBody"]
    ))
    story.append(Paragraph(
        "We express our deepest gratitude and profound respect to our academic supervisor, <b>Dr. Abdulrahman Obaid</b>, for his exceptional mentorship, invaluable technical guidance, constructive criticism, and continuous encouragement throughout all phases of this research. His scholarly insights into artificial intelligence and software architecture were instrumental in shaping the rigorous dual-gate design of the H-BRIDGE framework.",
        styles["FMBody"]
    ))
    story.append(Paragraph(
        "We extend our sincere thanks to the Dean, faculty members, and administrative staff of the Faculty of Computer Science &amp; Information Technology at the International University of Technology Twintech (I.U.T.T.) for providing the academic infrastructure and nurturing environment essential for our growth.",
        styles["FMBody"]
    ))
    story.append(Paragraph(
        "Finally, we extend our heartfelt appreciation to our families, friends, and colleagues for their enduring patience, moral support, and enthusiasm during the demanding months of engineering and system evaluation.",
        styles["FMBody"]
    ))

    story.append(PageBreak())

    # =========================================================================
    # 6. ABSTRACT
    # =========================================================================
    story.append(BookmarkFlowable("abstract_page", page_tracker))
    story.append(Paragraph("ABSTRACT", styles["FMTitle"]))
    story.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=12))

    story.append(Paragraph(
        "Modern digital banking and electronic payment architectures suffer from a fundamental security vulnerability: "
        "the identity gap between initial session authentication and continuous transaction execution. While traditional multi-factor "
        "authentication (MFA) verifies user identity at login, static credentials and session tokens fail to detect post-authentication "
        "compromise, including session hijacking, automated form-injection malware, and unauthorized access via compromised workstations. "
        "To resolve this critical vulnerability, this graduation thesis introduces <b>H-BRIDGE</b>, an integrated hybrid verification "
        "framework that unifies Behavioral Human Signatures (BHS) and Behavioral Device Signatures (BDS) to enforce zero-friction, "
        "transaction-bound identity verification.",
        styles["FMBody"]
    ))
    story.append(Paragraph(
        "H-BRIDGE establishes a principled Dual-Gate architecture that cleanly separates physical machine identity from continuous "
        "behavioral state verification. Gate 1 deterministically enforces endpoint identity through an asymmetric Ed25519 cryptographic key "
        "sealed in the Windows Data Protection API (DPAPI) combined with static SMBIOS and WMI hardware serials, achieving a verified 0.0% "
        "False Acceptance Rate against unauthorized physical machines. Gate 2 evaluates continuous behavioral dynamics by constructing a unified "
        "31-dimensional multimodal feature space (<i>X<sub>hybrid</sub> &isin; &reals;<sup>31</sup></i>) concatenating 23 BHS keystroke and mouse "
        "features with 8 BDS operating system workload telemetry indicators. Crucially, the system enforces <b>Zero-Knowledge Privacy</b>: "
        "telemetry collection intercepts raw timing deltas and kinematic vectors without recording keystroke character literals, field values, "
        "or sensitive financial data. Furthermore, H-BRIDGE is engineered as an autonomous, headless verification engine capable of embedding "
        "seamlessly into any modern banking ledger, ERP, or fintech infrastructure via standardized REST APIs.",
        styles["FMBody"]
    ))
    story.append(Paragraph(
        "Unmeasured physical sensors are handled via an Honest Sentinel Policy (ADR-08) using neutral baseline imputation (Z = 0.0) with explicit "
        "missingness flags. Empirical evaluation was conducted under a rigorous two-stage benchmarking protocol. On a cleaned 88-participant "
        "benchmark corpus (1,760 sessions), the champion BHS Random Forest model evaluated via 5-fold user-stratified GroupKFold cross-validation "
        "achieved a ROC-AUC of 0.9149, an Accuracy of 85.66%, and an Equal Error Rate (EER) of 17.40%. On the 29,432-sample host telemetry dataset, "
        "the BDS Random Forest model achieved a ROC-AUC of 0.9997 for workload stress anomaly detection. When evaluated across four standardized threat "
        "scenarios via chimeric multimodal fusion, the hybrid Random Forest classifier achieved a ROC-AUC of 0.9013, an Accuracy of 81.08%, and "
        "reduced the False Acceptance Rate (FAR) by 28.88% relative to human biometrics alone. The system is implemented as a full-stack financial "
        "application comprising a FastAPI microservice, a standalone native Windows CIM/WMI agent, and a React banking client, fully validated through "
        "61 passing end-to-end integration and unit tests. In compliance with European Banking Authority PSD2 RTS Article 5 and NIST SP 800-63B guidelines, "
        "transaction-bound dynamic linking guarantees tamper-proof non-repudiation, demonstrating a production-viable, privacy-preserving paradigm for secure digital banking.",
        styles["FMBody"]
    ))
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        "<b>Keywords:</b> Behavioral Biometrics, Keystroke Dynamics, Mouse Dynamics, Hardware Telemetry, Multimodal Fusion, Dynamic Linking, Financial Fraud Prevention, Machine Learning, Dual-Gate Architecture, Ed25519 Attestation, PSD2 RTS, Headless Integration, Zero-Knowledge Privacy.",
        styles["TableCell"]
    ))

    story.append(PageBreak())

    # =========================================================================
    # 7. TABLE OF CONTENTS
    # =========================================================================
    story.append(BookmarkFlowable("toc_page", page_tracker))
    story.append(Paragraph("TABLE OF CONTENTS", styles["FMTitle"]))
    story.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=10))

    toc_rows = [
        [Paragraph("<b>Document Section</b>", styles["TableHeader"]), Paragraph("<b>Page</b>", styles["TableHeader"])],
        [Paragraph("CERTIFICATE OF APPROVAL", styles["TableCellBold"]), Paragraph(str(page_tracker.get("approval_page", 2)), styles["TableCellCenter"])],
        [Paragraph("DECLARATION OF AUTHORSHIP", styles["TableCellBold"]), Paragraph(str(page_tracker.get("declaration_page", 3)), styles["TableCellCenter"])],
        [Paragraph("PROJECT COPYRIGHT NOTICE &amp; DEDICATION", styles["TableCellBold"]), Paragraph(str(page_tracker.get("copyright_page", 4)), styles["TableCellCenter"])],
        [Paragraph("ACKNOWLEDGMENTS", styles["TableCellBold"]), Paragraph(str(page_tracker.get("ack_page", 5)), styles["TableCellCenter"])],
        [Paragraph("ABSTRACT", styles["TableCellBold"]), Paragraph(str(page_tracker.get("abstract_page", 6)), styles["TableCellCenter"])],
        [Paragraph("TABLE OF CONTENTS", styles["TableCellBold"]), Paragraph(str(page_tracker.get("toc_page", 7)), styles["TableCellCenter"])],
        [Paragraph("LIST OF FIGURES", styles["TableCellBold"]), Paragraph(str(page_tracker.get("lof_page", 9)), styles["TableCellCenter"])],
        [Paragraph("LIST OF TABLES", styles["TableCellBold"]), Paragraph(str(page_tracker.get("lot_page", 10)), styles["TableCellCenter"])],
        [Paragraph("LIST OF ABBREVIATIONS &amp; ACRONYMS", styles["TableCellBold"]), Paragraph(str(page_tracker.get("loa_page", 11)), styles["TableCellCenter"])],

        # Chapter 1
        [Paragraph("<b>1. CHAPTER 1: INTRODUCTION</b>", styles["TableCellBold"]), Paragraph(str(page_tracker.get("ch1_start", 12)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;1.1 Introduction", styles["TableCell"]), Paragraph(str(page_tracker.get("sec_1_1", 12)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;1.2 Context and Motivation", styles["TableCell"]), Paragraph(str(page_tracker.get("sec_1_2", 13)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;1.3 Problem Description / Problem Statement", styles["TableCell"]), Paragraph(str(page_tracker.get("sec_1_3", 14)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;1.4 Importance of the Problem", styles["TableCell"]), Paragraph(str(page_tracker.get("sec_1_4", 15)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;1.5 Proposed Solution / Research Approach", styles["TableCellBold"]), Paragraph(str(page_tracker.get("sec_1_5", 15)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;&nbsp;&nbsp;• Headless Architectural Embeddability into Any External System", styles["TableCell"]), Paragraph(str(page_tracker.get("sec_1_5", 15)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;&nbsp;&nbsp;• Zero-Knowledge Privacy &amp; Sensitive Context Decoupling", styles["TableCell"]), Paragraph(str(page_tracker.get("sec_1_5", 16)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;1.6 Aim and Objectives", styles["TableCell"]), Paragraph(str(page_tracker.get("sec_1_6", 16)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;1.7 Scope and System Boundaries", styles["TableCell"]), Paragraph(str(page_tracker.get("sec_1_7", 17)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;1.8 Targeted Users / Beneficiaries", styles["TableCell"]), Paragraph(str(page_tracker.get("sec_1_8", 18)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;1.9 Methodology", styles["TableCell"]), Paragraph(str(page_tracker.get("sec_1_9", 18)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;1.10 Project Plan and Milestones", styles["TableCell"]), Paragraph(str(page_tracker.get("sec_1_10", 19)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;1.11 Conclusion", styles["TableCell"]), Paragraph(str(page_tracker.get("sec_1_11", 20)), styles["TableCellCenter"])],

        # Chapter 2
        [Paragraph("<b>2. CHAPTER 2: BACKGROUND, LITERATURE REVIEW &amp; DATASETS</b>", styles["TableCellBold"]), Paragraph(str(page_tracker.get("ch2_start", 21)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;2.1 Introduction (Scope &amp; Organization)", styles["TableCell"]), Paragraph(str(page_tracker.get("sec_2_1", 21)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;2.2 Theoretical Background (ML Concepts &amp; Biometrics)", styles["TableCell"]), Paragraph(str(page_tracker.get("sec_2_2", 21)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;2.3 Related Methods &amp; Algorithms", styles["TableCell"]), Paragraph(str(page_tracker.get("sec_2_3", 24)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;2.4 Task-Specific Background (Kinematics &amp; Hardware Root of Trust)", styles["TableCell"]), Paragraph(str(page_tracker.get("sec_2_4", 25)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;2.5 Available Datasets &amp; Benchmarks", styles["TableCell"]), Paragraph(str(page_tracker.get("sec_2_5", 26)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;2.6 Evaluation Metrics &amp; Protocols", styles["TableCell"]), Paragraph(str(page_tracker.get("sec_2_6", 28)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;2.7 Related Work: Comparative Systematic Review", styles["TableCellBold"]), Paragraph(str(page_tracker.get("sec_2_7", 29)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;2.8 Gaps, Open Problems, and Research Opportunities", styles["TableCell"]), Paragraph(str(page_tracker.get("sec_2_8", 31)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;2.9 Required Tools, Skills, and Resources", styles["TableCell"]), Paragraph(str(page_tracker.get("sec_2_9", 32)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;2.10 Conclusion", styles["TableCell"]), Paragraph(str(page_tracker.get("sec_2_10", 33)), styles["TableCellCenter"])],

        # Chapter 3
        [Paragraph("<b>3. CHAPTER 3: DATASET COLLECTION AND REQUIREMENTS</b>", styles["TableCellBold"]), Paragraph(str(page_tracker.get("ch3_start", 34)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;3.1 Introduction", styles["TableCell"]), Paragraph(str(page_tracker.get("sec_3_1", 34)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;3.2 Data / Dataset Specification (Modality Tables)", styles["TableCell"]), Paragraph(str(page_tracker.get("sec_3_2", 34)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;&nbsp;&nbsp;• The Authoritative 31-Dimensional Fused Feature Vector", styles["TableCellBold"]), Paragraph(str(page_tracker.get("sec_3_2", 36)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;3.3 Dataset Collection Methodology &amp; Zero-Knowledge Privacy", styles["TableCellBold"]), Paragraph(str(page_tracker.get("sec_3_3", 38)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;3.4 Annotation, Ground Truth &amp; Threat Scenarios", styles["TableCell"]), Paragraph(str(page_tracker.get("sec_3_4", 39)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;3.5 Data Preprocessing, Normalization &amp; Honest Sentinel Policy", styles["TableCell"]), Paragraph(str(page_tracker.get("sec_3_5", 41)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;3.6 Data Limitations and Bias Analysis", styles["TableCell"]), Paragraph(str(page_tracker.get("sec_3_6", 42)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;3.7 Experimental Requirements &amp; Headless System Integration", styles["TableCellBold"]), Paragraph(str(page_tracker.get("sec_3_7", 43)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;&nbsp;&nbsp;• Headless REST Verification API Contract", styles["TableCell"]), Paragraph(str(page_tracker.get("sec_3_7", 45)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;3.8 Ethical Considerations, Fairness &amp; Governance", styles["TableCell"]), Paragraph(str(page_tracker.get("sec_3_8", 47)), styles["TableCellCenter"])],
        [Paragraph("&nbsp;&nbsp;3.9 Conclusion", styles["TableCell"]), Paragraph(str(page_tracker.get("sec_3_9", 48)), styles["TableCellCenter"])],

        # References
        [Paragraph("<b>REFERENCES (IEEE Citation Standards)</b>", styles["TableCellBold"]), Paragraph(str(page_tracker.get("ref_start", 49)), styles["TableCellCenter"])],
    ]

    toc_table = Table(toc_rows, colWidths=[405, 80])
    toc_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('PADDING', (0,0), (-1,-1), 3.5),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT])
    ]))
    story.append(toc_table)

    story.append(PageBreak())

    # =========================================================================
    # 8. LIST OF FIGURES
    # =========================================================================
    story.append(BookmarkFlowable("lof_page", page_tracker))
    story.append(Paragraph("LIST OF FIGURES", styles["FMTitle"]))
    story.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=10))

    fig_rows = [
        [Paragraph("<b>Figure No.</b>", styles["TableHeader"]), Paragraph("<b>Figure Title &amp; Description</b>", styles["TableHeader"]), Paragraph("<b>Context</b>", styles["TableHeader"]), Paragraph("<b>Page</b>", styles["TableHeader"])],
        [Paragraph("Figure 1.1", styles["TableCellBold"]), Paragraph("The Critical Identity Gap in Endpoint Transaction Verification", styles["TableCell"]), Paragraph("Chapter 1", styles["TableCell"]), Paragraph(str(page_tracker.get("fig_1_1", 14)), styles["TableCellCenter"])],
        [Paragraph("Figure 1.2", styles["TableCellBold"]), Paragraph("Headless H-BRIDGE Architecture &amp; System Embedding Topology", styles["TableCell"]), Paragraph("Chapter 1", styles["TableCell"]), Paragraph(str(page_tracker.get("fig_1_2", 16)), styles["TableCellCenter"])],
        [Paragraph("Figure 2.1", styles["TableCellBold"]), Paragraph("H-BRIDGE Three-Tier Verification Architecture &amp; Telemetry Data Flow", styles["TableCell"]), Paragraph("Chapter 2", styles["TableCell"]), Paragraph(str(page_tracker.get("fig_2_1", 22)), styles["TableCellCenter"])],
        [Paragraph("Figure 2.2", styles["TableCellBold"]), Paragraph("Unified 31-Dimensional Multimodal Feature Vector Architecture", styles["TableCell"]), Paragraph("Chapter 2", styles["TableCell"]), Paragraph(str(page_tracker.get("fig_2_2", 27)), styles["TableCellCenter"])],
        [Paragraph("Figure 3.1", styles["TableCellBold"]), Paragraph("Dual-Gate Verification Workflow and Dynamic Linking Pipeline", styles["TableCell"]), Paragraph("Chapter 3", styles["TableCell"]), Paragraph(str(page_tracker.get("fig_3_1", 44)), styles["TableCellCenter"])],
        [Paragraph("Figure 3.2", styles["TableCellBold"]), Paragraph("Adaptive Behavioral Profile Update and Drift Governance Architecture", styles["TableCell"]), Paragraph("Chapter 3", styles["TableCell"]), Paragraph(str(page_tracker.get("fig_3_2", 46)), styles["TableCellCenter"])]
    ]
    fig_table = Table(fig_rows, colWidths=[65, 275, 75, 70])
    fig_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('PADDING', (0,0), (-1,-1), 4.5),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT])
    ]))
    story.append(fig_table)

    story.append(PageBreak())

    # =========================================================================
    # 9. LIST OF TABLES
    # =========================================================================
    story.append(BookmarkFlowable("lot_page", page_tracker))
    story.append(Paragraph("LIST OF TABLES", styles["FMTitle"]))
    story.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=10))

    tab_rows = [
        [Paragraph("<b>Table No.</b>", styles["TableHeader"]), Paragraph("<b>Table Title &amp; Scope</b>", styles["TableHeader"]), Paragraph("<b>Context</b>", styles["TableHeader"]), Paragraph("<b>Page</b>", styles["TableHeader"])],
        [Paragraph("Table 1.1", styles["TableCellBold"]), Paragraph("H-BRIDGE 16-Week Research &amp; Engineering Milestones", styles["TableCell"]), Paragraph("Chapter 1", styles["TableCell"]), Paragraph(str(page_tracker.get("tab_1_1", 19)), styles["TableCellCenter"])],
        [Paragraph("Table 2.1", styles["TableCellBold"]), Paragraph("Comparative Analysis of Authentication Modalities in Prior Art", styles["TableCell"]), Paragraph("Chapter 2", styles["TableCell"]), Paragraph(str(page_tracker.get("tab_2_1", 24)), styles["TableCellCenter"])],
        [Paragraph("Table 2.2", styles["TableCellBold"]), Paragraph("Systematic Comparison of Related Works vs. H-BRIDGE Framework", styles["TableCell"]), Paragraph("Chapter 2", styles["TableCell"]), Paragraph(str(page_tracker.get("tab_2_2", 30)), styles["TableCellCenter"])],
        [Paragraph("Table 3.1", styles["TableCellBold"]), Paragraph("Multi-Modal Dataset Specifications (Format, Sample Rate, Privacy)", styles["TableCell"]), Paragraph("Chapter 3", styles["TableCell"]), Paragraph(str(page_tracker.get("tab_3_1", 35)), styles["TableCellCenter"])],
        [Paragraph("Table 3.2", styles["TableCellBold"]), Paragraph("Authoritative 31-Dimensional Fused Feature Specification", styles["TableCell"]), Paragraph("Chapter 3", styles["TableCell"]), Paragraph(str(page_tracker.get("tab_3_2", 37)), styles["TableCellCenter"])],
        [Paragraph("Table 3.3", styles["TableCellBold"]), Paragraph("Multimodal Threat Evaluation Scenarios (Chimeric Association)", styles["TableCell"]), Paragraph("Chapter 3", styles["TableCell"]), Paragraph(str(page_tracker.get("tab_3_3", 40)), styles["TableCellCenter"])],
        [Paragraph("Table 3.4", styles["TableCellBold"]), Paragraph("Baseline Machine Learning Model Architecture &amp; Rationale", styles["TableCell"]), Paragraph("Chapter 3", styles["TableCell"]), Paragraph(str(page_tracker.get("tab_3_4", 43)), styles["TableCellCenter"])],
        [Paragraph("Table 3.5", styles["TableCellBold"]), Paragraph("Core REST API Verification Endpoints Specification", styles["TableCell"]), Paragraph("Chapter 3", styles["TableCell"]), Paragraph(str(page_tracker.get("tab_3_5", 45)), styles["TableCellCenter"])],
        [Paragraph("Table 3.6", styles["TableCellBold"]), Paragraph("Input &amp; Output Verification Payload Schema Definitions", styles["TableCell"]), Paragraph("Chapter 3", styles["TableCell"]), Paragraph(str(page_tracker.get("tab_3_6", 46)), styles["TableCellCenter"])],
    ]
    tab_table = Table(tab_rows, colWidths=[65, 275, 75, 70])
    tab_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('PADDING', (0,0), (-1,-1), 4.5),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT])
    ]))
    story.append(tab_table)

    story.append(PageBreak())

    # =========================================================================
    # 10. LIST OF ABBREVIATIONS & ACRONYMS
    # =========================================================================
    story.append(BookmarkFlowable("loa_page", page_tracker))
    story.append(Paragraph("LIST OF ABBREVIATIONS &amp; ACRONYMS", styles["FMTitle"]))
    story.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=10))

    abbrev_data = [
        [Paragraph("<b>Abbreviation</b>", styles["TableHeader"]), Paragraph("<b>Full Definition / Terminology</b>", styles["TableHeader"])],
        [Paragraph("ADR", styles["TableCellBold"]), Paragraph("Architectural Decision Record", styles["TableCell"])],
        [Paragraph("AFR", styles["TableCellBold"]), Paragraph("Application Functional Requirement", styles["TableCell"])],
        [Paragraph("AI", styles["TableCellBold"]), Paragraph("Artificial Intelligence", styles["TableCell"])],
        [Paragraph("API", styles["TableCellBold"]), Paragraph("Application Programming Interface", styles["TableCell"])],
        [Paragraph("AUC", styles["TableCellBold"]), Paragraph("Area Under the ROC Curve", styles["TableCell"])],
        [Paragraph("BDS", styles["TableCellBold"]), Paragraph("Behavioral Device Signature", styles["TableCell"])],
        [Paragraph("BHS", styles["TableCellBold"]), Paragraph("Behavioral Human Signature", styles["TableCell"])],
        [Paragraph("CIM", styles["TableCellBold"]), Paragraph("Common Information Model (DMTF standard)", styles["TableCell"])],
        [Paragraph("DPAPI", styles["TableCellBold"]), Paragraph("Data Protection Application Programming Interface (Microsoft Windows)", styles["TableCell"])],
        [Paragraph("EBA", styles["TableCellBold"]), Paragraph("European Banking Authority", styles["TableCell"])],
        [Paragraph("EdDSA", styles["TableCellBold"]), Paragraph("Edwards-Curve Digital Signature Algorithm (Ed25519, RFC 8032)", styles["TableCell"])],
        [Paragraph("EER", styles["TableCellBold"]), Paragraph("Equal Error Rate", styles["TableCell"])],
        [Paragraph("EWMA", styles["TableCellBold"]), Paragraph("Exponentially Weighted Moving Average", styles["TableCell"])],
        [Paragraph("FAR", styles["TableCellBold"]), Paragraph("False Acceptance Rate", styles["TableCell"])],
        [Paragraph("FRR", styles["TableCellBold"]), Paragraph("False Rejection Rate", styles["TableCell"])],
        [Paragraph("GDPR", styles["TableCellBold"]), Paragraph("General Data Protection Regulation (Regulation (EU) 2016/679)", styles["TableCell"])],
        [Paragraph("GPU", styles["TableCellBold"]), Paragraph("Graphics Processing Unit", styles["TableCell"])],
        [Paragraph("IQR", styles["TableCellBold"]), Paragraph("Interquartile Range", styles["TableCell"])],
        [Paragraph("JSON", styles["TableCellBold"]), Paragraph("JavaScript Object Notation", styles["TableCell"])],
        [Paragraph("MFA", styles["TableCellBold"]), Paragraph("Multi-Factor Authentication", styles["TableCell"])],
        [Paragraph("MFR", styles["TableCellBold"]), Paragraph("Machine-Learning Functional Requirement", styles["TableCell"])],
        [Paragraph("MLOps", styles["TableCellBold"]), Paragraph("Machine Learning Operations", styles["TableCell"])],
        [Paragraph("NIST", styles["TableCellBold"]), Paragraph("National Institute of Standards and Technology (U.S.)", styles["TableCell"])],
        [Paragraph("OTP", styles["TableCellBold"]), Paragraph("One-Time Password / Passcode", styles["TableCell"])],
        [Paragraph("PII", styles["TableCellBold"]), Paragraph("Personally Identifiable Information", styles["TableCell"])],
        [Paragraph("PSD2", styles["TableCellBold"]), Paragraph("Revised Payment Services Directive (Directive (EU) 2015/2366)", styles["TableCell"])],
        [Paragraph("REST", styles["TableCellBold"]), Paragraph("Representational State Transfer", styles["TableCell"])],
        [Paragraph("RF", styles["TableCellBold"]), Paragraph("Random Forest Classifier", styles["TableCell"])],
        [Paragraph("ROC", styles["TableCellBold"]), Paragraph("Receiver Operating Characteristic", styles["TableCell"])],
        [Paragraph("RTS", styles["TableCellBold"]), Paragraph("Regulatory Technical Standards (EBA / PSD2)", styles["TableCell"])],
        [Paragraph("SMBIOS", styles["TableCellBold"]), Paragraph("System Management Basic Input/Output System", styles["TableCell"])],
        [Paragraph("TLS", styles["TableCellBold"]), Paragraph("Transport Layer Security", styles["TableCell"])],
        [Paragraph("TPM", styles["TableCellBold"]), Paragraph("Trusted Platform Module (TCG 2.0)", styles["TableCell"])],
        [Paragraph("UUID", styles["TableCellBold"]), Paragraph("Universally Unique Identifier", styles["TableCell"])],
        [Paragraph("WMI", styles["TableCellBold"]), Paragraph("Windows Management Instrumentation", styles["TableCell"])],
    ]
    abbrev_table = Table(abbrev_data, colWidths=[95, 390])
    abbrev_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('PADDING', (0,0), (-1,-1), 3.0),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT])
    ]))
    story.append(abbrev_table)

    story.append(PageBreak())
    return story
