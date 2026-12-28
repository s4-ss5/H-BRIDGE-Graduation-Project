"""
H-BRIDGE Master Graduation Report Document Generator
Generates submission-ready academic DOCX and PDF.
"""

import os
import re
import sys
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
import win32com.client

from build_helpers import (
    COLOR_NAVY, COLOR_TEAL, COLOR_BODY, COLOR_MUTED, COLOR_WHITE,
    HEX_NAVY, HEX_TEAL, HEX_ROW_ALT, HEX_BORDER, HEX_CALLOUT_BG,
    set_cell_margins, set_cell_shading, set_cell_borders,
    clean_math_text, add_formatted_runs, add_callout, add_figure,
    add_table_from_md
)

def create_document():
    doc = docx.Document()
    
    # Configure default page setup (1-inch margins)
    for section in doc.sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)
        section.page_width = Inches(8.5)
        section.page_height = Inches(11.0)
        
    # Configure Normal Style
    style_normal = doc.styles['Normal']
    style_normal.font.name = 'Calibri'
    style_normal.font.size = Pt(11)
    style_normal.font.color.rgb = COLOR_BODY
    style_normal.paragraph_format.line_spacing = 1.15
    style_normal.paragraph_format.space_after = Pt(6)
    style_normal.paragraph_format.space_before = Pt(0)
    
    return doc

def build_cover_page(doc):
    p_header = doc.add_paragraph()
    p_header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_header.paragraph_format.space_before = Pt(0)
    p_header.paragraph_format.space_after = Pt(2)
    
    r1 = p_header.add_run("INTERNATIONAL UNIVERSITY OF TECHNOLOGY TWINTECH (I.U.T.T.)\n")
    r1.font.name = 'Calibri'
    r1.font.size = Pt(13)
    r1.font.bold = True
    r1.font.color.rgb = COLOR_NAVY
    
    r2 = p_header.add_run("FACULTY OF COMPUTER SCIENCE & INFORMATION TECHNOLOGY\nDEPARTMENT OF COMPUTER SCIENCE & INFORMATION TECHNOLOGY")
    r2.font.name = 'Calibri'
    r2.font.size = Pt(11)
    r2.font.bold = True
    r2.font.color.rgb = COLOR_TEAL
    
    # Separator line
    p_sep = doc.add_paragraph()
    p_sep.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sep.paragraph_format.space_before = Pt(8)
    p_sep.paragraph_format.space_after = Pt(28)
    r_sep = p_sep.add_run("―" * 45)
    r_sep.font.color.rgb = RGBColor(160, 174, 192)
    
    # Title
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(0)
    p_title.paragraph_format.space_after = Pt(14)
    r_title = p_title.add_run("H-BRIDGE: A HYBRID BEHAVIORAL DEVICE AND HUMAN SIGNATURE (BDS-BHS) FRAMEWORK FOR TRANSACTION-BASED USER VERIFICATION")
    r_title.font.name = 'Georgia'
    r_title.font.size = Pt(20)
    r_title.font.bold = True
    r_title.font.color.rgb = COLOR_NAVY
    
    # Subtitle / Purpose
    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_before = Pt(0)
    p_sub.paragraph_format.space_after = Pt(24)
    r_sub = p_sub.add_run("A Graduation Project Report Submitted in Partial Fulfillment of the Requirements for the Degree of Bachelor of Science in Computer Science and Information Technology")
    r_sub.font.name = 'Calibri'
    r_sub.font.size = Pt(11.5)
    r_sub.font.italic = True
    r_sub.font.color.rgb = COLOR_MUTED
    
    # By line
    p_by = doc.add_paragraph()
    p_by.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_by.paragraph_format.space_before = Pt(8)
    p_by.paragraph_format.space_after = Pt(6)
    r_by = p_by.add_run("Submitted by:")
    r_by.font.name = 'Calibri'
    r_by.font.size = Pt(11)
    r_by.font.bold = True
    r_by.font.color.rgb = COLOR_NAVY
    
    # Student authors in a 2-column centered layout table
    authors = [
        "Ali Mohammed Al-Hawani",
        "Abdulrahim Yahya Ghalib",
        "Tariq Khaled Al-Akwa",
        "Sari Ameen Al-Awadhi",
        "Amr Abdulwali Al-Jamrah",
        "Abdulrahman Nabil Al-Wajeeh"
    ]
    t_auth = doc.add_table(rows=3, cols=2)
    t_auth.alignment = WD_TABLE_ALIGNMENT.CENTER
    idx = 0
    for r in range(3):
        for c in range(2):
            cell = t_auth.cell(r, c)
            cell.width = Inches(3.0)
            set_cell_margins(cell, top=40, bottom=40, left=80, right=80)
            set_cell_borders(cell, False, False, False, False)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            r_name = p.add_run("• " + authors[idx])
            r_name.font.name = 'Calibri'
            r_name.font.size = Pt(11)
            r_name.font.bold = True
            r_name.font.color.rgb = COLOR_BODY
            idx += 1
            
    # Supervisor
    p_sup = doc.add_paragraph()
    p_sup.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sup.paragraph_format.space_before = Pt(28)
    p_sup.paragraph_format.space_after = Pt(2)
    r_sup_lbl = p_sup.add_run("Supervised by:\n")
    r_sup_lbl.font.name = 'Calibri'
    r_sup_lbl.font.size = Pt(11)
    r_sup_lbl.font.bold = True
    r_sup_lbl.font.color.rgb = COLOR_NAVY
    
    r_sup_val = p_sup.add_run("Dr. Abdulrahman Obaid")
    r_sup_val.font.name = 'Calibri'
    r_sup_val.font.size = Pt(13)
    r_sup_val.font.bold = True
    r_sup_val.font.color.rgb = COLOR_TEAL
    
    p_date = doc.add_paragraph()
    p_date.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_date.paragraph_format.space_before = Pt(36)
    p_date.paragraph_format.space_after = Pt(0)
    r_date = p_date.add_run("Sana'a, Yemen\nAcademic Session: 2025 / 2026")
    r_date.font.name = 'Calibri'
    r_date.font.size = Pt(10.5)
    r_date.font.bold = True
    r_date.font.color.rgb = COLOR_MUTED

