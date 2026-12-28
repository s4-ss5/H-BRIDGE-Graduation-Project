# CHAPTER 1: INTRODUCTION

## A Hybrid Behavioral Device and Human Signature (BDS-BHS) Framework for Transaction-Based User Verification

---

### 1.1 Introduction

Digital services now handle sensitive activities such as financial payments, wire transfers, and administrative account modifications. Conventional authentication mechanisms—such as usernames, passwords, session cookies, and multi-factor authentication (MFA) SMS tokens—confirm only that valid credentials were presented at the initial login boundary. Crucially, they do not verify that the legitimate account owner is the physical entity operating the keyboard and mouse at the exact moment a sensitive transaction is requested [3].

This project addresses that gap by designing, implementing, and evaluating **H-BRIDGE**: a transaction-triggered verification system that combines two complementary streams of physical and behavioral evidence:
- **A Behavioral Human Signature (BHS):** Describes how a person interacts with the application interface during input sequences, focusing on keystroke timing (such as key hold times and transition flight latencies) and mouse dynamics [6, 8, 12, 14, 15].
- **A Behavioral Device Signature (BDS):** Describes the characteristics of the physical client computer and its operating environment, combining relatively stable hardware identifiers with dynamic operating-system telemetry such as processor utilization, memory usage, and workload state [1, 4, 5, 11, 13, 16].

Unlike passive surveillance systems that perform continuous background monitoring throughout an active session, H-BRIDGE enforces **transaction-triggered verification**. Verification routines execute exclusively when a sensitive financial transaction is submitted. This transaction-triggered design avoids unnecessary computing overhead, preserves user privacy, and provides post-login assurance at the point of greatest financial risk.

The project combines Artificial Intelligence with a working banking application for a practical reason. The AI component learns what "normal" looks like for a user and an enrolled device, and determines whether a new transaction request is consistent with those baselines. The application component captures the telemetry, binds it cryptographically to the transaction details, executes the verification decision, and handles the outcome (`ALLOW`, `CONFIRM`, or `REJECT`) within an atomic banking workflow. A machine learning model evaluated solely offline cannot demonstrate its operational viability, user friction, or network latency within a live transaction pipeline; conversely, a banking application without an intelligent verification model has no capability to detect session misuse.

---

### 1.2 Context and Motivation

#### Academic and Technical Motivation
Previous research has established that human behavioral patterns—such as typing rhythms on a keyboard [6, 14], mouse cursor trajectories [8, 12], and stylometric or navigational habits [7, 15]—provide distinctive evidence of human identity. In parallel, computer systems research has shown that physical computing devices can be distinguished through hardware configurations, micro-architectural execution timing [4], power consumption patterns [5], and network traffic characteristics [1, 11, 13, 16].

However, these two lines of research have historically been studied in isolation:
- **Behavioral Biometrics (BHS) Limits:** Human interaction patterns exhibit natural intra-user variation. Typing rhythm changes naturally with fatigue, distraction, illness, stress, task urgency, and different physical keyboards [6, 14]. Relying solely on behavioral biometrics can lead to high false rejection rates (FRR) or brittle models.
- **Device Fingerprinting (BDS) Limits:** Device signatures can corroborate that a request originated from a registered physical computer, but they cannot verify who is sitting in front of the screen. If an authorized user leaves their workstation unlocked, an unauthorized person can execute transactions from the trusted hardware without detection [1, 4, 5, 11].

Neither modality provides definitive identity proof on its own; rather, they offer **complementary sources of evidence**. This leaves three fundamental research questions:
1. Does early feature-level fusion of human behavioral features and dynamic device telemetry improve verification accuracy over using either modality alone?
2. How should reference profiles be updated adaptively as legitimate behavior drifts over time without allowing unauthorized activity to corrupt the baseline?
3. How can verification be executed within the brief observation window available when a user enters transaction details without causing disruptive delay?

#### Practical and Industry Motivation
Account takeover (ATO), session hijacking, and unauthorized transactional fraud represent severe challenges across digital banking and e-commerce:
- **Javelin Strategy & Research (2026):** Reports that account takeover remained the costliest category of identity fraud in the United States in 2025, with losses exceeding **$15 billion** and affecting 6 million consumers, an 18% increase from 2024 [17].
- **Federal Bureau of Investigation (FBI) IC3 (2025/2026):** Recorded **$20.877 billion** in reported internet-crime losses in 2025, a 26% year-over-year increase, with cyber-enabled fraud accounting for almost 85% of total losses [18].
- **Signifyd (2026):** Merchant-network data revealed a **78% year-over-year surge** in account takeover attempts between January and April 2026 [19].

Many financial platforms currently implement risk-based authentication (RBA). However, these implementations often depend on superficial, easily spoofed indicators—such as public IP addresses, HTTP User-Agent headers, or browser cookies. Attackers using residential proxies, VPN tunnels, or stolen session cookies easily bypass these controls. A system that verifies both the physical computer and the person operating it at the moment of financial transfer—escalating to step-up verification only when the evidence is doubtful—reduces fraud while avoiding unnecessary friction for legitimate users.

---

### 1.3 Problem Definition

Traditional authentication mechanisms establish that a valid account, active session token, or recognized device cookie is present. However, they cannot verify that the legitimate human account owner is the entity currently operating the machine. This creates a critical security gap between **session/device possession** and **living human identity**.

For example, a legitimate user may log in on a trusted computer in an office and step away while the session remains active. An unauthorized individual can then access the unlocked computer and submit a fraudulent fund transfer using valid credentials and an authorized machine [3]. Similarly, Infostealer malware can exfiltrate active session tokens and replay them from an attacker's computer.

Single-source verification mechanisms cannot resolve this gap:
- **BHS alone** cannot reliably authenticate brief transaction events without elevated false rejections due to natural typing variance [6, 14].
- **BDS alone** confirms machine consistency, not human identity [1, 4, 5, 11].

The problem addressed by this project is therefore the **absence of a transaction-triggered verification mechanism that simultaneously validates the registered device and the human operator**, providing explainable, low-latency decisions that remain dependable as legitimate behavior and device conditions change.

#### Why a Hybrid (AI + Application) Approach Is Required
The relationship between fine-motor typing intervals and operating-system performance counters is non-linear, high-dimensional, and distinct for each user and machine. Fixed heuristic rules and static thresholds fail: strict thresholds produce unacceptable false rejections for legitimate users with varying typing cadences, while loose thresholds permit impostors to pass. Machine-learning models are necessary to learn user-specific profiles and evaluate multimodal feature vectors.

Simultaneously, the problem exists strictly inside a live transaction workflow. The models must be embedded in an application that collects data in real time, cryptographically binds the telemetry to the transaction material, returns a decision within an acceptable latency budget ($\le 50\,\text{ms}$ on the server), and enforces the outcome (`ALLOW`, `CONFIRM`, or `REJECT`) within an atomic financial ledger. Neither the AI models nor the application can solve the problem alone.

---

### 1.4 Proposed AI-Driven Solution

The proposed H-BRIDGE framework delivers a transaction-triggered verification architecture structured into three independent evaluation tracks and a deterministic hardware gate:

```
[ Client Browser (BHS Capture) ]       [ Windows CIM/WMI Agent (BDS Capture) ]
               │                                          │
               └──────────────┬───────────────────────────┘
                              ▼
        [ Signed TLS Payload with Ed25519 Agent Signature & Nonce ]
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│               H-BRIDGE VERIFICATION SERVICE                 │
│                                                             │
│  1. Gate 1: Deterministic Hardware Consistency Check        │
│  2. Feature Extraction & Z-Score Normalization Engine       │
│  3. Model Evaluation Tracks (Option A Architecture):        │
│     • Track A: Standalone BHS-Only Model (23 Features)      │
│     • Track B: Standalone BDS-Only Model (8 Features)       │
│     • Track C: Fused Multimodal Model (31 Features)         │
│  4. Authoritative Decision Policy (ALLOW / CONFIRM / REJECT)│
│  5. Bounded Adaptive Profile Update (EWMA Safeguards)       │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
               [ Atomic Banking Ledger Action ]
```

1. **Gate 1: Deterministic Hardware Consistency Gate:** Evaluates relatively stable physical hardware identifiers (SMBIOS UUID, motherboard serial, BIOS serial, CPU model, and TPM presence) against the user's enrolled hardware profile (`static_bds_service.py`). Hardware mismatches trigger an immediate hard rejection (`DEFINITE_MISMATCH`).
2. **Option A Machine Learning Architecture (Three Evaluated Models):**
   - **BHS-Only Model:** Evaluates a 23-dimensional feature vector of biometric timing deviations (keystroke dwell times, flight times, latencies, and mouse movement metrics).
   - **BDS-Only Model:** Evaluates an 8-dimensional feature vector of operating-system telemetry deviations (CPU load, processor utilization, memory pressure, and distance metrics).
   - **Hybrid Fusion Model:** Concatenates the normalized BHS and BDS deviation vectors into a unified 31-dimensional representation ($X_{\text{hybrid}} \in \mathbb{R}^{31}$) evaluated by an ensemble Random Forest classifier.
3. **Decision Module:** Maps the deterministic hardware gate result and the hybrid model's classification score to an authoritative three-tier security policy:
   - **Allow:** The transaction executes immediately when the hardware matches and the behavioral model expresses high confidence ($S \ge \tau_{\text{high}}$).
   - **Confirm:** When the hardware matches but the behavioral score falls in an ambiguous band ($\tau_{\text{low}} \le S < \tau_{\text{high}}$), the transaction is held pending an out-of-band one-time passcode (OTP) challenge.
   - **Reject:** When hardware mismatches or the behavioral score falls below the rejection floor ($S < \tau_{\text{low}}$), the transaction is blocked immediately.
4. **Adaptive Update Mechanism:** Updates reference profiles gradually over time using an Exponentially Weighted Moving Average (EWMA, $\alpha = 0.10$). Crucially, updates are restricted to verified `ALLOW` transactions, with rate limits and administrative rollback capabilities to prevent malicious profile poisoning.

#### Integration into the Application
The frontend application captures keystroke intervals without recording sensitive text content. A companion Windows background agent collects hardware metrics and signs the payload using an Ed25519 private key sealed via the Windows Data Protection API (DPAPI). When the user submits a transfer, the payload is transmitted over TLS with a single-use challenge nonce and transaction material digest (`tx_digest`). The verification service evaluates the request and returns an explainable decision within 50 milliseconds, allowing the banking ledger to commit or roll back the transfer atomically.

---

### 1.5 Aim and Objectives

#### 1.5.1 Research Aim
To design, train, and experimentally evaluate a hybrid BDS-BHS verification framework that determines whether an in-flight transaction is being executed by the legitimate user on their registered device, evaluating whether feature-level fusion improves verification over standalone BHS-only and BDS-only baselines.

#### 1.5.2 Application Aim
To develop a functional and usable web banking application and host-level Windows agent that integrates the verification models into a real transaction flow, producing explainable decisions with sub-50ms server processing without creating unnecessary user friction.

#### 1.5.3 Specific Objectives

##### Research Objectives (RO)
- **RO-1 (Dataset Preparation & Benchmarking):** Curate and evaluate standardized benchmark datasets—specifically the 88-participant Behaviour Biometrics Dataset [25] for BHS and collected workstation telemetry for BDS—establishing independent baseline performance for each modality.
- **RO-2 (Feature Engineering & Specification):** Formulate and document the 31-dimensional feature vector, defining feature extraction methods, Z-score normalization with variance floors, and missing-value policies.
- **RO-3 (Fusion Model Implementation):** Design and train a feature-level fusion Random Forest classifier that combines normalized BHS and BDS deviation vectors into an aligned representation.
- **RO-4 (Empirical Evaluation vs. Baselines):** Compare the hybrid fusion model against standalone BHS-only and BDS-only baselines using Equal Error Rate (EER), False Acceptance Rate (FAR), False Rejection Rate (FRR), and ROC-AUC under strict user-separated cross-validation.
- **RO-5 (Adaptive Drift Investigation):** Evaluate the adaptive profile update mechanism under simulated longitudinal drift, verifying that legitimate behavioral changes are assimilated while unauthorized observations are blocked.

##### Application Objectives (AO)
- **AO-1 (Banking UI/UX):** Construct a usable web interface in React and TypeScript featuring transaction submission flows and explainable verification modals showing decision reasons.
- **AO-2 (Client-Side Behavioral Collector):** Build a browser-based telemetry collector that captures microsecond-level timing intervals without recording or storing typed character literals.
- **AO-3 (Host Windows Agent):** Implement a native Windows client agent utilizing WMI/CIM and PowerShell to collect platform hardware identifiers and real-time performance counters.
- **AO-4 (Cryptographic Payload Signing):** Implement Ed25519 asymmetric cryptographic signing within the host agent, protecting private keys at rest via Windows DPAPI.
- **AO-5 (Verification Microservice):** Develop an asynchronous REST verification service in FastAPI and SQLAlchemy capable of serving on-demand decisions in under 50 milliseconds.
- **AO-6 (Auditability & Administration):** Build an administrative portal for reviewing verification logs, monitoring decision distributions, and adjusting policy thresholds.

---

### 1.6 Targeted Users and Scope

#### 1.6.1 Targeted Users
- **Retail Banking Users (End Users):** Account holders executing financial transfers who receive transparent, low-friction security on their registered devices, encountering confirmation prompts only when genuine behavioral or contextual anomalies appear.
- **Security Administrators & Fraud Analysts:** Security staff who require explainable audit trails, visibility into whether a rejection was triggered by hardware or behavior, and the ability to adjust policy thresholds.
- **Researchers and Engineers:** Academic researchers and developers seeking an open, reproducible framework for multimodal biometric and device verification.

#### 1.6.2 Scope
The project covers both research deliverables and application features: dataset preprocessing, feature extraction, reference profile construction, feature-level fusion, cryptographic endpoint signing, adaptive profile updating, transaction-triggered verification, and a functional online banking web application.

#### 1.6.3 Exclusions and System Boundaries
To maintain rigorous project boundaries, the following areas are explicitly excluded:
- **Continuous Session Monitoring:** Verification executes strictly upon the submission of a sensitive transaction; continuous surveillance throughout an entire user session is excluded.
- **Replacement of Primary Login:** The framework operates as an adaptive, post-login verification layer; it does not replace primary passwords or initial login MFA.
- **Mobile Platforms:** The host agent is designed specifically for physical Windows desktop and laptop environments (Windows 10/11); mobile platforms (iOS/Android) and non-Windows operating systems are excluded from the current prototype.
- **Privileged Hardware-Level Energy Probing:** Dynamic telemetry is obtained via standard operating system performance counters (`psutil`); invasive hardware power-metering rigs or privileged CPU registers (such as direct RAPL hardware interfaces [5]) are excluded.
- **Defense Against Kernel-Level Malware:** The system does not claim resistance against compromised operating-system kernels that hook WMI providers or inject kernel-level synthetic input events.

---

### 1.7 Methodology

The project follows a dual-track engineering methodology combining the **Design Science Research (DSR)** framework with the **CRISP-DM (Cross-Industry Standard Process for Data Mining)** process, executed in iterative Agile cycles:

