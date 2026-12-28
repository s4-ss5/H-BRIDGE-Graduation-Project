"""
report_chapter1.py
Chapter 1: Introduction for the H-BRIDGE Graduation Project Report.
Strictly follows the "Research-based projects (AI experiments & datasets)" curriculum guideline,
incorporating complete text, tables, figures, embeddability patterns, and zero-knowledge privacy guarantees.
"""

from reportlab.platypus import Paragraph, Spacer, Table, TableStyle, PageBreak, HRFlowable
from reportlab.lib import colors
from report_styles import (
    PRIMARY, SECONDARY, ACCENT, TEXT_DARK, TEXT_MUTED, BORDER_COLOR, BG_LIGHT, BG_ALT,
    BOX_BG, BOX_BORDER, BookmarkFlowable
)

def build_chapter1(styles, page_tracker):
    story = []

    story.append(BookmarkFlowable("ch1_start", page_tracker))
    story.append(Paragraph("CHAPTER 1: INTRODUCTION", styles["ChapterHeading"]))
    story.append(Paragraph("A Hybrid Behavioral Device and Human Signature (BDS-BHS) Framework for Transaction-Based User Verification", styles["ChapterSub"]))
    story.append(HRFlowable(width="100%", thickness=1.5, color=PRIMARY, spaceAfter=14))

    # =========================================================================
    # 1.1 INTRODUCTION
    # =========================================================================
    story.append(BookmarkFlowable("sec_1_1", page_tracker))
    story.append(Paragraph("1.1 Introduction", styles["SecHeading"]))
    story.append(Paragraph(
        "Digital services now handle the world's most sensitive transactional activities, including high-value financial payments, "
        "cross-border wire transfers, corporate treasury allocations, and administrative core-banking account modifications. "
        "Conventional authentication mechanisms—such as alphanumeric passwords, session cookies, SMS-delivered One-Time Passcodes (OTPs), "
        "and mobile push authenticators—suffer from an architectural limitation: they confirm only that valid credentials were "
        "presented at the initial login boundary. Crucially, traditional security paradigms fail to verify that the legitimate account owner "
        "is the physical human entity actively operating the workstation keyboard and mouse at the exact instant an irreversible financial "
        "transaction is committed.",
        styles["Body"]
    ))
    story.append(Paragraph(
        "This research resolves this persistent vulnerability by designing, engineering, and empirically evaluating <b>H-BRIDGE</b>: "
        "an autonomous, transaction-triggered verification framework that unifies two complementary streams of physical and biological evidence:",
        styles["Body"]
    ))
    story.append(Paragraph(
        "• <b>Behavioral Human Signatures (BHS):</b> Captures the fine-grained neuromotor and cognitive habits of the individual operating "
        "the interface during data entry, measuring millisecond-level keystroke timing intervals (such as key hold durations and transition "
        "flight latencies) alongside continuous mouse cursor kinematics (velocity distributions, spatial curvature, and path acceleration).",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "• <b>Behavioral Device Signatures (BDS):</b> Establishes a deterministic and behavioral profile of the physical endpoint, combining "
        "tamper-resistant hardware roots of trust (SMBIOS UUID, motherboard serial, CPU stepping, and TPM attestation) with dynamic operating "
        "system workload telemetry (processor thread contention, memory commit ratio, and system context switches).",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "Unlike invasive surveillance technologies that conduct perpetual background monitoring—introducing unacceptable computational "
        "overheads and severe privacy liabilities—H-BRIDGE enforces <i>transaction-triggered verification</i>. The cryptographic and "
        "machine learning verification pipelines execute exclusively when an authenticated user initiates an explicit transaction. "
        "This transactional design enforces maximal zero-trust assurance at the precise moment of financial exposure while maintaining "
        "zero operational overhead during passive navigation.",
        styles["Body"]
    ))

    # =========================================================================
    # 1.2 CONTEXT AND MOTIVATION
    # =========================================================================
    story.append(BookmarkFlowable("sec_1_2", page_tracker))
    story.append(Paragraph("1.2 Context and Motivation", styles["SecHeading"]))
    story.append(Paragraph("Academic and Technical Motivation", styles["SubSecHeading"]))
    story.append(Paragraph(
        "In academic literature, human behavioral biometrics and hardware endpoint identification have historically developed along "
        "completely disjoint research tracks. Behavioral biometrics researchers have demonstrated that typing rhythms and pointer dynamics "
        "can identify individuals with substantial statistical accuracy. Concurrently, computer systems and security researchers have "
        "proved that physical computers exhibit distinctive silicon fingerprints via clock drift, GPU execution variances, and hardware counters. "
        "However, evaluating either modality in isolation introduces critical structural failure modes:",
        styles["Body"]
    ))
    story.append(Paragraph(
        "1. <b>Behavioral Biometrics (BHS) Limitations:</b> Human interaction patterns naturally exhibit high intra-user variance. Typing rhythms "
        "and motor movements fluctuate under physical fatigue, psychological stress, environmental distractions, task urgency, or changing physical "
        "peripherals. Consequently, relying exclusively on behavioral biometrics produces unacceptably high False Rejection Rates (FRR &ge; 15%) "
        "or forces classifiers to adopt dangerously loose decision boundaries.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "2. <b>Device Fingerprinting (BDS) Limitations:</b> Endpoint telemetry can deterministically confirm that a transaction request originated "
        "from an authorized, registered motherboard and operating system. However, hardware is completely oblivious to the person operating it. "
        "If an authorized user leaves their workstation unlocked in an enterprise or banking back-office, an internal impostor or unauthorized third "
        "party can execute fraudulent transfers from the trusted hardware without triggering a single device alarm.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "Because neither modality provides complete identity certainty in isolation, H-BRIDGE investigates whether early feature-level fusion "
        "of biological timing vectors with endpoint operating telemetry can create a symbiotic verification boundary where hardware certainty "
        "anchors biological drift, and behavioral analysis detects unauthorized physical workstation takeovers.",
        styles["Body"]
    ))

    story.append(Paragraph("Practical and Industry Motivation", styles["SubSecHeading"]))
    story.append(Paragraph(
        "In the commercial financial sector, Account Takeover (ATO), session hijacking, and automated transactional fraud represent an existential "
        "threat. The 2026 Javelin Strategy &amp; Research Identity Fraud Study reported that account takeover remained the costliest category of "
        "identity fraud, generating over $15 billion in annual losses across six million consumers—an 18% surge over the preceding year. Concurrently, "
        "the Federal Bureau of Investigation (FBI) Internet Crime Complaint Center (IC3) recorded $20.877 billion in reported cybercrime losses, with "
        "cyber-enabled financial fraud representing 85% of incidents. Furthermore, commercial threat intelligence (Signifyd, 2026) revealed a 78% "
        "year-over-year surge in automated credential-stuffing and post-authentication takeover attacks.",
        styles["Body"]
    ))
    story.append(Paragraph(
        "Modern regulatory frameworks—most notably the European Banking Authority (EBA) Revised Payment Services Directive (PSD2 RTS Article 5) and "
        "NIST SP 800-63B—strictly mandate <i>Dynamic Linking</i>, requiring payment transactions to be uniquely bound to the specific transaction "
        "amount and beneficiary account. Existing commercial Risk-Based Authentication (RBA) engines rely almost entirely on superficial, easily "
        "spoofed attributes: source IP addresses, geo-location lookups, and browser User-Agent strings. Modern Infostealer malware (such as RedLine, "
        "Racoon, and Lumma) routinely bypass these checks by exfiltrating active session tokens and replaying them through residential proxy networks.",
        styles["Body"]
    ))

    # =========================================================================
    # 1.3 PROBLEM DESCRIPTION / PROBLEM STATEMENT
    # =========================================================================
    story.append(BookmarkFlowable("sec_1_3", page_tracker))
    story.append(Paragraph("1.3 Problem Description / Problem Statement", styles["SecHeading"]))
    story.append(Paragraph(
        "The core research problem addressed by this thesis is <b>the critical identity gap between initial session authentication and continuous "
        "transaction execution</b>. Conventional security architectures authenticate the user at session ingress (t = 0), generating a bearer session "
        "token (JWT or cookie). From that point forward, the server assumes that any subsequent transaction submitted with that token is authorized, "
        "creating three severe attack vectors:",
        styles["Body"]
    ))
    story.append(Paragraph(
        "• <b>Physical Session Takeover:</b> An authorized workstation user steps away from their desk; an unauthorized coworker or physical intruder "
        "submits a fraudulent transfer over the active session.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "• <b>Man-in-the-Browser &amp; Token Replay:</b> Malware exfiltrates session tokens from browser memory, replaying them from an external adversary "
        "device to execute unauthorized wires.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "• <b>Automated Bot Injection:</b> Headless browser automation scripts (Puppeteer, Selenium) inject programmatic transfers into legitimate sessions.",
        styles["Bullet"]
    ))

    story.append(BookmarkFlowable("fig_1_1", page_tracker))
    story.append(Paragraph(
        "<b>Figure 1.1:</b> The Critical Identity Gap in Endpoint Transaction Verification. While login-time MFA validates initial credential "
        "possession, the entire transaction lifecycle remains vulnerable to session hijacking, token replay, and unauthorized physical desk takeover.",
        styles["FigureCaption"]
    ))

    # =========================================================================
    # 1.4 IMPORTANCE OF THE PROBLEM
    # =========================================================================
    story.append(BookmarkFlowable("sec_1_4", page_tracker))
    story.append(Paragraph("1.4 Importance of the Problem", styles["SecHeading"]))
    story.append(Paragraph(
        "Resolving the post-authentication identity gap yields transformative benefits across three primary domains:",
        styles["Body"]
    ))
    story.append(Paragraph(
        "1. <b>Academic Importance:</b> It bridges the historical gap between human neuromuscular kinematic theory and systems security engineering. "
        "By defining a formal 31-dimensional multimodal feature space (<i>X<sub>hybrid</sub> &isin; &reals;<sup>31</sup></i>) that mathematically aligns "
        "biological timing distributions with dynamic hardware moments, this work establishes a reproducible benchmark for multimodal fusion in fraud research.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "2. <b>Industrial &amp; Financial Importance:</b> Financial institutions can prevent unauthorized wire transfers and account takeovers in real time "
        "without degrading user experience. By operating transparently under typical conditions and escalating to Step-Up OTP only in ambiguous cases, "
        "H-BRIDGE eliminates payment friction while ensuring full regulatory compliance with PSD2 RTS Article 5 dynamic linking mandates.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "3. <b>Societal &amp; Privacy Importance:</b> In an era of pervasive digital surveillance, H-BRIDGE proves that enterprise-grade security does "
        "not require intrusive surveillance. By implementing an uncompromising Zero-Knowledge telemetry architecture, the system guarantees that personal "
        "privacy and financial integrity coexist harmoniously.",
        styles["Bullet"]
    ))

    # =========================================================================
    # 1.5 PROPOSED SOLUTION / RESEARCH APPROACH
    # =========================================================================
    story.append(BookmarkFlowable("sec_1_5", page_tracker))
    story.append(Paragraph("1.5 Proposed Solution / Research Approach", styles["SecHeading"]))
    story.append(Paragraph(
        "To resolve the identity gap, this thesis introduces the <b>H-BRIDGE Dual-Gate Verification Architecture</b>. The system enforces a strict "
        "separation between deterministic machine identification and probabilistic behavioral verification:",
        styles["Body"]
    ))
    story.append(Paragraph(
        "• <b>Gate 1 (Deterministic Endpoint Attestation):</b> Evaluates immutable hardware identifiers (SMBIOS UUID, motherboard serial, CPU stepping) "
        "combined with an asymmetric Ed25519 cryptographic key sealed in the Windows Data Protection API (DPAPI). If an unregistered device submits a "
        "request, Gate 1 triggers an immediate, deterministic hard rejection (0.0% False Acceptance Rate), preventing token replay attacks completely.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "• <b>Gate 2 (Probabilistic Behavioral Verification):</b> If the device passes Gate 1, Gate 2 constructs a unified 31-dimensional feature vector "
        "combining 23 BHS keystroke/mouse timing indicators with 8 BDS operating system workload telemetry features. A calibrated Random Forest ensemble "
        "evaluates the vector against the enrolled user baseline, outputting a verification confidence score.",
        styles["Bullet"]
    ))

    # CALLOUT BOX 1: EMBEDDABILITY INTO ANY EXTERNAL SYSTEM
    story.append(Spacer(1, 4))
    embed_box_content = [
        [Paragraph("<b>ARCHITECTURAL EMBEDDABILITY: HEADLESS INTEGRATION INTO ANY SYSTEM</b>", styles["CalloutHeader"])],
        [Paragraph(
            "A primary engineering contribution of H-BRIDGE is its <b>universal headless architecture</b>. The core verification engine is completely "
            "decoupled from the reference banking frontend, operating as an autonomous, high-throughput verification oracle that can be embedded into "
            "ANY external digital ecosystem—including commercial core banking platforms (Temenos, Finacle), payment gateways (Stripe, Adyen), corporate "
            "ERP networks (SAP, Oracle), and high-security defense or healthcare portals. Integration is achieved via three standardized deployment models:<br/>"
            "1. <b>Headless REST API:</b> Any external backend can query <code>POST /api/v1/verify</code> synchronously over mutual TLS, receiving an "
            "authoritative JSON decision (ALLOW, CONFIRM, REJECT) with sub-50ms execution latency.<br/>"
            "2. <b>Drop-In Client Telemetry SDK:</b> A lightweight JavaScript/TypeScript SDK (&lt; 18 KB) that embeds into any web application with two lines "
            "of code, automatically capturing zero-knowledge interaction timings and transmitting them securely in the transaction payload.<br/>"
            "3. <b>Enterprise Endpoint Agent Daemon:</b> A silent, standalone Windows CIM/WMI service deployed via Group Policy / Intune that signs host "
            "telemetry using machine-sealed Ed25519 keys, providing zero-touch endpoint attestation for corporate treasury workstations.",
            styles["CalloutText"]
        )]
    ]
    embed_box = Table(embed_box_content, colWidths=[485])
    embed_box.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), BOX_BG),
        ('BOX', (0,0), (-1,-1), 1, BOX_BORDER),
        ('PADDING', (0,0), (-1,-1), 7),
    ]))
    story.append(embed_box)
    story.append(Spacer(1, 6))

    # CALLOUT BOX 2: ZERO-KNOWLEDGE PRIVACY
    privacy_box_content = [
        [Paragraph("<b>ZERO-KNOWLEDGE PRIVACY: SENSITIVE CONTEXT &amp; CONTENT DECOUPLING</b>", styles["CalloutHeader"])],
        [Paragraph(
            "Traditional security tools and keyloggers present severe privacy and compliance risks by recording raw keystrokes, typed characters, and form inputs. "
            "H-BRIDGE solves this via an uncompromising <b>Zero-Knowledge Behavioral Extraction Principle</b>:<br/>"
            "• <b>NO Transaction Context or Content:</b> The client telemetry collector never captures or inspects the semantic meaning or character values of typed inputs. "
            "Account numbers, passwords, PINs, recipient names, transfer amounts, and text fields are strictly ignored and discarded at the DOM boundary.<br/>"
            "• <b>Kinematic &amp; Timing Patterns ONLY:</b> Telemetry collection is restricted purely to physical microsecond time intervals (key hold duration <i>t<sub>keyup</sub> - t<sub>keydown</sub></i>, "
            "digraph flight time <i>t<sub>keydown, i+1</sub> - t<sub>keyup, i</sub></i>) and mathematical mouse motion kinematics (velocity <i>dx/dt</i>, acceleration <i>d<sup>2</sup>x/dt<sup>2</sup></i>, "
            "path curvature, and trajectory jitter).<br/>"
            "This architectural decoupling guarantees complete immunity against credential harvesting, eliminates insider eavesdropping risks, and ensures strict "
            "compliance with the European Union General Data Protection Regulation (GDPR Article 25 - Privacy by Design) and the California Consumer Privacy Act (CCPA).",
            styles["CalloutText"]
        )]
    ]
    privacy_box = Table(privacy_box_content, colWidths=[485])
    privacy_box.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#F0FDF4")), # Light green
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#16A34A")),
        ('PADDING', (0,0), (-1,-1), 7),
    ]))
    story.append(privacy_box)
    story.append(Spacer(1, 8))

    # =========================================================================
    # 1.6 AIM AND OBJECTIVES
    # =========================================================================
    story.append(BookmarkFlowable("sec_1_6", page_tracker))
    story.append(Paragraph("1.6 Aim and Objectives", styles["SecHeading"]))
    story.append(Paragraph(
        "<b>High-Level Research Aim:</b> To design, implement, and empirically validate an autonomous, zero-friction multimodal verification "
        "framework that unifies behavioral human dynamics and hardware endpoint signatures to eliminate post-authentication transaction fraud.",
        styles["Body"]
    ))
    story.append(Paragraph(
        "<b>Specific Research Objectives (RO):</b>", styles["BodyBold"]
    ))
    story.append(Paragraph(
        "• <b>RO-1 (Dataset Preparation &amp; Curation):</b> Curate, clean, and benchmark multi-participant biometric corpora (the 88-participant "
        "Mendeley BHS dataset [25] comprising 1,760 sessions) and host OS telemetry corpora (29,432 samples), establishing baseline metrics.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "• <b>RO-2 (Unified Feature Engineering):</b> Formulate the authoritative 31-dimensional fused feature space (<i>X<sub>hybrid</sub> &isin; &reals;<sup>31</sup></i>), "
        "specifying mathematical extraction, robust IQR normalization, and variance floor regularization.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "• <b>RO-3 (Dual-Gate Multimodal Fusion):</b> Implement and train feature-level fusion ensemble models (Random Forest, XGBoost, LightGBM) combining "
        "23 BHS timing indicators with 8 BDS host performance counters.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "• <b>RO-4 (Empirical Evaluation across Threat Scenarios):</b> Evaluate verification performance using user-stratified 5-fold GroupKFold cross-validation "
        "across four standardized adversarial threat scenarios (Genuine, Bot Takeover, Compromised Workstation, Sybil Hijack).",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "• <b>RO-5 (Poisoning-Resistant Adaptive Profiling):</b> Formulate and evaluate bounded Exponentially Weighted Moving Average (EWMA) updating algorithms "
        "to accommodate natural user behavioral drift while preventing adversarial profile poisoning.",
        styles["Bullet"]
    ))

    story.append(Paragraph("<b>Specific Application Objectives (AO):</b>", styles["BodyBold"]))
    story.append(Paragraph(
        "• <b>AO-1 (Headless Verification Engine):</b> Develop an asynchronous, high-throughput REST verification microservice in FastAPI capable of sub-50ms inference.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "• <b>AO-2 (Zero-Knowledge Client Collector):</b> Build a lightweight, non-invasive browser collector that captures microsecond timing intervals without reading text values.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "• <b>AO-3 (Native Endpoint Attestation Agent):</b> Engineer a standalone Windows background service utilizing WMI/CIM and DPAPI-sealed Ed25519 signing.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "• <b>AO-4 (PSD2 Dynamic Linking Compliance):</b> Implement cryptographic non-repudiation binding transfer amount and payee account directly to the verification token.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "• <b>AO-5 (End-to-End Validation):</b> Verify system integrity through a comprehensive test suite of 61 unit, integration, and security tests.",
        styles["Bullet"]
    ))

    # =========================================================================
    # 1.7 SCOPE AND SYSTEM BOUNDARIES
    # =========================================================================
    story.append(BookmarkFlowable("sec_1_7", page_tracker))
    story.append(Paragraph("1.7 Scope and System Boundaries", styles["SecHeading"]))
    story.append(Paragraph(
        "<b>Research Boundaries:</b> This investigation focuses on desktop and workstation computing environments, reflecting the primary "
        "platforms utilized for corporate banking, wire approvals, and financial administrative workflows. Input dynamics are restricted "
        "to standard QWERTY keyboards and physical pointing devices (optical mouse and high-precision trackpads). Machine learning evaluation "
        "is conducted on supervised tabular ensembles (Random Forest, Gradient Boosting, XGBoost, LightGBM) and Multilayer Perceptrons (MLP).",
        styles["Body"]
    ))
    story.append(Paragraph(
        "<b>Exclusions &amp; Limitations:</b> Mobile-specific biometric sensors (touchscreen swipe pressure, device orientation via accelerometer "
        "and gyroscope) are outside the primary experimental scope and reserved for future extensions. Furthermore, network-layer routing anomalies "
        "(such as BGP hijacking or ISP proxy analysis) are treated as auxiliary signals and not modeled in the core 31-dimensional feature vector.",
        styles["Body"]
    ))

    # =========================================================================
    # 1.8 TARGETED USERS / BENEFICIARIES
    # =========================================================================
    story.append(BookmarkFlowable("sec_1_8", page_tracker))
    story.append(Paragraph("1.8 Targeted Users / Beneficiaries", styles["SecHeading"]))
    story.append(Paragraph(
        "• <b>Commercial Financial Institutions &amp; Digital Banks:</b> Organizations seeking robust protection against wire fraud, session hijacking, "
        "and credential-stuffing botnets without introducing frustrating step-up challenges for authentic users.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "• <b>Security Operations Center (SOC) Teams &amp; Fraud Analysts:</b> Incident response teams requiring explainable verification audit trails, "
        "clear attribution between hardware mismatches and behavioral anomalies, and fine-grained policy tuning.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "• <b>Fintech Developers &amp; Platform Architects:</b> Software engineers requiring an easily embeddable, headless verification oracle that drops "
        "into existing web applications with minimal integration overhead.",
        styles["Bullet"]
    ))
    story.append(Paragraph(
        "• <b>Academic &amp; Cybersecurity Researchers:</b> Scholars investigating multimodal biometric fusion, biometric drift, and zero-knowledge telemetry architectures.",
        styles["Bullet"]
    ))

    # =========================================================================
    # 1.9 METHODOLOGY
    # =========================================================================
    story.append(BookmarkFlowable("sec_1_9", page_tracker))
    story.append(Paragraph("1.9 Methodology", styles["SecHeading"]))
    story.append(Paragraph(
        "The project follows a rigorous, dual-track experimental methodology. The <b>Research Track</b> encompasses benchmark dataset acquisition, "
        "noise filtering, mathematical formulation of the 31-dimensional feature vector, chimeric synthetic pairing across four operational threat scenarios, "
        "and user-stratified 5-fold cross-validation. The <b>Engineering Track</b> executes the Software Development Life Cycle (SDLC) to build the React "
        "telemetry client, the Windows DPAPI/WMI agent daemon, the FastAPI verification service, and the atomic double-entry banking ledger. "
        "The two tracks converge during model serialization (Joblib) and live integration testing.",
        styles["Body"]
    ))

    # =========================================================================
    # 1.10 PROJECT PLAN AND MILESTONES
    # =========================================================================
    story.append(BookmarkFlowable("sec_1_10", page_tracker))
    story.append(Paragraph("1.10 Project Plan and Milestones", styles["SecHeading"]))
    story.append(Paragraph(
        "The project was executed across an intensive 16-week lifecycle structured into synchronized research and application milestones:",
        styles["Body"]
    ))

    story.append(BookmarkFlowable("tab_1_1", page_tracker))
    story.append(Paragraph("<b>Table 1.1:</b> H-BRIDGE 16-Week Research &amp; Engineering Milestones", styles["TableCaption"]))

    milestones_data = [
        [Paragraph("<b>Weeks</b>", styles["TableHeader"]), Paragraph("<b>Research Milestones</b>", styles["TableHeader"]), Paragraph("<b>Engineering Milestones</b>", styles["TableHeader"])],
        [Paragraph("Weeks 1–2", styles["TableCellBold"]), Paragraph("Literature review; dataset acquisition (Mendeley BHS [25], CIC-IDS); theoretical formulation.", styles["TableCell"]), Paragraph("System requirements formulation; user stories; database schema &amp; ledger architecture.", styles["TableCell"])],
        [Paragraph("Weeks 3–4", styles["TableCellBold"]), Paragraph("Signal cleaning, outlier removal, and mathematical feature extraction formulation.", styles["TableCell"]), Paragraph("Backend REST API foundation (FastAPI, SQLAlchemy); double-entry ledger implementation.", styles["TableCell"])],
        [Paragraph("Weeks 5–7", styles["TableCellBold"]), Paragraph("Baseline BHS model training; standalone BDS telemetry anomaly detection evaluation.", styles["TableCell"]), Paragraph("React banking frontend; client-side behavioral event listener and circular buffer.", styles["TableCell"])],
        [Paragraph("Weeks 8–9", styles["TableCellBold"]), Paragraph("Multimodal feature-level fusion; 31-dimensional vector formulation; hyperparameter optimization.", styles["TableCell"]), Paragraph("Native Windows CIM/WMI agent; Ed25519 key generation and Windows DPAPI sealing.", styles["TableCell"])],
        [Paragraph("Weeks 10–11", styles["TableCellBold"]), Paragraph("User-stratified 5-fold cross-validation; EER, FAR, FRR, ROC-AUC benchmarking against baselines.", styles["TableCell"]), Paragraph("End-to-end integration of verification API with transaction pipeline; Admin audit portal.", styles["TableCell"])],
        [Paragraph("Weeks 12–13", styles["TableCellBold"]), Paragraph("Longitudinal drift simulation; adaptive EWMA updating and profile poisoning defense tests.", styles["TableCell"]), Paragraph("Authoritative quad-state policy enforcement (ALLOW, CONFIRM, REJECT); OTP step-up flow.", styles["TableCell"])],
        [Paragraph("Week 14", styles["TableCellBold"]), Paragraph("Final synthesis of empirical results across four canonical operational threat scenarios.", styles["TableCell"]), Paragraph("Integration test suite execution (61 tests passing); sub-50ms latency profiling.", styles["TableCell"])],
        [Paragraph("Weeks 15–16", styles["TableCellBold"]), Paragraph("Academic thesis compilation, review, defense preparation, and bibliography compilation.", styles["TableCell"]), Paragraph("Docker containerization; Cloudflare tunnel staging deployment; production packaging.", styles["TableCell"])],
    ]
    ms_table = Table(milestones_data, colWidths=[65, 210, 210])
    ms_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('PADDING', (0,0), (-1,-1), 4.0),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT])
    ]))
    story.append(ms_table)
    story.append(Spacer(1, 8))

    # =========================================================================
    # 1.11 CONCLUSION
    # =========================================================================
    story.append(BookmarkFlowable("sec_1_11", page_tracker))
    story.append(Paragraph("1.11 Conclusion", styles["SecHeading"]))
    story.append(Paragraph(
        "This introductory chapter established the critical post-authentication identity gap in modern financial systems. It articulated why "
        "combining behavioral human biometrics with dynamic device telemetry provides a superior verification paradigm over unimodal alternatives. "
        "The chapter formalized the dual research and application aims, delineated the operational boundaries, articulated the universal headless "
        "embeddability of the architecture, established the strict Zero-Knowledge privacy principles governing data collection, and scheduled the 16-week project lifecycle.",
        styles["Body"]
    ))
    story.append(Paragraph(
        "Chapter 2 presents an exhaustive review of related literature, surveying behavioral biometrics, endpoint telemetry techniques, machine learning "
        "classification paradigms, and enterprise integration patterns, identifying the critical research gaps that motivate the H-BRIDGE architecture.",
        styles["Body"]
    ))

    story.append(PageBreak())
    return story
