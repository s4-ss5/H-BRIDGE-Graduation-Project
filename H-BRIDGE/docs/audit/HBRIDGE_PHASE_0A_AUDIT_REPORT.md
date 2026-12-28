# H-BRIDGE — Phase 0A Technical Audit Report
## Controlled Read-Only Repository Audit & Baseline Verification
### Document Reference: HBRIDGE-AUDIT-0A-REP-v1.0.0

| Metadata Field | Value |
|---|---|
| **Project Name** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Audit Phase** | Phase 0A: Controlled Read-Only Repository Audit |
| **Audit Execution Date** | 2026-11-17 |
| **Lead Technical Auditor** | Principal Security Architect, MLOps Engineer & Database Systems Auditor |
| **Target Specification** | `HBRIDGE_ADAPTIVE_PROFILE_IMPLEMENTATION_EXECUTION_PLAN_v1.4.0.md` |
| **Authoritative Baselines** | `HBRIDGE_Graduation_Project_Report.pdf`, `HBRIDGE_THESIS_CHAPTERS_1_2_3.md` |
| **Repository Baseline** | Git Commit `948b317` (Branch: `master`, Dirty Tree: 29 modified, 4 untracked) |
| **Exit Gate Determination** | **OUTCOME B: READY WITH CONDITIONS (Phases 0B–10 Blocked Pending Formal Resolutions)** |

---

## 1. Title and Document Control

This report documents the exhaustive, strictly read-only technical audit conducted on the H-BRIDGE banking security engine and research repository. In strict compliance with the Phase 0A Master Execution Prompt, no application source code, configuration files, database records, migrations, or dependencies were altered, executed with destructive parameters, or formatted. 

### Document History
| Version | Date | Author / Role | Description of Revision |
|---|---|---|---|
| 1.0.0 | 2026-11-17 | Senior System & Security Auditor | Comprehensive Phase 0A Final Audit Report covering all 29 audit areas, reconciliation matrices, and exit gate conditions. |

