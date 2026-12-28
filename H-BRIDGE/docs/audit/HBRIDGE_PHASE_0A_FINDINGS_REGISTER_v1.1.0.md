# H-BRIDGE — Phase 0A Findings Register (Reconciled)
## Comprehensive Technical Defect Inventory, Audit Reconciliation & Traceability Matrix
### Document Reference: HBRIDGE-AUDIT-0A-REG-v1.1.0

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Audit Phase** | Phase 0A: Controlled Read-Only Repository Audit |
| **Document Version** | 1.1.0 (Reconciled Independent Review) |
| **Date** | 2026-11-17 |
| **Auditing Body** | Independent Senior Engineering Review Committee |
| **Repository Baseline** | Git Commit `948b317` (`master`, dirty working tree) |
| **Target Specification** | `HBRIDGE_ADAPTIVE_PROFILE_IMPLEMENTATION_EXECUTION_PLAN_v1.4.0.md` |

---

## 1. Executive Summary & Reconciliation Overview

This Reconciled Findings Register independently evaluates all 28 original audit findings from Phase 0A, corrects historical severity inflations and misinterpretations, and incorporates **6 newly identified critical engineering defects** discovered during source code inspection.

### 1.1 Reconciliation Status Taxonomy
Every finding is audited and assigned one of the following formal statuses:
- **`CONFIRMED`**: Finding verified by reproducible repository source code or data evidence.
- **`CONFIRMED_WITH_CORRECTION`**: Finding verified, but technical scope, severity, or remediation requires correction.
- **`PARTIALLY_CONFIRMED`**: Core issue exists, but impact was overstated or mitigated by existing controls.
- **`NOT_REPRODUCIBLE`**: Code inspection failed to confirm the reported defect.
- **`INCORRECT`**: Finding represents a misunderstanding of intended architecture or statistical principles.
- **`DUPLICATE`**: Finding is technically identical to another finding and merged.
- **`REQUIRES_MORE_EVIDENCE`**: Insufficient data in repository to confirm or deny.

### 1.2 Final Reconciled Severity Distribution

```
+---------------------------------------------------------------------------------------------------------+
|                                    FINAL RECONCILED SEVERITY TOTALS                                     |
+------------------------------------+----------+----------+----------+---------+-------------------------+
| Category                           | CRITICAL |   HIGH   |  MEDIUM  |   LOW   | TOTAL BY CATEGORY       |
+------------------------------------+----------+----------+----------+---------+-------------------------+
| Security & Cryptography (SEC)      |    3     |    2     |    1     |    0    | 6 (4 original + 2 new)  |
| Database & Concurrency (DB)        |    0     |    4     |    1     |    1    | 6 (reclassified DB-01)  |
| Machine Learning & Pipeline (ML)   |    1     |    4     |    2     |    0    | 7 (6 original + 1 new)  |
| Statistics & Datasets (STAT)       |    0     |    2     |    1     |    0    | 3                       |
| Architecture & Operations (ARCH)   |    1     |    3     |    2     |    0    | 6 (5 original + 1 new)  |
| Testing & Quality Assurance (TEST) |    0     |    2     |    1     |    0    | 3                       |
| Governance & Lineage (GOV)         |    0     |    2     |    1     |    0    | 3 (new category)        |
+------------------------------------+----------+----------+----------+---------+-------------------------+
| FINAL RECONCILED TOTALS            |  5 CRIT  | 19 HIGH  |  9 MED   |  1 LOW  | 34 TOTAL FINDINGS       |
+------------------------------------+----------+----------+----------+---------+-------------------------+
```

---

## 2. Reconciled Inventory of Original 28 Findings

### 2.1 Security & Cryptography (SEC)

#### FIND-SEC-01: Hardcoded Default Secret Key Fallback
- **Status**: `CONFIRMED`
- **Severity**: **CRITICAL**
- **Location**: `backend/app/auth/jwt.py:14-16`
- **Repository Evidence**: `JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "hbridge-secret-super-secure-key-graduation-2026")`.
- **Technical Assessment**: If `JWT_SECRET_KEY` is not explicitly set in the deployment environment, any attacker with repository access can forge valid JWT tokens for any user ID and role (`ADMIN`, `ROLE_SECOPS_CHECKER`), completely bypassing authentication.
- **Impact**: Full authentication and authorization bypass.
- **Remediation**: Eliminate fallback default string. Add startup validation in `main.py` asserting `JWT_SECRET_KEY` is set and has $\ge 32$ bytes of entropy, failing closed (`sys.exit(1)`) if missing.
- **Resolution Phase**: Phase 0B.
- **Acceptance Test**: `TC-SEC-01`.