def build_front_matter(doc):
    # Section break for Front Matter (Roman numerals i, ii, iii...)
    sec_fm = doc.add_section(WD_SECTION.NEW_PAGE)
    sec_fm.header.is_linked_to_previous = False
    sec_fm.footer.is_linked_to_previous = False
    
    # Set Roman lower numbering
    pg_roman = parse_xml(f'<w:pgNumType {nsdecls("w")} w:fmt="romanLower" w:start="1"/>')
    sec_fm._sectPr.append(pg_roman)
    
    # Roman footer
    f_p = sec_fm.footer.paragraphs[0]
    f_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fld = parse_xml(f'<w:fldSimple {nsdecls("w")} w:instr="PAGE"/>')
    f_p._p.append(fld)
    
    # 1. Certificate of Approval
    h1 = doc.add_heading("CERTIFICATE OF APPROVAL", level=1)
    h1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h1.runs[0].font.name = 'Georgia'
    h1.runs[0].font.size = Pt(16)
    h1.runs[0].font.bold = True
    h1.runs[0].font.color.rgb = COLOR_NAVY
    
    p_cert = doc.add_paragraph()
    p_cert.paragraph_format.space_before = Pt(14)
    p_cert.paragraph_format.space_after = Pt(12)
    p_cert.paragraph_format.line_spacing = 1.25
    p_cert.add_run("This is to certify that the graduation project report titled:\n\n")
    r_t = p_cert.add_run("“H-BRIDGE: A Hybrid Behavioral Device and Human Signature (BDS-BHS) Framework for Transaction-Based User Verification”\n\n")
    r_t.font.bold = True
    r_t.font.color.rgb = COLOR_NAVY
    p_cert.add_run("prepared and submitted by the following candidates in partial fulfillment of the requirements for the degree of Bachelor of Science in Computer Science and Information Technology has been examined, evaluated, and approved by the Examination Committee:\n\n")
    p_cert.add_run("• Ali Mohammed Al-Hawani\n• Abdulrahim Yahya Ghalib\n• Tariq Khaled Al-Akwa\n• Sari Ameen Al-Awadhi\n• Amr Abdulwali Al-Jamrah\n• Abdulrahman Nabil Al-Wajeeh\n")
    
    # Approval Signatures Table
    t_sig = doc.add_table(rows=4, cols=2)
    t_sig.alignment = WD_TABLE_ALIGNMENT.CENTER
    sig_entries = [
        ("Supervisor: Dr. Abdulrahman Obaid", "Signature: _______________________"),
        ("Internal Examiner: ____________________", "Signature: _______________________"),
        ("External Examiner: ____________________", "Signature: _______________________"),
        ("Dean of Faculty: _______________________", "Date: ___________________________")
    ]
    for r_i, (lbl, sig) in enumerate(sig_entries):
        c1, c2 = t_sig.cell(r_i, 0), t_sig.cell(r_i, 1)
        c1.width = Inches(3.2)
        c2.width = Inches(3.2)
        set_cell_borders(c1, False, False, False, False)
        set_cell_borders(c2, False, False, False, False)
        set_cell_margins(c1, top=80, bottom=80, left=40, right=40)
        set_cell_margins(c2, top=80, bottom=80, left=40, right=40)
        p1 = c1.paragraphs[0]
        p1.add_run(lbl).font.bold = True
        p2 = c2.paragraphs[0]
        p2.add_run(sig)
        
    doc.add_page_break()
    
    # 2. Declaration of Authorship
    h_dec = doc.add_heading("DECLARATION OF AUTHORSHIP", level=1)
    h_dec.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h_dec.runs[0].font.name = 'Georgia'
    h_dec.runs[0].font.size = Pt(16)
    h_dec.runs[0].font.bold = True
    h_dec.runs[0].font.color.rgb = COLOR_NAVY
    
    p_dec = doc.add_paragraph()
    p_dec.paragraph_format.space_before = Pt(14)
    p_dec.paragraph_format.space_after = Pt(12)
    p_dec.paragraph_format.line_spacing = 1.25
    p_dec.add_run("We, the undersigned students of the Faculty of Computer Science & Information Technology at the International University of Technology Twintech (I.U.T.T.), hereby declare that this graduation project report titled “H-BRIDGE: A Hybrid Behavioral Device and Human Signature (BDS-BHS) Framework for Transaction-Based User Verification” is our own original academic and technical work.\n\n")
    p_dec.add_run("We confirm that:\n")
    p_dec.add_run("1. This work has not previously been submitted in whole or in part for any degree, diploma, or other qualification at this or any other academic institution.\n")
    p_dec.add_run("2. All verbatim quotations, algorithms, published datasets, and theoretical contributions from external literature have been explicitly acknowledged and referenced using IEEE citation standards.\n")
    p_dec.add_run("3. All experimental methodologies, empirical results, and software implementations reported herein accurately reflect the actual findings and codebase developed during this research.\n\n")
    
    # Signatures
    t_dsig = doc.add_table(rows=3, cols=2)
    t_dsig.alignment = WD_TABLE_ALIGNMENT.CENTER
    s_names = [
        "Ali Mohammed Al-Hawani", "Abdulrahim Yahya Ghalib",
        "Tariq Khaled Al-Akwa", "Sari Ameen Al-Awadhi",
        "Amr Abdulwali Al-Jamrah", "Abdulrahman Nabil Al-Wajeeh"
    ]
    for r_i in range(3):
        for c_i in range(2):
            cell = t_dsig.cell(r_i, c_i)
            cell.width = Inches(3.2)
            set_cell_borders(cell, False, False, False, False)
            set_cell_margins(cell, top=60, bottom=60, left=40, right=40)
            p = cell.paragraphs[0]
            p.add_run(f"Name: {s_names[r_i*2 + c_i]}\nSignature: ___________________")
            p.runs[0].font.size = Pt(10)
            
    doc.add_page_break()

    # 3. Project Copyright & Dedication
    h_cpr = doc.add_heading("PROJECT COPYRIGHT NOTICE", level=1)
    h_cpr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h_cpr.runs[0].font.name = 'Georgia'
    h_cpr.runs[0].font.size = Pt(16)
    h_cpr.runs[0].font.bold = True
    h_cpr.runs[0].font.color.rgb = COLOR_NAVY
    
    p_cpr = doc.add_paragraph()
    p_cpr.paragraph_format.space_before = Pt(14)
    p_cpr.paragraph_format.space_after = Pt(24)
    p_cpr.paragraph_format.line_spacing = 1.25
    p_cpr.add_run("© Copyright 2026 by International University of Technology Twintech (I.U.T.T.) and the Authors.\nAll rights reserved.\n\nNo part of this report, associated software codebases, architectural designs, or experimental artifacts may be reproduced, distributed, stored in a retrieval system, or transmitted in any form or by any means—electronic, mechanical, photocopying, recording, or otherwise—without prior written permission from the copyright owners and the Department of Computer Science & Information Technology, I.U.T.T., Sana'a, Yemen.")
    
    h_ded = doc.add_heading("DEDICATION", level=1)
    h_ded.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h_ded.runs[0].font.name = 'Georgia'
    h_ded.runs[0].font.size = Pt(16)
    h_ded.runs[0].font.bold = True
    h_ded.runs[0].font.color.rgb = COLOR_NAVY
    
    p_ded = doc.add_paragraph()
    p_ded.paragraph_format.space_before = Pt(14)
    p_ded.paragraph_format.space_after = Pt(12)
    p_ded.paragraph_format.line_spacing = 1.25
    p_ded.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_ded = p_ded.add_run("To our beloved parents, whose unconditional love, sacrifices, and unwavering encouragement have been the guiding beacon of our educational journey;\n\nTo our teachers and mentors, who inspired us to pursue academic excellence and scientific integrity;\n\nAnd to the resilient people and aspiring scholars of Yemen, this work is humbly dedicated.")
    r_ded.font.italic = True
    
    doc.add_page_break()

    # 4. Acknowledgments
    h_ack = doc.add_heading("ACKNOWLEDGMENTS", level=1)
    h_ack.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h_ack.runs[0].font.name = 'Georgia'
    h_ack.runs[0].font.size = Pt(16)
    h_ack.runs[0].font.bold = True
    h_ack.runs[0].font.color.rgb = COLOR_NAVY
    
    p_ack = doc.add_paragraph()
    p_ack.paragraph_format.space_before = Pt(14)
    p_ack.paragraph_format.space_after = Pt(12)
    p_ack.paragraph_format.line_spacing = 1.25
    p_ack.add_run("First and foremost, all praise and gratitude are due to Almighty Allah for bestowing upon us the health, wisdom, strength, and perseverance to successfully complete this graduation project.\n\n")
    p_ack.add_run("We express our deepest gratitude and profound respect to our academic supervisor, ")
    r_dr = p_ack.add_run("Dr. Abdulrahman Obaid")
    r_dr.font.bold = True
    p_ack.add_run(", for his exceptional mentorship, invaluable technical guidance, constructive criticism, and continuous encouragement throughout all phases of this research. His scholarly insights into artificial intelligence and software architecture were instrumental in shaping the rigorous dual-gate design of the H-BRIDGE framework.\n\n")
    p_ack.add_run("We extend our sincere thanks to the Dean, faculty members, and administrative staff of the Faculty of Computer Science & Information Technology at the International University of Technology Twintech (I.U.T.T.) for providing the academic infrastructure and nurturing environment essential for our growth.\n\n")
    p_ack.add_run("Finally, we extend our heartfelt appreciation to our families, friends, and colleagues for their enduring patience, moral support, and enthusiasm during the demanding months of engineering and system evaluation.")

    doc.add_page_break()

    # 5. Executive Abstract
    h_abs = doc.add_heading("ABSTRACT", level=1)
    h_abs.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h_abs.runs[0].font.name = 'Georgia'
    h_abs.runs[0].font.size = Pt(16)
    h_abs.runs[0].font.bold = True
    h_abs.runs[0].font.color.rgb = COLOR_NAVY
    
    p_abs = doc.add_paragraph()
    p_abs.paragraph_format.space_before = Pt(14)
    p_abs.paragraph_format.space_after = Pt(10)
    p_abs.paragraph_format.line_spacing = 1.20
    p_abs.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    
    abs_text = (
        "Modern digital banking and electronic payment architectures suffer from a fundamental security vulnerability: "
        "the identity gap between initial session authentication and continuous transaction execution. While traditional multi-factor "
        "authentication (MFA) verifies user identity at login, static credentials and session tokens fail to detect post-authentication compromise, "
        "including session hijacking, automated form-injection malware, and unauthorized access via compromised workstations. To resolve this critical "
        "vulnerability, this graduation thesis introduces H-BRIDGE, an integrated hybrid verification framework that unifies Behavioral Human Signatures (BHS) "
        "and Behavioral Device Signatures (BDS) to enforce zero-friction, transaction-bound identity verification. "
        "H-BRIDGE establishes a principled Dual-Gate architecture that cleanly separates physical machine identity from continuous behavioral state verification. "
        "Gate 1 deterministically enforces endpoint identity through an asymmetric Ed25519 cryptographic key sealed in the Windows Data Protection API (DPAPI) "
        "combined with static SMBIOS and WMI hardware serials, achieving a verified 0.0% False Acceptance Rate against unauthorized physical machines. "
        "Gate 2 evaluates continuous behavioral dynamics by constructing a unified 31-dimensional multimodal feature space ($X_{\\text{hybrid}} \\in \\mathbb{R}^{31}$) "
        "concatenating 23 BHS keystroke and mouse features with 8 BDS operating system workload telemetry indicators. "
        "Unmeasured physical sensors are handled via an Honest Sentinel Policy (ADR-08) using neutral baseline imputation ($Z = 0.0$) with explicit missingness flags. "
        "Empirical evaluation was conducted under a rigorous two-stage benchmarking protocol. On a cleaned 88-participant benchmark corpus (1,760 sessions), the champion BHS Random Forest model "
        "evaluated via 5-fold user-stratified GroupKFold cross-validation achieved a ROC-AUC of 0.9149, an Accuracy of 85.66%, and an Equal Error Rate (EER) of 17.40%. "
        "On the 29,432-sample host telemetry dataset, the BDS Random Forest model achieved a ROC-AUC of 0.9997 for workload stress anomaly detection. "
        "When evaluated across four standardized threat scenarios via chimeric multimodal fusion, the hybrid Random Forest classifier achieved a ROC-AUC of 0.9013, an Accuracy of 81.08%, "
        "and reduced the False Acceptance Rate (FAR) by 28.88% relative to human biometrics alone. "
        "The system is implemented as a full-stack financial application comprising a FastAPI microservice, a standalone native Windows CIM/WMI agent, "
        "and a React banking client, fully validated through 61 passing end-to-end integration and unit tests. In compliance with European Banking Authority PSD2 RTS Article 5 "
        "and NIST SP 800-63B guidelines, transaction-bound dynamic linking guarantees tamper-proof non-repudiation, demonstrating a production-viable, privacy-preserving paradigm for secure digital banking."
    )
    add_formatted_runs(p_abs, abs_text, base_size=Pt(10.5))
    
    p_kw = doc.add_paragraph()
    p_kw.paragraph_format.space_before = Pt(8)
    p_kw.paragraph_format.space_after = Pt(14)
    r_kw_lbl = p_kw.add_run("Keywords: ")
    r_kw_lbl.font.bold = True
    r_kw_lbl.font.color.rgb = COLOR_NAVY
    r_kw_val = p_kw.add_run("Behavioral Biometrics, Keystroke Dynamics, Mouse Dynamics, Hardware Telemetry, Multimodal Fusion, Dynamic Linking, Financial Fraud Prevention, Machine Learning, Dual-Gate Architecture, Ed25519 Attestation, PSD2 RTS.")
    r_kw_val.font.italic = True
    
    doc.add_page_break()

    # 6. Table of Contents & Lists
    h_toc = doc.add_heading("TABLE OF CONTENTS", level=1)
    h_toc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h_toc.runs[0].font.name = 'Georgia'
    h_toc.runs[0].font.size = Pt(16)
    h_toc.runs[0].font.bold = True
    h_toc.runs[0].font.color.rgb = COLOR_NAVY
    
    p_toc_note = doc.add_paragraph()
    p_toc_note.paragraph_format.space_before = Pt(8)
    p_toc_note.paragraph_format.space_after = Pt(8)
    fld_toc = parse_xml(r'<w:fldSimple %s w:instr="TOC \o &quot;1-3&quot; \h \z \u"/>' % nsdecls('w'))
    p_toc_note._p.append(fld_toc)
    
    doc.add_page_break()

    # 7. List of Figures
    h_lof = doc.add_heading("LIST OF FIGURES", level=1)
    h_lof.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h_lof.runs[0].font.name = 'Georgia'
    h_lof.runs[0].font.size = Pt(16)
    h_lof.runs[0].font.bold = True
    h_lof.runs[0].font.color.rgb = COLOR_NAVY
    
    figures_list = [
        ("Figure 1.1", "The Critical Identity Gap in Endpoint Transaction Verification", "Chapter 1"),
        ("Figure 2.1", "H-BRIDGE Three-Tier Verification Architecture & Data Flow", "Chapter 2"),
        ("Figure 2.2", "Unified 31-Dimensional Multimodal Feature Vector Architecture", "Chapter 2"),
        ("Figure 2.3", "BHS Champion Random Forest ROC-AUC Curve (88 Participants)", "Chapter 2"),
        ("Figure 2.4", "Gini Feature Importance Distribution of Champion BHS Model", "Chapter 2"),
        ("Figure 2.5", "Cross-Validation Confusion Matrices of BHS Champion Model (5 Folds)", "Chapter 2"),
        ("Figure 3.1", "Dual-Gate Verification Workflow and Dynamic Linking Pipeline", "Chapter 3"),
        ("Figure 3.2", "Adaptive Behavioral Profile Update and Drift Governance Architecture", "Chapter 3")
    ]
    t_lof = doc.add_table(rows=len(figures_list) + 1, cols=3)
    t_lof.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr_tr = t_lof.rows[0]._tr.get_or_add_trPr()
    hdr_tr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
    for c_i, h_t in enumerate(["Figure No.", "Figure Title & Description", "Context"]):
        cell = t_lof.cell(0, c_i)
        set_cell_shading(cell, HEX_NAVY)
        set_cell_margins(cell, 80, 80, 100, 100)
        p = cell.paragraphs[0]
        r = p.add_run(h_t)
        r.font.bold = True
        r.font.color.rgb = COLOR_WHITE
        r.font.size = Pt(9.5)
        
    for r_i, (f_num, f_title, f_ctx) in enumerate(figures_list):
        row = t_lof.rows[r_i + 1]
        for c_i, val in enumerate([f_num, f_title, f_ctx]):
            cell = row.cells[c_i]
            set_cell_margins(cell, 60, 60, 100, 100)
            set_cell_borders(cell, True, True, True, True, HEX_BORDER)
            set_cell_shading(cell, HEX_ROW_ALT if r_i % 2 == 1 else "FFFFFF")
            p = cell.paragraphs[0]
            r = p.add_run(val)
            r.font.size = Pt(9)
            if c_i == 0:
                r.font.bold = True
                
    doc.add_page_break()

    # 8. List of Tables
    h_lot = doc.add_heading("LIST OF TABLES", level=1)
    h_lot.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h_lot.runs[0].font.name = 'Georgia'
    h_lot.runs[0].font.size = Pt(16)
    h_lot.runs[0].font.bold = True
    h_lot.runs[0].font.color.rgb = COLOR_NAVY
    
    tables_list = [
        ("Table 1.1", "H-BRIDGE Research and Development Milestones", "Chapter 1"),
        ("Table 2.1", "Comparative Analysis of Authentication Modalities in Prior Art", "Chapter 2"),
        ("Table 2.2", "Unified 31-Dimensional Feature Space Architecture", "Chapter 2"),
        ("Table 2.3", "Empirical Evaluation Metrics of the Champion BHS Random Forest Model", "Chapter 2"),
        ("Table 2.4", "Multimodal Hybrid Model Evaluation Across Threat Scenarios", "Chapter 2"),
        ("Table 3.1", "Targeted User Personas and Behavioral Characteristics", "Chapter 3"),
        ("Table 3.2", "Device Telemetry & Hardware Identifier Inventory", "Chapter 3"),
        ("Table 3.3", "Multimodal Threat Evaluation Scenarios (Chimeric Association)", "Chapter 3"),
        ("Table 3.4", "Authoritative 31-Dimensional Fused Feature Specification", "Chapter 3"),
        ("Table 3.5", "Application Functional Requirements (AFR)", "Chapter 3"),
        ("Table 3.6", "AI & Machine-Learning Functional Requirements (MFR)", "Chapter 3"),
        ("Table 3.7", "System Resource and Latency Budgets", "Chapter 3"),
        ("Table 3.8", "Core REST API Endpoint Specifications", "Chapter 3"),
        ("Table 3.9", "Input and Output Verification Schemas", "Chapter 3"),
        ("Table 3.10", "Authoritative Quad-State Verification Truth Table", "Chapter 3"),
        ("Table 3.11", "Technical Risk Register and Architectural Mitigations", "Chapter 3")
    ]
    t_lot = doc.add_table(rows=len(tables_list) + 1, cols=3)
    t_lot.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr_tr2 = t_lot.rows[0]._tr.get_or_add_trPr()
    hdr_tr2.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
    for c_i, h_t in enumerate(["Table No.", "Table Title & Scope", "Chapter"]):
        cell = t_lot.cell(0, c_i)
        set_cell_shading(cell, HEX_NAVY)
        set_cell_margins(cell, 80, 80, 100, 100)
        p = cell.paragraphs[0]
        r = p.add_run(h_t)
        r.font.bold = True
        r.font.color.rgb = COLOR_WHITE
        r.font.size = Pt(9.5)
        
    for r_i, (t_num, t_title, t_ctx) in enumerate(tables_list):
        row = t_lot.rows[r_i + 1]
        for c_i, val in enumerate([t_num, t_title, t_ctx]):
            cell = row.cells[c_i]
            set_cell_margins(cell, 60, 60, 100, 100)
            set_cell_borders(cell, True, True, True, True, HEX_BORDER)
            set_cell_shading(cell, HEX_ROW_ALT if r_i % 2 == 1 else "FFFFFF")
            p = cell.paragraphs[0]
            r = p.add_run(val)
            r.font.size = Pt(9)
            if c_i == 0:
                r.font.bold = True

    doc.add_page_break()

    # 9. List of Abbreviations
    h_abb = doc.add_heading("LIST OF ABBREVIATIONS & ACRONYMS", level=1)
    h_abb.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h_abb.runs[0].font.name = 'Georgia'
    h_abb.runs[0].font.size = Pt(16)
    h_abb.runs[0].font.bold = True
    h_abb.runs[0].font.color.rgb = COLOR_NAVY
    
    abbreviations = [
        ("ADR", "Architectural Decision Record"),
        ("AFR", "Application Functional Requirement"),
        ("AI", "Artificial Intelligence"),
        ("API", "Application Programming Interface"),
        ("AUC", "Area Under the ROC Curve"),
        ("BDS", "Behavioral Device Signature"),
        ("BHS", "Behavioral Human Signature"),
        ("CIM", "Common Information Model"),
        ("DPAPI", "Data Protection Application Programming Interface (Microsoft Windows)"),
        ("EBA", "European Banking Authority"),
        ("EdDSA", "Edwards-Curve Digital Signature Algorithm"),
        ("EER", "Equal Error Rate"),
        ("EWMA", "Exponentially Weighted Moving Average"),
        ("FAR", "False Acceptance Rate"),
        ("FRR", "False Rejection Rate"),
        ("GDPR", "General Data Protection Regulation (Regulation (EU) 2016/679)"),
        ("GPU", "Graphics Processing Unit"),
        ("IETF", "Internet Engineering Task Force"),
        ("IQR", "Interquartile Range"),
        ("JSON", "JavaScript Object Notation"),
        ("MFA", "Multi-Factor Authentication"),
        ("MFR", "Machine-Learning Functional Requirement"),
        ("MLOps", "Machine Learning Operations"),
        ("NIST", "National Institute of Standards and Technology"),
        ("OTP", "One-Time Password"),
        ("PSD2", "Payment Services Directive 2 (Directive (EU) 2015/2366)"),
        ("REST", "Representational State Transfer"),
        ("RF", "Random Forest Classifier"),
        ("ROC", "Receiver Operating Characteristic"),
        ("RTS", "Regulatory Technical Standards (EBA)"),
        ("SMBIOS", "System Management Basic Input/Output System"),
        ("TLS", "Transport Layer Security"),
        ("TPM", "Trusted Platform Module (TCG 2.0)"),
        ("UUID", "Universally Unique Identifier"),
        ("WMI", "Windows Management Instrumentation")
    ]
    t_abb = doc.add_table(rows=len(abbreviations) + 1, cols=2)
    t_abb.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr_tr3 = t_abb.rows[0]._tr.get_or_add_trPr()
    hdr_tr3.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
    for c_i, h_t in enumerate(["Abbreviation", "Full Definition / Terminology"]):
        cell = t_abb.cell(0, c_i)
        set_cell_shading(cell, HEX_NAVY)
        set_cell_margins(cell, 80, 80, 100, 100)
        p = cell.paragraphs[0]
        r = p.add_run(h_t)
        r.font.bold = True
        r.font.color.rgb = COLOR_WHITE
        r.font.size = Pt(9.5)
        
    for r_i, (abbr, defn) in enumerate(abbreviations):
        row = t_abb.rows[r_i + 1]
        c1, c2 = row.cells[0], row.cells[1]
        c1.width = Inches(2.0)
        c2.width = Inches(4.5)
        for c_i, val in enumerate([abbr, defn]):
            cell = row.cells[c_i]
            set_cell_margins(cell, 50, 50, 100, 100)
            set_cell_borders(cell, True, True, True, True, HEX_BORDER)
            set_cell_shading(cell, HEX_ROW_ALT if r_i % 2 == 1 else "FFFFFF")
            p = cell.paragraphs[0]
            r = p.add_run(val)
            r.font.size = Pt(9)
            if c_i == 0:
                r.font.bold = True

