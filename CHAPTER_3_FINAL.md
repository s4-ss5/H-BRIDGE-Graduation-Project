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