#### FIND-SEC-02: Circular Biometric Profile Poisoning via Immediate EWMA Updates
- **Status**: `CONFIRMED`
- **Severity**: **CRITICAL**
- **Location**: `backend/app/services/profile_governance_service.py:147-155, 210-218`
- **Repository Evidence**: `profile_governance_service.request_bhs_update` calculates EWMA ($\alpha=0.10$) and immediately activates the new profile version row (`candidate.is_active = True`, `active.is_active = False`) if the shift is $\le 1.0\sigma$. It is called on every transaction with `decision == "APPROVED"`.
- **Technical Assessment**: Creates an exploitable "slow boiling frog" vulnerability. An impostor who gets 3–4 marginal transactions approved permanently shifts the template toward their own typing dynamics.
- **Impact**: Biometric profile hijacking and permanent legitimate user lockout.
- **Remediation**: Permanently deactivate `apply_approved_transfer_update` in Phase 0B. Replace with 21-day + 72-hour batch Welford aggregation in Phase 2.
- **Resolution Phase**: Phase 0B (Deactivation) / Phase 2 (Welford).
- **Acceptance Test**: `TC-SEC-02`.

#### FIND-SEC-03: Absence of Maker-Checker Dual Authorization in Runtime Services
- **Status**: `CONFIRMED`
- **Severity**: **HIGH**
- **Location**: `backend/app/api/v1/admin.py:45-120`
- **Repository Evidence**: Admin endpoints verify only `current_user.role == "ADMIN"`. A single administrator can initiate, approve, and activate profile updates and device trust overrides.
- **Technical Assessment**: Violates core banking segregation-of-duties standards.
- **Impact**: Single rogue or compromised administrative account can corrupt biometric profiles.
- **Remediation**: Implement `ROLE_SECOPS_MAKER` and `ROLE_SECOPS_CHECKER` RBAC with explicit `proposer_id != approver_id` constraint and Ed25519 signature verification.
- **Resolution Phase**: Phase 4.
- **Acceptance Test**: `TC-GOV-01`.

#### FIND-SEC-04: Absence of External Key Management Service (KMS) or Hardware Security Module (HSM)
- **Status**: `CONFIRMED_WITH_CORRECTION`
- **Severity**: **HIGH** (Corrected from CRITICAL)
- **Location**: `backend/app/services/profile_governance_service.py:32-55`
- **Repository Evidence**: Keys derived from local filesystem environment variables. No HSM integration.
- **Correction**: For an academic graduation project, requiring physical hardware HSM (FIPS 140-2 Level 3) is operationally impossible for local evaluator testing. A software mock provider (`SoftwareMockTrustAnchor`) is technically justified for CI/testing, while defining the enterprise PKCS#11 / Cloud KMS interface for production.
- **Impact**: Server filesystem compromise exposes signing keys.
- **Remediation**: Implement `TrustAnchorInterface` with `SoftwareMockTrustAnchor` for testing and `CloudKmsTrustAnchor` for production (ADR-005).
- **Resolution Phase**: Phase 0B (Interface) / Phase 5 (Drivers).
- **Acceptance Test**: `TC-SEC-03`.

#### FIND-SEC-05: Missing Cryptographic and System Packages in Dependency Manifest
- **Status**: `CONFIRMED`
- **Severity**: **MEDIUM**
- **Location**: `backend/requirements.txt` vs `agent/crypto.py:15`
- **Repository Evidence**: `backend/requirements.txt` lacks `cryptography`, `psutil`, `canonicaljson`, `scipy`, `alembic`.
- **Impact**: Fresh installations fail during agent startup or cryptographic verification.
- **Remediation**: Create a unified `requirements.lock` with pinned versions and SHA-256 hashes.
- **Resolution Phase**: Phase 0B.
- **Acceptance Test**: `TC-DEP-01`.

---

### 2.2 Database & Concurrency (DB)

#### FIND-DB-01: Synchronous Pragmas Permit Uncommitted State Desynchronization
- **Status**: `CONFIRMED_WITH_CORRECTION`
- **Severity**: **HIGH** (Reclassified from CRITICAL)
- **Location**: `backend/app/database/session.py:18-25`
- **Repository Evidence**: `PRAGMA synchronous = NORMAL;` active on SQLite connection.
- **Correction**: In SQLite WAL mode, `NORMAL` guarantees against database corruption across application crashes. The specific risk is that an operating system crash or physical power cut immediately after writing a profile intent could lose the last WAL frame before checkpoint. Reclassified from Critical to High.
- **Impact**: Potential trust-anchor desynchronization across host power loss.
- **Remediation**: Use dedicated database connection factory for intent state machine executing `PRAGMA synchronous = FULL;` (ADR-004).
- **Resolution Phase**: Phase 0B.
- **Acceptance Test**: `TC-DB-02`.

#### FIND-DB-02: Total Absence of Adaptive Schema Tables
- **Status**: `CONFIRMED`
- **Severity**: **HIGH**
- **Location**: `backend/data/hbridge_bank.db`
- **Repository Evidence**: Inspection of live SQLite schema confirmed 0 of the 8 adaptive tables exist.
- **Impact**: Database cannot store evidence, proposals, intents, or quarantine states.
- **Remediation**: Author Alembic migration establishing the 8 tables in Phase 1 (not Phase 0B).
- **Resolution Phase**: Phase 1.
- **Acceptance Test**: `TC-SCH-01`.