- **Research Workflow (CRISP-DM):** Data acquisition $\rightarrow$ data cleaning and validation $\rightarrow$ feature extraction $\rightarrow$ reference profile construction $\rightarrow$ baseline model training (BHS-only, BDS-only) $\rightarrow$ fusion model training $\rightarrow$ empirical evaluation (EER, FAR, FRR, ROC-AUC) $\rightarrow$ adaptive update experiments.
- **Application Workflow (Agile / SDLC):** Requirements analysis $\rightarrow$ architectural design $\rightarrow$ frontend and Windows agent development $\rightarrow$ verification API and ledger integration $\rightarrow$ automated testing $\rightarrow$ prototype deployment.

The two workflows converge at the integration phase, where trained model pipelines are serialized using Joblib and served within the FastAPI verification service.

---

### 1.8 Plan and Milestones

The proposed 16-week project plan is structured into parallel research and application deliverables:

| Weeks | Research Milestone | Application Milestone |
| :--- | :--- | :--- |
| **Weeks 1–2** | Literature review; benchmark dataset acquisition (Killourhy-Maxion [14], Mendeley [25]). | Requirements formulation; user stories; database schema and ledger design. |
| **Weeks 3–4** | Raw signal cleaning, noise filtering, and mathematical feature extraction formulation. | Backend API foundation (FastAPI, SQLAlchemy); double-entry ledger implementation. |
| **Weeks 5–7** | Baseline BHS model training; standalone BDS telemetry model evaluation. | React frontend dashboard; browser behavioral event listener and buffer. |
| **Weeks 8–9** | Feature-level fusion model training; hyperparameter tuning; probability calibration. | Native Windows CIM/WMI agent; Ed25519 key generation and DPAPI sealing. |
| **Weeks 10–11**| Cross-validation; EER, FAR, FRR, and ROC-AUC benchmarking against baselines. | Integration of verification API with transfer workflow; Admin audit portal. |
| **Weeks 12–13**| Longitudinal drift experiments; adaptive update safeguards and poisoning defense tests. | Multi-tier policy enforcement (`ALLOW`, `CONFIRM`, `REJECT`); OTP challenge flow. |
| **Week 14** | Final synthesis of experimental benchmarks across all four operational scenarios. | End-to-end integration testing; latency profiling; adversarial simulation. |
| **Weeks 15–16**| Academic report compilation, review, and presentation preparation. | Docker containerization; staging deployment; final UI and bug fixes. |

---

### 1.9 Expected Contributions

#### Academic and Research Contributions
1. **Multimodal BDS-BHS Feature-Level Fusion:** Empirical evaluation demonstrating that concatenating behavioral human biometrics and host device telemetry into a unified 31-dimensional feature vector improves classification performance over standalone single-source baselines under controlled benchmark conditions.
2. **Evaluation Across Four Verification Scenarios:** A structured evaluation protocol assessing system discrimination across four operational states: Genuine User on Registered Device, Impostor Human on Registered Device, Legitimate User on Unregistered Device, and Dual Impostor.
3. **Poisoning-Resistant Adaptive Baseline Updating:** A documented protocol for assimilating legitimate longitudinal drift using high-confidence transactions while preventing impostor observations from corrupting reference templates.

#### Practical and Engineering Contributions
1. **Functional Fullstack Banking Platform:** A working online banking application featuring checking and savings accounts, atomic balance transfers, and transaction-time verification.
2. **Native Endpoint Telemetry & Cryptographic Agent:** A lightweight Windows agent that extracts relatively stable hardware identifiers and dynamic performance counters, signing all payloads with host-sealed Ed25519 keys.
3. **Sub-50ms Server Verification Engine:** An asynchronous FastAPI verification microservice that performs feature extraction, Z-score normalization, model inference, and policy enforcement within 50 milliseconds.
4. **Transparent, Multi-Tiered User Experience:** An explainable security interface that replaces opaque rejections with clear decision categories, providing visibility into both device and behavioral matching metrics.

---

### 1.10 Summary

This chapter established the problem of verifying that the legitimate user is operating their registered device when a sensitive transaction is requested. It explained why combining behavioral biometrics with device signatures, and why integrating an AI verification model into a functional application, are both necessary. It defined the research and application aims, outlined the system scope and boundaries, detailed the research methodology, and summarized the expected academic and engineering contributions.

Chapter 2 provides a critical review of related literature, examining behavioral biometric modalities, device fingerprinting techniques, anomaly detection algorithms, and enterprise integration patterns.

---

# CHAPTER 2: BACKGROUND, LITERATURE REVIEW & SYSTEM CONTEXT

---

### 2.1 Introduction

This chapter combines two essential perspectives:
1. **The AI and Biometrics Research Background:** The statistical concepts, machine-learning models, benchmark datasets, and prior studies that support behavioral human verification and host device identification.
2. **The Application and System Engineering Context:** The architectural patterns, cryptographic protocols, endpoint security boundaries, and privacy safeguards needed to operationalize machine-learning models inside an online financial application.

The chapter is organized as follows:
- **Section 2.2** defines the domain context, threat landscape, and practical motivation.
- **Section 2.3** reviews the theoretical foundations of behavioral biometrics, device fingerprinting, machine-learning algorithms, and prior art.
- **Section 2.4** surveys related commercial and academic systems and describes common integration patterns.
- **Section 2.5** analyzes candidate datasets, ground-truth annotation, preprocessing pipelines, and data ethics.
- **Section 2.6** examines model families from the literature, defines the complete 31-dimensional feature vector, and discusses inference-time constraints.
- **Section 2.7** outlines the engineering tools, frameworks, and MLOps considerations.
- **Section 2.8** covers data privacy regulations (GDPR), profile security, profile poisoning defenses, and ethical considerations.
- **Section 2.9** presents a comparative gap analysis of prior art versus H-BRIDGE.
- **Section 2.10** articulates the initial design rationale for model selection, feature-level fusion, and server-side inference.
- **Section 2.11** summarizes the chapter and transitions to Chapter 3.

---

### 2.2 Domain Background & Motivation

The operational domain of this work is **transaction-level security in digital financial services**, including online retail banking, wire transfers, and high-privilege account management. Three stakeholder groups share an interest in this domain:
- **Service Providers:** Carry legal and financial liability for unauthorized transfers and face regulatory penalties for fraud compliance failures.
- **Security Administrators & Fraud Operations:** Require explainable, low-false-alarm alerts and tamper-evident audit trails to investigate suspicious transfers.
- **End Users:** Require robust protection against account compromise while expecting a seamless banking experience free from intrusive, repetitive authentication challenges.

#### Threat Landscape and the Session–Human Identity Gap
Conventional web authentication relies on a shared secret (password) and an initial second factor (SMS OTP or authenticator app) to establish an authenticated session. Once authenticated, the server issues a session token (such as a JSON Web Token or HTTP session cookie). From that point forward, traditional web architectures treat all subsequent HTTP requests bearing that token as authorized [3].

This creates a critical vulnerability: **credentials and session tokens prove possession of an active session, not the ongoing identity of the person acting at that moment** [3]. This vulnerability is exploited across three common attack vectors:
1. **Physical Session Takeover:** A legitimate user authenticates on a trusted computer in an office or home environment and steps away. An insider or unauthorized person can access the unlocked terminal and submit financial transfers using valid credentials and an authorized machine [3].
2. **Remote Session Hijacking:** Infostealer malware (such as Lumma or RedLine) exfiltrates session cookies from client browsers. Attackers import these cookies into remote browsers to execute unauthorized payments, completely bypassing login-time MFA.
3. **Automated Credential Stuffing:** Scripted bots use stolen credentials through automated browsers with rotating IP addresses to submit unauthorized transactions.

The magnitude of this threat is demonstrated by recent industry data:
- **Javelin Strategy & Research (2026):** Account takeover fraud remained the costliest form of identity fraud in the United States in 2025, producing losses exceeding **$15 billion** across 6 million consumers, an 18% increase from 2024 [17].
- **Federal Bureau of Investigation (FBI) IC3 (2025/2026):** Recorded **$20.877 billion** in reported cybercrime losses in 2025 (a 26% year-over-year surge), with cyber-enabled fraud accounting for nearly 85% of total losses [18].
- **Signifyd (2026):** Reported a **78% year-over-year increase** in account takeover attempts across merchant networks between January and April 2026 [19].

Transaction-triggered verification—which checks the consistency of the physical device and the behavioral typing cadence at the moment a transfer is submitted—directly addresses these vulnerabilities without burdening users with continuous authentication during ordinary browsing.

---

### 2.3 Theoretical Background

#### 2.3.1 Behavioral Human Signatures (BHS)
Behavioral biometrics identify a person from habitual, neuromuscular patterns exhibited during human-computer interaction, rather than physiological traits (like fingerprints or iris scans) or shared secrets [8, 9]. Three primary modalities are relevant to desktop environments:
- **Keystroke Dynamics:** When a person types, their motor habits produce distinctive timing cadences [6, 14]. These are quantified through:
  - *Key Dwell Time ($t_{\text{dwell}}$):* The duration a physical key remains pressed ($t_{\text{keyup}} - t_{\text{keydown}}$).
  - *Inter-Key Flight Time ($t_{\text{flight}}$):* The time between releasing one key and pressing the next ($t_{\text{keydown}, i+1} - t_{\text{keyup}, i}$).
  - *Key-to-Key Latency ($t_{\text{latency}}$):* The elapsed time between consecutive key presses ($t_{\text{keydown}, i+1} - t_{\text{keydown}, i}$).
  Foundational studies by Killourhy and Maxion [14] and Roth et al. [6] demonstrated that keystroke timing profiles can reliably differentiate users under controlled conditions.
- **Mouse Dynamics:** Mouse cursor velocity, acceleration, angular curvature, and click durations reflect individual motor skills and cognitive processing [8, 12]. Shen et al. [12] and Gamboa and Fred [8] showed that angle transitions and movement speed provide valuable continuous identity signals.
- **Browsing & Navigational Behavior:** Higher-level interaction characteristics, such as page dwell pauses, form completion pacing, and input sequences, provide complementary contextual evidence [7, 15].

**The Challenge of Intra-Subject Variability:** Unlike physiological biometrics, behavioral biometrics exhibit natural intra-user variance [6, 14]. An individual's typing rhythm changes with physical fatigue, emotional stress, distraction, caffeine intake, task urgency, and different physical keyboards. Models relying solely on behavioral biometrics risk elevated False Rejection Rates (FRR) unless combined with complementary identity signals.

#### 2.3.2 Behavioral Device Signatures (BDS)
Device fingerprinting identifies and corroborates a client computing endpoint using measurable hardware and operating-system characteristics:
- **Physical Hardware Identifiers:** Grounded in silicon and firmware properties:
  - System Universally Unique Identifier (SMBIOS UUID) [21].
  - Motherboard printed circuit board (PCB) serial number.
  - BIOS/UEFI firmware serial number and version.
  - CPU model, stepping, and architecture flags.
  - Trusted Platform Module (TPM 2.0) presence and manufacturer identity [22].
  - Peripheral serials: Physical disk drive serials, GPU PCI IDs [4], and physical MAC addresses.
- **Dynamic Operating-System Workload Telemetry:** Reflects real-time system performance and workload state:
  - CPU Processor Utilization (%).
  - CPU Package Temperature ($^\circ\text{C}$).
  - System Run-Queue Load Average.
  - Virtual Memory Working Set Utilization (%).
  - Battery Charge Level (%) and AC Line Status.
  - Estimated CPU Package Power (Watts) [5].
- **Hardware Availability and Permissions:** Measurements like CPU package temperature and power draw cannot be read universally across all Windows machines without specialized vendor drivers or administrative permissions. In H-BRIDGE, the native Windows agent enforces an **honest sentinel policy (ADR-08)**: if a hardware sensor is unreadable or unsupported, it is explicitly reported as `NOT_APPLICABLE` and scored neutrally ($Z = 0.0$, representing the exact population baseline mean with zero deviation), accompanied by an explicit boolean missingness indicator (`is_missing = True`), rather than fabricating synthetic measurements.

#### 2.3.3 Machine-Learning Concepts Used in This Project
- **One-Class & Anomaly Detection:** In transaction verification, training datasets typically possess labeled observations for the enrolled account owner, while negative (impostor) data is either absent or limited. Models learn a statistical envelope representing normal behavior and flag significant deviations as anomalies. Common approaches include One-Class SVM [12, 15], Mahalanobis distance metrics [2, 3], and distance-based anomaly detectors [14].
- **Feature Extraction & Normalization:** Raw timestamped event streams must be converted into numerical feature vectors. Features are normalized using per-user enrollment parameters:
  $$Z_j = \frac{x_j - \mu_j}{\max(\sigma_j, 1.0 \times 10^{-4})}$$
  The variance floor ($1.0 \times 10^{-4}$) prevents division-by-zero on features with zero enrollment variance.
- **Ensemble Classification (Random Forest):** Supervised ensemble classifiers combine multiple decision trees to model complex non-linear feature interactions [5, 7, 15].
- **Probability Calibration:** The raw output of a Random Forest represents the fraction of decision trees voting for a class, which does not constitute a true Bayesian posterior probability. To ensure that decision thresholds correspond to meaningful risk levels, probability calibration techniques—such as Platt scaling (sigmoid calibration) or isotonic regression fitted on a separate validation split—must be applied if probabilistic guarantees are claimed.
- **Feature-Level Fusion:** Multimodal signals can be combined at the score level (averaging separate model outputs), the decision level (boolean logic), or the feature level. H-BRIDGE adopts **early feature-level fusion** [24], concatenating normalized BHS and BDS deviation vectors into a unified vector ($X_{\text{hybrid}} \in \mathbb{R}^{31}$) before model evaluation. High-dimensional feature concatenation allows the classifier to discover cross-modal correlations, provided that variance floors prevent numerical instability [24].
- **Evaluation Metrics:** Verification performance is evaluated using standard biometric criteria [14, 15]:
  - **False Acceptance Rate (FAR):** The proportion of impostor transactions incorrectly classified as legitimate.
  - **False Rejection Rate (FRR):** The proportion of legitimate transactions incorrectly flagged or rejected.
  - **Equal Error Rate (EER):** The operating threshold where $\text{FAR} = \text{FRR}$, indicating overall discrimination capacity.
  - **ROC-AUC:** The Area Under the Receiver Operating Characteristic Curve, quantifying discrimination across all decision thresholds.
- **Concept Drift & Adaptive Updating:** Human behavioral biometrics drift over time due to habituation or ergonomics. A static baseline profile becomes unrepresentative, causing FRRs to climb. Adaptive updating gradually adjusts baseline profiles using verified legitimate observations.

#### 2.3.4 Prior Art in Similar AI Solutions
Early host-based intrusion detection systems profiled user activity using standard-deviation thresholds, but suffered from high false-positive rates due to rigid boundaries [2]. Subsequent research by Legg et al. [3] improved anomaly detection by combining user and role profiles with PCA and Mahalanobis distance metrics.

