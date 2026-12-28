"""
report_chapter3.py
Chapter 3: Dataset Collection and Requirements for the H-BRIDGE Graduation Project Report.
Strictly follows the "Research-based projects (AI experiments & datasets)" curriculum guideline,
incorporating complete dataset specifications, modality tables, 31-dimensional feature schema,
zero-knowledge privacy collection protocols, preprocessing pipelines, experimental setups,
headless REST API contract, and ethical governance.
"""

import os
from reportlab.platypus import Paragraph, Spacer, Table, TableStyle, PageBreak, Image, HRFlowable
from reportlab.lib import colors
from report_styles import (
    PRIMARY, SECONDARY, ACCENT, TEXT_DARK, TEXT_MUTED, BORDER_COLOR, BG_LIGHT, BG_ALT,
    BOX_BG, BOX_BORDER, BookmarkFlowable
)

def build_chapter3(styles, page_tracker):
    story = []

    story.append(BookmarkFlowable("ch3_start", page_tracker))
    story.append(Paragraph("CHAPTER 3: DATASET COLLECTION AND REQUIREMENTS", styles["ChapterHeading"]))
    story.append(Paragraph("Multimodal Data Specifications, Zero-Knowledge Ingestion, Feature Engineering, and Experimental System Requirements", styles["ChapterSub"]))
    story.append(HRFlowable(width="100%", thickness=1.5, color=PRIMARY, spaceAfter=14))

    # =========================================================================
    # 3.1 INTRODUCTION
    # =========================================================================
    story.append(BookmarkFlowable("sec_3_1", page_tracker))
    story.append(Paragraph("3.1 Introduction", styles["SecHeading"]))
    story.append(Paragraph(
        "This chapter defines the empirical datasets, data collection protocols, mathematical preprocessing pipelines, and experimental requirements "
        "governing the H-BRIDGE verification framework. To achieve rigorous, reproducible evaluation, the research requires both fine-grained biological "
        "interaction data and high-frequency operating system performance counters. Furthermore, because H-BRIDGE is engineered as a production-grade, "
        "headless verification engine, this chapter formalizes the functional requirements, API contracts, latency budgets, and ethical safeguards "
        "necessary to embed the framework into live enterprise financial environments.",
        styles["Body"]
    ))
    story.append(Paragraph(
        "The chapter is organized as follows: Section 3.2 details the dataset modalities and the complete 31-dimensional feature specification; Section 3.3 "
        "articulates the collection methodology and Zero-Knowledge privacy architecture; Section 3.4 establishes ground-truth annotation across four adversarial "
        "threat scenarios; Section 3.5 formalizes data preprocessing, normalization, and the Honest Sentinel imputation policy; Section 3.6 analyzes data limitations "
        "and demographic bias; Section 3.7 establishes experimental requirements, baseline models, and the headless REST verification API contract; Section 3.8 "
        "addresses ethical governance and fairness; and Section 3.9 concludes the chapter.",
        styles["Body"]
    ))

    # =========================================================================
    # 3.2 DATA / DATASET SPECIFICATION
    # =========================================================================
    story.append(BookmarkFlowable("sec_3_2", page_tracker))
    story.append(Paragraph("3.2 Data / Dataset Specification", styles["SecHeading"]))
    story.append(Paragraph(
        "H-BRIDGE operates across four distinct data modalities: (1) Keystroke Timing Dynamics, (2) Mouse Kinematics, (3) Host Operating System Telemetry, "
        "and (4) Cryptographic Hardware Root-of-Trust Attestation. Table 3.1 provides the comprehensive modality specification matrix following "
        "standardized research requirements:",
        styles["Body"]
    ))

    story.append(BookmarkFlowable("tab_3_1", page_tracker))
    story.append(Paragraph("<b>Table 3.1:</b> Multi-Modal Dataset Specifications (Format, Sample Rate, Privacy &amp; Licensing)", styles["TableCaption"]))

    ds_spec_data = [
        [Paragraph("<b>Dataset / Modality</b>", styles["TableHeader"]), Paragraph("<b>Type</b>", styles["TableHeader"]), Paragraph("<b>Source</b>", styles["TableHeader"]), Paragraph("<b>Items / Size</b>", styles["TableHeader"]), Paragraph("<b>Sample Rate / Fields</b>", styles["TableHeader"]), Paragraph("<b>Privacy &amp; License</b>", styles["TableHeader"])],
        [Paragraph("BHS Keystroke Timing", styles["TableCellBold"]), Paragraph("Temporal series", styles["TableCell"]), Paragraph("Mendeley Data [25]", styles["TableCell"]), Paragraph("88 subjects, 1,760 sessions", styles["TableCell"]), Paragraph("Microsecond timestamps; dwell/flight times", styles["TableCell"]), Paragraph("CC BY 4.0; Zero-Knowledge (No text logged)", styles["TableCell"])],
        [Paragraph("BHS Mouse Kinematics", styles["TableCellBold"]), Paragraph("Kinematic vectors", styles["TableCell"]), Paragraph("Mendeley Data [25]", styles["TableCell"]), Paragraph("1,760 trajectory trials", styles["TableCell"]), Paragraph("60–125 Hz; velocity, curvature, jerk", styles["TableCell"]), Paragraph("CC BY 4.0; Coordinates relative to window", styles["TableCell"])],
        [Paragraph("BDS Host Telemetry", styles["TableCellBold"]), Paragraph("System counters", styles["TableCell"]), Paragraph("Enterprise Workstations", styles["TableCell"]), Paragraph("29,432 workload records", styles["TableCell"]), Paragraph("1 Hz polling; CPU, memory, thread queues", styles["TableCell"]), Paragraph("Proprietary/Cleaned; Zero PII captured", styles["TableCell"])],
        [Paragraph("Gate 1 Endpoint Identity", styles["TableCellBold"]), Paragraph("Cryptographic token", styles["TableCell"]), Paragraph("Windows WMI / DPAPI", styles["TableCell"]), Paragraph("6 enrolled workstation classes", styles["TableCell"]), Paragraph("SMBIOS UUID, motherboard serial, Ed25519", styles["TableCell"]), Paragraph("Sealed via DPAPI; Nonce-bound signing", styles["TableCell"])],
    ]
    ds_table = Table(ds_spec_data, colWidths=[95, 75, 80, 85, 80, 70])
    ds_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('PADDING', (0,0), (-1,-1), 3.0),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT])
    ]))
    story.append(ds_table)
    story.append(Spacer(1, 8))

    story.append(Paragraph("The Authoritative 31-Dimensional Fused Feature Specification", styles["SubSecHeading"]))
    story.append(Paragraph(
        "H-BRIDGE concatenates normalized behavioral biometric deviations and host system telemetry deviations into a unified 31-dimensional "
        "feature space: <i>X<sub>hybrid</sub> = [x<sub>1</sub>, x<sub>2</sub>, ..., x<sub>31</sub>]<sup>T</sup> &isin; &reals;<sup>31</sup></i>. "
        "Table 3.2 documents the authoritative feature catalog, defining mathematical extraction methods, normalization protocols, and missingness handling:",
        styles["Body"]
    ))

    story.append(BookmarkFlowable("tab_3_2", page_tracker))
    story.append(Paragraph("<b>Table 3.2:</b> Authoritative 31-Dimensional Fused Feature Specification (X<sub>hybrid</sub> &isin; &reals;<sup>31</sup>)", styles["TableCaption"]))

    feat_data = [
        [Paragraph("<b>Idx</b>", styles["TableHeader"]), Paragraph("<b>Feature Name</b>", styles["TableHeader"]), Paragraph("<b>Source</b>", styles["TableHeader"]), Paragraph("<b>Description / Extraction Method</b>", styles["TableHeader"]), Paragraph("<b>Normalization &amp; Imputation</b>", styles["TableHeader"])],
        [Paragraph("1", styles["TableCellCenter"]), Paragraph("dwell_mean", styles["TableCellBold"]), Paragraph("BHS", styles["TableCell"]), Paragraph("Mean key hold duration (t_keyup - t_keydown)", styles["TableCell"]), Paragraph("RobustScaler; baseline Z=0.0 imputation", styles["TableCell"])],
        [Paragraph("2", styles["TableCellCenter"]), Paragraph("dwell_std", styles["TableCellBold"]), Paragraph("BHS", styles["TableCell"]), Paragraph("Standard deviation of key hold durations", styles["TableCell"]), Paragraph("Variance floor regularization (&sigma;_floor = 0.050)", styles["TableCell"])],
        [Paragraph("3", styles["TableCellCenter"]), Paragraph("flight_mean", styles["TableCellBold"]), Paragraph("BHS", styles["TableCell"]), Paragraph("Mean flight latency between successive keystrokes", styles["TableCell"]), Paragraph("RobustScaler; baseline Z=0.0 imputation", styles["TableCell"])],
        [Paragraph("4", styles["TableCellCenter"]), Paragraph("flight_std", styles["TableCellBold"]), Paragraph("BHS", styles["TableCell"]), Paragraph("Standard deviation of flight latencies", styles["TableCell"]), Paragraph("Variance floor regularization (&sigma;_floor = 0.050)", styles["TableCell"])],
        [Paragraph("5", styles["TableCellCenter"]), Paragraph("flight_median", styles["TableCellBold"]), Paragraph("BHS", styles["TableCell"]), Paragraph("Median keystroke flight transition latency", styles["TableCell"]), Paragraph("Median-centered interquartile normalization", styles["TableCell"])],
        [Paragraph("6", styles["TableCellCenter"]), Paragraph("flight_skew", styles["TableCellBold"]), Paragraph("BHS", styles["TableCell"]), Paragraph("Fisher-Pearson standardized skewness of flight times", styles["TableCell"]), Paragraph("Bounded [-3.0, 3.0]; neutral Z=0.0 imputation", styles["TableCell"])],
        [Paragraph("7", styles["TableCellCenter"]), Paragraph("flight_kurt", styles["TableCellBold"]), Paragraph("BHS", styles["TableCell"]), Paragraph("Excess kurtosis (peakedness) of flight distribution", styles["TableCell"]), Paragraph("Robust Z-score scaling; neutral Z=0.0", styles["TableCell"])],
        [Paragraph("8", styles["TableCellCenter"]), Paragraph("typing_speed", styles["TableCellBold"]), Paragraph("BHS", styles["TableCell"]), Paragraph("Keystrokes per minute (chars / total_time)", styles["TableCell"]), Paragraph("Z-score scaling against enrolled typing rate", styles["TableCell"])],
        [Paragraph("9", styles["TableCellCenter"]), Paragraph("pause_count", styles["TableCellBold"]), Paragraph("BHS", styles["TableCell"]), Paragraph("Number of flight pauses exceeding 1,000ms threshold", styles["TableCell"]), Paragraph("Log-transformed count scaling", styles["TableCell"])],
        [Paragraph("10", styles["TableCellCenter"]), Paragraph("pause_ratio", styles["TableCellBold"]), Paragraph("BHS", styles["TableCell"]), Paragraph("Fraction of total typing time spent in idle pauses", styles["TableCell"]), Paragraph("Linear min-max normalization [0, 1]", styles["TableCell"])],
        [Paragraph("11", styles["TableCellCenter"]), Paragraph("dwell_skew", styles["TableCellBold"]), Paragraph("BHS", styles["TableCell"]), Paragraph("Asymmetry of key hold duration distribution", styles["TableCell"]), Paragraph("RobustScaler; baseline Z=0.0 imputation", styles["TableCell"])],
        [Paragraph("12", styles["TableCellCenter"]), Paragraph("dwell_kurt", styles["TableCellBold"]), Paragraph("BHS", styles["TableCell"]), Paragraph("Tail heaviness of key hold duration distribution", styles["TableCell"]), Paragraph("RobustScaler; baseline Z=0.0 imputation", styles["TableCell"])],
        [Paragraph("13", styles["TableCellCenter"]), Paragraph("digraph_latency", styles["TableCellBold"]), Paragraph("BHS", styles["TableCell"]), Paragraph("Mean transition time for high-frequency key pairs", styles["TableCell"]), Paragraph("Robust Z-score deviation against user profile", styles["TableCell"])],
        [Paragraph("14", styles["TableCellCenter"]), Paragraph("trigraph_latency", styles["TableCellBold"]), Paragraph("BHS", styles["TableCell"]), Paragraph("Mean transition duration across three-key triplets", styles["TableCell"]), Paragraph("Robust Z-score deviation against user profile", styles["TableCell"])],
        [Paragraph("15", styles["TableCellCenter"]), Paragraph("key_jitter", styles["TableCellBold"]), Paragraph("BHS", styles["TableCell"]), Paragraph("Microsecond timing fluctuation between hold intervals", styles["TableCell"]), Paragraph("Scaled variance against baseline profile", styles["TableCell"])],
        [Paragraph("16", styles["TableCellCenter"]), Paragraph("backspace_rate", styles["TableCellBold"]), Paragraph("BHS", styles["TableCell"]), Paragraph("Frequency of backspace corrections per 100 keypresses", styles["TableCell"]), Paragraph("Normalized error correction frequency ratio", styles["TableCell"])],
        [Paragraph("17", styles["TableCellCenter"]), Paragraph("mouse_velocity", styles["TableCellBold"]), Paragraph("BHS", styles["TableCell"]), Paragraph("Mean tangential velocity of pointer movement (&Delta;s/&Delta;t)", styles["TableCell"]), Paragraph("Log-scaled velocity Z-score against profile", styles["TableCell"])],
        [Paragraph("18", styles["TableCellCenter"]), Paragraph("mouse_accel", styles["TableCellBold"]), Paragraph("BHS", styles["TableCell"]), Paragraph("Mean acceleration of pointer cursor movements", styles["TableCell"]), Paragraph("Standardized kinematic acceleration scaling", styles["TableCell"])],
        [Paragraph("19", styles["TableCellCenter"]), Paragraph("mouse_jerk", styles["TableCellBold"]), Paragraph("BHS", styles["TableCell"]), Paragraph("Rate of change of acceleration (d^3s/dt^3)", styles["TableCell"]), Paragraph("Key indicator for detecting robotic bot paths", styles["TableCell"])],
        [Paragraph("20", styles["TableCellCenter"]), Paragraph("path_curvature", styles["TableCellBold"]), Paragraph("BHS", styles["TableCell"]), Paragraph("Ratio of chord displacement to total trajectory path length", styles["TableCell"]), Paragraph("Bounded [0.0, 1.0]; bot movements approach 0.0", styles["TableCell"])],
        [Paragraph("21", styles["TableCellCenter"]), Paragraph("angular_velocity", styles["TableCellBold"]), Paragraph("BHS", styles["TableCell"]), Paragraph("Rate of cursor directional angle change per millisecond", styles["TableCell"]), Paragraph("Standardized angular rotation distribution", styles["TableCell"])],
        [Paragraph("22", styles["TableCellCenter"]), Paragraph("click_dwell", styles["TableCellBold"]), Paragraph("BHS", styles["TableCell"]), Paragraph("Mouse button depression duration (mousedown to mouseup)", styles["TableCell"]), Paragraph("Z-score deviation against baseline profile", styles["TableCell"])],
        [Paragraph("23", styles["TableCellCenter"]), Paragraph("bhs_profile_dist", styles["TableCellBold"]), Paragraph("BHS", styles["TableCell"]), Paragraph("Mahalanobis distance to enrolled human centroid", styles["TableCell"]), Paragraph("Multivariate statistical deviation metric", styles["TableCell"])],
        [Paragraph("24", styles["TableCellCenter"]), Paragraph("cpu_user_pct", styles["TableCellBold"]), Paragraph("BDS", styles["TableCell"]), Paragraph("Operating system user-mode CPU percentage (0–100%)", styles["TableCell"]), Paragraph("Honest Sentinel Z=0.0; flag set if unmeasured", styles["TableCell"])],
        [Paragraph("25", styles["TableCellCenter"]), Paragraph("mem_avail_mb", styles["TableCellBold"]), Paragraph("BDS", styles["TableCell"]), Paragraph("Physical RAM available to operating system in MB", styles["TableCell"]), Paragraph("Log-transformed available physical memory", styles["TableCell"])],
        [Paragraph("26", styles["TableCellCenter"]), Paragraph("mem_commit_ratio", styles["TableCellBold"]), Paragraph("BDS", styles["TableCell"]), Paragraph("Committed memory charges divided by total commit limit", styles["TableCell"]), Paragraph("Ratio bounded [0.0, 1.0]; detects stress", styles["TableCell"])],
        [Paragraph("27", styles["TableCellCenter"]), Paragraph("thread_count", styles["TableCellBold"]), Paragraph("BDS", styles["TableCell"]), Paragraph("Total active threads dispatched across operating system", styles["TableCell"]), Paragraph("Robust Z-score scaling against host baseline", styles["TableCell"])],
        [Paragraph("28", styles["TableCellCenter"]), Paragraph("context_switches", styles["TableCellBold"]), Paragraph("BDS", styles["TableCell"]), Paragraph("Rate of kernel context switches per second", styles["TableCell"]), Paragraph("Log-scaled rate; detects automated malware loops", styles["TableCell"])],
        [Paragraph("29", styles["TableCellCenter"]), Paragraph("system_uptime_s", styles["TableCellBold"]), Paragraph("BDS", styles["TableCell"]), Paragraph("Elapsed seconds since operating system boot", styles["TableCell"]), Paragraph("Linear scaling; detects sudden device reboots", styles["TableCell"])],
        [Paragraph("30", styles["TableCellCenter"]), Paragraph("bds_profile_dist", styles["TableCellBold"]), Paragraph("BDS", styles["TableCell"]), Paragraph("Normalized Euclidean distance to enrolled host telemetry", styles["TableCell"]), Paragraph("Host anomaly metric; baseline Z=0.0", styles["TableCell"])],
        [Paragraph("31", styles["TableCellCenter"]), Paragraph("missing_indicators", styles["TableCellBold"]), Paragraph("BDS", styles["TableCell"]), Paragraph("Binary flag count of unmeasured physical telemetry fields", styles["TableCell"]), Paragraph("Honest Sentinel flag: penalizes missing sensors", styles["TableCell"])],
    ]
    feat_table = Table(feat_data, colWidths=[25, 95, 45, 170, 150])
    feat_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('PADDING', (0,0), (-1,-1), 2.2),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT])
    ]))
    story.append(feat_table)
    story.append(Spacer(1, 8))

    # =========================================================================
    # 3.3 DATASET COLLECTION METHODOLOGY & ZERO-KNOWLEDGE PRIVACY
    # =========================================================================
    story.append(BookmarkFlowable("sec_3_3", page_tracker))
    story.append(Paragraph("3.3 Dataset Collection Methodology &amp; Zero-Knowledge Privacy", styles["SecHeading"]))
    story.append(Paragraph(
        "<b>Collection Protocols:</b> Data ingestion is governed by strict ethical and technical protocols. In the 88-participant BHS study, subjects "
        "interacted with a standardized payment dialogue under both normal and time-pressured experimental conditions. Each participant executed 20 trials "
        "(10 genuine sessions and 10 cross-user impostor sessions), yielding 1,760 evaluated transactional interaction traces.",
        styles["Body"]
    ))
    story.append(Paragraph(
        "<b>Zero-Knowledge Privacy Architecture:</b> In compliance with GDPR Article 25 (Privacy by Design) and NIST SP 800-63B guidelines, the H-BRIDGE client collector "
        "enforces a mathematical decoupling between interaction dynamics and semantic content. The client-side listener attaches to DOM event primitives "
        "(<code>keydown</code>, <code>keyup</code>, <code>mousemove</code>) and extracts <b>microsecond timestamps and pixel displacement deltas ONLY</b>. "
        "The string values of typed characters, form field contents, recipient account numbers, transfer amounts, and security credentials are NEVER "
        "read, stored, or transmitted. The client telemetry buffer retains only numerical flight/dwell durations and kinematic vectors, guaranteeing zero risk of keylogging exfiltration.",
        styles["Body"]
    ))

    # =========================================================================
    # 3.4 ANNOTATION, GROUND TRUTH & THREAT SCENARIOS
    # =========================================================================
    story.append(BookmarkFlowable("sec_3_4", page_tracker))
    story.append(Paragraph("3.4 Annotation, Ground Truth &amp; Threat Scenarios", styles["SecHeading"]))
    story.append(Paragraph(
        "To rigorously assess multimodal discrimination, H-BRIDGE establishes a <b>Chimeric Synthetic Pairing Protocol</b> that pairs human behavioral sessions "
        "with registered or foreign endpoint telemetry states across four canonical operational threat scenarios, detailed in Table 3.3:",
        styles["Body"]
    ))

    story.append(BookmarkFlowable("tab_3_3", page_tracker))
    story.append(Paragraph("<b>Table 3.3:</b> Multimodal Threat Evaluation Scenarios (Chimeric Association)", styles["TableCaption"]))

    scen_data = [
        [Paragraph("<b>Scenario</b>", styles["TableHeader"]), Paragraph("<b>Threat Designation</b>", styles["TableHeader"]), Paragraph("<b>Human Identity</b>", styles["TableHeader"]), Paragraph("<b>Device Identity</b>", styles["TableHeader"]), Paragraph("<b>Operational Context</b>", styles["TableHeader"]), Paragraph("<b>Target Decision</b>", styles["TableHeader"])],
        [Paragraph("SC-1", styles["TableCellBold"]), Paragraph("Genuine Transaction", styles["TableCell"]), Paragraph("Enrolled Owner", styles["TableCell"]), Paragraph("Registered Device", styles["TableCell"]), Paragraph("Legitimate user operating trusted enrolled workstation", styles["TableCell"]), Paragraph("<b>ALLOW</b> (Zero friction)", styles["TableCellBold"])],
        [Paragraph("SC-2", styles["TableCellBold"]), Paragraph("Session Hijack / Impostor", styles["TableCell"]), Paragraph("Impostor Human", styles["TableCell"]), Paragraph("Registered Device", styles["TableCell"]), Paragraph("Physical desk takeover on an unlocked enterprise PC", styles["TableCell"]), Paragraph("<b>CONFIRM / REJECT</b>", styles["TableCellBold"])],
        [Paragraph("SC-3", styles["TableCellBold"]), Paragraph("Credential Replay / Bot", styles["TableCell"]), Paragraph("Enrolled Owner", styles["TableCell"]), Paragraph("Unregistered Host", styles["TableCell"]), Paragraph("Stolen credentials or cookie replayed on external device", styles["TableCell"]), Paragraph("<b>REJECT (Gate 1)</b>", styles["TableCellBold"])],
        [Paragraph("SC-4", styles["TableCellBold"]), Paragraph("Full Sybil Attack", styles["TableCell"]), Paragraph("Impostor Human", styles["TableCell"]), Paragraph("Unregistered Host", styles["TableCell"]), Paragraph("External adversary executing fraud from foreign PC", styles["TableCell"]), Paragraph("<b>REJECT (Gate 1 &amp; 2)</b>", styles["TableCellBold"])],
    ]
    scen_table = Table(scen_data, colWidths=[55, 95, 75, 75, 115, 70])
    scen_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('PADDING', (0,0), (-1,-1), 3.5),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT])
    ]))
    story.append(scen_table)
    story.append(Spacer(1, 8))

    # =========================================================================
    # 3.5 DATA PREPROCESSING, NORMALIZATION & HONEST SENTINEL POLICY
    # =========================================================================
    story.append(BookmarkFlowable("sec_3_5", page_tracker))
    story.append(Paragraph("3.5 Data Preprocessing, Normalization &amp; Honest Sentinel Policy", styles["SecHeading"]))
    story.append(Paragraph(
        "<b>RobustScaler Normalization:</b> Because human motor timing distributions exhibit heavy positive skew and extreme outlier spikes (e.g., long pauses "
        "when answering a phone call), standard z-score normalization (mean-variance) produces distorted representations. H-BRIDGE applies <b>RobustScaler</b> "
        "using median centering and Interquartile Range (IQR) scaling: <i>z = (x - Q<sub>2</sub>) / (Q<sub>3</sub> - Q<sub>1</sub>)</i>. To prevent division-by-zero "
        "instabilities for users with highly repetitive typing rhythms, an empirical variance floor is enforced (&sigma;<sub>floor</sub> = 0.030s for mean dwell).",
        styles["Body"]
    ))
    story.append(Paragraph(
        "<b>Honest Sentinel Policy (ADR-08):</b> In real-world enterprise deployments, physical sensors may fail or be inaccessible (e.g., non-admin browser execution "
        "preventing CPU temperature readout). Traditional systems crash or arbitrarily fabricate synthetic numbers. H-BRIDGE introduces the <b>Honest Sentinel Policy</b>: "
        "unmeasured sensors are assigned neutral baseline values (Z = 0.0) while simultaneously setting an explicit binary missingness flag (Feature 31). "
        "This allows the downstream Random Forest to learn that missing sensors represent reduced attestation confidence rather than malicious evasion.",
        styles["Body"]
    ))

    # =========================================================================
    # 3.6 DATA LIMITATIONS AND BIAS ANALYSIS
    # =========================================================================
    story.append(BookmarkFlowable("sec_3_6", page_tracker))
    story.append(Paragraph("3.6 Data Limitations and Bias Analysis", styles["SecHeading"]))
    story.append(Paragraph(
        "<b>Demographic &amp; Hardware Heterogeneity:</b> The primary behavioral benchmark comprises 88 subjects executing desktop payment workflows. "
        "Variations in physical peripheral hardware (mechanical gaming keyboards with 2mm actuation vs. membrane laptop chiclet keys with 1mm travel) "
        "introduce base timing shifts. H-BRIDGE mitigates this by normalizing each user's transaction vectors against their own enrolled device baseline.",
        styles["Body"]
    ))
    story.append(Paragraph(
        "<b>Class Imbalance Mitigation:</b> In production banking environments, fraudulent transactions represent fewer than 0.1% of events. "
        "To prevent classifier degradation towards the majority class, training protocols enforce cost-sensitive loss weighting and balanced sample bootstrapping.",
        styles["Body"]
    ))

    # =========================================================================
    # 3.7 EXPERIMENTAL REQUIREMENTS & HEADLESS SYSTEM INTEGRATION
    # =========================================================================
    story.append(BookmarkFlowable("sec_3_7", page_tracker))
    story.append(Paragraph("3.7 Experimental Requirements &amp; Headless System Integration", styles["SecHeading"]))
    story.append(Paragraph(
        "<b>Baseline Models &amp; Architectural Rationale:</b> To empirically establish the superiority of feature-level multimodal fusion, H-BRIDGE benchmarks "
        "six diverse model families against the same cross-validation partitions, summarized in Table 3.4:",
        styles["Body"]
    ))

    story.append(BookmarkFlowable("tab_3_4", page_tracker))
    story.append(Paragraph("<b>Table 3.4:</b> Baseline Machine Learning Model Architecture &amp; Rationale", styles["TableCaption"]))

    base_data = [
        [Paragraph("<b>Model Family</b>", styles["TableHeader"]), Paragraph("<b>Architecture / Parameters</b>", styles["TableHeader"]), Paragraph("<b>Training Time</b>", styles["TableHeader"]), Paragraph("<b>Inference Latency</b>", styles["TableHeader"]), Paragraph("<b>Empirical Selection Rationale</b>", styles["TableHeader"])],
        [Paragraph("Logistic Regression", styles["TableCellBold"]), Paragraph("L2 penalty, C=1.0, liblinear solver", styles["TableCell"]), Paragraph("&lt; 0.5s", styles["TableCell"]), Paragraph("0.4 ms", styles["TableCell"]), Paragraph("Linear baseline; fails to capture non-linear cross-modal correlations.", styles["TableCell"])],
        [Paragraph("Support Vector Classifier", styles["TableCellBold"]), Paragraph("RBF kernel, C=10.0, gamma='scale'", styles["TableCell"]), Paragraph("4.2s", styles["TableCell"]), Paragraph("8.5 ms", styles["TableCell"]), Paragraph("Strong margin separation; poor scaling to large enterprise userbases.", styles["TableCell"])],
        [Paragraph("Multilayer Perceptron (MLP)", styles["TableCellBold"]), Paragraph("2 hidden layers (64, 32), ReLU, Adam", styles["TableCell"]), Paragraph("18.5s", styles["TableCell"]), Paragraph("3.2 ms", styles["TableCell"]), Paragraph("Expressive; vulnerable to tabular overfitting on small sample sizes.", styles["TableCell"])],
        [Paragraph("Gradient Boosting (GB-200-3)", styles["TableCellBold"]), Paragraph("200 estimators, max_depth=3, lr=0.05", styles["TableCell"]), Paragraph("12.1s", styles["TableCell"]), Paragraph("2.8 ms", styles["TableCell"]), Paragraph("High ROC-AUC (0.9013); resilient to missing telemetry indicators.", styles["TableCell"])],
        [Paragraph("<b>Random Forest (Champion)</b>", styles["TableCellBold"]), Paragraph("<b>100 trees, max_depth=12, Gini split</b>", styles["TableCell"]), Paragraph("<b>3.4s</b>", styles["TableCell"]), Paragraph("<b>1.9 ms</b>", styles["TableCell"]), Paragraph("<b>Champion model: 85.66% Acc, 0.9149 ROC-AUC, lowest inference jitter.</b>", styles["TableCellBold"])],
    ]
    base_table = Table(base_data, colWidths=[95, 105, 55, 65, 165])
    base_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('PADDING', (0,0), (-1,-1), 3.0),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT])
    ]))
    story.append(base_table)
    story.append(Spacer(1, 8))

    # Embed Figure 3.1
    fig31_path = r"d:\College\Semester 7\Graduation project\extracted_images\img_p58_0.png"
    if os.path.exists(fig31_path):
        story.append(Image(fig31_path, width=475, height=235))
        story.append(BookmarkFlowable("fig_3_1", page_tracker))
        story.append(Paragraph(
            "<b>Figure 3.1:</b> Dual-Gate Verification Workflow and Dynamic Linking Pipeline, separating deterministic DPAPI hardware attestation (Gate 1) "
            "from continuous 31-dimensional multimodal behavioral verification (Gate 2).",
            styles["FigureCaption"]
        ))
        story.append(Spacer(1, 6))

    story.append(Paragraph("Headless Verification REST API Specification", styles["SubSecHeading"]))
    story.append(Paragraph(
        "To embed H-BRIDGE into any banking platform, the service exposes standardized REST endpoints over TLS 1.3, documented in Table 3.5:",
        styles["Body"]
    ))

    story.append(BookmarkFlowable("tab_3_5", page_tracker))
    story.append(Paragraph("<b>Table 3.5:</b> Core REST API Verification Endpoints Specification", styles["TableCaption"]))

    api_data = [
        [Paragraph("<b>HTTP Method &amp; Route</b>", styles["TableHeader"]), Paragraph("<b>Auth Scope</b>", styles["TableHeader"]), Paragraph("<b>Payload Summary</b>", styles["TableHeader"]), Paragraph("<b>Target SLA Latency</b>", styles["TableHeader"])],
        [Paragraph("POST /api/v1/verify", styles["TableCellBold"]), Paragraph("Bearer JWT / API Key", styles["TableCell"]), Paragraph("Transaction details, raw BHS timings, host BDS metrics, signed token", styles["TableCell"]), Paragraph("&lt; 50 ms (p95)", styles["TableCellCenter"])],
        [Paragraph("POST /api/v1/enroll/device", styles["TableCellBold"]), Paragraph("User Enrolled Admin", styles["TableCell"]), Paragraph("Static hardware serials, SMBIOS UUID, Ed25519 public key", styles["TableCell"]), Paragraph("&lt; 150 ms (p95)", styles["TableCellCenter"])],
        [Paragraph("GET /api/v1/profiles/{user_id}", styles["TableCellBold"]), Paragraph("Admin / Auditor", styles["TableCell"]), Paragraph("Current adaptive baseline profile vectors, EWMA drift history", styles["TableCell"]), Paragraph("&lt; 20 ms (p95)", styles["TableCellCenter"])],
        [Paragraph("POST /api/v1/verify/otp", styles["TableCellBold"]), Paragraph("User In-Flight", styles["TableCell"]), Paragraph("Out-of-band OTP token for CONFIRM decision step-up challenge", styles["TableCell"]), Paragraph("&lt; 30 ms (p95)", styles["TableCellCenter"])],
    ]
    api_table = Table(api_data, colWidths=[130, 95, 175, 85])
    api_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('PADDING', (0,0), (-1,-1), 3.5),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT])
    ]))
    story.append(api_table)
    story.append(Spacer(1, 8))

    # Embed Figure 3.2
    fig32_path = r"d:\College\Semester 7\Graduation project\extracted_images\img_p62_0.png"
    if os.path.exists(fig32_path):
        story.append(Image(fig32_path, width=475, height=245))
        story.append(BookmarkFlowable("fig_3_2", page_tracker))
        story.append(Paragraph(
            "<b>Figure 3.2:</b> Adaptive Behavioral Profile Update and Drift Governance Architecture, employing bounded EWMA (&alpha; = 0.10) "
            "with administrative rollback safeguards to prevent adversarial template poisoning.",
            styles["FigureCaption"]
        ))
        story.append(Spacer(1, 6))

    # =========================================================================
    # 3.8 ETHICAL CONSIDERATIONS, FAIRNESS & GOVERNANCE
    # =========================================================================
    story.append(BookmarkFlowable("sec_3_8", page_tracker))
    story.append(Paragraph("3.8 Ethical Considerations, Fairness &amp; Governance", styles["SecHeading"]))
    story.append(Paragraph(
        "<b>User Dignity &amp; Privacy Preservation:</b> H-BRIDGE guarantees that security does not degenerate into pervasive workplace surveillance. "
        "The system executes verification strictly on transactional boundaries, completely abstains from reading typed textual inputs or clipboard buffers, "
        "and never transmits unencrypted hardware identifiers across public networks.",
        styles["Body"]
    ))
    story.append(Paragraph(
        "<b>Algorithmic Fairness &amp; Accessibility:</b> Users experiencing temporary physical fatigue, temporary hand injury, or permanent motor tremors "
        "must not suffer categorical financial disenfranchisement. In H-BRIDGE, atypical neuromotor inputs produce intermediate confidence scores that "
        "trigger the <code>CONFIRM</code> step-up challenge (out-of-band SMS or authenticator app OTP) rather than punitive hard rejection. "
        "Once confirmed via OTP, the user's authentic baseline is gradually adapted without penalizing accessibility.",
        styles["Body"]
    ))

    # =========================================================================
    # 3.9 CONCLUSION
    # =========================================================================
    story.append(BookmarkFlowable("sec_3_9", page_tracker))
    story.append(Paragraph("3.9 Conclusion", styles["SecHeading"]))
    story.append(Paragraph(
        "This chapter established the comprehensive dataset specifications, zero-knowledge ingestion protocols, and experimental requirements governing H-BRIDGE. "
        "By defining the authoritative 31-dimensional feature schema, establishing the Honest Sentinel missing-sensor policy, formalizing the headless REST API contracts, "
        "and validating privacy-preserving data governance, this chapter confirms the complete empirical and operational readiness of the dataset. "
        "These rigorous foundations prepare the architecture directly for model training, cross-validation benchmarking, and production deployment in Chapter 4.",
        styles["Body"]
    ))

    story.append(PageBreak())
    return story