#### FIND-DB-03: Missing Composite Hardware Ownership Foreign Key Constraints
- **Status**: `CONFIRMED`
- **Severity**: **HIGH**
- **Location**: `backend/app/models/bhs.py` & `device.py`
- **Repository Evidence**: `bhs_profiles` links only to `users.id`, omitting composite `(user_id, device_identifier)` foreign key.
- **Impact**: Allows cross-device biometric profile pollution.
- **Remediation**: Add composite unique and foreign key constraints on `(user_id, device_identifier)` across all adaptive tables (ADR-004).
- **Resolution Phase**: Phase 1.
- **Acceptance Test**: `TC-DB-03`.

#### FIND-DB-04: Unbounded Multi-Process Write Contention Risk in SQLite WAL Mode
- **Status**: `CONFIRMED`
- **Severity**: **HIGH**
- **Location**: `backend/app/database/session.py`
- **Repository Evidence**: SQLite permits a single writer. Concurrent write transactions fail with `OperationalError: database is locked` if busy timeout is unset.
- **Impact**: HTTP 500 errors during simultaneous user transfers and background worker aggregation.
- **Remediation**: Set `PRAGMA busy_timeout = 30000;` (30s) and enforce `BEGIN IMMEDIATE` on write transactions.
- **Resolution Phase**: Phase 0B.
- **Acceptance Test**: `TC-DB-04`.

#### FIND-DB-05: Missing Alembic Migration Framework
- **Status**: `CONFIRMED`
- **Severity**: **MEDIUM**
- **Location**: `backend/`
- **Repository Evidence**: Zero migration scripts in repository; database created via `Base.metadata.create_all`.
- **Impact**: Schema updates cannot be audited, versioned, or rolled back safely.
- **Remediation**: Initialize Alembic, baseline existing 20 tables as Revision 001, and script adaptive tables as Revision 002.
- **Resolution Phase**: Phase 0B.
- **Acceptance Test**: `TC-MIG-01`.

#### FIND-DB-06: Widespread Deprecated `datetime.utcnow()` Usage
- **Status**: `CONFIRMED`
- **Severity**: **LOW**
- **Location**: `backend/app/database/seed.py:217, 558, 622, 670, 707`
- **Repository Evidence**: Emits 154 Python 3.12 deprecation warnings during test collection.
- **Impact**: Deprecation failure in Python 3.14+; potential timezone ambiguity.
- **Remediation**: Refactor all occurrences to `datetime.now(timezone.utc)`.
- **Resolution Phase**: Phase 0B.
- **Acceptance Test**: `TC-QA-01`.

---

### 2.3 Machine Learning & Feature Pipeline (ML)

#### FIND-ML-01: Cross-Fold Identity and Session Leakage in Champion Fusion Model Evaluation
- **Status**: `CONFIRMED`
- **Severity**: **CRITICAL**
- **Location**: `research/fusion/train_fusion_model.py:195-217`
- **Repository Evidence**: Uses row-level `StratifiedKFold(n_splits=5, shuffle=True)`. Multiple sessions from the same `user_id` are distributed across both training and validation folds.
- **Technical Assessment**: Memorization of individual typing characteristics inflates reported accuracy (81.08%) and ROC-AUC (0.9013). Generalization to unseen users is significantly lower.
- **Impact**: Overly optimistic performance claims; real-world error rates higher than documented.
- **Remediation**: Refactor training pipeline to use subject-level `GroupKFold(n_splits=5)` grouping strictly on `user_id` (ADR-009).
- **Resolution Phase**: Phase 8 (MLOps Retraining).
- **Acceptance Test**: `TC-ML-03`.

#### FIND-ML-02: Purely Synthetic Cross-Modal Correlation between BHS and BDS
- **Status**: `CONFIRMED`
- **Severity**: **HIGH**
- **Location**: `research/fusion/train_fusion_model.py:128-179`
- **Repository Evidence**: Random sampling of BDS rows concatenated with BHS rows (`bds_legit_df.sample(...)`).
- **Technical Assessment**: No true physical cross-modal covariance exists between typing speed and CPU temperature in the training dataset.
- **Impact**: Model learns an artificial Cartesian boundary rather than genuine human-device behavioral interaction.
- **Remediation**: Formally document this constraint in thesis architecture; evaluate Gate 2 and Gate 3 independently in production policy engine.
- **Resolution Phase**: Phase 0A Documentation / Phase 8.
- **Acceptance Test**: `TC-ML-04`.