Over the past two decades, researchers advanced specific modalities:
- Killourhy and Maxion [14] compared 14 anomaly detection algorithms on keystroke dynamics, establishing Manhattan and Euclidean distance baselines.
- Roth et al. [6] and Shen et al. [12] demonstrated that keystroke and mouse dynamics could authenticate users continuously during desktop sessions.
- In recent years, deep learning has been applied to behavioral and system logs:
  - **Lantzos et al. (2026):** Proposed continuous behavioral authentication via multi-expert BERT analysis [10]. Notably, this work focuses on Android system logs—analyzing mobile device state, network identity, battery timing, and Wi-Fi topology—rather than desktop keystroke or mouse dynamics.
  - **Podapati, Nigam, and Das (2025):** Published a comprehensive Systematization of Knowledge (SoK) on context- and behavior-aware adaptive authentication [9], identifying high user resistance to frequent authentication prompts, limited explainability, and elevated false-positive rates in existing adaptive mobile frameworks.
  - **Aneja et al. (2018):** Applied deep learning architectures to IoT device fingerprinting using network traffic timing signals [11].

---

### 2.4 Related Systems & Integrations

#### 2.4.1 Commercial and Academic Approaches
Modern fraud prevention systems combine several layers of evidence:
- **Commercial Behavioral Risk Platforms:** Platforms such as **BioCatch** and **BehavioSec (LexisNexis)** monitor in-session mouse dynamics, swipe behavior, and typing cadence to detect remote desktop takeovers and automated bots. Identity management systems like **Duo Security** and **Okta Adaptive MFA** evaluate IP reputation, geolocation velocity, and device management compliance to enforce risk-based step-up authentication.
- **FIDO2 / WebAuthn:** The **FIDO2 / WebAuthn** standard (combining W3C Web Authentication and the FIDO Client to Authenticator Protocol, CTAP [20]) provides hardware-backed public-key authentication using local platform authenticators (such as Windows Hello, Touch ID, or security keys). While FIDO2 provides cryptographic proof of device possession at login, it does not evaluate continuous behavioral biometrics or dynamic machine state during the session.

#### 2.4.2 Limitations of Prior Art
The literature reviewed reveals three recurring limitations:
1. **Modality Isolation:** Academic studies almost universally evaluate the human [6, 7, 8, 12, 14, 15] or the device [1, 4, 5, 11, 13, 16] in complete isolation. Few studies explore early feature-level fusion combining both signals.
2. **Offline Evaluation vs. Operational Context:** Most research prototypes are evaluated offline on static, pre-recorded CSV files. They do not demonstrate how data is harvested in real time from browser interfaces, how hardware extraction bypasses sandbox restrictions, or how verification integrates with an atomic financial ledger.
3. **User Friction and Prompt Fatigue:** As documented by Podapati et al. [9], continuous or overly sensitive verification prototypes frequently alienate users with intrusive authentication challenges and opaque "black-box" rejections.

#### 2.4.3 Enterprise Integration Patterns
In production environments, machine-learning verification models are integrated using several standard patterns:
- **RESTful Microservices:** The verification engine runs as an independent service (such as FastAPI). The web application sends telemetry payloads via JSON over TLS and receives an asynchronous risk score and policy decision.
- **Server-Side vs. Edge Inference:** Centralized server-side inference ensures that proprietary model weights and sensitive user reference profiles remain securely protected within the corporate perimeter. Edge (in-browser) inference reduces server load, but exposes model internals to reverse engineering and complicates profile synchronization.
- **Multi-Tiered Risk Flow:** Rather than imposing a binary pass/fail rule, systems employ a tri-state policy: low-risk requests pass (`ALLOW`), medium-risk requests trigger a step-up confirmation challenge (`CONFIRM`), and high-risk or hardware-mismatched requests are blocked (`REJECT`).

---

### 2.5 Datasets, Benchmarks & Data Pipeline

#### 2.5.1 Candidate Datasets
To evaluate the H-BRIDGE framework, several candidate data sources were analyzed:
- **Keystroke Dynamics:** The benchmark dataset compiled by Killourhy and Maxion [14], containing 51 subjects typing a static password string across 400 repetitions over multiple sessions.
- **Mouse Dynamics:** Public corpora, such as the Balabit Mouse Dynamics Challenge dataset and the fixed-task dataset of Shen et al. [12], capturing trajectory coordinates, velocity, and angular transitions.
- **Primary BHS Benchmark Dataset (Behaviour Biometrics Dataset [25]):** Hosted on Mendeley Data (`doi:10.17632/fnf8b85kr6.1`), this corpus provides keystroke, mouse, and touchscreen dynamics collected from **88 human participants** across **1,760 financial data-entry instances** (entering credit card credentials in a desktop interface), comprising 10 legitimate and 10 illegitimate trials per participant. The dataset is provided in raw JSON event logs and processed JSON/XLSX tabular representations.
- **Primary BDS Telemetry Dataset (`bds_device_telemetry_sample.csv`):** An internal project dataset comprising **29,432 continuous time-series records** captured from a reference workstation (`pc1`) at 10.0 Hz, tracking 6 operating-system performance counters across normal desktop activity (14,466 legitimate rows) and heavy processor stress/workload spikes (14,966 anomaly rows).

#### 2.5.2 Ground Truth and the Synthetic Pairing Protocol
In verification classification, ground truth is formulated across binary categories: Genuine ($y = 1$) vs. Impostor ($y = 0$).

Because the public BHS dataset does not contain host hardware telemetry, H-BRIDGE establishes a **two-stage evaluation protocol**:
1. **Independent Benchmark Evaluation:** BHS models are evaluated independently on the public dataset [25], while BDS models are evaluated independently on the collected workstation telemetry dataset.
2. **Hybrid Integration Evaluation (Constructed Pairing):** BHS behavioral trials are systematically associated with BDS telemetry records across four operational scenarios:
   - *Scenario 1 (Genuine):* Registered user paired with registered device telemetry $\rightarrow$ Expected: `ALLOW`.
   - *Scenario 2 (Impostor Human):* Different user paired with registered device telemetry $\rightarrow$ Expected: `CONFIRM` or `REJECT`.
   - *Scenario 3 (Impostor Device):* Registered user paired with unregistered device telemetry $\rightarrow$ Expected: `CONFIRM` or `REJECT`.
   - *Scenario 4 (Dual Impostor):* Different user paired with unregistered device telemetry $\rightarrow$ Expected: `REJECT`.

*Methodological Statement:* When evaluating models on constructed pairings, the hybrid results measure how well the feature-level fusion engine can process and classify multimodal signals simultaneously under simulated cross-modal conditions, rather than natural environmental co-variation. This limitation is formally acknowledged and documented.

#### 2.5.3 Data Preprocessing Pipeline
Raw biometric and telemetry data passes through a multi-stage preprocessing pipeline [8, 11, 15]:
1. **Validation & Filtering:** Input streams are validated against strict JSON schemas. Timestamp inversions and irregular events are discarded [8].
2. **Feature Extraction:** Raw keydown/keyup events are converted into timing durations (dwell, flight, and latency), while operating-system metrics are parsed into numeric indicators.
3. **Z-Score Normalization with Variance Floors:** Features are normalized using per-user enrollment parameters:
   $$Z_j = \frac{x_j - \mu_j}{\max(\sigma_j, 1.0 \times 10^{-4})}$$
   The variance floor prevents division-by-zero on features with zero enrollment variance.
4. **Missing Value Policy:** Missing BDS fields are explicitly encoded as `NOT_APPLICABLE` (scored neutrally as $Z = 0.0$ (exact baseline mean deviation), accompanied by an explicit missingness indicator), preventing missing sensor data from being mistaken for an intentional attack.

#### 2.5.4 Privacy and Ethical Governance
Collecting behavioral biometrics and hardware telemetry introduces significant privacy obligations. The H-BRIDGE pipeline follows strict data protection principles [3]:
- **Zero Keylogging Policy:** The browser event listener captures only the timing intervals between keystrokes; the actual characters, text strings, and card numbers typed by the user are never recorded or stored.
- **Informed Consent & Anonymization:** Telemetry records are stripped of personally identifiable information (PII) and bound to randomized UUIDs.
- **Encrypted Local Storage:** All baseline profiles and hardware identifiers are cryptographically hashed and sealed at rest.

---

### 2.6 Models & Architectures from Literature

#### 2.6.1 Survey of Model Families
Table 2.1 summarizes the model families investigated in the literature and their relevance to H-BRIDGE:

**Table 2.1: Model Families Evaluated in the Literature**

| Model Family | Examples in Literature | Typical Architecture or Method | Operational Strengths | Operational Limitations | Relevance to H-BRIDGE |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Statistical / Threshold** | Pannell & Ashman [2], Legg et al. [3] | Mean $\pm k\sigma$ limits, Mahalanobis distance, PCA | Extremely fast; zero training compute; simple interpretation | Brittle under natural behavioral variance; elevated false positives [2] | Evaluated as baseline; incorporated into Gate 1 checks |
| **Distance-Based Detectors** | Killourhy & Maxion [14] | Manhattan and Euclidean distance to mean template | Direct distance metric; no negative training data required | Requires threshold tuning; assumes linear feature relationships | Baseline benchmark for BHS keystroke verification |
| **One-Class Classifiers** | Shen et al. [12], Abramson & Aha [15] | Eigenspace transform, Random Subspace, One-Class SVM | Trains exclusively on positive enrollment data; effective outlier rejection | Sensitive to hyperparameter ($\nu, \gamma$) tuning; risk of overfitting [15] | Evaluated for single-user enrollment scenarios |
| **Ensemble Classifiers** | Botvinnik et al. [5], Brocardo et al. [7], Abramson & Aha [15] | Random Forest, ExtraTrees | Captures non-linear multimodal feature interactions; robust to noise | Requires representative background impostor data for training | **Adopted as primary H-BRIDGE fusion classifier** |
| **Convolutional Neural Networks** | Laor et al. [4], Aneja et al. [11] | 1D/2D CNNs operating on packet timing or execution plots | Discovers complex spatial/temporal representations | High computational latency; requires large datasets | Excluded from server inference to maintain $<50\text{ms}$ budget |
| **Transformer / Sequential Models** | Lantzos et al. [10] | Multi-expert BERT log analysis over event tokens | Models long-range sequential dependencies across interaction logs | High memory footprint; excessive inference latency for real-time web transactions | Excluded from real-time transaction loop; suitable for offline audit |

#### 2.6.2 The 31-Dimensional Feature Specification
A critical contribution of H-BRIDGE is early feature-level concatenation. The complete 31-dimensional feature vector ($X_{\text{hybrid}} \in \mathbb{R}^{31}$) is specified in Table 2.2:

**Table 2.2: Complete H-BRIDGE 31-Dimensional Feature Specification**

| Index | Feature Name | Source | Data Type | Extraction Method | Normalization & Preprocessing | Missing-Value Policy |
| :---: | :--- | :---: | :---: | :--- | :--- | :--- |
| **1** | `dwell_mean` | BHS | Numeric (s) | Mean key hold duration ($t_{\text{keyup}} - t_{\text{keydown}}$) | Z-score deviation against user profile ($\mu, \sigma$) with empirical variance floor ($\sigma_{\text{floor}} = 0.030$) | Impute baseline $Z = 0.0$ if no keys |
| **2** | `dwell_std` | BHS | Numeric (s) | Standard deviation of key hold durations | Z-score deviation against user profile ($\sigma_{\text{floor}} = 0.050$, soft-penalized $0.5\times$ when session variance $< \mu_\sigma$) | Impute baseline $Z = 0.0$ if $< 2$ keys |
| **3** | `dwell_median` | BHS | Numeric (s) | Median key hold duration (robust central tendency) | Z-score deviation against user profile ($\sigma_{\text{floor}} = 0.030$) | Impute baseline $Z = 0.0$ if no keys |
| **4** | `dwell_iqr` | BHS | Numeric (s) | Interquartile range ($Q_3 - Q_1$) of key hold durations | Z-score deviation against user profile ($\sigma_{\text{floor}} = 0.030$) | Impute baseline $Z = 0.0$ if $< 2$ keys |
| **5** | `flight_mean` | BHS | Numeric (s) | Mean inter-key transition latency ($t_{\text{keydown}, i+1} - t_{\text{keyup}, i}$) | Z-score deviation against user profile ($\sigma_{\text{floor}} = 0.200$) | Impute baseline $Z = 0.0$ if no transitions |
| **6** | `flight_std` | BHS | Numeric (s) | Standard deviation of inter-key transition latencies | Z-score deviation against user profile ($\sigma_{\text{floor}} = 0.250$, soft-penalized $0.5\times$ when session variance $< \mu_\sigma$) | Impute baseline $Z = 0.0$ if $< 2$ transitions |
| **7** | `flight_median` | BHS | Numeric (s) | Median inter-key flight latency | Z-score deviation against user profile ($\sigma_{\text{floor}} = 0.150$) | Impute baseline $Z = 0.0$ if no transitions |
| **8** | `flight_iqr` | BHS | Numeric (s) | Interquartile range of inter-key flight latencies | Z-score deviation against user profile ($\sigma_{\text{floor}} = 0.200$, soft-penalized $0.5\times$ when session variance $< \mu_\sigma$) | Impute baseline $Z = 0.0$ if $< 2$ transitions |
| **9** | `zero_flight_ratio` | BHS | Numeric (ratio) | Proportion of near-zero flight transitions (overlapping keys) | Z-score deviation against user profile ($\sigma_{\text{floor}} = 0.050$) | Neutral $Z = 0.0$ if no transitions |
| **10** | `key_rate` | BHS | Numeric (keys/s) | Active keystroke rate (burst-adjusted typing speed) | Z-score deviation against user profile ($\sigma_{\text{floor}} = 1.0$) | Impute baseline $Z = 0.0$ if no input |
| **11** | `total_key_time` | BHS | Numeric (s) | Cumulative active typing duration across transaction fields | Task-length volume counter: bounded at $Z \le 0.3$ during cross-task verification | Impute baseline $Z = 0.0$ if no input |
| **12** | `dwell_flight_ratio` | BHS | Numeric (ratio) | Ratio of mean dwell duration to mean flight duration | Z-score deviation against user profile ($\sigma_{\text{floor}} = 0.15$) | Impute baseline $Z = 0.0$ if zero flight |
| **13** | `traj_mean` | BHS | Numeric (px) | Mean cursor stroke trajectory displacement distance | Z-score deviation against user profile ($\sigma_{\text{floor}} = 150.0$) | Impute baseline $Z = 0.0$ if mouse unused |
| **14** | `traj_std` | BHS | Numeric (px) | Standard deviation of mouse stroke trajectory lengths | Z-score deviation against user profile ($\sigma_{\text{floor}} = 120.0$) | Impute baseline $Z = 0.0$ if mouse unused |
| **15** | `traj_sum` | BHS | Numeric (px) | Cumulative cursor travel distance during form navigation | Task-length volume counter: bounded at $Z \le 0.3$ during cross-task verification | Impute baseline $Z = 0.0$ if mouse unused |
| **16** | `mouse_vel_mean` | BHS | Numeric (px/s) | Mean cursor velocity during active pointer strokes | Z-score deviation against user profile ($\sigma_{\text{floor}} = 180.0$) | Impute baseline $Z = 0.0$ if mouse unused |
| **17** | `mouse_vel_std` | BHS | Numeric (px/s) | Standard deviation of cursor stroke velocities | Z-score deviation against user profile ($\sigma_{\text{floor}} = 140.0$) | Impute baseline $Z = 0.0$ if mouse unused |
| **18** | `mouse_straight_mean` | BHS | Numeric (ratio) | Mean trajectory straightness ratio (displacement / arc length) | Z-score deviation against user profile ($\sigma_{\text{floor}} = 0.15$) | Impute baseline $Z = 0.0$ if mouse unused |
| **19** | `movement_count` | BHS | Numeric (count) | Total count of segmented cursor stroke movements | Task-length volume counter: bounded at $Z \le 0.3$ during cross-task verification | Impute baseline $Z = 0.0$ if mouse unused |
| **20** | `dwell_count` | BHS | Numeric (count) | Total count of key-press dwell intervals | Task-length volume counter: bounded at $Z \le 0.3$ during cross-task verification | Impute baseline $Z = 0.0$ if no keys |
| **21** | `flight_count` | BHS | Numeric (count) | Total count of inter-key flight intervals | Task-length volume counter: bounded at $Z \le 0.3$ during cross-task verification | Impute baseline $Z = 0.0$ if no transitions |
| **22** | `bhs_manhattan_dist` | BHS | Numeric (float) | $\sum_{i=1}^{21} \|Z_i\|$ across normalized BHS deviation features | Appended summary deviation metric | Computed from available features |
| **23** | `bhs_euclidean_dist` | BHS | Numeric (float) | $\sqrt{\sum_{i=1}^{21} Z_i^2}$ across normalized BHS deviation features | Appended summary deviation metric | Computed from available features |
| **24** | `cpu_temperature_z` | BDS | Numeric (float) | CPU package temperature ($^\circ\text{C}$) via host agent | Z-score deviation against device baseline ($\sigma_{\text{floor}} = 1.0$) | Impute baseline $Z = 0.0$ (`NOT_APPLICABLE`) |
| **25** | `cpu_usage_z` | BDS | Numeric (float) | Total CPU utilization percentage (%) via `psutil` | Z-score deviation against device baseline ($\sigma_{\text{floor}} = 2.0$) | Impute baseline $Z = 0.0$ if unreadable |
| **26** | `cpu_load_z` | BDS | Numeric (float) | Operating system run-queue load average | Z-score deviation against device baseline ($\sigma_{\text{floor}} = 0.5$) | Impute baseline $Z = 0.0$ if unreadable |
| **27** | `memory_usage_z` | BDS | Numeric (float) | Virtual memory RAM working set percentage (%) | Z-score deviation against device baseline ($\sigma_{\text{floor}} = 1.0$) | Impute baseline $Z = 0.0$ if unreadable |
| **28** | `battery_level_z` | BDS | Numeric (float) | Battery charge percentage or AC power state | Z-score deviation against device baseline ($\sigma_{\text{floor}} = 1.0$) | Impute baseline $Z = 0.0$ for AC desktop |
| **29** | `cpu_power_z` | BDS | Numeric (float) | Estimated CPU package power draw (Watts) | Z-score deviation against device baseline ($\sigma_{\text{floor}} = 1.5$) | Impute baseline $Z = 0.0$ (`NOT_APPLICABLE`) |
| **30** | `bds_manhattan_dist` | BDS | Numeric (float) | $\sum_{j=24}^{29} \|Z_j\|$ across normalized BDS telemetry deviations | Appended summary deviation metric | Computed from available features |
| **31** | `bds_euclidean_dist` | BDS | Numeric (float) | $\sqrt{\sum_{j=24}^{29} Z_j^2}$ across normalized BDS telemetry deviations | Appended summary deviation metric | Computed from available features |

