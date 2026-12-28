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