#### FIND-ML-03: Real Champion Model Metrics Exhibit High False Rejection Rate (FRR)
- **Status**: `CONFIRMED`
- **Severity**: **HIGH**
- **Location**: `research/evaluation/hbridge_multimodal_metrics.json`
- **Repository Evidence**: Serialized champion metrics show raw ML fusion has **29.83% FRR** and **11.96% FAR**.
- **Impact**: One in three genuine transactions is rejected by the raw ML classifier alone.
- **Remediation**: Document that production usability is achieved via the multi-tier policy (Gate 1 static hardware pass-through + Step-Up fallback), not raw ML alone.
- **Resolution Phase**: Phase 0A Documentation.
- **Acceptance Test**: `TC-ML-05`.

#### FIND-ML-04: Train/Serve Skew in Volume Feature Clamping
- **Status**: `CONFIRMED_WITH_CORRECTION`
- **Severity**: **HIGH** (Elevated from Medium)
- **Location**: `research/fusion/train_fusion_model.py:91` vs `backend/app/verification/bhs_service.py:294`
- **Repository Evidence**: Training script clamps volume features at $1.6\sigma$ (`min(1.6, raw_z)`), while runtime `bhs_service.py` clamps volume features at $0.3\sigma$ (`min(0.3, raw_z)`).
- **Technical Assessment**: A $5.3\times$ discrepancy exists between training normalization and runtime serving. The production model evaluates inputs outside its training distribution.
- **Impact**: Systematic distortion of distance metrics and risk scores in production.
- **Remediation**: Unify volume clamping threshold to a single constant ($0.5\sigma$) across both training and inference.
- **Resolution Phase**: Phase 0B (Constant Sync) / Phase 8 (Retraining).
- **Acceptance Test**: `TC-FEAT-03`.

#### FIND-ML-05: Absence of Automated Feature Drift and Outlier Detection in Production Pipeline
- **Status**: `CONFIRMED`
- **Severity**: **MEDIUM**
- **Location**: `backend/app/verification/fusion_service_v2.py`
- **Repository Evidence**: Runtime verification evaluates single-point Z-scores without calculating rolling Population Stability Index (PSI) or Kolmogorov-Smirnov drift metrics.
- **Impact**: Long-term model performance degradation goes unnoticed.
- **Remediation**: Implement automated rolling PSI calculation in background MLOps worker (Phase 8).
- **Resolution Phase**: Phase 8.
- **Acceptance Test**: `TC-MLOPS-03`.

#### FIND-ML-06: Discrepancy between Model Bundles and Serialized Artifact Storage
- **Status**: `CONFIRMED`
- **Severity**: **MEDIUM**
- **Location**: `research/models/` vs `research/fusion/`
- **Repository Evidence**: Duplicate and conflicting model bundles exist in multiple directories with differing metadata dictionaries.
- **Impact**: Risk of loading outdated or uncalibrated models.
- **Remediation**: Establish a single authoritative model registry with SHA-256 verification at startup (ADR-009).
- **Resolution Phase**: Phase 0B.
- **Acceptance Test**: `TC-REG-01`.

---

### 2.4 Statistical & Datasets (STAT)

#### FIND-STAT-01: Research Dataset Cannot Support 300 Distinct-Subject Impostor Benchmark
- **Status**: `CONFIRMED`
- **Severity**: **HIGH**
- **Location**: `research/BHS/BHS_enhanced_feature_dataset.csv`
- **Repository Evidence**: Contains exactly 88 distinct subjects (`user_id` 1 to 88).
- **Technical Assessment**: Running a 300-subject distinct-subject test is physically impossible. On $N=88$, zero false accepts yields a 95% Clopper-Pearson upper bound of $3.35\%$, which cannot certify sub-1% FAR.
- **Impact**: Statistical claims of sub-1% FAR certification are mathematically impossible on existing data.
- **Remediation**: Calibrate Phase 0B/1 gates to $N=88$ cohort ($[0.0\%, 3.35\%]$) and define an external collection plan for the remaining 212 subjects (ADR-007).
- **Resolution Phase**: Phase 0A Scope Adjustment.
- **Acceptance Test**: `TC-STAT-01`.

#### FIND-STAT-02: BDS Dataset Originates from a Single Workstation
- **Status**: `CONFIRMED`
- **Severity**: **HIGH**
- **Location**: `research/BDS/bds_device_telemetry_sample.csv`
- **Repository Evidence**: 100% of 29,432 rows have `identifier == "pc1"`.
- **Impact**: Machine learning models cannot learn inter-device hardware variation across different CPU/RAM/Thermal platforms.
- **Remediation**: Restrict BDS telemetry model scope to anomaly detection against a specific device's enrolled baseline (ADR-007).
- **Resolution Phase**: Phase 0A Clarification.
- **Acceptance Test**: `TC-STAT-02`.