*Important Architectural Distinction:* Static hardware identifiers (SMBIOS UUID, motherboard serial, BIOS serial, CPU model, and TPM presence) are **never** treated as continuous numeric features in the 31-dimensional vector. They are evaluated independently by **Gate 1** (`static_bds_service.py`) using deterministic string matching and anti-spoofing rules.

*Cross-Task Variance & Volume Normalization:* To prevent false biometric rejections when users transition between free-text paragraph enrollment and short structured bank transfer forms, H-BRIDGE establishes three feature normalization principles: (1) empirical variance floors ($\sigma_{\text{floor}}$) derived from the 1,760-session Mendeley corpus prevent zero-variance collapse; (2) a consistency softening factor ($Z \times 0.5$) ensures users are not penalized for typing cleaner or more steadily in form inputs; and (3) task-length volume counters are bounded ($Z \le 0.3$) so character count differences do not trigger false fraud alarms.

#### 2.6.3 Inference-Time Constraints
In an online banking application, verification occurs synchronously during transaction submission. The entire end-to-end execution chain—comprising payload reception, cryptographic signature verification, database profile retrieval, feature extraction, Z-score normalization, model inference, and ledger update—must execute within an acceptable delay, well under 2.0 seconds total, with server-side processing under 50 milliseconds. Classical ensemble models (Random Forest) execute in less than 5 milliseconds on a standard multi-core server CPU, whereas deep neural networks or transformers introduce significant execution overhead without delivering proportional gains in transaction-level accuracy [6, 7, 12].

---

### 2.7 Tools, Frameworks, and MLOps Considerations

Building a reliable verification framework requires a modern software engineering and machine-learning stack:
- **Model Training & Data Science:** Developed in **Python 3.12** using **Scikit-Learn** [23] for ensemble classifiers, **NumPy** and **SciPy** for numerical routines and distance calculations, and **Pandas** for dataset handling.
- **Inference Serving:** Implemented using **FastAPI**, an asynchronous, high-performance web framework capable of handling concurrent transaction requests with minimal latency.
- **Model Serialization & Artifact Storage:** Trained models, feature schemas, and normalization parameters are serialized using **Joblib** into version-tagged artifacts (`.joblib` / `.json`), ensuring identical inference pipelines between training and production.
- **Version Control & Artifact Tracking:** Source code is managed via **Git**, while dataset manifests and model checkpoints are cataloged with SHA-256 cryptographic hashes.
- **Automated Testing (CI/CD):** Automated test suites implemented in **Pytest** validate unit functionality, API contracts, adversarial edge cases, and cryptographic signature verification.
- **Containerization & Deployment:** The backend API, verification engine, and database are packaged using **Docker Compose** to ensure reproducible runtime environments.
- **Monitoring & Retraining:** Verification logs capture transaction decision distributions, score histograms, and false-rejection feedback to detect operational concept drift. Periodic adaptive updates are scheduled to assimilate legitimate behavioral changes over multi-week intervals (initial 3-to-4-week baseline window).

---

### 2.8 Security, Privacy & Ethical Considerations

#### 2.8.1 Data Protection Regulations & GDPR Compliance
Biometric interaction patterns and hardware configurations constitute personal data under international regulations, notably the European Union General Data Protection Regulation (GDPR):
- **GDPR Article 9 (Special Category Data):** Biometric data is treated as special-category personal data when processed for the purpose of uniquely identifying a natural person. H-BRIDGE enforces strict data minimization:
  1. *Zero Keylogging Policy:* The browser event listener intercepts exclusively timing differences between events; keystroke scan codes and character literals are discarded immediately at the browser event loop.
  2. *Pseudonymization & Cryptographic Hashing:* Device identifiers (MAC addresses, motherboard serials, disk IDs) are hashed using SHA-256 with an application salt prior to database storage.
  3. *Right to Erasure (Article 17):* Registered users can inspect and delete enrolled behavioral profiles and device bindings via the user settings interface.
- **GDPR Article 22 (Automated Individual Decision-Making):** Applies to decisions based solely on automated processing that produce legal or similarly significant effects. H-BRIDGE ensures compliance by providing human-readable reason codes for all decisions and establishing an out-of-band step-up confirmation mechanism (`CONFIRM`), ensuring that ambiguous automated assessments do not result in arbitrary account lockouts.

#### 2.8.2 Protection of Stored Profiles & In-Transit Telemetry
All communication between client browsers, native Windows agents, and backend services enforces TLS 1.3 encryption. On the host endpoint, the agent's private signing key is sealed using the **Windows Data Protection API (DPAPI)**, binding the cryptographic key directly to the user's Windows login security context. On the server, stored user reference templates are encrypted at rest using AES-256-GCM.

#### 2.8.3 Profile Poisoning Defenses and Feedback Loops
An inherent vulnerability in adaptive biometric systems is **profile poisoning**: if an unauthorized intruder executes a sequence of transactions, an unconstrained adaptive updater might assimilate the attacker's behavioral patterns into the user's reference template. Furthermore, relying uncritically on `ALLOW` decisions creates a potential feedback loop, because an `ALLOW` decision is not absolute proof of legitimacy.