def parse_markdown_to_docx(doc, md_filepath, chapter_num=1):
    with open(md_filepath, 'r', encoding='utf-8') as f:
        lines = f.readlines()
        
    in_table = False
    table_lines = []
    
    in_blockquote = False
    blockquote_lines = []
    
    idx = 0
    total_lines = len(lines)
    
    while idx < total_lines:
        line = lines[idx]
        stripped = line.strip()
        
        # Check if table block is active
        if stripped.startswith('|'):
            table_lines.append(stripped)
            idx += 1
            continue
        elif table_lines:
            # Process table
            header_line = table_lines[0]
            headers = [c.strip() for c in header_line.split('|')[1:-1]]
            data_rows = []
            for r_line in table_lines[1:]:
                # skip divider line
                if re.match(r'^[\|\s\:\-]+$', r_line):
                    continue
                cells = [c.strip() for c in r_line.split('|')[1:-1]]
                data_rows.append(cells)
            add_table_from_md(doc, headers, data_rows)
            table_lines = []
            
        # Check if blockquote is active
        if stripped.startswith('>'):
            # remove leading >
            content = stripped[1:].strip()
            blockquote_lines.append(content)
            idx += 1
            continue
        elif blockquote_lines:
            b_text = " ".join(blockquote_lines)
            title = ""
            if b_text.startswith('[!NOTE]') or b_text.startswith('[!IMPORTANT]') or b_text.startswith('[!TIP]'):
                parts = b_text.split(']', 1)
                title = parts[0][2:]
                b_text = parts[1].strip()
            add_callout(doc, title, b_text)
            blockquote_lines = []
            
        # Blank line
        if not stripped:
            idx += 1
            continue
            
        # Horizontal rule
        if stripped == '---':
            idx += 1
            continue
            
        # Headings
        if stripped.startswith('# '):
            h_text = stripped[2:].strip()
            h = doc.add_heading(level=1)
            h.paragraph_format.space_before = Pt(20)
            h.paragraph_format.space_after = Pt(8)
            h.paragraph_format.keep_with_next = True
            add_formatted_runs(h, h_text, base_size=Pt(17), base_color=COLOR_NAVY, base_font='Georgia', is_bold=True)
            idx += 1
            continue
            
        if stripped.startswith('## '):
            h_text = stripped[3:].strip()
            h = doc.add_heading(level=2)
            h.paragraph_format.space_before = Pt(14)
            h.paragraph_format.space_after = Pt(6)
            h.paragraph_format.keep_with_next = True
            add_formatted_runs(h, h_text, base_size=Pt(13.5), base_color=COLOR_TEAL, base_font='Georgia', is_bold=True)
            idx += 1
            continue
            
        if stripped.startswith('### '):
            h_text = stripped[4:].strip()
            h = doc.add_heading(level=2)
            h.paragraph_format.space_before = Pt(12)
            h.paragraph_format.space_after = Pt(4)
            h.paragraph_format.keep_with_next = True
            add_formatted_runs(h, h_text, base_size=Pt(12.5), base_color=COLOR_NAVY, base_font='Calibri', is_bold=True)
            
            # Figure trigger checks
            if chapter_num == 1 and "1.3 Problem Definition" in h_text:
                pass # will insert after intro paragraph
            elif chapter_num == 2 and "2.3 Theoretical Background" in h_text:
                pass
            idx += 1
            continue
            
        if stripped.startswith('#### '):
            h_text = stripped[5:].strip()
            h = doc.add_heading(level=3)
            h.paragraph_format.space_before = Pt(10)
            h.paragraph_format.space_after = Pt(3)
            h.paragraph_format.keep_with_next = True
            add_formatted_runs(h, h_text, base_size=Pt(11.5), base_color=RGBColor(45, 55, 72), base_font='Calibri', is_bold=True)
            
            if chapter_num == 2 and "2.6.2 The 31-Dimensional Feature Specification" in h_text:
                add_figure(doc, "presentation_assets/diagram_fusion_vector.png", "Figure 2.2: Unified 31-Dimensional Multimodal Feature Vector Architecture ($X_{\\text{hybrid}} \\in \\mathbb{R}^{31}$), concatenating 23 BHS dynamic features with 8 BDS telemetry features.")
            elif chapter_num == 3 and "3.5.4 Authoritative Decision Policy Truth Table" in h_text:
                add_figure(doc, "presentation_assets/diagram_dual_gate_workflow.png", "Figure 3.1: Dual-Gate Verification Workflow and Transaction-Bound Dynamic Linking Pipeline, separating deterministic hardware attestation (Gate 1) from continuous behavioral inference (Gate 2).")
            elif chapter_num == 3 and "3.7.3 Monitoring and Drift Detection" in h_text:
                add_figure(doc, "presentation_assets/diagram_adaptive_governance.png", "Figure 3.2: Adaptive Behavioral Profile Update and Drift Governance Architecture, employing bounded EWMA (α = 0.10) and rollback safeguards.")
            idx += 1
            continue
            
        if stripped.startswith('##### '):
            h_text = stripped[6:].strip()
            h = doc.add_heading(level=4)
            h.paragraph_format.space_before = Pt(8)
            h.paragraph_format.space_after = Pt(2)
            h.paragraph_format.keep_with_next = True
            add_formatted_runs(h, h_text, base_size=Pt(11), base_color=COLOR_MUTED, base_font='Calibri', is_bold=True, is_italic=True)
            idx += 1
            continue
            
        # Bullet list item
        if stripped.startswith('- ') or stripped.startswith('* '):
            item_text = stripped[2:].strip()
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.25)
            p.paragraph_format.first_line_indent = Inches(-0.15)
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(3)
            r_bullet = p.add_run("•  ")
            r_bullet.font.bold = True
            r_bullet.font.color.rgb = COLOR_NAVY
            add_formatted_runs(p, item_text, base_size=Pt(10.5))
            idx += 1
            continue
            
        # Numbered list item
        m_num = re.match(r'^(\d+)\.\s+(.*)$', stripped)
        if m_num:
            num_str = m_num.group(1)
            item_text = m_num.group(2)
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.3)
            p.paragraph_format.first_line_indent = Inches(-0.2)
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(3)
            r_num = p.add_run(f"{num_str}. ")
            r_num.font.bold = True
            r_num.font.color.rgb = COLOR_NAVY
            add_formatted_runs(p, item_text, base_size=Pt(10.5))
            idx += 1
            continue
            
        # Regular paragraph
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.15
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        add_formatted_runs(p, stripped, base_size=Pt(11))
        
        # Check figure insertions after key narrative paragraphs
        if chapter_num == 1 and "The identity gap manifests during three high-risk transaction vectors" in stripped:
            add_figure(doc, "presentation_assets/diagram_identity_gap.png", "Figure 1.1: The Critical Identity Gap in Endpoint Transaction Verification: Valid credentials and active session tokens fail to guarantee the physical identity of the human operator or the integrity of the host workstation.")
        elif chapter_num == 2 and "H-BRIDGE implements a hybrid three-tier verification architecture" in stripped:
            add_figure(doc, "presentation_assets/diagram_three_tier_architecture.png", "Figure 2.1: H-BRIDGE Three-Tier Verification Architecture: Interaction telemetry from the React banking client and system telemetry from the native Windows CIM/WMI agent converge on the FastAPI verification service.")
        elif chapter_num == 2 and "Table 2.3 documents the empirical classification results across all evaluation metrics" in stripped:
            add_figure(doc, "presentation_assets/bhs_champion_roc_curve.png", "Figure 2.3: BHS Champion Random Forest ROC-AUC Curve (ROC-AUC = 0.9149) across 5-fold user-stratified GroupKFold cross-validation on 88 participants.")
            add_figure(doc, "presentation_assets/bhs_champion_feature_importance.png", "Figure 2.4: Gini Feature Importance Distribution of the Champion BHS Model, demonstrating dominant discriminator power in mouse velocity variance and keystroke dwell times.")
            add_figure(doc, "presentation_assets/bhs_champion_confusion_matrices.png", "Figure 2.5: Cross-Validation Confusion Matrices of the BHS Champion Model across 5 user-stratified folds, showing balanced genuine recall (71.31%) and low false acceptances (7.17%).")
            
        idx += 1
        
    # Flush remaining table if at end of file
    if table_lines:
        header_line = table_lines[0]
        headers = [c.strip() for c in header_line.split('|')[1:-1]]
        data_rows = []
        for r_line in table_lines[1:]:
            if re.match(r'^[\|\s\:\-]+$', r_line):
                continue
            cells = [c.strip() for c in r_line.split('|')[1:-1]]
            data_rows.append(cells)
        add_table_from_md(doc, headers, data_rows)