#### FIND-STAT-03: Rule of Three Precision Claims Misstated as Global FRR Certification
- **Status**: `CONFIRMED`
- **Severity**: **MEDIUM**
- **Location**: Execution Plan v1.4.0 Section 6.2
- **Repository Evidence**: Text claims 10 holdout transactions per user proves operational FRR $< 5\%$.
- **Technical Assessment**: For $N=10$ with 0 errors, Rule of Three gives $3/10 = 30\%$, and Clopper-Pearson gives $25.89\%$. It is a coarse catastrophic failure guard, not a precision FRR certification.
- **Remediation**: Clarify documentation to state 10-sample holdout filters catastrophic profile collapse ($\text{FRR} < 26\%$).
- **Resolution Phase**: Phase 0A Documentation.
- **Acceptance Test**: `TC-STAT-03`.

---

### 2.5 Architecture & Operations (ARCH)

#### FIND-ARCH-01: Total Absence of Background Queue or Asynchronous Worker Infrastructure
- **Status**: `CONFIRMED`
- **Severity**: **CRITICAL**
- **Location**: `backend/` root
- **Repository Evidence**: Zero queue or worker daemons (no Celery, RQ, Redis, or persistent thread runner).
- **Impact**: Heavy statistical Welford calculations would block FastAPI HTTP request threads or fail to execute.
- **Remediation**: Implement in-process transactional leased worker with SQLite `reconciliation_lease` (ADR-003).
- **Resolution Phase**: Phase 5.
- **Acceptance Test**: `TC-ARCH-01`.

#### FIND-ARCH-02: Missing Dedicated Endpoints for Adaptive Profile Lifecycle
- **Status**: `CONFIRMED`
- **Severity**: **HIGH**
- **Location**: `backend/app/api/v1/`
- **Repository Evidence**: Zero endpoints exist under `/api/v1/adaptive/*`.
- **Impact**: Administrators and frontend cannot inspect proposals, history, or quarantine status.
- **Remediation**: Author `app/api/v1/adaptive.py` implementing the 6 core lifecycle endpoints (Phase 7).
- **Resolution Phase**: Phase 7.
- **Acceptance Test**: `TC-API-01`.

#### FIND-ARCH-03: Two-Phase Commit Intent Durability Protocol Not Implemented
- **Status**: `CONFIRMED_WITH_CORRECTION`
- **Severity**: **HIGH**
- **Location**: `backend/app/services/profile_governance_service.py`
- **Repository Evidence**: Direct table overwrite without pre-commit intent logging.
- **Correction**: Do not describe this as a "Distributed 2PC" between SQLite and external CAS. Framing corrected to "Durable Intent State Machine with Idempotent CAS and Startup Reconciliation".
- **Impact**: Crash during profile cutover leaves system in ambiguous state.
- **Remediation**: Implement `profile_activation_intent` state machine (`PREPARED`, `COMMITTED`, `ABORTED`) with startup reconciler in Phase 5.
- **Resolution Phase**: Phase 5.
- **Acceptance Test**: `TC-INTENT-01`.

#### FIND-ARCH-04: Lack of Scoped Quarantine Isolation Architecture
- **Status**: `CONFIRMED`
- **Severity**: **MEDIUM**
- **Location**: `backend/app/services/profile_governance_service.py`
- **Repository Evidence**: Binary active/inactive profile state. No modality-specific quarantine.
- **Impact**: Typing drift forces total cardholder rejection rather than fallback to hardware-only Gate 1 with OTP.
- **Remediation**: Implement scoped quarantine (`BHS_ONLY`, `BDS_ONLY`, `FULL`) stored in `quarantine_records` (ADR-008).
- **Resolution Phase**: Phase 6.
- **Acceptance Test**: `TC-QR-01`.

#### FIND-ARCH-05: Missing Outbox Pattern Event Infrastructure
- **Status**: `CONFIRMED`
- **Severity**: **MEDIUM**
- **Location**: `backend/app/models/` & `services/`
- **Repository Evidence**: Security events written synchronously within HTTP transaction handlers.
- **Impact**: Audit logger failure causes primary banking transaction to abort.
- **Remediation**: Introduce `outbox_events` table and asynchronous transactional delivery.
- **Resolution Phase**: Phase 1 (Schema) / Phase 5 (Worker).
- **Acceptance Test**: `TC-EVT-01`.

---

### 2.6 Testing & Quality Assurance (TEST)

#### FIND-TEST-01: Zero Existing Unit or Integration Tests for Adaptive Profile System
- **Status**: `CONFIRMED`
- **Severity**: **HIGH**
- **Location**: `backend/tests/`
- **Repository Evidence**: 61 existing tests cover baseline banking, Gate 1, and agent crypto; 0 of 59 adaptive tests exist.
- **Impact**: Zero regression protection for adaptive profile implementation.
- **Remediation**: Author all 59 adaptive test cases across Phases 0B through 7.
- **Resolution Phase**: Phases 0B–7.
- **Acceptance Test**: `TC-TEST-01`.