H-BRIDGE mitigates this risk through a multi-tier defense:
1. **Strict Trust Gating:** Updates occur only when all three conditions are met:
   $$\text{Update Permitted} \iff \text{Decision} == \text{`ALLOW'} \quad \wedge \quad \text{Gate 1 Verified} \quad \wedge \quad S \ge \tau_{\text{high}}$$
2. **Bounded Exponential Moving Average (EWMA):** Baseline updates apply a conservative learning rate ($\alpha = 0.10$):
   $$\mu_{\text{new}} = (1 - \alpha) \mu_{\text{old}} + \alpha x_{\text{observed}}$$
   This limits the influence of any single transaction on the user's reference template.
3. **Auditability and Rollback:** Historical profile versions are retained with timestamped snapshots, allowing security administrators to roll back corrupted profiles if fraudulent activity is identified post-transaction.

#### 2.8.4 Accessibility, Bias & Fairness
Individual interaction rhythms vary across users with motor impairments, tremors, or temporary physical injuries, as well as users utilizing ergonomic keyboards. Rigid binary security systems disenfranchise these users with chronic false rejections. H-BRIDGE addresses this through its **tri-state policy**: borderline scores are never summarily rejected; instead, they trigger a secure step-up confirmation flow (`CONFIRM`), providing a fair, non-punitive verification fallback.

---

### 2.9 Comparative Analysis & Gap Identification

Table 2.3 provides a systematic comparative analysis contrasting H-BRIDGE with prominent research prototypes and commercial systems from the literature:

**Table 2.3: Systematic Comparison of Related Work vs. H-BRIDGE**

| Study / System | Human Biometrics (BHS) | Device Telemetry (BDS) | Fusion Strategy | Adaptive Baseline Updating | Deployed in Live Financial Workflow |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Keystroke & Mouse Studies**<br>(Roth [6], Gamboa [8], Shen [12], Killourhy [14]) | **Yes**<br>(Dwell, flight, trajectory) | **No**<br>(Ignored) | None (Single modality) | Limited or static templates | **No**<br>(Evaluated offline on static datasets) |
| **Stylometry & Log Models**<br>(Brocardo [7], Lantzos [10]) | **Yes**<br>(Stylometry, BERT logs) | **No**<br>(Ignored) | None (Text / event sequences) | **No** | **No**<br>(Post-hoc forensic evaluation) |
| **Silicon & Hardware Fingerprinting**<br>(Marian [1], Laor [4], Botvinnik [5], Aneja [11], Uluagac [13], Bezawada [16]) | **No**<br>(Unaware of user) | **Yes**<br>(GPU, RAPL power, network, WMI) | None (Hardware only) | **No** (Static hardware) | **No**<br>(Standalone measurement probes) |
| **Profile-Based Anomaly Detectors**<br>(Pannell & Ashman [2], Legg et al. [3]) | **Partly**<br>(Command frequencies) | **Partly**<br>(Host workstation IDs) | Score / Engine weighting [2] | **No** | **Prototype**<br>(Synthetic enterprise logs) |
| **Mobile Adaptive Auth Frameworks**<br>(Podapati et al. [9]) | **Yes**<br>(Touchscreen, gait) | **Partly**<br>(Mobile sensor context) | Multi-score heuristics | Discussed conceptually | **Mobile / Continuous**<br>(High prompt fatigue reported) |
| **Commercial Identity Platforms**<br>(BioCatch, BehavioSec, Duo Security) | **Yes** (Commercial closed-source) | **Partly** (Browser cookies, IP, OS) | Proprietary score-level risk scoring | Proprietary closed algorithms | **Yes**<br>(Enterprise cloud platforms) |
| **H-BRIDGE (This Work)** | **Yes**<br>(Keystroke dwell/flight, mouse dynamics) | **Yes**<br>(WMI hardware UUIDs, OS kernel telemetry) | **Feature-Level Concatenation**<br>($X_{\text{hybrid}} \in \mathbb{R}^{31}$) | **Yes**<br>(Bounded EWMA, poisoning safeguards) | **Yes**<br>(Fullstack banking ledger + Windows agent) |

#### Research Gap Identified in the Literature
Within the reviewed academic literature, a clear gap exists: **prior published research prototypes evaluate human behavioral biometrics and host device telemetry almost exclusively as separate, isolated mechanisms, typically evaluated offline without end-to-end integration into a live transaction workflow.** 

Commercial systems combine multiple signals, but rely on proprietary, closed-source risk scoring engines that cannot be independently reproduced or audited by the research community. H-BRIDGE fills this gap by delivering an open, reproducible framework combining deterministic hardware checks with a 31-dimensional feature-level fusion classifier embedded in an atomic banking workflow.

---

### 2.10 Initial System/Model Design Rationale

Based on the review of the literature, the H-BRIDGE architecture was designed around four core technical decisions:

1. **Option A Machine Learning Architecture:** To provide a rigorous scientific evaluation supporting Research Objective RO-4, H-BRIDGE trains and evaluates three separate models:
   - *BHS-Only Model:* Evaluates 23 keystroke and mouse deviation features.
   - *BDS-Only Model:* Evaluates 8 operating-system telemetry deviation features.
   - *Hybrid Fusion Model:* Evaluates the concatenated 31-dimensional feature vector ($X_{\text{hybrid}}$).
   These models are preceded by **Gate 1**, an independent deterministic hardware identity check.
2. **Feature-Level Concatenation Rationale:** Feature-level fusion was selected over score-level fusion because it allows the ensemble classifier to discover cross-modal interactions (such as correlations between typing cadence and system workload) before producing a decision probability.
3. **Server-Side Inference Rationale:** All feature extraction, normalization, profile storage, and model inference execute on the server. This keeps proprietary model weights and sensitive user baseline profiles securely within the enterprise perimeter, enables centralized audit logging, simplifies adaptive profile updates, and avoids client-side device performance bottlenecks.
4. **Five-Stage Transaction Verification Flow:**
   1. The browser captures interaction timing during input, while the native Windows agent collects hardware identifiers and performance telemetry.
   2. On submission, the client transmits the payload signed with the agent's Ed25519 key, bound to a fresh challenge nonce and transaction material digest (`tx_digest`).
   3. The verification service validates the digital signature, evaluates Gate 1 hardware consistency, normalizes the 31-dimensional feature vector, loads the user's reference profile, and executes model inference.
   4. The decision engine maps the hardware status and model probability to policy outcomes (`ALLOW`, `CONFIRM`, `REJECT`) and returns the verdict and scores to the application.
   5. If cleared (`ALLOW`), the banking ledger commits the atomic transfer, and the observation is queued to adaptively update the reference template.

---

### 2.11 Conclusion

This chapter reviewed the academic literature, empirical benchmarks, and system integration patterns governing behavioral biometrics, device fingerprinting, and transaction security. It established that traditional single-source authentication mechanisms cannot resolve the critical gap between session possession and human identity. By examining the limitations of prior art, the chapter identified the need for a transaction-triggered, feature-level fused verification framework. The chapter defined the complete 31-dimensional feature specification, addressed Random Forest probability calibration, and established the Option A multi-model architecture.

Chapter 3 builds directly upon these foundations by defining the formal requirements, detailing dataset specifications and preprocessing pipelines, specifying complete REST API contracts, and establishing testing, deployment, and acceptance criteria for the H-BRIDGE framework.

---

# CHAPTER 3: SYSTEM ANALYSIS, DATA COLLECTION & REQUIREMENTS

---

### 3.1 Introduction

The H-BRIDGE system bridges two interdependent technical domains: Artificial Intelligence research and enterprise application engineering. Neither domain can fulfill the verification mandate in isolation:
- **The AI Requirements:** Define the benchmark datasets, preprocessing transformations, 31-dimensional feature vector, machine-learning models, and evaluation protocols needed to determine whether an in-flight transaction is consistent with the legitimate user and device (Chapters 1 and 2).
- **The Application Requirements:** Define the client-side data collectors, native host Windows agent, cryptographic key protection, atomic double-entry banking ledgers, and responsive user interfaces that execute verification decisions in real time.

An AI model that meets theoretical accuracy targets but introduces excessive inference latency cannot be deployed in a live financial workflow; conversely, a banking application lacking a mathematically validated multimodal model possesses no intelligence to prevent session hijacking. Therefore, both dimensions are specified in unison and linked through an authoritative Application Programming Interface (API) contract (Section 3.5).

#### Organization of the Chapter
- **Section 3.2** specifies the datasets, the 31-dimensional feature vector, sensor availability policies, and data partitioning protocols.
- **Section 3.3** formalizes the system's Functional Requirements across Application (AFR) and AI Model (MFR) boundaries.
- **Section 3.4** specifies Non-Functional Requirements (NFR) governing performance budgets, model lifecycle, security, compliance, and integration (INT).
- **Section 3.5** provides the complete API specification, including endpoint definitions, input/output schemas, standardized error codes, and the authoritative decision truth table.
- **Section 3.6** details the architectural analysis justifying server-side inference over on-device execution.
- **Section 3.7** establishes the testing, evaluation, and operational drift monitoring frameworks.
- **Section 3.8** outlines deployment, containerization, and DevOps specifications.
- **Section 3.9** details the team composition and technical skills required to deliver the system.
- **Section 3.10** establishes the formal Acceptance Criteria and project deliverables.

#### Conventions & Priority Scheme
Requirements throughout this chapter utilize standardized identifiers:
- `AFR-xx`: Application Functional Requirements
- `MFR-xx`: Machine Learning Functional Requirements
- `NFR-xx`: Non-Functional & Quality Requirements
- `INT-xx`: System Integration Requirements

Each requirement is assigned a priority based on the standard MoSCoW classification:
- **Must:** Essential capability required for the core verification and transaction workflow to function.
- **Should:** High-priority feature expected in production, but the core verification loop can execute without it.
- **Could:** Optional enhancement or future capability that enriches monitoring or operational flexibility.

Numerical values presented in Section 3.4 represent concrete design budgets to be verified empirically during acceptance testing.

---

### 3.2 Data Collection & Dataset Specifications

#### 3.2.1 BHS Dataset
To train and evaluate the Behavioral Human Signature (BHS) models on realistic desktop financial interactions, H-BRIDGE utilizes the public **Behaviour Biometrics Dataset** [25], published on Mendeley Data.

**Table 3.1: Specification of the Public BHS Benchmark Dataset**

| Property | Specification |
| :--- | :--- |
| **Dataset Source** | Mendeley Data, doi: `10.17632/fnf8b85kr6.1` [25] |
| **Participant Count** | 88 human subjects |
| **Session Structure** | 1 experimental recording session per participant (88 unique sessions) |
| **Trial Instances** | 20 data-entry instances per session (1,760 total transaction instances):<br>• 10 genuine/legitimate trials per participant<br>• 10 illegitimate/impostor trials per participant |
| **Data-Entry Task** | Realistic entry of 16-digit credit card numbers, expiration dates, and cardholder details within a desktop graphical user interface |
| **Captured Modalities** | Keystroke dynamics (timing intervals), mouse dynamics, and touchscreen interactions |
| **Data Formats** | Raw microsecond-timestamped JSON event files and processed tabular feature representations in JSON and spreadsheet (XLSX) formats |
| **Ground-Truth Labels** | Binary: Legitimate = `1`, Illegitimate = `0`. Illegitimate instances consist of other subjects entering identical card credentials under adversarial simulation |

#### 3.2.2 BDS Data & Sensor Availability Policy
The Behavioral Device Signature (BDS) describes the physical and operational characteristics of the client workstation. Because modern browser security sandboxes prohibit JavaScript from accessing physical hardware serials or low-level kernel counters, BDS telemetry is collected by the H-BRIDGE native Windows agent executing via Windows Management Instrumentation (WMI) and Common Information Model (CIM) providers.

**Table 3.2: BDS Hardware and Operational Telemetry Field Groups**

| Group | Field Examples | Nature | Purpose in Verification |
| :--- | :--- | :--- | :--- |
| **Platform Identifiers** | SMBIOS System UUID, Motherboard Serial Number, BIOS Firmware Serial and Version [21] | **Static** | Deterministic hardware consistency check (Gate 1); zero-tolerance matching |
| **Component Properties** | Processor Model & Stepping, Physical Storage Controller Serial, Dedicated GPU PCI ID [4], Primary MAC Address | **Static** | Secondary deterministic silicon verification (Gate 1) |
| **Operating System Telemetry** | CPU Processor Utilization (%), CPU Package Temperature ($^\circ\text{C}$), Virtual Memory Working Set (%), Estimated TDP Power Draw [5] | **Dynamic** | Workload anomaly detection (Gate 2); continuous state verification against physical workstation baseline (RAM: $60.0\% \pm 18.0\%$, CPU: $25.0\% \pm 22.0\%$) |
| **Collection Metadata** | Microsecond Timestamp, Pseudonymous Device ID, OS Version/Build, Agent Execution Status (`complete`, `partial`, `failed`) | **Control** | Cryptographic payload attestation, freshness verification, and audit logging |

**Collection Governance Rules and Sensor Availability (ADR-08):**
1. **Informed User Consent:** Device telemetry is captured only after the user explicitly registers the workstation during the account enrollment wizard.
2. **Pseudonymization & Cryptographic Hashing:** Raw hardware strings (e.g., motherboard serials and MAC addresses) are never stored in plain text; they are cryptographically salted and hashed using SHA-256 before database persistence.
3. **Hardware Root of Trust & Signing:** The Windows agent generates an asymmetric Ed25519 key pair [29], sealing the private key using the Windows Data Protection API (DPAPI). All BDS telemetry submissions are cryptographically signed, enforcing transaction-level dynamic linking in alignment with European Banking Authority PSD2 RTS Article 5 [26] and NIST SP 800-63B guidelines [27].
4. **TPM Information Boundary:** While the presence of a Trusted Platform Module (TPM 2.0) is recorded as a platform indicator, it is utilized as an informational security sentinel rather than a cryptographically attested endorsement certificate [22].
5. **Honest Sentinel Policy (ADR-08):** Advanced physical measurements—specifically CPU package temperature and estimated CPU package power—are hardware-, driver-, and permission-dependent on Windows systems. If these sensors are unavailable on a user's machine, the host agent explicitly reports their status as `NOT_APPLICABLE` with a `None` value. The verification engine assigns them a neutral baseline deviation ($Z = 0.0$, representing the exact population baseline mean with zero distance penalty), accompanied by an explicit boolean missingness indicator (`is_missing = True`), ensuring that unmeasurable sensors are never populated with fabricated numbers nor unfairly penalize authentic users.

#### 3.2.3 Two-Stage Evaluation and the Hybrid Dataset
Because public biometrics repositories rarely capture paired human behavioral biometrics and host machine telemetry from the same physical computer session, H-BRIDGE establishes a **two-stage research evaluation protocol**:

1. **Stage 1: Independent Benchmark Evaluations**
   - *BHS Benchmark:* Evaluates keystroke and mouse anomaly detection exclusively on the public 88-subject Behaviour Biometrics Dataset [25].
   - *BDS Benchmark:* Evaluates device workload anomaly detection on the 29,432-sample workstation telemetry dataset (`bds_device_telemetry_sample.csv`), which was synthetically generated using hardware model baselines to model authentic and high-load/anomalous desktop operating states.
2. **Stage 2: Hybrid Integration Evaluation (Constructed Association)**
   - BHS interaction observations from the benchmark corpus are systematically joined with BDS host telemetry records across four standardized operational scenarios:

**Table 3.3: Hybrid Dataset Pairing Scenarios and Verification Truth Matrix**

| Scenario ID | Scenario Name | User Identity | Device Identity | Operational Context | Target Decision |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **SC-1** | **Genuine Transaction** | Enrolled Account Owner | Registered Client Device | Legitimate user operating their trusted workstation | **`ALLOW`** |
| **SC-2** | **Impostor Human** | Unauthorized Individual | Registered Client Device | Physical session takeover on an unlocked computer [3] | **`REJECT`** or **`CONFIRM`** |
| **SC-3** | **Impostor Device** | Enrolled Account Owner | Unregistered Client Device | Stolen credentials or session token replay from attacker machine | **`REJECT`** or **`CONFIRM`** |
| **SC-4** | **Dual Impostor** | Unauthorized Individual | Unregistered Client Device | Automated credential stuffing / botnet transfer attempt | **`REJECT`** |

*Explicit Limitation Statement:* The hybrid evaluation measures the discrimination and classification capability of the feature-level fusion engine under constructed cross-modal associations. It serves as an architectural integration benchmark and simulation, not as evidence of natural co-recorded correlation between human biometrics and host machine telemetry.

#### 3.2.4 Preprocessing & The 31-Dimensional Feature Vector
Incoming telemetry is processed through an automated pipeline: validation, noise cleaning, Z-score normalization with variance floors, and feature concatenation.

Table 3.4 defines the complete 31-dimensional feature vector ($X_{\text{hybrid}} \in \mathbb{R}^{31}$) evaluated by the fusion model:

**Table 3.4: Complete 31-Dimensional Feature Specification**

| Index | Feature Name | Source | Data Type | Extraction Method | Normalization & Preprocessing | Missing-Value Policy |
| :---: | :--- | :---: | :---: | :--- | :--- | :--- |
| **1** | `dwell_mean` | BHS | Numeric (s) | Mean key hold duration ($t_{\text{keyup}} - t_{\text{keydown}}$) | Z-score deviation against user profile ($\mu, \sigma$) with empirical variance floor ($\sigma_{\text{floor}} = 0.030$) | Impute baseline $Z = 0.0$ if no keys |
| **2** | `dwell_std` | BHS | Numeric (s) | Standard deviation of key hold durations | Z-score deviation against user profile ($\sigma_{\text{floor}} = 0.050$, soft-penalized $0.5\times$ when session variance $< \mu_\sigma$) | Impute baseline $Z = 0.0$ if $< 2$ keys |
| **3** | `dwell_median` | BHS | Numeric (s) | Median key hold duration (robust central tendency) | Z-score deviation against user profile ($\sigma_{\text{floor}} = 0.030$) | Impute baseline $Z = 0.0$ if no keys |
| **4** | `dwell_iqr` | BHS | Numeric (s) | Interquartile range ($Q_3 - Q_1$) of key hold durations | Z-score deviation against user profile ($\sigma_{\text{floor}} = 0.030$) | Impute baseline $Z = 0.0$ if $< 2$ keys |
| **5** | `flight_mean` | BHS | Numeric (s) | Mean inter-key transition latency ($t_{\text{keydown}, i+1} - t_{\text{keyup}, i}$) | Z-score deviation against user profile ($\sigma_{\text{floor}} = 0.200$) | Impute baseline $Z = 0.0$ if no transitions |
| **6** | `flight_std` | BHS | Numeric (s) | Standard deviation of inter-key transition latencies | Z-score deviation against user profile ($\sigma_{\text{floor}} = 0.250$, soft-penalized $0.5\times$ when session variance $< \mu_\sigma$) | Impute baseline $Z = 0.0$ if $< 2$ transitions |
| **7** | `flight_median` | BHS | Numeric (s) | Median inter-key flight latency | Z-score deviation against user profile ($\sigma_{\text{floor}} = 0.150$) | Impute baseline $Z = 0.0$ if no transitions |
| **8** | `flight_iqr` | BHS | Numeric (s) | Interquartile range of inter-key flight latencies | Z-score deviation against user profile ($\sigma_{\text{floor}} = 0.200$, soft-penalized $0.5\times$ when session variance $< \mu_\sigma$) | Impute baseline $Z = 0.0$ if $< 2$ transitions |
| **9** | `zero_flight_ratio` | BHS | Numeric (ratio) | Proportion of near-zero flight transitions (overlapping keys) | Z-score deviation against user profile ($\sigma_{\text{floor}} = 0.050$) | Neutral $Z = 0.0$ if no transitions |
| **10** | `key_rate` | BHS | Numeric (keys/s) | Active keystroke rate (burst-adjusted typing speed) | Z-score deviation against user profile ($\sigma_{\text{floor}} = 1.0$) | Impute baseline $Z = 0.0$ if no input |
| **11** | `total_key_time` | BHS | Numeric (s) | Cumulative active typing duration across transaction fields | Task-length volume counter: bounded at $Z \le 0.3$ during cross-task verification | Impute baseline $Z = 0.0$ if no input |
| **12** | `dwell_flight_ratio` | BHS | Numeric (ratio) | Ratio of mean dwell duration to mean flight duration | Z-score deviation against user profile ($\sigma_{\text{floor}} = 0.15$) | Impute baseline $Z = 0.0$ if zero flight |
| **13** | `traj_mean` | BHS | Numeric (px) | Mean cursor stroke trajectory displacement distance | Z-score deviation against user profile ($\sigma_{\text{floor}} = 150.0$) | Impute baseline $Z = 0.0$ if mouse unused |
| **14** | `traj_std` | BHS | Numeric (px) | Standard deviation of mouse stroke trajectory lengths | Z-score deviation against user profile ($\sigma_{\text{floor}} = 120.0$) | Impute baseline $Z = 0.0$ if mouse unused |
| **15** | `traj_sum` | BHS | Numeric (px) | Cumulative cursor travel distance during form navigation | Task-length volume counter: bounded at $Z \le 0.3$ during cross-task verification | Impute baseline $Z = 0.0$ if mouse unused |
| **16** | `mouse_vel_mean` | BHS | Numeric (px/s) | Mean cursor velocity during active pointer strokes | Z-score deviation against user profile ($\sigma_{\text{floor}} = 180.0$) | Impute baseline $Z = 0.0$ if mouse unused |
| **17** | `mouse_vel_std` | BHS | Numeric (px/s) | Standard deviation of cursor stroke velocities | Z-score deviation against user profile ($\sigma_{\text{floor}} = 140.0$) | Impute baseline $Z = 0.0$ if mouse unused |
| **18** | `mouse_straight_mean` | BHS | Numeric (ratio) | Mean trajectory straightness ratio (displacement / arc length) | Z-score deviation against user profile ($\sigma_{\text{floor}} = 0.15$) | Impute baseline $Z = 0.0$ if mouse unused |
| **19** | `movement_count` | BHS | Numeric (count) | Total count of segmented cursor stroke movements | Task-length volume counter: bounded at $Z \le 0.3$ during cross-task verification | Impute baseline $Z = 0.0$ if mouse unused |
| **20** | `dwell_count` | BHS | Numeric (count) | Total count of key-press dwell intervals | Task-length volume counter: bounded at $Z \le 0.3$ during cross-task verification | Impute baseline $Z = 0.0$ if no keys |
| **21** | `flight_count` | BHS | Numeric (count) | Total count of inter-key flight intervals | Task-length volume counter: bounded at $Z \le 0.3$ during cross-task verification | Impute baseline $Z = 0.0$ if no transitions |
| **22** | `bhs_manhattan_dist` | BHS | Numeric (float) | $\sum_{i=1}^{21} \|Z_i\|$ across normalized BHS deviation features | Appended summary deviation metric | Computed from available features |
| **23** | `bhs_euclidean_dist` | BHS | Numeric (float) | $\sqrt{\sum_{i=1}^{21} Z_i^2}$ across normalized BHS deviation features | Appended summary deviation metric | Computed from available features |
| **24** | `cpu_temperature_z` | BDS | Numeric (float) | CPU package temperature ($^\circ\text{C}$) via host agent | Z-score deviation against device baseline ($\sigma_{\text{floor}} = 1.0$) | Impute baseline $Z = 0.0$ (`NOT_APPLICABLE`) |
| **25** | `cpu_usage_z` | BDS | Numeric (float) | Total CPU utilization percentage (%) via `psutil` | Z-score deviation against device baseline ($\sigma_{\text{floor}} = 2.0$) | Impute baseline $Z = 0.0$ if unreadable |
| **26** | `cpu_load_z` | BDS | Numeric (float) | Operating system run-queue load average | Z-score deviation against device baseline ($\sigma_{\text{floor}} = 0.5$) | Impute baseline $Z = 0.0$ if unreadable |
| **27** | `memory_usage_z` | BDS | Numeric (float) | Virtual memory RAM working set percentage (%) | Z-score deviation against device baseline ($\sigma_{\text{floor}} = 1.0$) | Impute baseline $Z = 0.0$ if unreadable |
| **28** | `battery_level_z` | BDS | Numeric (float) | Battery charge percentage or AC power state | Z-score deviation against device baseline ($\sigma_{\text{floor}} = 1.0$) | Impute baseline $Z = 0.0$ for AC desktop |
| **29** | `cpu_power_z` | BDS | Numeric (float) | Estimated CPU package power draw (Watts) | Z-score deviation against device baseline ($\sigma_{\text{floor}} = 1.5$) | Impute baseline $Z = 0.0$ (`NOT_APPLICABLE`) |
| **30** | `bds_manhattan_dist` | BDS | Numeric (float) | $\sum_{j=24}^{29} \|Z_j\|$ across normalized BDS telemetry deviations | Appended summary deviation metric | Computed from available features |
| **31** | `bds_euclidean_dist` | BDS | Numeric (float) | $\sqrt{\sum_{j=24}^{29} Z_j^2}$ across normalized BDS telemetry deviations | Appended summary deviation metric | Computed from available features |

*Gate 1 Separation:* Static hardware indicators (SMBIOS UUID, motherboard serial, BIOS serial, CPU model, and TPM presence) are **never** treated as continuous numeric features in the 31-dimensional vector. They are evaluated independently by **Gate 1** (`static_bds_service.py`) using deterministic string matching and anti-spoofing rules.

#### 3.2.4.1 Cross-Task Normalization and Variance Preservation
A critical research finding in behavioral biometrics is that human typing dynamics naturally vary across different user interface tasks:
1. **Empirical Intra-User Variance Floors:** When a reference profile is generated from limited enrollment interactions (e.g., a single calibration paragraph), sample variance collapses to zero. Standard deviation floors ($\sigma_{\text{floor}}$) derived from the 1,760-session Mendeley dataset prevent artificial Z-score blowouts.
2. **Consistency Softening Rule:** During structured transaction authoring (such as typing bank account numbers and amounts), legitimate humans frequently exhibit *more consistent* typing (lower standard deviation and IQR) than during free-form paragraph entry. Rather than treating lower variance as a statistical anomaly, the H-BRIDGE feature normalization engine applies a soft-penalty factor ($Z_{\text{adjusted}} = 0.5 \times Z_{\text{raw}}$) when observed variance is lower than the reference baseline for dispersion features (`dwell_std`, `flight_std`, `flight_iqr`).
3. **Task-Length Volume Invariance:** The five volume counters (`dwell_count`, `flight_count`, `total_key_time`, `traj_sum`, `movement_count`) reflect the physical length of the form dialog rather than neuromuscular timing traits. During live verification, volume Z-scores are bounded at $Z \le 0.3$ to ensure that brief transfer forms are never misclassified as fraudulent due to character count differences.

#### 3.2.5 Data Partitioning Protocol
To ensure experimental rigor and avoid data leakage in a user-specific verification system:
1. **Background Training Cohort:** A subset of participants is reserved for fitting the general Random Forest decision trees and learning multimodal feature interactions.
2. **Evaluation Cohort:** For each participant evaluated in the testing split:
   - **Enrollment Split:** A fixed set of legitimate observations (e.g., the first 5 legitimate trials) is used exclusively to construct the user's reference baseline ($\mu, \sigma$).
   - **Validation Split:** Used exclusively to calibrate decision thresholds ($\tau_{\text{high}}, \tau_{\text{low}}$) and probability scaling.
   - **Test Split:** The remaining legitimate trials and all impostor trials are reserved for final evaluation. Test observations are strictly prohibited from contributing to profile construction or normalization parameter estimation.

#### 3.2.6 Dataset Limitations
- **Single-Session BHS Constraints:** The public Behaviour Biometrics Dataset [25] provides one recording session per participant. Consequently, within-session behavioral variation can be studied, but long-term longitudinal drift cannot be observed directly from this dataset.
- **Fixed-Task Scope:** The benchmark task consists of fixed-field financial card entry. While highly representative of checkout and transfer dialogs, typing dynamics may exhibit higher variance during free-form text input.
- **Platform Scope:** Host BDS telemetry collection is currently implemented for Windows desktop environments; cross-platform validation across macOS and Linux remains a future objective.

---

### 3.3 Functional Requirements

#### 3.3.1 Application Functional Requirements (AFR)

**Table 3.5: Application Functional Requirements Matrix**

| ID | Requirement Description | Priority |
| :--- | :--- | :--- |
| **AFR-01** | The system shall permit users to register accounts, sign in, and establish sessions using conventional authentication (username and password). | **Must** |
| **AFR-02** | The system shall guide new users through a behavioral enrollment wizard to capture baseline BHS interaction profiles. | **Must** |
| **AFR-03** | The system shall allow users to enroll physical desktop devices (BDS profiles) via the native host agent and bind them to their account. | **Must** |
| **AFR-04** | The application shall passively capture keyboard and mouse timing intervals in the browser, buffering only recent interaction events without recording typed text. | **Must** |
| **AFR-05** | The application shall intercept fund transfer submissions, executing verification synchronously before committing transactions to the banking ledger. | **Must** |
| **AFR-06** | The application shall display real-time verification verdicts (`ALLOW`, `CONFIRM`, `REJECT`) alongside explicit reason categories and matching scores. | **Must** |
| **AFR-07** | When a transaction is flagged with `CONFIRM`, the application shall trigger an out-of-band one-time passcode (OTP) verification modal. | **Must** |
| **AFR-08** | A rejected or unconfirmed transaction shall automatically abort the transfer, preserve account balances, and apply policy-based security holds. | **Should** |
| **AFR-09** | The system shall provide an account dashboard allowing users to view transaction histories, ledger balances, and verification outcomes. | **Should** |
| **AFR-10** | The system shall provide an administrative portal enabling security officers to adjust policy thresholds ($\tau_{\text{high}}, \tau_{\text{low}}$). | **Should** |
| **AFR-11** | The system shall enable administrators and researchers to import benchmark BHS/BDS data files for training and evaluation. | **Should** |
| **AFR-12** | The system shall allow users to inspect enrolled devices, revoke device authorizations, and request complete erasure of behavioral profiles. | **Should** |
| **AFR-13** | The system shall maintain an immutable, tamper-evident audit log of all verification evaluations, cryptographic signatures, and policy actions. | **Should** |
| **AFR-14** | An administrative dashboard shall display real-time visual charts of verification volumes, decision distributions, and anomaly score trends. | **Could** |

#### 3.3.2 AI Functional Requirements (MFR)

**Table 3.6: AI and Model Functional Requirements Matrix (Option A Architecture)**

| ID | Requirement Description | Priority |
| :--- | :--- | :--- |
| **MFR-01** | The model pipeline shall train an independent BHS-only Random Forest classifier evaluating the 23-dimensional biometric deviation vector. | **Must** |
| **MFR-02** | The model pipeline shall train an independent BDS-only Random Forest classifier evaluating the 8-dimensional telemetry deviation vector. | **Must** |
| **MFR-03** | The model pipeline shall train a multimodal feature-level fusion Random Forest classifier evaluating the unified 31-dimensional feature vector. | **Must** |
| **MFR-04** | The system shall build per-user and per-device reference baseline profiles ($\mu_j, \sigma_j$) from legitimate enrollment observations. | **Must** |
| **MFR-05** | Gate 1 shall evaluate deterministic hardware consistency, verifying SMBIOS UUID, motherboard, BIOS, and CPU serials with anti-spoofing checks. | **Must** |
| **MFR-06** | The system shall construct the 31-dimensional fused feature vector ($X_{\text{hybrid}}$), explicitly handling unreadable sensors via neutral baseline imputation ($Z=0.0$). | **Must** |
| **MFR-07** | On-demand inference: the service shall verify a single transaction request and return a result through the REST API within 50 ms. | **Must** |
| **MFR-08** | Batch inference: the service shall evaluate benchmark test splits and report FAR, FRR, EER, and ROC-AUC for BHS-only, BDS-only, and Hybrid models. | **Must** |
| **MFR-09** | The service shall classify evidence from each modality into standard categories: `consistent`, `suspicious`, `insufficient`, or `technical_failure`. | **Must** |
| **MFR-10** | The decision engine shall map combined hardware authenticity and model probabilities to policy actions (`ALLOW`, `CONFIRM`, `REJECT`) via the authoritative truth table. | **Must** |
| **MFR-11** | Model version selection: the service shall load a specified model version, and an administrator shall be able to choose the active version. | **Should** |
| **MFR-12** | Adaptive update: profiles shall be updated using verified `ALLOW` observations via bounded EWMA ($\alpha=0.10$), with logging and rollback capability. | **Should** |
| **MFR-13** | The training pipeline shall record all random seeds, data splits, and hyperparameters to guarantee complete experimental reproducibility. | **Must** |

---

### 3.4 Non-Functional & Integration Requirements

#### 3.4.1 Performance and Resource Budgets

**Table 3.7: System Performance Budgets**

| ID | Requirement Description | Target Design Budget | Verification Method |
| :--- | :--- | :--- | :--- |
| **NFR-01** | Total verification turnaround latency (client request to UI decision modal) | $\le 2.0\text{ seconds}$ (95th percentile) | End-to-end network timing |
| **NFR-02** | Server-side verification processing time (feature extraction + model inference) | $\le 50\text{ ms}$ (99th percentile) | Server-side execution profiling |
| **NFR-03** | Peak transaction throughput capacity on a single standard server instance | $\ge 20\text{ requests per second}$ | Load testing via Locust / ApacheBench |
| **NFR-04** | Server hardware inference constraint | Pure CPU execution; peak RAM $\le 512\text{ MB}$ | Container memory profiling |
| **NFR-05** | Client-side runtime impact of browser listener and native Windows agent | Zero perceptible UI lag; agent CPU usage $< 1\%$ | Windows Task Manager / Chrome DevTools |

#### 3.4.2 Model Lifecycle Management
- **Versioning & Rollback (Must):** All trained models are serialized as immutable Joblib artifacts tagged with semantic version strings (e.g., `v1.2.0`), accompanied by their corresponding feature schemas and normalization vectors. The verification engine can instantly rollback to a prior model artifact via configuration change without requiring a server reboot.
- **Probability Calibration (Should):** Random Forest probabilities are calibrated using Platt scaling (sigmoid calibration) fitted on validation data before decision thresholds are applied.
- **A/B Testing Infrastructure (Could):** The verification router accepts an optional administrative `model_version` parameter, allowing traffic routing between candidate models for production evaluation.

#### 3.4.3 Security and Compliance Requirements

**Table 3.8: Security and Compliance Requirements Matrix**

| ID | Requirement Description | Priority |
| :--- | :--- | :--- |
| **NFR-06** | All API endpoints shall enforce strict authentication via JWT bearer tokens and role-based access control (User, Admin, Auditor). | **Must** |
| **NFR-07** | All communications across browser, native agent, and backend services shall enforce TLS 1.3 encryption. | **Must** |
| **NFR-08** | Stored user profiles and baseline templates shall be encrypted at rest using AES-256-GCM with HMAC integrity validation. | **Must** |
| **NFR-09** | Secrets and private keys shall never reside in source code; they must be sealed via Windows DPAPI on the client or environment stores on the server. | **Must** |
| **NFR-10** | Replay Protection: Every verification request shall be bound to a single-use challenge nonce and transaction material digest (`tx_digest`). | **Must** |
| **NFR-11** | The verification endpoint shall enforce rate limiting to prevent automated brute-force or profiling attacks. | **Should** |
| **NFR-12** | The system shall comply with GDPR data protection principles: data minimization, informed consent, and right to erasure. | **Must** |
| **NFR-13** | Adaptive profile updates shall ingest only verified `ALLOW` transactions with bounded updates ($\alpha=0.10$), preventing profile poisoning. | **Must** |

#### 3.4.4 Quality & Reliability Requirements
- **Usability & Explainability:** Step-up confirmation challenges (`CONFIRM`) are restricted to genuinely ambiguous transactions, accompanied by explicit explanations (e.g., "Typing cadence varied significantly from baseline") to prevent user prompt fatigue [9].
- **Reliability & Graceful Degradation:** A technical failure in the local agent or verification service (e.g., database timeout or HTTP 503) is reported explicitly as `technical_failure` and never misclassified as fraud. Transactions encountering technical failures remain in a `PENDING` state or trigger manual confirmation rather than being automatically approved.
- **Maintainability:** Codebases for the frontend, backend, agent, and ML pipelines are cleanly decoupled, versioned in Git, and fully covered by automated regression test suites.

#### 3.4.5 Integration Requirements & Transaction Lifecycle (INT)

**Table 3.9: Integration Requirements Matrix**

| ID | Requirement Description |
| :--- | :--- |
| **INT-01** | The client application and backend verification service shall communicate exclusively via RESTful JSON APIs over TLS (Section 3.5). |
| **INT-02** | The native Windows agent shall communicate with the local browser application or backend through an authenticated cryptographic channel. |
| **INT-03** | The banking application ledger shall enforce the policy decision emitted by the verification engine without modifying or recomputing risk scores. |
| **INT-04** | The verification microservice and banking core shall execute as decoupled modules capable of being started, updated, and tested independently. |

```
Transaction Lifecycle & Material Binding:
1. User Submits Transfer ──► 2. Create PENDING Record ──► 3. Generate Material Digest (tx_digest)
                                                                 │
                                                                 ▼
6. Ledger Commit (ALLOW) ◄── 5. Decision Policy Engine ◄── 4. Verify Payload (Signature + Nonce)
   or Step-Up (CONFIRM)
   or Rollback (REJECT)
```

1. **Submission:** The user initiates a transfer in the web interface.
2. **Pending Registration:** The banking core creates a `PENDING_VERIFICATION` transaction record.
3. **Material Binding:** The system computes a canonical SHA-256 digest (`tx_digest`) locking the sender account, recipient account, transfer amount, and currency. A single-use challenge `nonce` is issued.
4. **Cryptographic Attestation:** The Windows agent inspects the material digest, collects hardware indicators, and signs the payload with its DPAPI-sealed Ed25519 private key.
5. **Verification Execution:** The backend validates the signature, consumes the nonce, checks Gate 1 hardware consistency, and evaluates the ML fusion model.
6. **Atomic State Transition:** If cleared (`ALLOW`), the transaction commits atomically; if ambiguous (`CONFIRM`), it holds for OTP; if rejected (`REJECT`) or failed (`TECHNICAL_FAILURE`), balances are preserved untouched.

---

### 3.5 API & Contract Definitions

The H-BRIDGE Verification Engine exposes a standardized RESTful API interface defining the contractual boundary between client applications and the verification core.

#### 3.5.1 API Endpoints Summary

**Table 3.10: H-BRIDGE REST API Endpoints Specification**

| Method | Endpoint Path | Functional Purpose | Required Access |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/verify` | Executes synchronous, on-demand verification for an in-flight transaction | Authenticated Application Client |
| `POST` | `/api/v1/verify/batch` | Evaluates a batch of test trials for offline benchmarking and research | Security Administrator / Researcher |
| `POST` | `/api/v1/profiles` | Enrolls baseline BHS behavioral profiles and binds registered BDS hardware | Authenticated Application Client |
| `POST` | `/api/v1/profiles/{user_id}/updates` | Submits trusted transaction observations to adaptively update user profiles | Verification Engine / Admin |
| `DELETE` | `/api/v1/profiles/{user_id}` | Deletes all stored biometric templates and device associations (GDPR Erasure) | Enrolled User / Administrator |
| `GET` | `/api/v1/models` | Lists all available model artifacts, versions, and deployment statuses | Administrator / Auditor |
| `PUT` | `/api/v1/models/active` | Dynamically selects the active model checkpoint for live inference | Security Administrator Only |
| `GET` | `/api/v1/health` | Emits service health metrics, model load states, and database connectivity | System Monitoring / Prometheus |

#### 3.5.2 Input Schema: `POST /api/v1/verify`

**Table 3.11: Input Payload Schema for `/api/v1/verify`**

| Field Name | Data Type | Required | Description & Validation Rules |
| :--- | :--- | :--- | :--- |
| `request_id` | String (UUIDv4) | **Yes** | Globally unique identifier generated by client for transaction idempotency |
| `user_id` | String (UUIDv4) | **Yes** | Identifier of the registered account holder submitting the transaction |
| `transaction_id` | String (UUIDv4) | **Yes** | Unique identifier of the pending financial transfer record |
| `nonce` | String (Base64) | **Yes** | Single-use challenge nonce issued by server to prevent replay attacks |
| `tx_digest` | String (Hex) | **Yes** | Canonical SHA-256 hash of transaction parameters (amount, accounts, currency) |
| `timestamp` | String (ISO 8601) | **Yes** | Microsecond UTC timestamp of the submission event |
| `signature` | String (Base64) | **Yes** | Ed25519 digital signature of the payload computed by local Windows agent |
| `bhs.features` | Array of Floats | **Yes** | Array of 21 extracted timing intervals (dwell/flight/mouse) without typed text |
| `bds.hardware` | Object | **Yes** | Salted SHA-256 hashes of SMBIOS UUID, motherboard serial, CPU, and MAC |
| `bds.telemetry` | Object (Nullable) | No | Optional performance metrics: CPU utilization, temperature, memory pressure |
| `bds.sensor_status`| Object | **Yes** | Map of sensor availability flags (e.g., `{"cpu_temperature": "NOT_APPLICABLE"}`) |
| `bds.collection_status`| String | **Yes** | Agent execution status: `"complete"`, `"partial"`, or `"failed"` |

#### 3.5.3 Output Schema: `POST /api/v1/verify`

**Table 3.12: Output Response Schema for `/api/v1/verify`**

| Field Name | Data Type | Description |
| :--- | :--- | :--- |
| `request_id` | String (UUIDv4) | Echoes the client's request identifier for verification correlation |
| `decision` | String | Definitive policy verdict: `"allow"`, `"confirm"`, or `"reject"` |
| `gate1_outcome`| String | Deterministic hardware check: `"VERIFIED_MATCH"`, `"AUTHORIZED_CHANGE"`, `"DEFINITE_MISMATCH"`, `"UNREGISTERED_DEVICE"`, `"INSUFFICIENT_EVIDENCE"` |
| `bhs_status` | String | Categorical human evidence rating: `"consistent"`, `"suspicious"`, `"insufficient"`, or `"technical_failure"` |
| `bds_status` | String | Categorical device evidence rating: `"consistent"`, `"suspicious"`, `"insufficient"`, or `"technical_failure"` |
| `hybrid_score` | Float ($0.0 \dots 1.0$) | Calibrated posterior probability of transaction legitimacy emitted by fusion model |
| `bhs_score` | Float ($0.0 \dots 1.0$) | Standalone behavioral biometric matching score against user enrollment baseline |
| `bds_score` | Float ($0.0 \dots 1.0$) | Standalone dynamic device telemetry score against enrolled baseline |
| `reasons` | Array of Strings | Human-readable explanation codes justifying the verdict (e.g., `["KEYSTROKE_FLIGHT_ANOMALY"]`) |
| `model_version` | String | Exact semantic version of the machine learning model artifact that produced the verdict |
| `policy_version` | String | Exact identifier of the security threshold policy active during evaluation |
| `latency_ms` | Integer | Total execution elapsed time within the verification microservice in milliseconds |

#### 3.5.4 Authoritative Decision Policy Truth Table

**Table 3.13: Authoritative Verification Decision Truth Table**

| Gate 1 Hardware Result | Behavioral Model Result | Action Verdict | Operational Ledger Action |
| :--- | :--- | :--- | :--- |
| **`VERIFIED_MATCH`** | **High Confidence ($S_{\text{hybrid}} \ge 0.65$, $S_{\text{BHS}} \ge 0.50$, $D_{\text{BHS}} \le 5.5$)** | **`APPROVED`** | Commit transfer immediately; execute atomic ledger settlement |
| **`VERIFIED_MATCH`** | **Ambiguous ($0.35 \le S_{\text{hybrid}} < 0.65$ or cadence mismatch)** | **`STEP_UP_REQUIRED`** | Hold transfer in `PENDING`; trigger priority out-of-band authorization |
| **`VERIFIED_MATCH`** | **Strong Anomaly ($S_{\text{hybrid}} < 0.35$ and high distance)** | **`REJECTED`** | Abort transfer; preserve balance; log high-priority fraud alert |
| **`AUTHORIZED_CHANGE`** (e.g. GPU upgraded)| Any Behavioral Result | **`STEP_UP_REQUIRED`** | Fail-closed: Hold transfer; require manual hardware confirmation |
| **`DEFINITE_MISMATCH`** (Hardware spoofed/changed)| Any Behavioral Result | **`REJECTED`** | Fail-closed: Immediate hard rejection; lock transfer; log critical alert |
| **`UNREGISTERED_DEVICE`** | Any Behavioral Result | **`REJECTED`** | Immediate hard rejection; require full device enrollment pairing |
| **`INSUFFICIENT_EVIDENCE`** (Agent did not run) | High Behavioral Confidence | **`STEP_UP_REQUIRED`** | Fail-closed: Never auto-approve without attestation; challenge user |
| **`TECHNICAL_FAILURE`** (DB timeout / 503 error) | Unknown | **`TECHNICAL_FAILURE`**| Fail-closed: Hold transaction; preserve ledger state; log diagnostics |

#### 3.5.5 Standardized Error Codes

**Table 3.14: Standardized HTTP Status and Error Codes**

| HTTP Status | Error Code | Operational Meaning & Remediation |
| :--- | :--- | :--- |
| `400` | `INVALID_REQUEST` | Malformed JSON syntax or schema constraint violation |
| `401` | `UNAUTHENTICATED` | Missing, expired, or cryptographically invalid JWT bearer token |
| `403` | `FORBIDDEN` | Requesting role lacks permission for the specified administrative route |
| `404` | `PROFILE_NOT_FOUND` | User baseline profile or registered device ID does not exist in database |
| `413` | `PAYLOAD_TOO_LARGE` | Client payload exceeds size ceiling (e.g., excessive telemetry arrays) |
| `422` | `SCHEMA_VALIDATION_FAILED` | Input fields violate semantic constraints or out-of-range floating values |
| `429` | `RATE_LIMITED` | Client exceeded maximum permitted verification requests per minute |
| `500` | `INTERNAL_ERROR` | Unhandled exception encountered during feature extraction or database query |
| `503` | `SERVICE_UNAVAILABLE` | Verification model is not loaded in memory or database is unreachable |

*Fail-Closed Guarantee:* If the verification service returns an HTTP 503 or technical exception, the banking application preserves account balances and holds the transaction in `PENDING_REVIEW` rather than automatically approving on missing evidence.

#### 3.5.6 Versioning Policies
- **API Versioning:** The API version is embedded explicitly in the URL path (`/api/v1/`). Adding backwards-compatible optional fields does not increment the major version; introducing breaking schema modifications mandates a new version path (`/api/v2/`).
- **Model Versioning:** Models adhere to `MAJOR.MINOR.PATCH` semantic versioning:
  - `MAJOR`: Fundamental modification of the feature vector schema (e.g., expanding from 31 to 45 features).
  - `MINOR`: Model retraining on updated datasets utilizing the identical feature schema.
  - `PATCH`: Hyperparameter re-tuning or probability calibration threshold adjustments.

---

### 3.6 Edge vs. Server-Side Inference Decision

A foundational architectural decision in designing H-BRIDGE was selecting between **server-side inference** and **on-device (edge/in-browser) inference**. Table 3.15 summarizes the comparative evaluation:

**Table 3.15: Architectural Evaluation: Server-Side vs. On-Device Inference**

| Evaluation Criterion | Server-Side Inference (Chosen Architecture) | On-Device / Edge Inference |
| :--- | :--- | :--- |
| **Profile Protection & Privacy** | **Superior:** Baseline profiles stay encrypted in enterprise database; never exposed to client | **Poor:** Sensitive user baseline profiles must be decrypted and stored on client device |
| **Model Security & IP Protection** | **Superior:** Model weights, decision trees, and thresholds remain private on secure server | **Poor:** Model binaries must be downloaded to browser; vulnerable to adversarial extraction |
| **Update & Rollback Velocity** | **Instant:** Update or rollback model artifacts globally in one central location | **Complex:** Requires pushing updates to thousands of distributed client browsers and agents |
| **Adaptive Update Control** | **Secure:** Profile updates verified centrally; strict gating prevents poisoning | **Fragile:** High vulnerability to client-side profile tampering and poisoning attacks |
| **Compute & Memory Overhead** | **Zero Client Cost:** Matrix normalization runs on server CPU in $<50\text{ms}$ | **Variable:** Dependent on user hardware; high memory footprint in browser engine |
| **Network & Latency Impact** | Adds network round-trip time ($\approx 30\text{--}80\text{ms}$), well within 2s budget | Lowest theoretical latency, but offset by client browser compilation delays |

**Decision Justification:**
H-BRIDGE adopts **centralized server-side inference**. Placing the model and reference templates on the server guarantees complete intellectual property protection, prevents clients from extracting user baseline vectors, ensures that adaptive profile updates are audited centrally against poisoning, and enables instant global model rollbacks. While on-device inference eliminates server compute overhead, the severe privacy risks and attack vulnerabilities associated with distributing sensitive biometric templates to untrusted client browsers render edge inference inappropriate for commercial banking applications.

---

### 3.7 Testing & Evaluation

#### 3.7.1 Application and Integration Testing
The software implementation is verified across four distinct tiers of testing:
1. **Application Unit Tests:** Validates core application mechanics: user registration, password hashing, JWT generation, browser event buffering (confirming typed text is never retained), double-entry ledger debit/credit conservation, and UI modal states.
2. **AI Component Unit Tests:** Validates mathematical logic: feature extraction routines, Z-score normalization with variance floors, deterministic Gate 1 hardware comparison, missing-evidence handling, and decision policy mapping.
3. **End-to-End Integration Tests:** Simulates complete transaction workflows from the browser and native agent, through REST endpoints, to database persistence, validating correct handling of all HTTP error codes and network timeouts.
4. **Adversarial & Acceptance Tests:** Exercises the four operational scenarios (Table 3.3) under simulated attacks, validating that hardware spoofing and typing mismatches are reliably intercepted.

#### 3.7.2 Model Evaluation Protocol
Model evaluation is executed in a controlled staging environment strictly adhering to zero-data-leakage protocols:
- **Group-Based Splitting:** Data is partitioned using `GroupKFold` cross-validation grouped strictly by `user_id`. Under no circumstances do observations from a test participant appear in the training or normalization folds.
- **Evaluation Metrics:** Classifiers are evaluated across standard biometric criteria: Equal Error Rate (EER), False Acceptance Rate (FAR), False Rejection Rate (FRR), Precision, Recall, F1-Score, and ROC-AUC [14].
- **Baseline Comparisons:** The hybrid 31-dimensional model is evaluated directly against BHS-only and BDS-only baselines across identical data splits to empirically measure fusion performance gains.
- **Latency Benchmarking:** Feature extraction and inference times are measured across 1,000 consecutive trials to verify adherence to the sub-50ms execution budget.

#### 3.7.3 Monitoring and Drift Detection

**Table 3.16: Production Monitoring and Concept Drift Surveillance Matrix**

| Monitored Dimension | Detection Methodology | Automated Operational Response |
| :--- | :--- | :--- |
| **Input Feature Drift** | Continuous statistical monitoring comparing running mean and variance of incoming $X_{\text{hybrid}}$ against training baselines | Flag drift warning in administrator console; queue for review |
| **Performance Drift** | Tracking longitudinal rates of user-initiated confirmation successes and false rejections | Trigger administrative alert; adjust policy thresholds ($\tau$) |
| **Score Distribution Shifts** | Kolmogorov-Smirnov test tracking shifts in the distribution of emitted posterior probabilities ($S$) | Investigate potential population behavioral drift |
| **Missing Telemetry Rates** | Measuring percentage of verification requests containing `insufficient` or `failed` BDS statuses | Alert systems administrator to investigate client agent failures |
| **Service Health & Latency** | Real-time monitoring of p95/p99 execution latency, error rates, and API throughput | Automated autoscaling; alert DevOps on duty |

---

### 3.8 Deployment & DevOps Requirements

**Table 3.17: Deployment, Infrastructure & DevOps Specification Matrix**

| Operational Domain | Requirement Specification | Priority |
| :--- | :--- | :--- |
| **Containerization** | The FastAPI verification engine, frontend web application, and database are packaged as multi-stage Docker containers to ensure identical runtimes. | **Must** |
| **Container Orchestration** | Docker Compose provides standard multi-container local and staging orchestration, architected to allow seamless migration to Kubernetes. | **Could** |
| **Application CI/CD Pipeline**| GitHub Actions pipeline executing automated linting, type-checking, and Pytest suites on every pull request prior to staging deployment. | **Should** |
| **MLOps Pipeline** | Automated validation scripts verifying that retrained model checkpoints pass acceptance accuracy thresholds before artifact registration. | **Should** |
| **Infrastructure as Code** | Environment configurations and container specifications version-controlled via declarative Compose/Dockerfile manifests. | **Could** |
| **Structured Logging** | JSON-formatted application and security audit logs capturing timestamps, UUIDs, scores, and reason codes, strictly excluding PII. | **Must** |
| **Observability & Metrics** | Prometheus metrics endpoint exposing verification counts, latency histograms, and error rates, visualized via Grafana dashboards. | **Should** |
| **Secret Management** | Application secrets, database passwords, and cryptographic keys injected exclusively via secure environment stores; zero secrets in code. | **Must** |

---

### 3.9 Required Skills & Team Composition

Executing a hybrid AI-application project of this breadth requires a multidisciplinary engineering team covering software development, machine learning, systems programming, and security:

**Table 3.18: Project Roles and Engineering Responsibilities**

| Role | Core Responsibilities in H-BRIDGE | Primary Technologies |
| :--- | :--- | :--- |
| **Full-Stack Developer** | Responsive React 18 UI, event listeners, double-entry banking ledger, FastAPI REST routers | React, TypeScript, FastAPI, SQLAlchemy, Tailwind CSS |
| **Machine Learning Engineer**| BHS/BDS feature extraction, Z-score normalization, Random Forest fusion training, cross-validation | Scikit-Learn, NumPy, SciPy, Joblib, Python 3.12 |
| **Systems & Security Engineer**| Native Windows CIM/WMI agent, DPAPI key sealing, Ed25519 digital signatures, hardware extraction | Windows PowerShell CIM, Cryptography, Win32 APIs |
| **MLOps & DevOps Engineer** | Docker containerization, CI/CD automated test pipelines, model artifact versioning, Prometheus monitoring | Docker, GitHub Actions, Pytest, Uvicorn |
| **QA & Verification Engineer**| Automated integration suites, adversarial attack simulation, latency benchmarking | Pytest, FastAPI TestClient, Vitest |
| **UX & Product Designer** | High-usability transaction workflows, transparent confirmation modals, accessible security indicators | Figma, UI Accessibility Standards (WCAG 2.1) |
| **Data & Privacy Reviewer** | Dataset governance, GDPR compliance, data minimization, consent workflows | GDPR Art 9/22, Data Privacy Standards |

---

### 3.10 Acceptance Criteria & Deliverables

#### 3.10.1 Acceptance Criteria

**Table 3.19: System Acceptance Criteria Matrix**

| Evaluation Area | Formal Acceptance Criterion |
| :--- | :--- |
| **Functional Application** | A registered user can log in, enroll a behavioral profile, register a device via the Windows agent, submit a transaction, and receive real-time verification verdicts (`ALLOW`, `CONFIRM`, `REJECT`) within the live UI. |
| **Transaction-Triggered Execution** | Verification executes exclusively upon submission of a high-risk transaction event, maintaining zero continuous surveillance during ordinary browsing. |
| **Model Discrimination (EER / AUC Target)**| The hybrid 31-dimensional fusion model achieved a ROC-AUC of **0.9013** (Accuracy **81.08%**), the BHS Universal Champion achieved ROC-AUC **0.9149** (Accuracy **85.66%**, EER **15.3%**), and the BDS Champion achieved ROC-AUC **0.9997** (Accuracy **99.8%**) under strict `GroupKFold` cross-validation on evaluation benchmarks. |
| **Deterministic Hardware Gate** | Gate 1 achieves a 0.0% False Acceptance Rate (0.0% FAR) when evaluated against unauthorized physical hardware. |
| **Latency Budget Compliance** | Total server-side verification processing time (feature extraction + normalization + inference) executes in under 50 ms ($t \le 50\text{ ms}$). |
| **Reproducible Experimentation** | All reported experimental results, training splits, and metrics can be reproduced identically using version-tagged scripts, fixed random seeds, and artifact manifests (MFR-13). |
| **Documented REST API** | All RESTful endpoints, request/response schemas, and error codes defined in Section 3.5 are fully implemented and verified via automated API test suites. |
| **Security & Privacy Enforcement** | Ed25519 digital signatures, DPAPI key sealing, TLS 1.3 transmission, and AES-256 profile encryption at rest are active and validated against tampering. |
| **Auditability & Observability** | Verification logs, health endpoints, and Prometheus metrics are fully operational, capturing decision distributions and reason codes without logging sensitive user input. |
| **Automated Test Coverage** | Application unit, AI component, integration, and security test suites achieve passing status across all functional modules. |

#### 3.10.2 Deliverables
1. **The Production Software Application:** The fully integrated web banking platform (React frontend + FastAPI backend + double-entry ledger).
2. **The Native Windows Agent:** The standalone endpoint telemetry collector utilizing PowerShell CIM/WMI with DPAPI Ed25519 cryptographic signing.
3. **Trained Model Artifacts & ML Codebase:** The version-controlled Joblib model artifacts, feature extractors, and reproducible training scripts.
4. **The Complete API Specification:** OpenAPI (Swagger) documentation and contract definitions for all verification endpoints.
5. **The Comprehensive Test Suite:** Automated Pytest integration and regression test suites covering normal and adversarial scenarios.
6. **Deployment Manifests:** Dockerfiles, Docker Compose configurations, and environment configuration templates.
7. **The Master Academic Report:** This formal thesis document detailing the theoretical foundations, implementation architecture, empirical evaluations, and limitations.

---

# REFERENCES

[1] T. Marian, H. Weatherspoon, K.-S. Lee, and A. Sagar, "Fmeter: Extracting indexable low-level system signatures by counting kernel function calls," in *Proc. Middleware 2012*, Springer, 2012, pp. 81–100, doi: 10.1007/978-3-642-35170-9_5.

[2] G. Pannell and H. Ashman, "Anomaly detection over user profiles for intrusion detection," School of Computer and Information Science, Edith Cowan University, Perth, Australia, 2010, doi: 10.4225/75/57b6744d34782.

[3] P. A. Legg, O. Buckley, M. Goldsmith, and S. Creese, "Automated insider threat detection system using user and role-based profile assessment," *IEEE Syst. J.*, vol. 11, no. 2, pp. 503–512, 2017, doi: 10.1109/JSYST.2015.2438442.

[4] T. Laor et al., "DRAWNAPART: A device identification technique based on remote GPU fingerprinting," in *Proc. Network and Distributed System Security (NDSS) Symp.*, 2022, doi: 10.14722/ndss.2022.24093.

[5] M. Botvinnik, T. Laor, T. Rokicki, C. Maurice, and Y. Oren, "The finger in the power: How to fingerprint PCs by monitoring their power consumption," in *Proc. DIMVA*, 2023, doi: 10.1007/978-3-031-35504-2_2.

[6] J. Roth, X. Liu, and D. Metaxas, "On continuous user authentication via typing behavior," *IEEE Trans. Image Process.*, vol. 23, no. 10, pp. 4611–4624, 2014, doi: 10.1109/TIP.2014.2348802.

[7] M. L. Brocardo, I. Traore, and I. Woungang, "Toward a framework for continuous authentication using stylometry," in *Proc. IEEE Int. Conf. Advanced Information Networking and Applications (AINA)*, 2014, doi: 10.1109/AINA.2014.18.

[8] H. Gamboa and A. Fred, "A behavioral biometric system based on human-computer interaction," in *Biometric Technology for Human Identification*, vol. 5404, SPIE, 2004, pp. 381–392, doi: 10.1117/12.542625.

[9] V. H. Podapati, D. Nigam, and S. Das, "SoK: A systematic review of context- and behavior-aware adaptive authentication in mobile environments," *arXiv:2507.21101*, 2025. [Online]. Available: https://arxiv.org/abs/2507.21101

[10] S. Lantzos, I. Syrigos, A. Apostolaras, and T. Korakis, "Continuous behavioral authentication via multi-expert BERT log analysis for secure data sharing," *arXiv:2606.21900v2*, 2026. [Online]. Available: https://arxiv.org/abs/2606.21900

[11] S. Aneja, N. Aneja, and M. S. Islam, "IoT device fingerprint using deep learning," in *Proc. IEEE Int. Conf. Internet of Things and Intelligence System (IOTAIS)*, 2018, doi: 10.1109/IOTAIS.2018.8600824.

[12] C. Shen, Z. Cai, X. Guan, Y. Du, and R. A. Maxion, "User authentication through mouse dynamics," *IEEE Trans. Inf. Forensics Security*, vol. 8, no. 1, pp. 16–30, 2013, doi: 10.1109/TIFS.2012.2223677.

[13] A. S. Uluagac, S. V. Radhakrishnan, C. Corbett, A. Baca, and R. Beyah, "A passive technique for fingerprinting wireless devices with wired-side observations," in *Proc. IEEE Conf. Communications and Network Security (CNS)*, 2013, pp. 305–313, doi: 10.1109/CNS.2013.6682720.

[14] K. S. Killourhy and R. A. Maxion, "Comparing anomaly-detection algorithms for keystroke dynamics," in *Proc. IEEE/IFIP Int. Conf. Dependable Systems and Networks (DSN)*, 2009, pp. 125–134, doi: 10.1109/DSN.2009.5270346.

[15] M. Abramson and D. W. Aha, "User authentication from web browsing behavior," in *Proc. 26th Int. Florida Artificial Intelligence Research Society Conf. (FLAIRS)*, 2013.

[16] B. Bezawada, M. Bachani, J. Peterson, H. Shirazi, I. Ray, and I. Ray, "Behavioral fingerprinting of IoT devices," in *Proc. Workshop on Attacks and Solutions in Hardware Security*, ACM, 2018, pp. 41–50, doi: 10.1145/3266444.3266452.

[17] Javelin Strategy & Research, "2026 Identity Fraud Study: The Illusion of Progress," Javelin Strategy & Research, Research Report, Apr. 2026. [Online]. Available: https://javelinstrategy.com/research/2026-identity-fraud-study

[18] Federal Bureau of Investigation (FBI), Internet Crime Complaint Center (IC3), "2025 Internet Crime Report," Federal Bureau of Investigation, Washington, D.C., Annual Report, 2026. [Online]. Available: https://www.ic3.gov/AnnualReport/Reports/2025_IC3Report.pdf

[19] Signifyd, "State of Fraud Report 2026: The Rise of AI-Industrialized Account Takeover," Signifyd Enterprise Fraud Intelligence, Annual Report, 2026. [Online]. Available: https://www.signifyd.com/resources/reports/state-of-fraud-2026

[20] World Wide Web Consortium (W3C) and FIDO Alliance, "Web Authentication: An API for accessing Public Key Credentials Level 2 (WebAuthn) & Client to Authenticator Protocol (CTAP)," W3C Recommendation / FIDO Alliance Proposed Standard, 2021. [Online]. Available: https://www.w3.org/TR/webauthn-2/

[21] Distributed Management Task Force (DMTF), "System Management BIOS (SMBIOS) Reference Specification," DSP0134, Version 3.7.0, 2023. [Online]. Available: https://www.dmtf.org/standards/smbios

[22] Trusted Computing Group (TCG), "TPM 2.0 Library Specification: Architecture," TCG Published Specification, Revision 01.59, 2019. [Online]. Available: https://trustedcomputinggroup.org/resource/tpm-library-specification/

[23] F. Pedregosa et al., "Scikit-learn: Machine Learning in Python," *Journal of Machine Learning Research (JMLR)*, vol. 12, pp. 2825–2830, 2011.

[24] S. Ramírez-Gallego et al., "Data intrinsic problems in high-dimensional classification: A study on the effect of feature selection and dimensionality reduction," *Information Sciences*, vol. 408, pp. 218–231, 2017.

[25] Mendeley Data, "Behaviour Biometrics Dataset," Mendeley Data, V1, 2021, doi: 10.17632/fnf8b85kr6.1. [Online]. Available: https://data.mendeley.com/datasets/fnf8b85kr6/1

[26] European Banking Authority (EBA), "Regulatory Technical Standards on strong customer authentication and secure communication under Directive (EU) 2015/2366 (PSD2)," Commission Delegated Regulation (EU) 2018/389, 2018. [Online]. Available: https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A32018R0389

[27] National Institute of Standards and Technology (NIST), "Digital Identity Guidelines: Authentication and Lifecycle Management," NIST Special Publication 800-63B, U.S. Department of Commerce, 2017 (updated 2020), doi: 10.6028/NIST.SP.800-63b.

[28] Federal Financial Institutions Examination Council (FFIEC), "Authentication and Access to Financial Institution Services and Systems," FFIEC Guidance, Washington, D.C., Aug. 2021.

[29] S. Josefsson and I. Liusvaara, "Edwards-Curve Digital Signature Algorithm (EdDSA)," RFC 8032, Internet Engineering Task Force (IETF), Jan. 2017, doi: 10.17487/RFC8032.

[30] C. E. Shannon, "A mathematical theory of communication," *Bell System Technical Journal*, vol. 27, no. 3, pp. 379–423, 1948, doi: 10.1002/j.1538-7305.1948.tb01338.x.