def build_references_section(doc):
    h = doc.add_heading(level=1)
    h.paragraph_format.space_before = Pt(20)
    h.paragraph_format.space_after = Pt(12)
    h.paragraph_format.keep_with_next = True
    r = h.add_run("REFERENCES")
    r.font.name = 'Georgia'
    r.font.size = Pt(18)
    r.font.bold = True
    r.font.color.rgb = COLOR_NAVY
    
    with open('REFERENCES.md', 'r', encoding='utf-8') as f:
        txt = f.read()
        
    ref_blocks = re.findall(r'(\[\d+\].*?)(?=(?:\n\[\d+\]|\Z))', txt, re.DOTALL)
    for block in ref_blocks:
        b_clean = " ".join(block.strip().splitlines())
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.4)
        p.paragraph_format.first_line_indent = Inches(-0.4)
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.15
        
        m_id = re.match(r'^(\[\d+\])\s*(.*)$', b_clean)
        if m_id:
            r_id = p.add_run(m_id.group(1) + " ")
            r_id.font.bold = True
            r_id.font.color.rgb = COLOR_NAVY
            r_id.font.size = Pt(10)
            add_formatted_runs(p, m_id.group(2), base_size=Pt(10))
        else:
            add_formatted_runs(p, b_clean, base_size=Pt(10))

