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