#### FIND-TEST-02: Live E2E Verification Tests Require Running External Server
- **Status**: `CONFIRMED`
- **Severity**: **HIGH**
- **Location**: `backend/tests/test_live_api_verification.py`
- **Repository Evidence**: Procedural script hardcoded to `http://127.0.0.1:8000`.
- **Impact**: Headless automated CI pipelines cannot run verification tests without orchestrating a detached server.
- **Remediation**: Refactor into standard pytest suite using `fastapi.testclient.TestClient`.
- **Resolution Phase**: Phase 0B.
- **Acceptance Test**: `TC-TEST-02`.

#### FIND-TEST-03: Absence of Latency SLA and Monotonic Benchmark Tests
- **Status**: `CONFIRMED`
- **Severity**: **MEDIUM**
- **Location**: `backend/tests/`
- **Repository Evidence**: No automated performance benchmark asserting $p95 \le 35\text{ ms}$, $p99 \le 50\text{ ms}$.
- **Impact**: Latency regressions go undetected.
- **Remediation**: Implement benchmark test suite measuring monotonic timing across Gate 1, 2, 3, and DB.
- **Resolution Phase**: Phase 7.
- **Acceptance Test**: `TC-PERF-01`.

---

## 3. Newly Discovered Critical Engineering Findings (6 New Findings)

#### FIND-NEW-01: Behavioral Model Proving Its Own Training Labels (Circular Self-Labelling)
- **Category**: Security & Cryptography / Algorithm
- **Severity**: **CRITICAL**
- **Status**: `CONFIRMED`
- **Location**: `backend/app/api/verification.py:602-608`
- **Repository Evidence**:
  ```python
  if decision == "APPROVED":
      profile_governance_service.request_bhs_update(
          db=db, user_id=current_user.id,
          new_session_features=features, tx_ref=tx.transaction_ref
      )
  ```
