"""
report_chapter2.py
Chapter 2: Background, Literature Review & Datasets for the H-BRIDGE Graduation Project Report.
Strictly follows the "Research-based projects (AI experiments & datasets)" curriculum guideline,
incorporating theoretical background, machine learning foundations, comparative review tables,
dataset surveys, and gap identification from the research literature.
"""

import os
from reportlab.platypus import Paragraph, Spacer, Table, TableStyle, PageBreak, Image, HRFlowable
from reportlab.lib import colors
from report_styles import (
    PRIMARY, SECONDARY, ACCENT, TEXT_DARK, TEXT_MUTED, BORDER_COLOR, BG_LIGHT, BG_ALT,
    BOX_BG, BOX_BORDER, BookmarkFlowable
)

def build_chapter2(styles, page_tracker):
    story = []

    story.append(BookmarkFlowable("ch2_start", page_tracker))
    story.append(Paragraph("CHAPTER 2: BACKGROUND, LITERATURE REVIEW &amp; DATASETS", styles["ChapterHeading"]))
    story.append(Paragraph("Theoretical Foundations, Algorithmic Paradigms, Dataset Surveys, and Comparative Gap Analysis", styles["ChapterSub"]))
    story.append(HRFlowable(width="100%", thickness=1.5, color=PRIMARY, spaceAfter=14))

    # =========================================================================
    # 2.1 INTRODUCTION (SCOPE & ORGANIZATION)
    # =========================================================================
    story.append(BookmarkFlowable("sec_2_1", page_tracker))
    story.append(Paragraph("2.1 Introduction (Scope &amp; Organization)", styles["SecHeading"]))
    story.append(Paragraph(
        "This chapter establishes the theoretical foundations, algorithmic lineages, and empirical benchmarks relevant to continuous, "
        "transaction-bound verification. The scope of this review encompasses four interconnected disciplines: (1) behavioral human biometrics, "
        "specifically keystroke timing dynamics and pointer kinematics; (2) operating system and hardware endpoint telemetry, spanning microarchitectural "
        "fingerprinting and cryptographic attestation; (3) machine learning classification paradigms, focusing on ensemble decision trees and feature-level "
        "multimodal fusion; and (4) privacy-preserving architectures that decouple behavioral patterns from semantic transaction content.",
        styles["Body"]
    ))
    story.append(Paragraph(
        "The chapter is structured as follows: Section 2.2 reviews theoretical background in machine learning and neuromotor biometrics; Section 2.3 "
        "examines related algorithms and their relative trade-offs; Section 2.4 analyzes task-specific pointer kinematics and hardware root of trust; "
        "Section 2.5 evaluates public benchmark datasets; Section 2.6 formalizes evaluation metrics; Section 2.7 delivers a systematic comparative "
        "review table; Section 2.8 articulates the identified research gaps; Section 2.9 summarizes tools and compute resources; and Section 2.10 concludes.",
        styles["Body"]
    ))

    # =========================================================================
    # 2.2 THEORETICAL BACKGROUND
    # =========================================================================
    story.append(BookmarkFlowable("sec_2_2", page_tracker))
    story.append(Paragraph("2.2 Theoretical Background", styles["SecHeading"]))
    story.append(Paragraph("Machine-Learning Concepts &amp; Classification Paradigms", styles["SubSecHeading"]))
    story.append(Paragraph(
        "Supervised machine learning algorithms map an input feature vector <i>x &isin; &reals;<sup>d</sup></i> to a discrete class label <i>y &isin; {0, 1}</i>, "
        "where <i>y = 0</i> represents a legitimate user transaction and <i>y = 1</i> denotes an impostor, compromised workstation, or automated bot. "
        "In behavioral biometrics and anomaly detection, tabular feature representations are predominant. Tree-based ensemble learning paradigms are "
        "especially well-suited for tabular telemetry data due to their invariance to monotonic feature scaling, resilience against multicollinearity, "
        "and superior sample efficiency compared to deep neural architectures [23]:",
        styles["Body"]
    ))
    story.append(Paragraph(
        "• <b>Random Forest (RF):</b> Constructs an ensemble of decorrelated decision trees using bagging (bootstrap aggregation) and random feature "
        "sub-spacing. By averaging the class probabilities of <i>B</i> trees, <i>f(x) = (1/B) &sum; T<sub>b</sub>(x)</i>, Random Forests achieve low variance "
        "and exceptional stability against outlier spikes common in human typing intervals [23].",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "• <b>Gradient Boosted Decision Trees (GBDT):</b> Trains trees sequentially, with each successive tree fitting the pseudo-residuals (negative gradient "
        "of the loss function) of the preceding ensemble. Advanced implementations such as <b>XGBoost</b> and <b>LightGBM</b> introduce second-order Taylor "
        "expansions, tree pruning, and histogram-based binning to optimize classification boundaries in high-dimensional feature spaces.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "• <b>Multilayer Perceptrons (MLP) &amp; Deep Networks:</b> Fully connected feedforward architectures with non-linear activation functions (ReLU, GELU). "
        "While highly expressive, deep architectures require extensive parameter tuning and larger sample sizes to prevent overfitting on tabular biometric vectors.",
        styles["Bullet"]
    ))

    story.append(Paragraph("Behavioral Human Signatures (BHS): Cognitive Neuromuscular Kinematics", styles["SubSecHeading"]))
    story.append(Paragraph(
        "Human interaction with computer peripherals is governed by established neuromotor and cognitive principles. When a user types or manipulates a mouse, "
        "their actions reflect internalized motor programs stored in the cerebellum and motor cortex. <b>Keystroke Dynamics</b> quantifies two fundamental "
        "temporal primitives: (1) <i>Dwell Time (Hold Time)</i>, defined as the duration between key depression and release, <i>t<sub>dwell</sub> = t<sub>keyup</sub> - t<sub>keydown</sub></i>; "
        "and (2) <i>Flight Time (Latency)</i>, defined as the transition interval between sequential keypresses, <i>t<sub>flight</sub> = t<sub>keydown, i+1</sub> - t<sub>keyup, i</sub></i> [6, 14]. "
        "Digraph and trigraph latencies exhibit strong intra-user consistency, reflecting muscle memory for common lexical or numerical transitions.",
        styles["Body"]
    ))
    story.append(Paragraph(
        "Concurrently, <b>Mouse Dynamics</b> quantifies spatial trajectory kinematics [8, 12]. Governed by Fitts' Law and the Minimum Jerk Principle of biological "
        "motor control, voluntary limb movements maximize kinematic smoothness, minimizing the third time derivative of position: "
        "<i>Jerk = &int; (d<sup>3</sup>x/dt<sup>3</sup>)<sup>2</sup> dt</i>. Automated software bots and scripted malware generate straight-line or step-function "
        "displacements that exhibit unnatural jerk discontinuities, enabling robust statistical discrimination [12].",
        styles["Body"]
    ))

    story.append(Paragraph("Behavioral Device Signatures (BDS): Endpoint Telemetry &amp; Attestation", styles["SubSecHeading"]))
    story.append(Paragraph(
        "In parallel with biological traits, computing devices possess unique physical and operational signatures. Modern operating systems continuously expose "
        "performance metrics via kernel counters (Windows Management Instrumentation / CIM in Windows, <code>/proc</code> in Linux). Dynamic performance "
        "indicators—such as CPU utilization, thread dispatch contention, processor interrupt rates, and memory commit charges—reflect host workload states [1, 4, 5]. "
        "When an automated script or background bot executes, it alters thread contention and memory churn, deviating from legitimate user baselines.",
        styles["Body"]
    ))
    story.append(Paragraph(
        "To prevent silicon spoofing, deterministic endpoint attestation anchors device identity using asymmetric cryptography (Ed25519) combined with "
        "immutable hardware properties (SMBIOS UUID, motherboard serial, CPU family, TPM 2.0 endorsement keys) [21, 22].",
        styles["Body"]
    ))

    # =========================================================================
    # 2.3 RELATED METHODS & ALGORITHMS
    # =========================================================================
    story.append(BookmarkFlowable("sec_2_3", page_tracker))
    story.append(Paragraph("2.3 Related Methods &amp; Algorithms", styles["SecHeading"]))
    story.append(Paragraph(
        "Extensive research has evaluated diverse algorithmic frameworks for behavioral biometric verification and device anomaly detection. "
        "Table 2.1 summarizes the major algorithmic families, their operational mechanisms, and their relative trade-offs:",
        styles["Body"]
    ))

    story.append(BookmarkFlowable("tab_2_1", page_tracker))
    story.append(Paragraph("<b>Table 2.1:</b> Comparative Analysis of Authentication Modalities in Prior Art", styles["TableCaption"]))

    mod_data = [
        [Paragraph("<b>Modality / Approach</b>", styles["TableHeader"]), Paragraph("<b>Key Algorithms</b>", styles["TableHeader"]), Paragraph("<b>Strengths</b>", styles["TableHeader"]), Paragraph("<b>Weaknesses &amp; Vulnerabilities</b>", styles["TableHeader"])],
        [Paragraph("Static Credentials &amp; MFA", styles["TableCellBold"]), Paragraph("Passcodes, SMS OTP, FIDO2 / WebAuthn [20]", styles["TableCell"]), Paragraph("Deterministic verification; universal industry support.", styles["TableCell"]), Paragraph("Point-in-time only; vulnerable to SIM swap, phishing, and post-login session hijack.", styles["TableCell"])],
        [Paragraph("Keystroke Dynamics (Unimodal)", styles["TableCellBold"]), Paragraph("Manhattan Distance, SVM, Random Forest [6, 14]", styles["TableCell"]), Paragraph("Continuous user verification; passive background collection.", styles["TableCell"]), Paragraph("High False Rejection Rate (FRR &gt; 15%) due to user fatigue, mood, and keyboard switching.", styles["TableCell"])],
        [Paragraph("Mouse Dynamics (Unimodal)", styles["TableCellBold"]), Paragraph("Hidden Markov Models, CNNs, Random Forest [8, 12]", styles["TableCell"]), Paragraph("Smooth trajectory analysis; detects automated cursor bots.", styles["TableCell"]), Paragraph("Requires extensive movement trails (10–30s); high latency unsuitable for quick payments.", styles["TableCell"])],
        [Paragraph("Browser / Silicon Fingerprinting", styles["TableCellBold"]), Paragraph("Canvas hashing, AudioContext, WebGL, SMBIOS [4, 5]", styles["TableCell"]), Paragraph("Hardware-level binding; zero human intervention.", styles["TableCell"]), Paragraph("Completely oblivious to human operator; vulnerable to anti-detect browsers and session relay.", styles["TableCell"])],
        [Paragraph("<b>H-BRIDGE Multimodal Fusion (This Work)</b>", styles["TableCellBold"]), Paragraph("Dual-Gate: Ed25519 Attestation + 31-dim RF Fusion", styles["TableCell"]), Paragraph("0.0% FAR on device; 28.88% FAR reduction on behavior; sub-50ms latency; Zero-Knowledge privacy.", styles["TableCell"]), Paragraph("Requires enrolled desktop/workstation baseline profile.", styles["TableCell"])],
    ]
    mod_table = Table(mod_data, colWidths=[105, 115, 125, 140])
    mod_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('PADDING', (0,0), (-1,-1), 3.5),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT])
    ]))
    story.append(mod_table)
    story.append(Spacer(1, 8))

    # =========================================================================
    # 2.4 TASK-SPECIFIC BACKGROUND
    # =========================================================================
    story.append(BookmarkFlowable("sec_2_4", page_tracker))
    story.append(Paragraph("2.4 Task-Specific Background", styles["SecHeading"]))
    story.append(Paragraph("Kinematic Feature Extraction from Raw Pointer Events", styles["SubSecHeading"]))
    story.append(Paragraph(
        "During a transactional data-entry sequence, pointer interactions generate a sequence of raw motion packets <i>(x<sub>i</sub>, y<sub>i</sub>, t<sub>i</sub>)</i>. "
        "To transform these discrete samples into an invariant biometric representation, H-BRIDGE computes temporal derivatives across overlapping sliding windows: "
        "tangential velocity <i>v<sub>i</sub> = &Delta;s<sub>i</sub> / &Delta;t<sub>i</sub></i>, acceleration <i>a<sub>i</sub> = &Delta;v<sub>i</sub> / &Delta;t<sub>i</sub></i>, "
        "and angular velocity <i>&omega;<sub>i</sub> = &Delta;&theta;<sub>i</sub> / &Delta;t<sub>i</sub></i>. Spatial curvature is computed as the ratio of chord distance "
        "to cumulative arc length, capturing individual hesitation patterns during target approach.",
        styles["Body"]
    ))
    story.append(Paragraph("Cryptographic Hardware Attestation &amp; Windows DPAPI", styles["SubSecHeading"]))
    story.append(Paragraph(
        "To enforce Gate 1 deterministic endpoint verification, H-BRIDGE implements a native background agent utilizing the Microsoft Windows Data "
        "Protection API (DPAPI). When an enterprise workstation is enrolled, the agent generates an asymmetric <b>Ed25519</b> keypair (RFC 8032 [29]). "
        "The 32-byte private key is encrypted via <code>CryptProtectData</code> using the machine-bound Master Key sealed by the OS kernel and TPM 2.0. "
        "During transaction execution, the agent queries static hardware serials via WMI/CIM (Win32_ComputerSystemProduct, Win32_BaseBoard) and signs "
        "a cryptographic challenge containing a single-use server nonce and the transaction SHA-256 digest (<code>tx_digest</code>), guaranteeing tamper-proof dynamic linking.",
        styles["Body"]
    ))

    # =========================================================================
    # 2.5 AVAILABLE DATASETS & BENCHMARKS
    # =========================================================================
    story.append(BookmarkFlowable("sec_2_5", page_tracker))
    story.append(Paragraph("2.5 Available Datasets &amp; Benchmarks", styles["SecHeading"]))
    story.append(Paragraph(
        "Evaluating behavioral biometrics and host telemetry requires realistic, rigorously collected corpora. Prior academic literature features several notable candidate datasets:",
        styles["Body"]
    ))
    story.append(Paragraph(
        "• <b>CMU Keystroke Benchmark (Killourhy &amp; Maxion [14]):</b> 51 subjects typing a fixed password string (.enterpw) across 8 sessions (400 repetitions per user). "
        "While authoritative, it evaluates static password entry rather than continuous transactional data entry.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "• <b>Clarkson II Keystroke Dataset:</b> Unconstrained typing from 39 users over several months. Highly realistic, but lacks concurrent pointing device interactions.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "• <b>Balabit Mouse Dynamics Challenge:</b> 10 users executing unconstrained mouse navigation. Evaluates general browsing rather than focused payment form completion.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "• <b>Mendeley Behaviour Biometrics Dataset (2021) [25]:</b> 88 human subjects completing realistic financial data-entry tasks (credit card numbers, "
        "expiration dates, and cardholder names) across 1,760 total transaction sessions. This corpus was selected as the authoritative BHS benchmark for H-BRIDGE "
        "because its data-entry workflow perfectly replicates online banking payment interfaces.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "• <b>Host Operating System Telemetry Dataset:</b> A collected enterprise corpus of 29,432 samples capturing high-frequency Windows kernel performance counters "
        "across normal user operation and synthetic workload stress anomalies.",
        styles["Bullet"]
    ))

    # Embed Figure 2.2 Image
    fig22_path = r"d:\College\Semester 7\Graduation project\extracted_images\img_p32_0.png"
    if os.path.exists(fig22_path):
        story.append(Spacer(1, 4))
        story.append(Image(fig22_path, width=475, height=235))
        story.append(BookmarkFlowable("fig_2_2", page_tracker))
        story.append(Paragraph(
            "<b>Figure 2.2:</b> Unified 31-Dimensional Multimodal Feature Vector Architecture (<i>X<sub>hybrid</sub> &isin; &reals;<sup>31</sup></i>), "
            "concatenating 23 Behavioral Human Signature (BHS) timing features with 8 Behavioral Device Signature (BDS) host telemetry counters.",
            styles["FigureCaption"]
        ))
        story.append(Spacer(1, 6))

    # =========================================================================
    # 2.6 EVALUATION METRICS & PROTOCOLS
    # =========================================================================
    story.append(BookmarkFlowable("sec_2_6", page_tracker))
    story.append(Paragraph("2.6 Evaluation Metrics &amp; Protocols", styles["SecHeading"]))
    story.append(Paragraph(
        "Biometric verification systems are evaluated using specialized statistical metrics defined by ISO/IEC 19795:",
        styles["Body"]
    ))
    story.append(Paragraph(
        "• <b>False Acceptance Rate (FAR):</b> The proportion of unauthorized impostor attempts incorrectly classified as the genuine account owner: "
        "<i>FAR = FP / (FP + TN)</i>. In banking, minimizing FAR is vital to prevent unauthorized fund exfiltration.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "• <b>False Rejection Rate (FRR):</b> The proportion of genuine user transactions incorrectly rejected or challenged: "
        "<i>FRR = FN / (TP + FN)</i>. Minimizing FRR preserves customer satisfaction and transaction completion rates.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "• <b>Equal Error Rate (EER):</b> The empirical operating threshold where FAR equals FRR. Lower EER indicates superior intrinsic discriminability.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "• <b>Receiver Operating Characteristic (ROC-AUC):</b> The area under the curve plotting True Positive Rate against False Positive Rate across all decision thresholds.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "<b>Cross-Validation Protocol:</b> To prevent statistical data leakage, H-BRIDGE enforces <b>5-fold user-stratified GroupKFold cross-validation</b>. "
        "All sessions belonging to a given participant are strictly confined to either the training partition or the evaluation partition, ensuring that models "
        "are evaluated on unseen human subjects.",
        styles["Body"]
    ))

    # =========================================================================
    # 2.7 RELATED WORK: COMPARATIVE REVIEW
    # =========================================================================
    story.append(BookmarkFlowable("sec_2_7", page_tracker))
    story.append(Paragraph("2.7 Related Work: Comparative Systematic Review", styles["SecHeading"]))
    story.append(Paragraph(
        "Table 2.2 delivers a systematic comparative analysis contrasting H-BRIDGE with prominent academic studies and commercial identity platforms:",
        styles["Body"]
    ))

    story.append(BookmarkFlowable("tab_2_2", page_tracker))
    story.append(Paragraph("<b>Table 2.2:</b> Systematic Comparison of Related Works vs. H-BRIDGE Framework", styles["TableCaption"]))

    rel_data = [
        [Paragraph("<b>Study / Platform</b>", styles["TableHeader"]), Paragraph("<b>Human (BHS)</b>", styles["TableHeader"]), Paragraph("<b>Device (BDS)</b>", styles["TableHeader"]), Paragraph("<b>Fusion Paradigm</b>", styles["TableHeader"]), Paragraph("<b>Privacy Design</b>", styles["TableHeader"]), Paragraph("<b>Live Deployment</b>", styles["TableHeader"])],
        [Paragraph("Roth et al. [6], Killourhy [14]", styles["TableCellBold"]), Paragraph("Yes (Keystroke timing)", styles["TableCell"]), Paragraph("No (Ignored)", styles["TableCell"]), Paragraph("None (Unimodal)", styles["TableCell"]), Paragraph("Vulnerable (Text logged)", styles["TableCell"]), Paragraph("Offline static corpus", styles["TableCell"])],
        [Paragraph("Gamboa [8], Shen [12]", styles["TableCellBold"]), Paragraph("Yes (Mouse dynamics)", styles["TableCell"]), Paragraph("No (Ignored)", styles["TableCell"]), Paragraph("None (Unimodal)", styles["TableCell"]), Paragraph("High (Kinematic only)", styles["TableCell"]), Paragraph("Offline benchmark", styles["TableCell"])],
        [Paragraph("Laor [4], Botvinnik [5]", styles["TableCellBold"]), Paragraph("No (Unaware of user)", styles["TableCell"]), Paragraph("Yes (GPU / Power)", styles["TableCell"]), Paragraph("None (Silicon only)", styles["TableCell"]), Paragraph("N/A (Hardware only)", styles["TableCell"]), Paragraph("Experimental probes", styles["TableCell"])],
        [Paragraph("Legg et al. [3], Pannell [2]", styles["TableCellBold"]), Paragraph("Partly (Command logs)", styles["TableCell"]), Paragraph("Partly (Host ID)", styles["TableCell"]), Paragraph("Score weighting heuristic", styles["TableCell"]), Paragraph("Low (Audit logs)", styles["TableCell"]), Paragraph("Synthetic enterprise logs", styles["TableCell"])],
        [Paragraph("Commercial Platforms (BioCatch, BehavioSec)", styles["TableCellBold"]), Paragraph("Yes (Proprietary)", styles["TableCell"]), Paragraph("Partly (Cookies, IP)", styles["TableCell"]), Paragraph("Proprietary risk scoring", styles["TableCell"]), Paragraph("Proprietary cloud logging", styles["TableCell"]), Paragraph("Enterprise closed cloud", styles["TableCell"])],
        [Paragraph("<b>H-BRIDGE (This Research)</b>", styles["TableCellBold"]), Paragraph("<b>Yes (23 BHS timing features)</b>", styles["TableCell"]), Paragraph("<b>Yes (8 BDS host counters + Gate 1)</b>", styles["TableCell"]), Paragraph("<b>Feature-Level (31-dim RF Concatenation)</b>", styles["TableCell"]), Paragraph("<b>Zero-Knowledge (No text/content captured)</b>", styles["TableCell"]), Paragraph("<b>Production Banking Ledger + Headless API</b>", styles["TableCell"])],
    ]
    rel_table = Table(rel_data, colWidths=[95, 80, 75, 80, 80, 75])
    rel_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('PADDING', (0,0), (-1,-1), 3.0),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT])
    ]))
    story.append(rel_table)
    story.append(Spacer(1, 8))

    # =========================================================================
    # 2.8 GAPS, OPEN PROBLEMS, AND RESEARCH OPPORTUNITIES
    # =========================================================================
    story.append(BookmarkFlowable("sec_2_8", page_tracker))
    story.append(Paragraph("2.8 Gaps, Open Problems, and Research Opportunities", styles["SecHeading"]))
    story.append(Paragraph(
        "A rigorous synthesis of the reviewed literature reveals five critical research gaps:",
        styles["Body"]
    ))
    story.append(Paragraph(
        "1. <b>Modality Siloing:</b> Academic studies examine human behavioral biometrics and hardware endpoint fingerprinting as isolated, non-communicating silos. "
        "No prior open-source work investigates early feature-level concatenation of neuromuscular timing with dynamic host operating-system counters.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "2. <b>The Session–Transaction Identity Gap:</b> Traditional MFA engines verify user identity exclusively at initial login, leaving in-flight transaction "
        "execution completely undefended against session hijacking, physical desk takeovers, and token-replay attacks.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "3. <b>Privacy Invasiveness &amp; Text Keylogging:</b> Prior keystroke verification prototypes routinely record ASCII character codes, exposing sensitive "
        "passwords and account details to security breaches and violating GDPR Privacy by Design principles.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "4. <b>Fragility to Missing Telemetry:</b> Existing multimodal architectures collapse when an endpoint sensor is missing or unmeasured. A principled policy "
        "is required to handle missing physical counters without corrupting model inference.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "5. <b>Latency &amp; Embeddability Barriers:</b> Heavy deep neural networks and complex graph models exhibit inference latencies of 500–2,000ms, making them "
        "unviable for high-speed financial transaction processing where latency budgets are strictly capped at 100ms.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "<b>H-BRIDGE Resolution:</b> H-BRIDGE addresses all five gaps by combining deterministic DPAPI Ed25519 hardware attestation (Gate 1) with a lightweight, "
        "sub-50ms 31-dimensional feature-level fusion ensemble (Gate 2), protected by strict Zero-Knowledge privacy decoupling and an Honest Sentinel imputation policy.",
        styles["Body"]
    ))

    # =========================================================================
    # 2.9 REQUIRED TOOLS, SKILLS, AND RESOURCES
    # =========================================================================
    story.append(BookmarkFlowable("sec_2_9", page_tracker))
    story.append(Paragraph("2.9 Required Tools, Skills, and Resources", styles["SecHeading"]))
    story.append(Paragraph(
        "The implementation and evaluation of H-BRIDGE leverage industry-standard, reproducible tools:",
        styles["Body"]
    ))
    story.append(Paragraph(
        "• <b>Machine Learning &amp; Analytics:</b> Python 3.12, scikit-learn 1.4 (RandomForestClassifier, RobustScaler, GroupKFold), XGBoost, LightGBM, NumPy, Pandas, SciPy.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "• <b>Cryptographic &amp; Systems Engineering:</b> PyCryptodome, cryptography (Ed25519, RFC 8032), Windows DPAPI, WMI / Common Information Model (CIM).",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "• <b>Backend &amp; Ledger Architecture:</b> FastAPI, Uvicorn (ASGI), Pydantic v2, SQLAlchemy, SQLite WAL mode with atomic double-entry transaction semantics.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "• <b>Hardware Environment &amp; Reproducibility:</b> 8-core x86_64 CPU, 16 GB DDR4 RAM, Windows 11 / Ubuntu 22.04 LTS. All experiments utilize fixed random seeds (seed=42) "
        "and deterministic cross-validation splits to ensure 100% scientific reproducibility.",
        styles["Bullet"]
    ))

    # =========================================================================
    # 2.10 CONCLUSION
    # =========================================================================
    story.append(BookmarkFlowable("sec_2_10", page_tracker))
    story.append(Paragraph("2.10 Conclusion", styles["SecHeading"]))
    story.append(Paragraph(
        "This chapter synthesized the theoretical foundations of behavioral biometrics, machine learning classification, and hardware attestation. "
        "It identified five structural gaps in prior art—most notably modality siloing, privacy invasiveness, and the session–transaction identity gap. "
        "These findings establish the empirical justification for the H-BRIDGE Dual-Gate framework. Chapter 3 formalizes the dataset collection protocols, "
        "defines the authoritative 31-dimensional feature schema, details the Zero-Knowledge privacy architecture, and establishes experimental requirements.",
        styles["Body"]
    ))

    story.append(PageBreak())
    return story