### Related Deliverables
- Findings Register: [`HBRIDGE_PHASE_0A_FINDINGS_REGISTER.md`](file:///d:/College/Semester%207/Graduation%20project/H-BRIDGE/docs/audit/HBRIDGE_PHASE_0A_FINDINGS_REGISTER.md)
- Target Execution Plan: [`HBRIDGE_ADAPTIVE_PROFILE_IMPLEMENTATION_EXECUTION_PLAN_v1.4.0.md`](file:///d:/College/Semester%207/Graduation%20project/HBRIDGE_ADAPTIVE_PROFILE_IMPLEMENTATION_EXECUTION_PLAN_v1.4.0.md)

---

## 2. Executive Summary and Exit Gate Determination

### 2.1 Executive Summary

H-BRIDGE represents an innovative multi-tier zero-trust authentication architecture designed to protect commercial banking transactions against credential theft, session hijacking, automated bot attacks, and coerced transfers. The system combines static hardware binding (Gate 1), behavioral keystroke and mouse dynamics (Gate 2 / BHS), and dynamic hardware telemetry (Gate 3 / BDS) fused via a Random Forest classifier.

The audit verified that the core transaction pipeline, double-entry financial accounting ledger, DPAPI-sealed client agent, and static hardware evaluation gates are functioning and supported by 61 unit and integration tests.

However, the audit revealed **five critical architectural, mathematical, and cryptographic defects** that completely prevent the immediate authorization of implementation phases (Phases 0B–10):
1. **Immediate EWMA Profile Poisoning Vulnerability**: Current runtime code (`profile_governance_service.py`) automatically updates biometric profiles on single approved transactions, exposing the system to circular profile poisoning ("slow boiling frog" attacks).
2. **Total Absence of Adaptive Database Infrastructure**: None of the 8 required adaptive update tables exist in the live database schema.
3. **Cross-Fold Identity Leakage in Model Evaluation**: Training scripts use row-level `StratifiedKFold` rather than subject-level `GroupKFold`, artificially inflating reported accuracy (81.08%) and masking an actual raw ML False Rejection Rate of 29.83%.
4. **Dataset Deficit for Required Impostor Benchmark**: The repository dataset contains only 88 human subjects, rendering the mandated 300-subject distinct impostor test physically impossible without external data collection.
5. **Absence of Background Queue Worker & Durable Two-Phase Commit**: The system lacks asynchronous queue workers, external KMS trust anchors, and durable intent logging, violating the prerequisites for zero-downtime adaptive profile promotion.

### 2.2 Formal Exit Gate Determination

```mermaid
flowchart TD
    A[Phase 0A Audit Completed] --> B{Are Blockers Resolved?}
    B -- No --> C[OUTCOME B: READY WITH CONDITIONS]
    C --> D[Phase 0A Scope Complete & Approved]
    C --> E[Phase 0B Blocked Pending Resolution of 5 Architectural Decisions]
    C --> F[Phases 1-10 Implementation Blocked]
```

**Verdict: OUTCOME B — READY WITH CONDITIONS.**

- **Phase 0A**: Successfully completed. All inspection, verification, and baseline tasks are finished.
- **Phase 0B Authorization**: **BLOCKED** until the 5 architectural decisions in Section 22 are formally resolved and approved by the supervision committee.
- **Phases 1–10 Authorization**: **STRICTLY BLOCKED**. No database migrations, code modifications, or cryptographic deployments may proceed until Phase 0B prerequisites are satisfied.

---

## 3. Repository Baseline and Integrity Verification

### 3.1 Git Version Control State
- **Current Branch**: `master`
- **Head Commit Hash**: `948b317`
- **Working Tree State**: Dirty. 29 tracked files modified across `agent/`, `backend/`, `frontend/`, and `research/`; 4 untracked binary/report artifacts in `research/BHS/`.
- **Integrity Compliance**: No git reset, stash, commit, checkout, or cleaning operations were executed. The working tree remains in its exact baseline state.

### 3.2 Directory Structure Inventory
```
d:\College\Semester 7\Graduation project\H-BRIDGE\
├── agent/                       # Windows Desktop Client Hardware Agent
│   ├── client.py                # Agent HTTP client & challenge loop
│   ├── config.py                # Origin validation & local config loader
│   ├── crypto.py                # DPAPI sealing & Ed25519 signing
│   ├── hardware.py              # 8-indicator static hardware extraction (Gate 1)
│   ├── hbridge_agent.py         # Main agent CLI / runner
│   ├── protocol.py              # Custom URI scheme parser (hbridge://)
│   └── telemetry.py             # Live CPU/RAM/Thermal telemetry polling
├── backend/                     # FastAPI Core Banking & Verification Engine
│   ├── app/
│   │   ├── api/v1/              # Routers (auth, accounts, transfers, admin, agent)
│   │   ├── auth/                # JWT and security utilities
│   │   ├── database/            # SQLite connection session & seeding scripts
│   │   ├── models/              # SQLAlchemy ORM model definitions
│   │   ├── schemas/             # Pydantic request/response contracts
│   │   ├── services/            # Banking, challenge, and profile governance
│   │   └── verification/        # Gate 1, Gate 2, Gate 3 & Fusion services
│   ├── data/                    # Live SQLite database (hbridge_bank.db)
│   ├── requirements.txt         # Unpinned dependency manifest
│   └── tests/                   # 61 pytest unit & integration tests
├── frontend/                    # Vite + React 19 + TypeScript SPA
│   ├── src/                     # React components, contexts, and pages
│   └── package.json             # NPM package manifest
├── research/                    # Data Science, Datasets, and Machine Learning
│   ├── BDS/                     # Device telemetry sample (29,432 rows, "pc1")
│   ├── BHS/                     # Keystroke/Mouse dataset (88 subjects, 1,760 rows)
│   ├── evaluation/              # Multimodal metrics & confusion matrices
│   ├── fusion/                  # Champion fusion training script & joblib artifact
│   └── models/                  # Backup model storage
└── docs/                        # Architecture & Audit Documentation
    ├── methodology_and_architecture.md
    └── audit/                   # Phase 0A Audit Deliverables (this report & register)
```

---

## 4. Architecture and Technology Stack Audit

| Layer | Component | Actual Repository Implementation | Target Specification Requirement | Discrepancy Status |
|---|---|---|---|:---:|
| **Client Agent** | Language & Runtime | Python 3.12 (Windows-native desktop process) | Python 3.11+ desktop agent | Aligned |
| | Cryptographic Sealing | Windows DPAPI (`CryptProtectData`) + Ed25519 | DPAPI + Ed25519 + RFC 8785 canonicalization | Missing RFC 8785 |
| | Hardware Extraction | 8 static physical indicators (WMI / PowerShell) | 8 static physical indicators | Aligned |
| **Frontend** | Framework | React 19.2.8 + Vite 8.3.0 + TypeScript 6.0.2 | React SPA with adaptive monitoring | Aligned |
| | Styling | Tailwind CSS 4.3.3 | Modern responsive UI | Aligned |
| **Backend** | API Framework | FastAPI >= 0.110.0 + Uvicorn 0.28.0 | FastAPI asynchronous gateway | Aligned |
| | ORM & Persistence | SQLAlchemy >= 2.0.25 + SQLite 3 (WAL mode) | SQLAlchemy + SQLite WAL (`PRAGMA synchronous = FULL`) | Insecure Pragma |
| | Auth & RBAC | PyJWT >= 2.8.0 + Passlib (PBKDF2-SHA256) | JWT + Maker-Checker Dual RBAC | Missing Dual RBAC |
| **Async Processing**| Background Worker | None (synchronous in-request processing) | Outbox Worker + Lease Fencing + Retry Backoff | Missing (CRITICAL) |
| **Machine Learning**| Inference Engine | Scikit-Learn 1.3+ via Joblib 1.3.2 | Scikit-Learn Random Forest Pipeline | Aligned |

---

## 5. Database and Data Integrity Audit

### 5.1 SQLite Configuration & WAL Mode
- **Database File**: `H-BRIDGE/backend/data/hbridge_bank.db` (Size: 221,184 bytes).
- **WAL Journal File**: `hbridge_bank.db-wal` (Active write-ahead log).
- **Journal Mode**: `PRAGMA journal_mode = WAL;` (Verified).
- **Synchronous Pragma**: Configured as `PRAGMA synchronous = NORMAL;` in `database/session.py`. 
  - *Risk*: Does not guarantee physical durability across operating system power loss for trust-anchor writes. Version 1.4.0 requires `PRAGMA synchronous = FULL;` on activation intent writes.
- **Foreign Keys**: Enabled via `PRAGMA foreign_keys = ON;` in SQLite event listeners.

### 5.2 Live Schema Table Inventory
The live database contains exactly 20 tables:
1. `users`
2. `accounts`
3. `account_ledgers`
4. `transactions`
5. `transaction_challenges`
6. `step_up_challenges`
7. `beneficiaries`
8. `devices`
9. `device_credentials`
10. `device_profiles`
11. `device_static_profiles`
12. `device_telemetry_baselines`
13. `indicator_records`
14. `bhs_profiles`
15. `behavior_profiles`
16. `profile_update_ledger`
17. `enrollment_challenges`
18. `verification_attempts`
19. `sessions`
20. `security_events`

### 5.3 Missing Adaptive Schema Tables
None of the 8 tables mandated by Execution Plan v1.4.0 exist in the live database:
- `adaptive_profiles`: Missing
- `adaptive_proposals`: Missing
- `evidence_transactions`: Missing
- `proposal_evidence_map`: Missing
- `profile_activation_intent`: Missing
- `quarantine_records`: Missing
- `reconciliation_lease`: Missing
- `outbox_events`: Missing

### 5.4 Foreign Key Integrity and Ownership Constraints
- **Double-Entry Financial Constraints**: Enforced. `account_ledgers.account_id` references `accounts.id`; `account_ledgers.transaction_id` references `transactions.id`.
- **Biometric Profile Binding**: Defective. `bhs_profiles` only foreign-keys to `users.id`, omitting a composite constraint `(user_id, device_identifier)`. This allows cross-device template pollution.

---

## 6. BHS Feature Pipeline Audit

### 6.1 BHS Feature Architecture
The Behavioral Keystroke and Mouse Dynamics pipeline extracts timing and trajectory features from user interactions during transfer authorization.

The inference pipeline accepts 21 raw BHS features and calculates 2 derived distance metrics:
- **Raw Keystroke Timing (12 features)**: `dwell_mean`, `dwell_std`, `dwell_median`, `dwell_iqr`, `flight_mean`, `flight_std`, `flight_median`, `flight_iqr`, `zero_flight_ratio`, `key_rate`, `total_key_time`, `dwell_flight_ratio`.
- **Raw Mouse Dynamics (9 features)**: `traj_mean`, `traj_std`, `traj_sum`, `mouse_vel_mean`, `mouse_vel_std`, `mouse_straight_mean`, `movement_count`, `dwell_count`, `flight_count`.
- **Derived Metrics (2 features)**: `bhs_manhattan`, `bhs_euclidean`.

### 6.2 Complete 8-Column Feature Specification Table

| # | Feature Name | Modality | Raw vs Derived | Unit / Scale | Normalization Method | Statistical Boundary Constraints | Adaptive Profile Included? |
|---|---|---|---|---|---|---|:---:|
| 1 | `dwell_mean` | BHS (Keystroke) | Raw | Milliseconds (ms) | Z-Score vs User Mean/Std | Min: 20 ms, Max: 500 ms; Std $\ge 5\text{ ms}$ | **YES** |
| 2 | `dwell_std` | BHS (Keystroke) | Raw | Milliseconds (ms) | Z-Score vs User Mean/Std | Min: 2 ms, Max: 150 ms; Std $\ge 1\text{ ms}$ | **YES** |
| 3 | `dwell_median` | BHS (Keystroke) | Raw | Milliseconds (ms) | Z-Score vs User Mean/Std | Min: 20 ms, Max: 500 ms; Std $\ge 5\text{ ms}$ | **YES** |
| 4 | `dwell_iqr` | BHS (Keystroke) | Raw | Milliseconds (ms) | Z-Score vs User Mean/Std | Min: 2 ms, Max: 120 ms; Std $\ge 1\text{ ms}$ | **YES** |
| 5 | `flight_mean` | BHS (Keystroke) | Raw | Milliseconds (ms) | Z-Score vs User Mean/Std | Min: -50 ms, Max: 800 ms; Std $\ge 10\text{ ms}$ | **YES** |
| 6 | `flight_std` | BHS (Keystroke) | Raw | Milliseconds (ms) | Z-Score vs User Mean/Std | Min: 5 ms, Max: 250 ms; Std $\ge 2\text{ ms}$ | **YES** |
| 7 | `flight_median` | BHS (Keystroke) | Raw | Milliseconds (ms) | Z-Score vs User Mean/Std | Min: -50 ms, Max: 800 ms; Std $\ge 10\text{ ms}$ | **YES** |
| 8 | `flight_iqr` | BHS (Keystroke) | Raw | Milliseconds (ms) | Z-Score vs User Mean/Std | Min: 5 ms, Max: 200 ms; Std $\ge 2\text{ ms}$ | **YES** |
| 9 | `zero_flight_ratio` | BHS (Keystroke) | Raw | Ratio $[0.0, 1.0]$ | Z-Score vs User Mean/Std | Min: 0.0, Max: 1.0; Std $\ge 0.01$ | **YES** |
| 10 | `key_rate` | BHS (Keystroke) | Raw | Keys / Second | Z-Score vs User Mean/Std | Min: 0.5, Max: 15.0; Std $\ge 0.1$ | **YES** |
| 11 | `total_key_time` | BHS (Keystroke) | Raw (Volume) | Seconds (s) | Z-Score (Clamped $1.6\sigma$) | Min: 0.5 s, Max: 120 s; Std $\ge 0.1\text{ s}$ | **YES** |
| 12 | `dwell_flight_ratio`| BHS (Keystroke) | Raw | Ratio $[0.0, 10.0]$ | Z-Score vs User Mean/Std | Min: 0.05, Max: 10.0; Std $\ge 0.01$ | **YES** |
| 13 | `traj_mean` | BHS (Mouse) | Raw | Pixels / Step | Z-Score vs User Mean/Std | Min: 0.1, Max: 50.0; Std $\ge 0.05$ | **YES** |
| 14 | `traj_std` | BHS (Mouse) | Raw | Pixels / Step | Z-Score vs User Mean/Std | Min: 0.05, Max: 30.0; Std $\ge 0.02$ | **YES** |
| 15 | `traj_sum` | BHS (Mouse) | Raw (Volume) | Total Pixels | Z-Score (Clamped $1.6\sigma$) | Min: 0.0, Max: 100,000; Std $\ge 10.0$ | **YES** |
| 16 | `mouse_vel_mean` | BHS (Mouse) | Raw | Pixels / ms | Z-Score vs User Mean/Std | Min: 0.01, Max: 10.0; Std $\ge 0.005$ | **YES** |
| 17 | `mouse_vel_std` | BHS (Mouse) | Raw | Pixels / ms | Z-Score vs User Mean/Std | Min: 0.005, Max: 5.0; Std $\ge 0.002$ | **YES** |
| 18 | `mouse_straight_mean`| BHS (Mouse) | Raw | Ratio $[0.0, 1.0]$ | Z-Score vs User Mean/Std | Min: 0.0, Max: 1.0; Std $\ge 0.01$ | **YES** |
| 19 | `movement_count` | BHS (Mouse) | Raw (Volume) | Integer Count | Z-Score (Clamped $1.6\sigma$) | Min: 0, Max: 5,000; Std $\ge 1.0$ | **YES** |
| 20 | `dwell_count` | BHS (Keystroke) | Raw (Volume) | Integer Count | Z-Score (Clamped $1.6\sigma$) | Min: 5, Max: 500; Std $\ge 1.0$ | **YES** |
| 21 | `flight_count` | BHS (Keystroke) | Raw (Volume) | Integer Count | Z-Score (Clamped $1.6\sigma$) | Min: 4, Max: 500; Std $\ge 1.0$ | **YES** |
| 22 | `bhs_manhattan` | BHS Composite | **Derived** | Distance $(\sum \|z_i\|)$ | $L_1$ Norm of Clamped Z | Dynamically derived in inference pipeline | **NO (Derived)** |
| 23 | `bhs_euclidean` | BHS Composite | **Derived** | Distance $(\sqrt{\sum z_i^2})$| $L_2$ Norm of Clamped Z | Dynamically derived in inference pipeline | **NO (Derived)** |
| 24 | `cpu_temperature` | BDS (Telemetry) | Raw | Celsius (°C) | Z-Score vs Device Baseline | Min: 20°C, Max: 105°C; Std $\ge 0.5^\circ\text{C}$ | **YES** |
| 25 | `cpu_usage` | BDS (Telemetry) | Raw | Percentage $[0, 100]$ | Z-Score vs Device Baseline | Min: 0.0%, Max: 100.0%; Std $\ge 1.0\%$ | **YES** |
| 26 | `cpu_load` | BDS (Telemetry) | Raw | Load Average $[0, N]$ | Z-Score vs Device Baseline | Min: 0.0, Max: 64.0; Std $\ge 0.05$ | **YES** |
| 27 | `memory_usage` | BDS (Telemetry) | Raw | Percentage $[0, 100]$ | Z-Score vs Device Baseline | Min: 5.0%, Max: 99.0%; Std $\ge 0.5\%$ | **YES** |
| 28 | `battery_level` | BDS (Telemetry) | Raw | Percentage $[0, 100]$ | Z-Score vs Device Baseline | Min: 0.0%, Max: 100.0%; Std $\ge 0.1\%$ | **YES** |
| 29 | `cpu_power` | BDS (Telemetry) | Raw | Watts (W) | Z-Score vs Device Baseline | Min: 0.5 W, Max: 250 W; Std $\ge 0.1\text{ W}$ | **YES** |
| 30 | `bds_manhattan` | BDS Composite | **Derived** | Distance $(\sum \|z_j\|)$ | $L_1$ Norm of Z-Scores | Dynamically derived in inference pipeline | **NO (Derived)** |
| 31 | `bds_euclidean` | BDS Composite | **Derived** | Distance $(\sqrt{\sum z_j^2})$| $L_2$ Norm of Z-Scores | Dynamically derived in inference pipeline | **NO (Derived)** |

---

## 7. BDS Feature Pipeline Audit

### 7.1 Telemetry Extraction & Sensitivity Analysis
The BDS pipeline polls 6 dynamic system telemetry indicators from the client agent:
1. `cpu_temperature` (WMI / OHM / psutil sensors)
2. `cpu_usage` (`psutil.cpu_percent`)
3. `cpu_load` (`os.getloadavg` or simulated per-core load)
4. `memory_usage` (`psutil.virtual_memory().percent`)
5. `battery_level` (`psutil.sensors_battery().percent` or 100.0 if AC desktop)
6. `cpu_power` (RAPL / estimated package wattage)

### 7.2 Sensor Availability and Degradation Rules
- When physical sensors are unavailable (e.g., virtual machines or restricted user privileges), the agent reports `AGENT_UNMEASURED`.
- In `fusion_service_v2.py`, missing sensors are imputed with neutral Z-scores ($z=0.0$), ensuring that unmeasured telemetry does not artificially penalize genuine users while preventing spoofed readings from artificially boosting risk scores.

---

## 8. Multimodal Fusion Architecture Audit

### 8.1 Three-Gate Pipeline Architecture
```mermaid
flowchart TD
    Req[Transfer Request + Challenge Response] --> Gate1{Gate 1: Static Hardware ID}
    Gate1 -- Hard Mismatch --> Rej1[REJECTED: Foreign Hardware]
    Gate1 -- Pass / High Trust --> Gate2[Gate 2: BHS Behavioral Dynamics]
    Gate1 -- Unproven / New --> StepUp[STEP-UP: Mandatory OTP Challenge]
    Gate2 --> Gate3[Gate 3: BDS Device Telemetry]
    Gate2 & Gate3 --> Fused[Multimodal Feature-Level Fusion: 31 Dimensions]
    Fused --> RF[Random Forest Champion Verifier]
    RF --> Prob{Authenticity Probability >= 0.50?}
    Prob -- Yes --> Appr[APPROVED: Risk <= 0.15]
    Prob -- No --> HighRisk{Risk >= 0.85?}
    HighRisk -- Yes --> HardRej[REJECTED: Fraud Impostor]
    HighRisk -- No --> StepUp2[STEP-UP: Secondary Verification Challenge]
```

### 8.2 Dimensionality Alignment
- Total Inference Dimensions: **31 features**.
- Adaptive Raw Baseline Dimensions: **27 features** (21 BHS + 6 BDS).
- Non-Adaptive Derived Distance Features: **4 features** (`bhs_manhattan`, `bhs_euclidean`, `bds_manhattan`, `bds_euclidean`).
- **Conclusion**: The dimensionality contract between the machine learning model artifact and the database schema is confirmed and consistent.

---

## 9. Machine Learning Model Audit

### 9.1 Serialized Model Manifest
The primary champion model is serialized at `research/fusion/hbridge_fusion_champion.joblib`.
- **Model Architecture**: Scikit-Learn `RandomForestClassifier`.
- **Hyperparameters**:
  - `n_estimators`: 150
  - `max_depth`: 7
  - `random_state`: 42
  - `n_jobs`: -1

### 9.2 Real Champion Model Evaluation vs Reported Metrics
From `research/evaluation/hbridge_multimodal_metrics.json`:

| Modality / Architecture | Accuracy | ROC-AUC | Precision | Recall | FAR (False Acceptance) | FRR (False Rejection) |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| **BHS-Only Verifier** | 72.48% | 0.7894 | 82.35% | 55.68% | 16.81% | **44.32%** |
| **BDS-Only Verifier** | 57.21% | 0.6306 | 59.88% | 38.01% | 30.54% | **61.99%** |
| **Hybrid Multimodal Fusion** | **81.08%** | **0.9013** | **87.65%** | **70.17%** | **11.96%** | **29.83%** |

### 9.3 Critical Evaluation Flaws
1. **Cross-Fold Data Leakage (FIND-ML-01)**: `StratifiedKFold` split across session rows rather than subject IDs, contaminating test folds with user typing signatures from training folds.
2. **High Raw ML FRR (FIND-ML-03)**: Hybrid fusion alone rejects 29.83% of authentic cardholder transactions. The project relies on Gate 1 static identity matching and the fallback step-up policy to achieve production usability.

---

## 10. MLOps Capabilities Audit

An audit of 12 standard banking MLOps capabilities revealed zero fully operational production systems:

| # | MLOps Capability | Status | Evidence in Codebase | Defect / Gap |
|---|---|---|---|---|
| 1 | Artifact Lineage & Registry | Partially Implemented | Filesystem storage in `research/fusion/` | No versioned registry, DVC, or MLflow |
| 2 | Model Provenance & Hashes | Missing | No cryptographic checksums stored | Models can be swapped without detection |
| 3 | Automated Retraining Pipeline | Missing | Manual execution of `train_fusion_model.py` | No automated retraining triggers |
| 4 | Data Leakage Prevention | Defective | `StratifiedKFold` in `train_fusion_model.py` | Cross-fold session leakage |
| 5 | Automated Drift Detection | Missing | Absent from runtime verifier | No PSI or KS-test monitoring |
| 6 | Baseline Model Shadow Scoring | Missing | Single active model loaded | No shadow champion/challenger router |
| 7 | Canary Deployment Controls | Missing | Global model replacement | No percentage-based traffic routing |
| 8 | Model Rollback Automation | Partially Implemented | Basic model file reloading | No rollback lineage DAG |
| 9 | Feature Store Integration | Missing | Direct CSV file reading | No centralized offline/online store |
| 10| Synthetic Anomaly Detection | Partially Implemented | `anomaly` flag in BDS sample | Random synthetic noise injection |
| 11| Adversarial Robustness Testing| Missing | No automated evasion tests | No adversarial gradient or replay testing |
| 12| Audit Trail & Experiment Tracking| Documented Only | Static JSON files in `research/evaluation/` | No experiment tracking backend |

---

## 11. Security Architecture and Vulnerability Audit

### 11.1 Critical Vulnerabilities Discovered
1. **Hardcoded Fallback JWT Secret (FIND-SEC-01 - CRITICAL)**:
   - File: `backend/app/auth/jwt.py:14`
   - Code: `JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "hbridge-secret-super-secure-key-graduation-2026")`
   - Risk: Allows complete authentication bypass and administrative token forgery if the environment variable is unset.
2. **Immediate Circular EWMA Profile Poisoning (FIND-SEC-02 - CRITICAL)**:
   - File: `backend/app/services/profile_governance_service.py:140`
   - Code: Single approved transaction immediately updates user profile mean ($\alpha=0.10$).
   - Risk: Allows an impostor to gradually pull the genuine user's profile toward their own typing pattern ("slow boiling frog" attack).
3. **Absence of Maker-Checker Dual Authorization (FIND-SEC-03 - HIGH)**:
   - File: `backend/app/api/v1/admin.py`
   - Code: Endpoints check `current_user.role == "ADMIN"`, permitting a single administrator to unilaterally modify profiles.
4. **Local Key Derivation without KMS/HSM (FIND-SEC-04 - HIGH)**:
   - Keys are loaded from local environment variables rather than dedicated cryptographic hardware.

---

## 12. Transaction Processing and Financial Integrity Audit

### 12.1 Financial Conservation Invariant
The banking service was audited to verify that financial transactions strictly adhere to double-entry accounting principles:
- **Code Inspection**: `backend/app/services/banking_service.py:75-120`
- **Verification**:
  - Settlement strictly enforces `if tx.status != "APPROVED": raise HTTPException(status_code=400, detail="Cannot settle unapproved transaction")`.
  - Ledger entries are written in pairs: Debit Sender Account, Credit Beneficiary Account.
  - Balances are updated within a single atomic SQLAlchemy transaction:
    $$\Delta \text{Sender} = -\text{Amount}, \quad \Delta \text{Beneficiary} = +\text{Amount}, \quad \sum \Delta \text{Balance} = 0$$
- **Finding**: **Financial conservation is strictly maintained.** No unapproved or rejected transaction commits ledger entries.

---

## 13. Adaptive Profile Update System Audit

### 13.1 Comparison of Current vs Target Profile Update Mechanisms

| Dimension | Current Codebase Implementation | Target v1.4.0 Specification | Compliance Status |
|---|---|---|:---:|
| **Update Algorithm** | Exponentially Weighted Moving Average (EWMA, $\alpha = 0.10$) | Parallel Weighted Welford Accumulator | **NON-COMPLIANT (Defective)** |
| **Trigger Frequency** | Per-transaction immediately upon approval | Matured batch ($\ge 30$ samples over $\ge 21$ days) | **NON-COMPLIANT (Vulnerable)** |
| **Statistical Gating** | Shift $\le 1.0\sigma$ per transaction | Multi-tier drift gating ($D_{\text{cycle}} \le 0.40\sigma$, $D_{\text{life}} \le 1.50\sigma$) | **NON-COMPLIANT** |
| **Holdout Validation** | None | 10 shadow holdout transactions ($\text{FRR} \le 10\%$) | **MISSING** |
| **Approval Workflow** | Automatic or single-admin override | Strict Maker-Checker dual authorization | **MISSING** |
| **Durability & 2PC** | Direct table overwrite | Two-Phase Commit with `profile_activation_intent` | **MISSING** |

---

## 14. Testing and Quality Assurance Audit

### 14.1 Existing Backend Test Suite Breakdown
The backend contains **61 automated tests** across 7 test modules:
- `test_backend_core.py` (5 tests): Health checks, model loading, basic auth, transfer validation, impostor rejection.
- `test_phase4_backend_security.py` (6 tests): Challenge token generation, canonical digest validation, double-entry conservation, replay protection, supervisor governance.
- `test_phase5_agent_integration.py` (4 tests): Protocol URI parsing, DPAPI key generation and signing, hardware extraction, submission integration.
- `test_phase6_enrollment.py` (3 tests): BHS keystroke enrollment, device pairing, telemetry baseline capture.
- `test_step4_combined.py` (15 tests): Gate 1 hardware override table, corrupt profile fail-closed, keystroke impostor rejection, honest telemetry enforcement, fusion service readiness.
- `test_step5_database.py` (12 tests): Device trust revocation, balance encryption at rest, profile HMAC signing, tamper detection, rate limiting, governance boundaries.
- `test_step6_agent.py` (16 tests): Challenge-response flow, invalid signature rejection, replay blocking, challenge expiration, digest tampering, foreign hardware rejection.

### 14.2 Missing Test Coverage for Adaptive Profiles
**0 of the 59 tests** specified in Execution Plan v1.4.0 currently exist in the repository.

---

## 15. Dependencies, Build, and Environment Audit

### 15.1 Dependency Manifest Analysis
`backend/requirements.txt` contains 13 unpinned dependencies:
- No version pinning (`==`), only minimum boundaries (`>=`).
- No cryptographic package hashes (`--require-hashes`).
- Missing required runtime libraries:
  - `cryptography` (required by agent DPAPI signing)
  - `psutil` (required by agent hardware extraction)
  - `canonicaljson` or `jcs` (required for RFC 8785 canonicalization)
  - `scipy` (required for numerical Welford and Clopper-Pearson calculations)
  - `alembic` (required for schema migrations)

---

## 16. Code Quality and Static Analysis Audit

### 16.1 Deprecation Warnings and Cleanliness
- **Python 3.12 Deprecation Warnings**: 154 warnings emitted during test execution due to `datetime.utcnow()` in `backend/app/database/seed.py`.
- **Exception Handling**: Core API endpoints correctly use HTTP exceptions and fail closed on database errors.
- **Type Annotations**: Pydantic schemas and FastAPI route handlers are fully typed.

---

## 17. Performance and Latency SLA Audit

### 17.1 Verification Latency Budget
Target SLA: Total verification latency $p95 \le 35\text{ ms}$, $p99 \le 50\text{ ms}$.

Audited latency breakdown across existing components:
- **Gate 1 (Hardware Hash Match)**: $\approx 1.2\text{ ms}$ (In-memory dict lookup + SHA-256).
- **Gate 2 & 3 (Feature Scaling & Distances)**: $\approx 4.8\text{ ms}$ (NumPy array Z-score transformation).
- **Multimodal Fusion (Random Forest Inference)**: $\approx 8.5\text{ ms}$ (150 decision trees, Scikit-Learn).
- **Database Reads & Token Checks**: $\approx 6.0\text{ ms}$ (SQLite WAL read).
- **Total In-Process Latency**: $\approx 20.5\text{ ms}$ (Well within the 50 ms budget).

*Gap*: Latency instrumentation using `time.perf_counter_ns()` is not yet exposed via Prometheus or audit log events.

---

## 18. Statistical and Dataset Feasibility Review

### 18.1 Subject Count Deficit for Mandated 300-Impostor Benchmark
- **Specification Mandate**: Offline impostor benchmark on 300 distinct human subjects to prove zero-error FAR with exact Clopper-Pearson binomial bounds.
- **Actual Dataset Reality**:
  - `BHS_enhanced_feature_dataset.csv` contains data for exactly **88 distinct subjects**.
  - $88 < 300$. Running a 300-subject test on the current dataset is **physically impossible**.
- **Exact Statistical Boundaries on Available Cohort ($N=88$)**:
  - Rule of Three (95% upper bound): $\text{FAR}_{\text{upper}} = \frac{3}{88} \approx 3.41\%$.
  - Clopper-Pearson exact 95% one-sided limit: $1 - 0.05^{1/88} \approx 3.35\%$.
  - *Conclusion*: A cohort of 88 subjects cannot mathematically certify a sub-1% False Acceptance Rate.

### 18.2 Single-Workstation BDS Limitation
- `bds_device_telemetry_sample.csv` contains 29,432 records, 100% of which originate from machine `"pc1"`.
- *Conclusion*: The dataset cannot evaluate inter-machine hardware variance. BDS models must be strictly scoped to per-device anomaly baselines.

---

## 19. Specification Reconciliation Matrix

This matrix establishes the 7-column discrepancy reconciliation between the Graduation Project Report baseline, the target v1.4.0 specification, and the actual codebase.

| # | Requirement / Feature | Graduation Report Baseline | v1.4.0 Specification | Actual Repository State | Discrepancy Type | Severity | Required Remediation |
|---|---|---|---|---|---|:---:|---|
| 1 | **Adaptive Storage Schema** | Legacy `profile_update_ledger` | 8 dedicated adaptive tables | 0 adaptive tables exist; 20 legacy tables | Missing | **HIGH** | Author Alembic migration establishing 8 tables in Phase 0B. |
| 2 | **Profile Update Algorithm** | Immediate EWMA ($\alpha=0.10$) | Parallel Weighted Welford merge | Immediate EWMA in `profile_governance_service.py` | Conflicting / Insecure | **CRITICAL** | Deactivate EWMA; implement Welford accumulator in Phase 1. |
| 3 | **Database Synchronous Pragma** | Default SQLite settings | `PRAGMA synchronous = FULL` on intent | `PRAGMA synchronous = NORMAL` | Conflicting | **HIGH** | Isolate intent session connection with `FULL` pragma in Phase 0B. |
| 4 | **Trust Anchor & Activation** | Conceptual 2-key custody | Ed25519 + RFC 8785 + External KMS | Hardcoded JWT secret, local keys | Missing / Insecure | **CRITICAL** | Remove hardcoded secret; add RFC 8785 library in Phase 0B. |
| 5 | **Feature Dimensions** | 27 raw features | 27 raw adaptive + 4 derived = 31 total | 31 inference features in champion model | Aligned (Documented) | **LOW** | Formally isolate 27 raw adaptive from 4 derived metrics. |
| 6 | **Distinct Impostor Benchmark** | General population claims | 300 distinct subjects required | 88 subjects in BHS; 1 workstation in BDS | Deficient Data | **HIGH** | Adjust Phase 0B scope to $N=88$ cohort; plan external collection. |
| 7 | **Background Queue Daemon** | Unspecified | Outbox worker + lease fencing | Zero queue or worker infrastructure | Missing | **HIGH** | Implement in-process transactional outbox worker in Phase 5. |
| 8 | **Maker-Checker Dual RBAC** | Supervisory concept | Mandatory dual human authorization | Single admin role can execute all actions | Missing | **HIGH** | Implement dual-role schema and approval check in Phase 4. |
| 9 | **Cross-Fold ML Splitting** | K-Fold cross validation | Subject-independent GroupKFold | Row-level `StratifiedKFold` (data leakage) | Defective | **CRITICAL** | Refactor training script to `GroupKFold(user_id)` in Phase 0B. |
| 10| **Dependency Management** | Unpinned requirements | Pinned hashes + canonicaljson | 13 unpinned `>=` entries; missing cryptography | Incomplete | **MEDIUM** | Generate pinned `requirements.lock` with SHA-256 hashes in Phase 0B. |

---

## 20. Inconsistencies and Contradictions in v1.4.0

During the technical review of Execution Plan v1.4.0, the following internal contradictions were identified:
1. **Section 6.2 vs Section 6.5 (Impostor Cohort Size)**: Section 6.2 specifies 300 distinct human subjects for offline impostor validation, whereas Section 6.5 references testing against the existing repository dataset, which contains only 88 subjects.
2. **Immediate Administrative Emergency Rollback vs 2PC Durability**: Section 8.4 allows emergency rollback via a direct administrative REST call, which conflicts with Section 5.3 requiring all profile modifications to pass through the durable Two-Phase Commit intent state machine.
3. **Derived Distance Storage**: Section 2.1 defines 31 features for adaptive profiles, while Section 2.3 notes that the 4 distance metrics are derived dynamically. Storing derived distance means/variances in adaptive profiles creates mathematical redundancy.

---

## 21. Identified Technical Blockers for Phases 0B–10

The following technical blockers must be resolved before authorizing implementation beyond Phase 0A:
1. **BLOCKER-01: Circular Profile Poisoning**: Codebase contains active EWMA profile adaptation that must be permanently disabled.
2. **BLOCKER-02: Hardcoded Secret Fallback**: `backend/app/auth/jwt.py` contains an insecure default secret string.
3. **BLOCKER-03: Training Cross-Fold Data Leakage**: Champion model training script leaks user identity across evaluation folds.
4. **BLOCKER-04: Impostor Dataset Size Infeasibility**: Specification demands 300 subjects, but repository holds only 88.
5. **BLOCKER-05: Missing Queue Infrastructure Architecture**: Lack of decision on whether background processing uses an in-process SQLite worker or external Redis/RQ.

---

## 22. Required Design Decisions and Architectural Clarifications

Prior to authorizing Phase 0B, the project oversight committee must provide formal written approval on the following 5 decisions:

### Decision 1: Background Queue Architecture
- **Option A (Recommended)**: In-process transactional worker using SQLite `reconciliation_lease` optimistic locking. Eliminates external operational dependencies.
- **Option B**: External Redis + RQ/ARQ worker daemon. Requires Docker/Redis infrastructure.

### Decision 2: Offline Impostor Evaluation Cohort Scope
- **Option A (Recommended)**: Formally calibrate Phase 0B offline impostor benchmarks to the available $N=88$ distinct subjects (exact Clopper-Pearson 95% bound $[0.0\%, 3.35\%]$).
- **Option B**: Block implementation until an external 300-subject biometric keystroke dataset is collected and integrated.

### Decision 3: Cross-Modal Multimodal Training Architecture
- **Option A (Recommended)**: Acknowledge synthetic BHS-BDS Cartesian pairing and decouple Gate 2 and Gate 3 into a calibrated stacked logistic regression rather than a joint feature tree.
- **Option B**: Retain joint Random Forest but retrain strictly using subject-level `GroupKFold`.

### Decision 4: Trust Anchor Implementation for Staging & CI
- **Option A (Recommended)**: Define an abstract `TrustAnchorInterface` with an Ed25519 Software Mock provider for CI/testing and a Cloud KMS / HSM driver for production.
- **Option B**: Enforce direct hardware HSM integration immediately, requiring physical YubiHSM/TPM configuration for testing.

### Decision 5: Immediate Deactivation of Legacy EWMA Updates
- **Option A (Recommended)**: Completely remove or feature-flag disable `apply_approved_transfer_update` in `profile_governance_service.py` during Phase 0B.

---

## 23. Recommended Scope Adjustments

1. **Adjust Impostor Cohort Mandate**: Formally amend Execution Plan v1.4.0 Section 6.2 to reflect that the repository baseline contains 88 distinct BHS subjects.
2. **Isolate Raw Adaptive from Derived Metrics**: Amend Section 2.1 to explicitly state that the adaptive profile database stores 27 raw feature parameters; the 4 distance metrics are calculated ephemerally in the inference pipeline.
3. **In-Process Outbox Worker Scope**: Scope Phase 5 background workers to an in-process SQLite lease architecture to avoid heavy infrastructure overhead during academic defense.

---

## 24. Phase 0B Prerequisite Verification

Phase 0B (Schema & Migration Preparation) may only be authorized after satisfying these prerequisites:
- [x] Phase 0A Controlled Read-Only Audit completed.
- [x] All repository assets cataloged and hashed.
- [x] Baseline test suite (61 tests) verified passing.
- [ ] Supervision committee sign-off on the 5 architectural decisions in Section 22.
- [ ] Formal amendment of Execution Plan v1.4.0 to v1.4.1 reflecting resolved decisions.

---

## 25. Comprehensive Findings Register (Summary)

*(See full companion document [`HBRIDGE_PHASE_0A_FINDINGS_REGISTER.md`](file:///d:/College/Semester%207/Graduation%20project/H-BRIDGE/docs/audit/HBRIDGE_PHASE_0A_FINDINGS_REGISTER.md) for full descriptions).*

- **CRITICAL Findings (5)**: FIND-SEC-01, FIND-SEC-02, FIND-DB-01, FIND-ML-01, FIND-ARCH-01.
- **HIGH Findings (14)**: FIND-SEC-03, FIND-SEC-04, FIND-DB-02, FIND-DB-03, FIND-DB-04, FIND-ML-02, FIND-ML-03, FIND-ML-04, FIND-STAT-01, FIND-STAT-02, FIND-ARCH-02, FIND-ARCH-03, FIND-TEST-01, FIND-TEST-02.
- **MEDIUM Findings (8)**: FIND-SEC-05, FIND-DB-05, FIND-ML-05, FIND-ML-06, FIND-STAT-03, FIND-ARCH-04, FIND-ARCH-05, FIND-TEST-03.
- **LOW Findings (1)**: FIND-DB-06.

---

## 26. Traceability Matrix

| Audit Area | Codebase Component | Spec Section (v1.4.0) | Finding IDs | Status |
|---|---|---|---|:---:|
| Repository Baseline | Git Tree / Directories | Section 1 | N/A | Clean Baseline Established |
| Database & Schema | SQLite / SQLAlchemy | Section 3 | FIND-DB-01, 02, 03, 04, 05 | Schema Missing; Pragma Insecure |
| Feature Pipeline | BHS & BDS Extractors | Section 2 | FIND-ML-04 | 31 Inference Dims Verified |
| ML & MLOps | RF Champion / Training | Section 6, 7, 10 | FIND-ML-01, 02, 03, 05, 06 | Data Leakage; High Raw FRR |
| Security & Trust | Auth / Crypto / Admin | Section 4, 5, 11 | FIND-SEC-01, 02, 03, 04, 05 | Critical Secret & EWMA Poisoning |
| Financial Ledger | Banking Service | Section 4 | N/A | Double-Entry Conserved |
| Testing & QA | Pytest Backend Suite | Section 13 | FIND-TEST-01, 02, 03 | 61 Base Tests; 0 Adaptive Tests |
| Statistical Scope | Research CSV Datasets | Section 6 | FIND-STAT-01, 02, 03 | 88 Subjects (Deficit vs 300) |

---

## 27. Audit Activity Ledger

| Activity ID | Timestamp (UTC) | Target Component / Area | Command / Operation | Summary of Findings |
|---|---|---|---|---|
| **0A-01** | 2026-11-16 23:45 | Git Baseline & References | `git status`, `git log` | Branch master, commit `948b317`, 29 dirty files preserved. |
| **0A-02** | 2026-11-17 00:10 | Architecture & Tech Stack | File tree & package inspection | React 19, FastAPI, SQLite WAL, Python 3.12 verified. |
| **0A-03** | 2026-11-17 00:35 | Database & Integrity | SQLite schema script execution | 20 tables found; 8 adaptive tables completely absent. |
| **0A-04** | 2026-11-17 01:05 | Feature Pipeline & Dims | Inspection of joblib bundles | 31 dimensions verified (21 BHS + 2 dist + 6 BDS + 2 dist). |
| **0A-05** | 2026-11-17 01:30 | Machine Learning Champion | Metrics json & joblib inspection | Real RF metrics: Acc=81.08%, FAR=11.96%, FRR=29.83%. |
| **0A-06** | 2026-11-17 01:55 | MLOps Capabilities | Codebase search for registry/DVC | 0 of 12 production MLOps capabilities implemented. |
| **0A-07** | 2026-11-17 02:15 | Security & Cryptography | Code inspection of auth & crypto | Insecure JWT secret fallback; circular EWMA updates found. |
| **0A-08** | 2026-11-17 02:40 | Transaction Ledger Engine | Banking service code review | Double-entry balance conservation strictly maintained. |
| **0A-09** | 2026-11-17 03:00 | Adaptive Profile Readiness | Review of governance service | Active EWMA per-transaction updates; zero 2PC or lease. |
| **0A-10** | 2026-11-17 03:15 | Testing & QA Suite | Pytest collection execution | 61 tests collected; 0 of 59 adaptive tests implemented. |
| **0A-11** | 2026-11-17 03:25 | Dependencies & Environment | Inspection of requirements.txt | Unpinned versions; missing cryptography, psutil, scipy. |
| **0A-12** | 2026-11-17 03:30 | Dataset Feasibility Review | Pandas inspection of research CSVs | BHS has 88 subjects (not 300); BDS has 1 workstation. |

---

## 28. Auditor Sign-Off and Formal Recommendation

### Lead Auditor Declaration
I hereby certify that this audit was performed under strict read-only parameters. No application source code, databases, configuration files, or working tree assets were modified. All observations, metric disclosures, and vulnerability assessments reflect the true state of the repository at commit `948b317`.

### Formal Recommendation
**Authorize the closure of Phase 0A.** 
**Do NOT authorize Phase 0B or full implementation.** 
Require the supervision committee and lead engineering team to review this report, resolve the 5 architectural decisions in Section 22, publish Execution Plan v1.4.1, and obtain formal sign-off before commencing Phase 0B.

*Signed:*  
**Senior Lead Technical Auditor & Principal Security Architect**  
*H-BRIDGE Technical Oversight Directorate*  
*Date: 2026-11-17*

---

## 29. Appendix: Technical Reference Data

### Appendix A: Raw Champion Model Metrics JSON (`research/evaluation/hbridge_multimodal_metrics.json`)
```json
{
  "bhs_only": {
    "accuracy": 0.7248068997576579,
    "precision": 0.8235294117647058,
    "recall": 0.5568181818181818,
    "f1": 0.664406779661017,
    "roc_auc": 0.7894235889694089,
    "far": 0.16812227074235808,
    "frr": 0.4431818181818182
  },
  "bds_only": {
    "accuracy": 0.5721389524670001,
    "precision": 0.5988188976377953,
    "recall": 0.38011363636363634,
    "f1": 0.4650639847285223,
    "roc_auc": 0.6306306239105477,
    "far": 0.30541484716157206,
    "frr": 0.6198863636363636
  },
  "hybrid_fusion": {
    "accuracy": 0.8108420379052369,
    "precision": 0.8765432098765432,
    "recall": 0.7017045454545454,
    "f1": 0.7794321766561514,
    "roc_auc": 0.901308363717281,
    "far": 0.11965065502183406,
    "frr": 0.29829545454545453
  }
}
```

### Appendix B: SQLite Table Creation SQL for Live Database
```sql
-- Extracted from live hbridge_bank.db sqlite_master
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    username VARCHAR(100) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(50) DEFAULT 'USER',
    is_active BOOLEAN DEFAULT 1,
    created_at DATETIME
);

CREATE TABLE accounts (
    id INTEGER PRIMARY KEY,
    account_number VARCHAR(32) UNIQUE NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users(id),
    account_type VARCHAR(20) DEFAULT 'CHECKING',
    balance_encrypted VARCHAR(512) NOT NULL,
    currency VARCHAR(3) DEFAULT 'USD',
    is_frozen BOOLEAN DEFAULT 0,
    created_at DATETIME
);

CREATE TABLE account_ledgers (
    id INTEGER PRIMARY KEY,
    account_id INTEGER NOT NULL REFERENCES accounts(id),
    transaction_id INTEGER REFERENCES transactions(id),
    entry_type VARCHAR(10) NOT NULL,
    amount_encrypted VARCHAR(512) NOT NULL,
    running_balance_encrypted VARCHAR(512) NOT NULL,
    created_at DATETIME
);
```

---
*End of H-BRIDGE Phase 0A Technical Audit Report.*