- **Description**: The system treats `decision == "APPROVED"` as positive behavioral evidence for template updating. However, `decision == "APPROVED"` is determined by the behavioral model itself!
- **Impact**: A machine learning model must never prove its own training labels. An attacker who bypasses Gate 1 (e.g. by using the victim's workstation) and scores marginally above the decision boundary immediately has their biometric signature ingested as legitimate training data.
- **Remediation**: Enforce ADR-006: Positive evidence eligibility requires independent high-assurance proof (Gate 1 cryptographic match + 21-day + 72-hour fraud dispute clearance window).
- **Resolution Phase**: Phase 0B (Immediate Deactivation) / Phase 2 (Maturation Pipeline).
- **Acceptance Test**: `TC-ELIG-01`.

#### FIND-NEW-02: Uncompleted Step-Up Transactions Contaminating Evidence Pool
- **Category**: Security & Cryptography
- **Severity**: **CRITICAL**
- **Status**: `CONFIRMED`
- **Location**: `backend/app/api/verification.py:470-474`
- **Repository Evidence**: Transactions in status `STEP_UP_REQUIRED` can have features extracted and staged before OTP challenge verification is confirmed.
- **Description**: If a transaction triggers `STEP_UP_REQUIRED` because the user typing dynamics deviated, and the user abandons the transfer or fails the OTP, the observed deviant keystrokes could remain in session challenges and enter the evidence candidate pool.
- **Impact**: Impostor keystrokes from abandoned or failed step-up challenges contaminate candidate profile proposals.
- **Remediation**: Enforce strict foreign-key linkage between `evidence_transactions` and verified `StepUpChallenge` completions (`is_verified == 1`). Transactions with unverified step-up challenges must be purged.
- **Resolution Phase**: Phase 2.
- **Acceptance Test**: `TC-ELIG-02`.

#### FIND-NEW-03: Mathematical Contradiction in Resource and Staffing Allocation in v1.4.0
- **Category**: Governance & Project Management
- **Severity**: **HIGH**
- **Status**: `CONFIRMED`
- **Location**: Execution Plan v1.4.0 Section 12.2
- **Repository Evidence**: Section 12 claims "12 Dedicated FTEs | 1,480 Total Person-Hours | 143 calendar days" and Phase 9 claims "5 FTE Analysts covering 240 person-hours across 45 calendar days".
- **Description**: 5 FTE analysts working 45 calendar days (32 working days) represents $5 \times 32 \times 8 = 1,280$ person-hours. Allocating only 240 person-hours represents an impossible $5.3\times$ mathematical contradiction. Furthermore, 12 FTEs over 143 days represents 9,600 person-hours, not 1,480.
- **Impact**: Renders project budgeting, staffing, and timeline undefendable during university academic examination.
- **Remediation**: Adopt ADR-012: Reconcile project effort to a realistic academic team of 4–5 student engineers working 1,480 total development hours, modeling Phase 9 as an automated shadow soak with light monitoring.
- **Resolution Phase**: Phase 0A Documentation (Plan v1.4.1).
- **Acceptance Test**: `TC-PLAN-01`.

#### FIND-NEW-04: Contamination Lineage Tracks Only Means, Permitting Variance Inflation Hijacking
- **Category**: Statistics & Lineage
- **Severity**: **HIGH**
- **Status**: `CONFIRMED`
- **Location**: `backend/app/services/profile_governance_service.py:163-165`
- **Repository Evidence**: Lineage tracking and candidate profile generation record `new_mean` but leave `old_std` unchanged or unmasked: `std_vector_json=crypto_service.encrypt_json(old_std, "bhs.std")`.
- **Description**: Welford updates calculate both mean $\mu_i$ and sample variance $\sigma_i^2$. If an update is contaminated, variance is inflated. If rollback restores only the clean mean, the inflated variance remains active, permanently widening the acceptance envelope.
- **Impact**: Impostor attacks become permanently easier even after mean rollback.
- **Remediation**: Adopt ADR-011: Store full bivariate statistical lineage ($\mu_i, \sigma_i^2, n_i$) and restore both clean mean and clean variance upon forward rollback.
- **Resolution Phase**: Phase 3 (Welford) / Phase 6 (Rollback).
- **Acceptance Test**: `TC-LINEAGE-01`.

#### FIND-NEW-05: Missing Monotonic Fencing Tokens on Leased Distributed Workers
- **Category**: Architecture & Distributed Systems
- **Severity**: **HIGH**
- **Status**: `CONFIRMED`
- **Location**: `backend/app/models/` (Absence of fencing tokens in schema)
- **Repository Evidence**: Schema lacks fencing token columns on `reconciliation_lease`, `adaptive_proposals`, and `profile_activation_intent`.
- **Description**: If a background worker acquires a lease, pauses (e.g. GC pause or slow disk I/O), loses its lease, and resumes, it will commit stale updates over newer worker results.
- **Impact**: Split-brain profile proposals and race conditions in background processing.
- **Remediation**: Add monotonic integer `fencing_token` to `reconciliation_lease` and require conditional writes (`WHERE fencing_token = :current_token`) on all proposal and intent commits (ADR-003).
- **Resolution Phase**: Phase 1 (Schema) / Phase 5 (Worker).
- **Acceptance Test**: `TC-ARCH-02`.

#### FIND-NEW-06: Missing Object-Level Authorization (IDOR Protection) on Proposal Endpoints
- **Category**: Security & Access Control
- **Severity**: **HIGH**
- **Status**: `CONFIRMED`
- **Location**: `backend/app/api/v1/`
- **Repository Evidence**: Proposed endpoint schemas lack tenant and device isolation checks.
- **Description**: Administrative proposal review routes must strictly verify that the proposal's `user_id` and `device_identifier` belong to valid, active accounts, preventing Insecure Direct Object References (IDOR).
- **Impact**: Cross-user profile inspection or modification.
- **Remediation**: Enforce object-level ownership validation and role-based filtering on all `/api/v1/adaptive/*` endpoints.
- **Resolution Phase**: Phase 4 / Phase 7.
- **Acceptance Test**: `TC-API-02`.

---

## 4. Master Traceability Matrix

| Finding ID | Final Status | Reconciled Severity | Codebase Evidence Location | Related ADR | Resolution Phase | Acceptance Test |
|---|:---:|:---:|---|:---:|:---:|:---:|
| **FIND-SEC-01** | `CONFIRMED` | **CRITICAL** | `backend/app/auth/jwt.py:14` | ADR-010 | Phase 0B | `TC-SEC-01` |
| **FIND-SEC-02** | `CONFIRMED` | **CRITICAL** | `backend/app/services/profile_governance_service.py:147` | ADR-006 | Phase 0B / Phase 2 | `TC-SEC-02` |
| **FIND-SEC-03** | `CONFIRMED` | **HIGH** | `backend/app/api/v1/admin.py:45` | ADR-010 | Phase 4 | `TC-GOV-01` |
| **FIND-SEC-04** | `CONFIRMED_WITH_CORRECTION` | **HIGH** | `backend/app/services/profile_governance_service.py:32` | ADR-005 | Phase 0B / Phase 5 | `TC-SEC-03` |
| **FIND-SEC-05** | `CONFIRMED` | **MEDIUM** | `backend/requirements.txt` | ADR-005 | Phase 0B | `TC-DEP-01` |
| **FIND-DB-01** | `CONFIRMED_WITH_CORRECTION` | **HIGH** | `backend/app/database/session.py:18` | ADR-004 | Phase 0B | `TC-DB-02` |
| **FIND-DB-02** | `CONFIRMED` | **HIGH** | `backend/data/hbridge_bank.db` | ADR-004 | Phase 1 | `TC-SCH-01` |
| **FIND-DB-03** | `CONFIRMED` | **HIGH** | `backend/app/models/bhs.py` | ADR-004 | Phase 1 | `TC-DB-03` |
| **FIND-DB-04** | `CONFIRMED` | **HIGH** | `backend/app/database/session.py` | ADR-004 | Phase 0B | `TC-DB-04` |
| **FIND-DB-05** | `CONFIRMED` | **MEDIUM** | `backend/` root | ADR-004 | Phase 0B | `TC-MIG-01` |
| **FIND-DB-06** | `CONFIRMED` | **LOW** | `backend/app/database/seed.py:217` | ADR-004 | Phase 0B | `TC-QA-01` |
| **FIND-ML-01** | `CONFIRMED` | **CRITICAL** | `research/fusion/train_fusion_model.py:195` | ADR-009 | Phase 8 | `TC-ML-03` |
| **FIND-ML-02** | `CONFIRMED` | **HIGH** | `research/fusion/train_fusion_model.py:128` | ADR-001 | Phase 0A / Phase 8 | `TC-ML-04` |
| **FIND-ML-03** | `CONFIRMED` | **HIGH** | `research/evaluation/hbridge_multimodal_metrics.json` | ADR-001 | Phase 0A | `TC-ML-05` |
| **FIND-ML-04** | `CONFIRMED_WITH_CORRECTION` | **HIGH** | `train_fusion_model.py:91` vs `bhs_service.py:294` | ADR-002 | Phase 0B / Phase 8 | `TC-FEAT-03` |
| **FIND-ML-05** | `CONFIRMED` | **MEDIUM** | `backend/app/verification/fusion_service_v2.py` | ADR-009 | Phase 8 | `TC-MLOPS-03` |
| **FIND-ML-06** | `CONFIRMED` | **MEDIUM** | `research/models/` vs `research/fusion/` | ADR-009 | Phase 0B | `TC-REG-01` |
| **FIND-STAT-01**| `CONFIRMED` | **HIGH** | `research/BHS/BHS_enhanced_feature_dataset.csv` | ADR-007 | Phase 0A Scope | `TC-STAT-01` |
| **FIND-STAT-02**| `CONFIRMED` | **HIGH** | `research/BDS/bds_device_telemetry_sample.csv` | ADR-007 | Phase 0A Scope | `TC-STAT-02` |
| **FIND-STAT-03**| `CONFIRMED` | **MEDIUM** | Execution Plan v1.4.0 Section 6.2 | ADR-007 | Phase 0A Docs | `TC-STAT-03` |
| **FIND-ARCH-01**| `CONFIRMED` | **CRITICAL** | `backend/` root | ADR-003 | Phase 5 | `TC-ARCH-01` |
| **FIND-ARCH-02**| `CONFIRMED` | **HIGH** | `backend/app/api/v1/` | ADR-010 | Phase 7 | `TC-API-01` |
| **FIND-ARCH-03**| `CONFIRMED_WITH_CORRECTION` | **HIGH** | `backend/app/services/profile_governance_service.py` | ADR-005 | Phase 5 | `TC-INTENT-01`|
| **FIND-ARCH-04**| `CONFIRMED` | **MEDIUM** | `backend/app/services/profile_governance_service.py` | ADR-008 | Phase 6 | `TC-QR-01` |
| **FIND-ARCH-05**| `CONFIRMED` | **MEDIUM** | `backend/app/models/` | ADR-003 | Phase 1 / Phase 5 | `TC-EVT-01` |
| **FIND-TEST-01**| `CONFIRMED` | **HIGH** | `backend/tests/` | All ADRs | Phases 0B–7 | `TC-TEST-01` |
| **FIND-TEST-02**| `CONFIRMED` | **HIGH** | `backend/tests/test_live_api_verification.py` | ADR-010 | Phase 0B | `TC-TEST-02` |
| **FIND-TEST-03**| `CONFIRMED` | **MEDIUM** | `backend/tests/` | ADR-001 | Phase 7 | `TC-PERF-01` |
| **FIND-NEW-01** | `CONFIRMED` | **CRITICAL** | `backend/app/api/verification.py:602` | ADR-006 | Phase 0B / Phase 2 | `TC-ELIG-01` |
| **FIND-NEW-02** | `CONFIRMED` | **CRITICAL** | `backend/app/api/verification.py:470` | ADR-006 | Phase 2 | `TC-ELIG-02` |
| **FIND-NEW-03** | `CONFIRMED` | **HIGH** | Execution Plan v1.4.0 Section 12.2 | ADR-012 | Phase 0A Docs | `TC-PLAN-01` |
| **FIND-NEW-04** | `CONFIRMED` | **HIGH** | `backend/app/services/profile_governance_service.py:163` | ADR-011 | Phase 3 / Phase 6 | `TC-LINEAGE-01`|
| **FIND-NEW-05** | `CONFIRMED` | **HIGH** | `backend/app/models/` (Missing fencing schema) | ADR-003 | Phase 1 / Phase 5 | `TC-ARCH-02` |
| **FIND-NEW-06** | `CONFIRMED` | **HIGH** | `backend/app/api/v1/` (Missing IDOR validation) | ADR-010 | Phase 4 / Phase 7 | `TC-API-02` |

---

*End of Reconciled Findings Register v1.1.0.*