def generate_report():
    print("Initializing document...")
    doc = create_document()
    
    print("Building cover page...")
    build_cover_page(doc)
    
    print("Building academic front matter...")
    build_front_matter(doc)
    
    # Section break for Main Body (Decimal numbering 1, 2, 3...)
    sec_body = doc.add_section(WD_SECTION.NEW_PAGE)
    sec_body.header.is_linked_to_previous = False
    sec_body.footer.is_linked_to_previous = False
    
    pg_dec = parse_xml(f'<w:pgNumType {nsdecls("w")} w:fmt="decimal" w:start="1"/>')
    sec_body._sectPr.append(pg_dec)
    
    # Header for main body
    hdr = sec_body.header.paragraphs[0]
    hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hdr_run = hdr.add_run("H-BRIDGE: Hybrid BDS-BHS Framework for Transaction Verification")
    hdr_run.font.name = 'Calibri'
    hdr_run.font.size = Pt(8.5)
    hdr_run.font.color.rgb = COLOR_MUTED
    
    # Footer for main body
    ftr = sec_body.footer.paragraphs[0]
    ftr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    ftr_fld = parse_xml(f'<w:fldSimple {nsdecls("w")} w:instr="PAGE"/>')
    ftr._p.append(ftr_fld)
    
    print("Parsing Chapter 1: Introduction...")
    parse_markdown_to_docx(doc, 'CHAPTER_1_FINAL.md', chapter_num=1)
    
    doc.add_page_break()
    print("Parsing Chapter 2: Literature Review and Theoretical Background...")
    parse_markdown_to_docx(doc, 'CHAPTER_2_FINAL.md', chapter_num=2)
    
    doc.add_page_break()
    print("Parsing Chapter 3: System Analysis, Data Collection & Requirements...")
    parse_markdown_to_docx(doc, 'CHAPTER_3_FINAL.md', chapter_num=3)
    
    doc.add_page_break()
    print("Compiling References...")
    build_references_section(doc)
    
    docx_path = os.path.abspath('HBRIDGE_Graduation_Project_Report_FINAL.docx')
    pdf_path = os.path.abspath('HBRIDGE_Graduation_Project_Report_FINAL.pdf')
    
    print(f"Saving Word document to {docx_path}...")
    doc.save(docx_path)
    print("Word document saved successfully.")
    
    print("Exporting PDF via Word COM Automation...")
    word = win32com.client.Dispatch('Word.Application')
    word.Visible = False
    try:
        wdoc = word.Documents.Open(docx_path)
        print("Updating Table of Contents and fields...")
        wdoc.Fields.Update()
        try:
            for toc in wdoc.TablesOfContents:
                toc.Update()
        except Exception as e:
            print("Note on TOC update:", e)
            
        page_count = wdoc.ComputeStatistics(2)
        print(f"Document computed total pages: {page_count}")
        
        print(f"Saving PDF to {pdf_path}...")
        wdoc.SaveAs(pdf_path, FileFormat=17) # 17 = wdFormatPDF
        wdoc.Close(SaveChanges=True)
        print("PDF exported successfully!")
    finally:
        word.Quit()
        
    print(f"ALL DELIVERABLES PRODUCED:\n- DOCX: {docx_path}\n- PDF: {pdf_path}\n- Total Pages: {page_count}")

if __name__ == '__main__':
    generate_report()
