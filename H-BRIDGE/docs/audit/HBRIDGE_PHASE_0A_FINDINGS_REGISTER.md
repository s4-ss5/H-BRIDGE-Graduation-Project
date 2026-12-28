# H-BRIDGE — Phase 0A Findings Register
## Controlled Read-Only Repository Audit
### Document Reference: HBRIDGE-AUDIT-0A-REG-v1.0.0

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Audit Phase** | Phase 0A: Controlled Read-Only Repository Audit |
| **Audit Date** | 2026-11-17 |
| **Auditor** | Principal Security Architect, MLOps Engineer & Database Systems Auditor |
| **Classification** | Internal Technical Audit / Implementation Gate Review |
| **Repository Baseline** | Git Commit `948b317` (Branch: `master`, Dirty Tree: 29 modified, 4 untracked) |
| **Target Specification** | `HBRIDGE_ADAPTIVE_PROFILE_IMPLEMENTATION_EXECUTION_PLAN_v1.4.0.md` |
| **Authoritative Baselines** | `HBRIDGE_Graduation_Project_Report.pdf`, `HBRIDGE_THESIS_CHAPTERS_1_2_3.md` |

---

## 1. Register Overview and Severity Taxonomy

This Findings Register compiles all architectural, algorithmic, statistical, database, security, and quality assurance defects, vulnerabilities, and discrepancies identified during the Phase 0A Controlled Read-Only Repository Audit of the H-BRIDGE codebase.

### Severity Definitions

- **CRITICAL**: Vulnerabilities or design defects that permit unauthorized biometric template modification, circular profile poisoning, security bypass, financial balance inconsistency, or crash-induced template corruption. **Blocks implementation beyond Phase 0A.**
- **HIGH**: Significant deviations from specifications, data leakage in model evaluation, missing core transactional safeguards, lack of external trust anchors, or dataset inadequacies that invalidate statistical guarantees. **Requires resolution before or during Phase 0B.**
- **MEDIUM**: Engineering debt, unpinned dependencies, lack of cryptographic package verification, missing automated outbox daemon, or missing derived metric validation schemas. **Must be addressed during phased implementation (Phases 1–7).**
- **LOW**: Code style discrepancies, deprecated library calls (e.g., `datetime.utcnow()`), or non-blocking documentation ambiguities.

---

## 2. Summary of Findings by Category

| Category | CRITICAL | HIGH | MEDIUM | LOW | Total |
|---|:---:|:---:|:---:|:---:|:---:|
| **Security & Cryptography (SEC)** | 2 | 2 | 1 | 0 | **5** |
| **Database & Concurrency (DB)** | 1 | 3 | 1 | 1 | **6** |
| **Machine Learning & Pipeline (ML)** | 1 | 3 | 2 | 0 | **6** |
| **Statistics & Datasets (STAT)** | 0 | 2 | 1 | 0 | **3** |
| **Architecture & Operations (ARCH)** | 1 | 2 | 2 | 0 | **5** |
| **Testing & Quality Assurance (TEST)** | 0 | 2 | 1 | 0 | **3** |
| **Total Findings** | **5** | **14** | **8** | **1** | **28** |

---

## 3. Comprehensive Inventory of Findings

### 3.1 Security & Cryptography Findings

#### FIND-SEC-01: Hardcoded Default Secret Key Fallback
- **Category:** Security & Cryptography
- **Severity:** CRITICAL
- **Location:** `H-BRIDGE/backend/app/auth/jwt.py:14-16`
- **Description:** The JWT authentication module provides a fallback string literal `JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "hbridge-secret-super-secure-key-graduation-2026")`. If the environment variable is not explicitly injected in production or testing, tokens are signed with this widely known static string.
- **Impact:** An attacker who knows this repository string can forge administrative JWT tokens, impersonate cardholders or supervisors, and gain unauthorized access to all API routes.
- **Remediation:** Remove the fallback default. Enforce a hard startup check requiring `JWT_SECRET_KEY` to be present and contain at least 256 bits of cryptographically secure entropy, failing closed (`sys.exit(1)`) if absent.
- **Resolution Phase:** Phase 0B.

#### FIND-SEC-02: Circular Biometric Profile Poisoning via Immediate EWMA Updates
- **Category:** Security & Cryptography / Algorithm
- **Severity:** CRITICAL
- **Location:** `H-BRIDGE/backend/app/services/profile_governance_service.py:140-195`
- **Description:** The existing profile update logic executes an immediate Exponentially Weighted Moving Average (EWMA, $\alpha = 0.10$) update on every approved transaction where the observed feature vector lies within $1.0\sigma$ of the current profile mean. There is no batching, no 21-day maturation delay, no holdout validation, and no dual-person administrative authorization.
- **Impact:** An impostor who successfully gets a single marginally deviating transaction approved (e.g., by exploiting Gate 1 pass-through or low transfer amounts) immediately pulls the biometric profile mean toward their own biometric characteristics ("slow boiling frog" attack). Repeated transactions systematically shift the template until genuine typing is rejected and the impostor is fully accepted.
- **Remediation:** Deprecate and deactivate immediate per-transaction EWMA adaptation in `profile_governance_service.py`. Enforce the v1.4.0 architecture: store unweighted feature vectors in `evidence_transactions`, require a minimum maturation of 21 days and 30 samples, perform Parallel Weighted Welford calculations, and mandate Maker-Checker supervisory sign-off.
- **Resolution Phase:** Phase 0B (Deactivation) / Phase 2 (Batch Ingestion).

#### FIND-SEC-03: Absence of Maker-Checker Dual Authorization in Runtime Services
- **Category:** Security & Cryptography / Governance
- **Severity:** HIGH
- **Location:** `H-BRIDGE/backend/app/api/v1/admin.py:45-120`
- **Description:** Administrative endpoints for governance and profile approval check only that the caller has `role == "ADMIN"`. There is no tracking of proposal originators, no enforcement of `proposer_id != approver_id`, and no second-officer signature requirement.
- **Impact:** A single compromised administrative account can generate, authorize, and commit arbitrary biometric profile changes, violating core banking separation-of-duties controls.
- **Remediation:** Implement explicit dual-role schema and runtime checks requiring `proposal.created_by != reviewer.id` and validating cryptographic challenge signatures from both officers before setting `status = APPROVED`.
- **Resolution Phase:** Phase 4.

#### FIND-SEC-04: Absence of External Key Management Service (KMS) or Hardware Security Module (HSM)
- **Category:** Security & Cryptography
- **Severity:** HIGH
- **Location:** `H-BRIDGE/backend/app/services/profile_governance_service.py:32-55`
- **Description:** The system references HMAC-SHA256 and AES-256-GCM symmetric profile encryption, but key material is derived from local filesystem environment variables without integration with external Hardware Security Modules (HSM), Cloud KMS, or Content Addressable Storage (CAS) trust anchors.
- **Impact:** Compromise of the backend operating system file tree or memory exposes master cryptographic keys, allowing attackers to forge profile signatures and decrypt balance records.
- **Remediation:** Implement an abstract `TrustAnchorInterface` supporting external KMS/HSM signing for production, while providing an isolated mock provider for automated integration testing.
- **Resolution Phase:** Phase 0B / Phase 5.

#### FIND-SEC-05: Missing Cryptographic and System Packages in Dependency Manifest
- **Category:** Security & Cryptography / Dependencies
- **Severity:** MEDIUM
- **Location:** `H-BRIDGE/backend/requirements.txt` vs `H-BRIDGE/agent/crypto.py:15`
- **Description:** The agent imports `cryptography.hazmat.primitives.asymmetric.ed25519` and `psutil`, yet neither package is defined in any `requirements.txt` file in the repository. Furthermore, required RFC 8785 JSON canonicalization libraries (`canonicaljson` or `jcs`) and `scipy` are completely absent.
- **Impact:** Environments provisioned from the repository manifest fail during agent initialization or cryptographic verification. Unpinned dependencies can lead to non-deterministic or vulnerable supply-chain builds.
- **Remediation:** Create a unified, pinned `requirements.lock` with SHA-256 hashes for backend and agent, adding `cryptography`, `psutil`, `canonicaljson`, and `scipy`.
- **Resolution Phase:** Phase 0B.

---

### 3.2 Database & Concurrency Findings

#### FIND-DB-01: Synchronous Pragmas Permit Uncommitted State Desynchronization
- **Category:** Database & Concurrency
- **Severity:** CRITICAL
- **Location:** `H-BRIDGE/backend/app/database/session.py:18-25`
- **Description:** The SQLite database engine initializes with `PRAGMA synchronous = NORMAL;`. In SQLite WAL mode, `NORMAL` guarantees database integrity against corruption across application crashes, but does NOT guarantee immediate physical durability to disk across operating system crashes or power failures before WAL checkpoints. Version 1.4.0 requires `PRAGMA synchronous = FULL;` on transactions updating the `profile_activation_intent` trust anchor.
- **Impact:** An OS power failure or kernel panic occurring immediately after a profile activation intent write could leave the on-disk state incomplete while an external client has already received an activation acknowledgement, causing trust-anchor desynchronization upon reboot.
- **Remediation:** Configure dedicated database session connections for the activation intent lifecycle that execute `PRAGMA synchronous = FULL;` prior to writing intent records, while retaining `NORMAL` for high-throughput transient read sessions.
- **Resolution Phase:** Phase 0B.

#### FIND-DB-02: Total Absence of Adaptive Schema Tables
- **Category:** Database & Concurrency
- **Severity:** HIGH
- **Location:** `H-BRIDGE/backend/data/hbridge_bank.db` / `H-BRIDGE/backend/app/models/`
- **Description:** Inspection of the live SQLite database and SQLAlchemy model definitions revealed that none of the 8 adaptive tables specified in v1.4.0 exist:
  1. `adaptive_profiles`
  2. `adaptive_proposals`
  3. `evidence_transactions`
  4. `proposal_evidence_map`
  5. `profile_activation_intent`
  6. `quarantine_records`
  7. `reconciliation_lease`
  8. `outbox_events`
- **Impact:** The database cannot store matured evidence, proposals, activation intents, or quarantine states.
- **Remediation:** Create Alembic migrations and SQLAlchemy ORM models in Phase 0B to establish the 8 required tables with foreign key constraints, indexes, and unique composite checks.
- **Resolution Phase:** Phase 0B.

#### FIND-DB-03: Missing Composite Hardware Ownership Foreign Key Constraints
- **Category:** Database & Concurrency
- **Severity:** HIGH
- **Location:** `H-BRIDGE/backend/app/models/bhs.py` & `device.py`
- **Description:** Existing `bhs_profiles` and `device_profiles` link independently to `users.id`, but do not enforce a composite foreign key constraint binding `(user_id, device_identifier)`.
- **Impact:** The database allows biometric profiles to be associated with user accounts without verifying that the referenced device identifier is registered to and owned by that specific user, creating an account takeover vulnerability via device re-registration.
- **Remediation:** Enforce composite foreign keys and composite unique constraints on `(user_id, device_identifier)` across all profile, evidence, and challenge tables.
- **Resolution Phase:** Phase 0B.

#### FIND-DB-04: Unbounded Multi-Process Write Contention Risk in SQLite WAL Mode
- **Category:** Database & Concurrency
- **Severity:** HIGH
- **Location:** `H-BRIDGE/backend/app/database/session.py`
- **Description:** While SQLite WAL mode allows concurrent readers and one writer, multiple Uvicorn worker processes or background outbox daemons contending for write locks will encounter `sqlite3.OperationalError: database is locked` if busy timeout and transaction isolation levels are improperly managed.
- **Impact:** High concurrent transaction volume or simultaneous background batch processing causes sporadic transaction aborts and 500 Internal Server Errors in production.
- **Remediation:** Set `PRAGMA busy_timeout = 30000;` (30 seconds), enforce `BEGIN IMMEDIATE` on all write transactions, and isolate background lease workers to single-threaded sequential execution.
- **Resolution Phase:** Phase 0B.

#### FIND-DB-05: Missing Alembic Migration Framework
- **Category:** Database & Concurrency
- **Severity:** MEDIUM
- **Location:** `H-BRIDGE/backend/`
- **Description:** The repository relies entirely on programmatic `Base.metadata.create_all(bind=engine)` and static seeding scripts (`app/database/seed.py`). There is no Alembic directory (`alembic/`), no migration history, and no rollback scripting.
- **Impact:** Schema upgrades in staging or production cannot be applied incrementally, audited, or safely rolled back without manual database recreation or raw SQL scripts.
- **Remediation:** Initialize Alembic (`alembic init alembic`), baseline current tables (Revision 001), and author Revision 002 for the 8 adaptive tables.
- **Resolution Phase:** Phase 0B.

#### FIND-DB-06: Widespread Deprecated `datetime.utcnow()` Usage in Seed Data and Models
- **Category:** Database & Concurrency / Code Quality
- **Severity:** LOW
- **Location:** `H-BRIDGE/backend/app/database/seed.py:217, 558, 622, 670, 707`
- **Description:** Seeding logic and database models make extensive use of `datetime.utcnow()`, emitting 154 deprecation warnings during test execution in Python 3.12.
- **Impact:** Code will break in Python 3.14+ when `datetime.utcnow()` is removed. Timestamps lack explicit UTC timezone awareness, risking timezone parsing errors.
- **Remediation:** Refactor all occurrences to `datetime.now(datetime.timezone.utc)`.
- **Resolution Phase:** Phase 0B / Phase 1.

---

### 3.3 Machine Learning & Feature Pipeline Findings

#### FIND-ML-01: Cross-Fold Identity and Session Leakage in Champion Fusion Model Evaluation
- **Category:** Machine Learning & Pipeline
- **Severity:** CRITICAL
- **Location:** `H-BRIDGE/research/fusion/train_fusion_model.py:195-217`
- **Description:** The multimodal fusion training pipeline evaluates model generalization using row-level `StratifiedKFold(n_splits=5, shuffle=True, random_state=42)`. Because the BHS dataset contains up to 20 typing sessions per subject, sessions from the same individual are simultaneously present in both training and test folds.
- **Impact:** The reported champion accuracy (81.08%), ROC-AUC (0.9013), and error rates are overly optimistic due to identity and pattern memorization across folds. The model's true performance on unseen subjects is lower.
- **Remediation:** Replace row-level `StratifiedKFold` with subject-level `GroupKFold(n_splits=5)` grouping strictly on `user_id`, ensuring no subject's sessions span both training and validation sets. Re-run and serialize honest out-of-subject performance metrics.
- **Resolution Phase:** Phase 0B / MLOps Retraining.

#### FIND-ML-02: Purely Synthetic Cross-Modal Correlation between BHS and BDS
- **Category:** Machine Learning & Pipeline
- **Severity:** HIGH
- **Location:** `H-BRIDGE/research/fusion/train_fusion_model.py:128-179`
- **Description:** BHS features (88 human subjects) and BDS telemetry (29,432 samples from 1 physical machine) were recorded in separate environments. In `train_fusion_model.py`, multimodal feature vectors were constructed by randomly sampling BDS telemetry and concatenating it with BHS feature vectors.
- **Impact:** The model learns no genuine physical cross-modal covariance between human typing rhythm and workstation hardware load. The learned fusion boundary represents an artificial Cartesian product rather than genuine behavioral-hardware interaction.
- **Remediation:** Document this fundamental dataset limitation explicitly in the project architecture. Model the multimodal fusion pipeline to evaluate BHS and BDS independently at Gate 2 and Gate 3, or combine calibrated unimodal confidence scores via logistic stacking rather than raw concatenated feature trees.
- **Resolution Phase:** Phase 0B / Phase 8.

#### FIND-ML-03: Real Champion Model Metrics Exhibit High False Rejection Rate (FRR)
- **Category:** Machine Learning & Pipeline
- **Severity:** HIGH
- **Location:** `H-BRIDGE/research/evaluation/hbridge_multimodal_metrics.json`
- **Description:** The serialized champion metrics in the repository reveal:
  - BHS-only: Accuracy = 72.48%, ROC-AUC = 0.7894, FAR = 16.81%, FRR = 44.32%
  - BDS-only: Accuracy = 57.21%, ROC-AUC = 0.6306, FAR = 30.54%, FRR = 61.99%
  - Hybrid Fusion: Accuracy = 81.08%, ROC-AUC = 0.9013, FAR = 11.96%, FRR = 29.83%
- **Impact:** Nearly 30% of genuine cardholder transactions are falsely rejected by the ML fusion verifier if evaluated without static hardware Gate 1 override or step-up verification. The graduation report claims of ~98% accuracy rely on the full composite pipeline (including Gate 1 static identity matching).
- **Remediation:** Clarify in all architectural and compliance documents that the 81.08% accuracy and 29.83% FRR apply to the raw ML classifier alone; the complete banking gateway achieves production-level trust through the multi-tier policy (Gate 1 static bypass + step-up OTP challenge).
- **Resolution Phase:** Phase 0A Documentation.

#### FIND-ML-04: Non-Stationary Volume Features Clamped Arbitrarily
- **Category:** Machine Learning & Pipeline
- **Severity:** HIGH
- **Location:** `H-BRIDGE/research/fusion/train_fusion_model.py:75, 91, 108`
- **Description:** Features representing transaction volume (`total_key_time`, `dwell_count`, `flight_count`, `traj_sum`, `movement_count`) are hard-clamped at $1.6\sigma$, while other features are clamped at $3.0\sigma$. Because transaction input lengths vary significantly between mobile, desktop, or different transfer notes, raw volume counts distort profile stability.
- **Impact:** Profile adaptation on volume counts risks severe distortion if user input length varies, leading to false rejections when transferring to new beneficiaries with long names.
- **Remediation:** Separate rate/duration metrics (`dwell_mean`, `key_rate`) from total counts. Exclude raw volume counts from the adaptive feature update vector, or normalize them strictly by session character length.
- **Resolution Phase:** Phase 1 (Welford Accumulator).

#### FIND-ML-05: Absence of Automated Feature Drift and Outlier Detection in Production Pipeline
- **Category:** Machine Learning & Pipeline
- **Severity:** MEDIUM
- **Location:** `H-BRIDGE/backend/app/verification/fusion_service_v2.py`
- **Description:** Runtime inference computes Z-scores against reference profiles but lacks automated tracking of feature drift (e.g., Population Stability Index, Kolmogorov-Smirnov tests) or automated alerting when incoming feature distributions deviate from training baselines.
- **Impact:** System performance degradation due to hardware changes, OS updates, or seasonal user typing shifts goes undetected until user complaints arise.
- **Remediation:** Implement rolling feature statistics and PSI calculation in the background MLOps evaluation worker.
- **Resolution Phase:** Phase 8.

#### FIND-ML-06: Discrepancy between Model Bundles and Serialized Artifact Storage
- **Category:** Machine Learning & Pipeline
- **Severity:** MEDIUM
- **Location:** `H-BRIDGE/research/models/` vs `H-BRIDGE/research/fusion/`
- **Description:** Serialized joblib artifacts exist in multiple locations (`research/models/`, `research/fusion/`, `research/BHS/`, `research/BDS/`) with differing timestamps and metadata dictionaries.
- **Impact:** Risk of loading an unverified or outdated model bundle into the backend production verification service.
- **Remediation:** Establish a single authoritative model artifact registry directory with SHA-256 integrity manifests verified at backend startup.
- **Resolution Phase:** Phase 0B.

---

### 3.4 Statistical & Dataset Feasibility Findings

#### FIND-STAT-01: Research Dataset Cannot Support 300 Distinct-Subject Impostor Benchmark
- **Category:** Statistics & Datasets
- **Severity:** HIGH
- **Location:** `H-BRIDGE/research/BHS/BHS_enhanced_feature_dataset.csv`
- **Description:** Version 1.4.0 (and reviews v1.3.7/v1.3.8) specifies an offline impostor benchmark requiring exactly 300 distinct human subjects to evaluate zero-error False Acceptance Rates with exact Clopper-Pearson binomial confidence intervals. Inspection of the repository dataset proves that `BHS_enhanced_feature_dataset.csv` contains data from only **88 distinct subjects** (1,760 total session rows, 20 sessions per subject).
- **Impact:** Executing a 300-subject distinct-subject impostor test on the existing repository data is physically impossible. With $N=88$ distinct impostors and 0 observed false accepts, the Rule of Three gives an upper bound of $3/88 \approx 3.41\%$, and the Clopper-Pearson 95% one-sided upper limit is $1 - 0.05^{1/88} \approx 3.35\%$, which cannot satisfy a sub-1% FAR certification.
- **Remediation:** Scope the Phase 0B and Phase 1 offline evaluation to the maximum available distinct cohort ($N=88$), explicitly noting the resulting confidence interval $[0.0\%, 3.35\%]$. Define an external data acquisition plan to collect the remaining 212 subjects prior to production compliance sign-off.
- **Resolution Phase:** Phase 0A / Phase 0B Scope Adjustment.

#### FIND-STAT-02: BDS Dataset Originates from a Single Workstation
- **Category:** Statistics & Datasets
- **Severity:** HIGH
- **Location:** `H-BRIDGE/research/BDS/bds_device_telemetry_sample.csv`
- **Description:** Analysis of all 29,432 records in `bds_device_telemetry_sample.csv` confirms that 100% of rows carry `identifier == "pc1"`. The dataset represents telemetry from a single physical workstation under normal and simulated stress conditions.
- **Impact:** Hardware cross-workstation variance cannot be evaluated using this sample. Machine learning models trained on this sample cannot learn inter-device behavioral variation across different CPU architectures, RAM configurations, or thermal throttling profiles.
- **Remediation:** Restrict the BDS telemetry model's scope to anomaly detection against a specific enrolled device's baseline rather than a universal device classifier. Device-specific baselines must be enrolled per physical workstation during Gate 1 pairing.
- **Resolution Phase:** Phase 0A / Architecture Clarification.

#### FIND-STAT-03: Rule of Three Precision Claims Misstated as Global FRR Certification
- **Category:** Statistics & Datasets
- **Severity:** MEDIUM
- **Location:** Execution Plan v1.4.0 Section 6.2 vs Statistical Reality
- **Description:** Evaluating 10 genuine holdout transactions per user over 21 days provides a sample size of $N=10$. If 0 rejections occur, the 95% Clopper-Pearson upper bound for that individual user's FRR is $1 - 0.05^{1/10} \approx 25.89\%$.
- **Impact:** An individual holdout test with $N=10$ cannot prove an operational FRR $< 5\%$. It serves only as a coarse sanity check against catastrophic profile regression.
- **Remediation:** Clarify the documentation to state that the 10-sample holdout gate is a catastrophic failure filter ($\text{FRR} < 26\%$), not a precision certification of sub-1% FRR.
- **Resolution Phase:** Phase 0A Documentation.

---

### 3.5 Architecture & Operational Findings

#### FIND-ARCH-01: Total Absence of Background Queue or Asynchronous Worker Infrastructure
- **Category:** Architecture & Operations
- **Severity:** CRITICAL
- **Location:** `H-BRIDGE/backend/` repository root
- **Description:** Version 1.4.0 mandates an asynchronous outbox processing worker with lease fencing, dead-letter queues, and retry policies for evidence maturation, proposal generation, and external KMS synchronization. Inspection of the repository confirms zero background queue infrastructure (no Celery, Redis, RQ, or persistent worker daemon).
- **Impact:** Either heavy statistical calculations (Welford updates, drift matrices) block the main FastAPI HTTP request-response thread, causing request timeouts, or background operations fail to execute entirely.
- **Remediation:** Implement an in-process transactional polling worker utilizing SQLite optimistic locking (`reconciliation_lease`), or introduce a lightweight external worker (Redis + RQ / ARQ) to decouple batch processing from the HTTP gateway.
- **Resolution Phase:** Phase 0B (Schema) / Phase 5 (Worker Implementation).

#### FIND-ARCH-02: Missing Dedicated Endpoints for Adaptive Profile Lifecycle
- **Category:** Architecture & Operations
- **Severity:** HIGH
- **Location:** `H-BRIDGE/backend/app/api/v1/`
- **Description:** The backend API router includes `/auth`, `/enrollment`, `/accounts`, `/transfers`, `/verification`, `/agent`, and `/admin`. There are no routes under `/api/v1/adaptive/*` for proposals, holdout status, evidence inspection, activation intent, or quarantine management.
- **Impact:** Neither front-end supervisors nor administrative scripts can interact with or inspect the proposed adaptive update lifecycle.
- **Remediation:** Develop and register the `app/api/v1/adaptive.py` router implementing the 6 required lifecycle endpoints in Phase 7.
- **Resolution Phase:** Phase 7.

#### FIND-ARCH-03: Two-Phase Commit Intent Durability Protocol Not Implemented
- **Category:** Architecture & Operations
- **Severity:** HIGH
- **Location:** `H-BRIDGE/backend/app/services/`
- **Description:** Version 1.4.0 specifies an atomic Two-Phase Commit (2PC) protocol with monotonic sequence nonces, durable intent logging, and crash-recovery startup reconciliation to prevent partial profile activation. Current profile updates execute as single, unprotected SQLAlchemy write transactions without pre-commit intent logging.
- **Impact:** An application crash or database connection drop midway through profile activation leaves the system in an ambiguous state where old and new profiles may be partially referenced.
- **Remediation:** Implement the `profile_activation_intent` state machine (`PREPARED`, `COMMITTED`, `ABORTED`) with startup reconciliation in `database/session.py`.
- **Resolution Phase:** Phase 5.

#### FIND-ARCH-04: Lack of Scoped Quarantine Isolation Architecture
- **Category:** Architecture & Operations
- **Severity:** MEDIUM
- **Location:** `H-BRIDGE/backend/app/services/profile_governance_service.py:200-245`
- **Description:** Existing rollback logic either restores an entire profile or leaves it active. There is no mechanism to selectively quarantine a single modality (e.g., quarantine BHS while keeping BDS active, or vice versa) when suspicious drift is detected.
- **Impact:** Any anomaly in typing dynamics forces the complete de-enrollment or total rejection of the cardholder, rather than falling back to hardware-only Gate 1 verification with step-up authentication.
- **Remediation:** Implement fine-grained scoped quarantine (`BHS_ONLY`, `BDS_ONLY`, `FULL`) stored in `quarantine_records` and enforced in `fusion_service_v2.py`.
- **Resolution Phase:** Phase 6.

#### FIND-ARCH-05: Missing Outbox Pattern Event Infrastructure
- **Category:** Architecture & Operations
- **Severity:** MEDIUM
- **Location:** `H-BRIDGE/backend/app/models/` & `services/`
- **Description:** Event publishing for security events and audit trails is written synchronously within HTTP transaction handlers. A failure in audit event logging can cause the primary banking transaction to abort.
- **Impact:** Violates separation of concerns and reduces transaction throughput.
- **Remediation:** Introduce the `outbox_events` table and transactional outbox pattern to persist events atomically with business records, allowing asynchronous delivery to external SIEM or audit loggers.
- **Resolution Phase:** Phase 0B / Phase 7.

---

### 3.6 Testing & Quality Assurance Findings

#### FIND-TEST-01: Zero Existing Unit or Integration Tests for Adaptive Profile System
- **Category:** Testing & Quality Assurance
- **Severity:** HIGH
- **Location:** `H-BRIDGE/backend/tests/`
- **Description:** While the backend contains 61 legacy unit and integration tests covering auth, transfers, static Gate 1 matching, and legacy governance, **0 of the 59 tests** specified in Execution Plan v1.4.0 exist in the repository.
- **Impact:** The adaptive profile implementation has zero automated test regression coverage.
- **Remediation:** Implement the 59 specified test cases across Phases 0B through 7 in strict lockstep with component development.
- **Resolution Phase:** Phases 0B–7.

#### FIND-TEST-02: Live E2E Verification Tests Require Running External Server
- **Category:** Testing & Quality Assurance
- **Severity:** HIGH
- **Location:** `H-BRIDGE/backend/tests/test_live_api_verification.py` & `test_live_e2e.py`
- **Description:** Live verification tests are written as standalone procedural scripts hardcoded to `http://127.0.0.1:8000` rather than standard `pytest` fixtures using FastAPI's in-memory `httpx.AsyncClient` or `TestClient`.
- **Impact:** Automated CI/CD pipelines cannot run these tests in headless environments without orchestrating a detached background Uvicorn server and pre-seeding a live database.
- **Remediation:** Refactor live tests into standard pytest suites using `fastapi.testclient.TestClient` with an ephemeral SQLite in-memory database fixture.
- **Resolution Phase:** Phase 0B.

#### FIND-TEST-03: Absence of Latency SLA and Monotonic Benchmark Tests
- **Category:** Testing & Quality Assurance
- **Severity:** MEDIUM
- **Location:** `H-BRIDGE/backend/tests/`
- **Description:** The system has no benchmark test verifying the 50 ms total verification latency SLA or measuring monotonic nanosecond timing across Gate 1, Gate 2, Gate 3, and database operations.
- **Impact:** Latency regressions in feature extraction or ML inference can be introduced unnoticed, causing degraded user experience during cardholder transfers.
- **Remediation:** Author dedicated performance benchmark tests using `time.perf_counter_ns()` asserting $p95 \le 35\text{ ms}$ and $p99 \le 50\text{ ms}$ under load.
- **Resolution Phase:** Phase 7.

---

## 4. Findings Traceability Matrix

| Finding ID | Title | Execution Plan v1.4.0 Ref | Technical Review Finding | Resolution Phase |
|---|---|---|---|:---:|
| **FIND-SEC-01** | Hardcoded JWT Secret Fallback | Section 11.2 | Rev 1.3.8 SEC-01 | Phase 0B |
| **FIND-SEC-02** | Immediate EWMA Profile Poisoning | Section 4.1, 5.1 | Rev 1.3.8 CRIT-01 | Phase 0B / Phase 2 |
| **FIND-SEC-03** | Missing Maker-Checker Dual Auth | Section 8.1, 11.1 | Rev 1.3.8 GOV-01 | Phase 4 |
| **FIND-SEC-04** | Missing External KMS/HSM Trust Anchor | Section 5.3, 11.3 | Rev 1.3.8 CRYPT-02 | Phase 0B / Phase 5 |
| **FIND-SEC-05** | Missing Dependencies in Manifest | Section 12.1 | Rev 1.3.8 DEP-01 | Phase 0B |
| **FIND-DB-01** | SQLite Synchronous Pragma Inadequacy | Section 5.3 | Rev 1.3.8 DB-01 | Phase 0B |
| **FIND-DB-02** | Absence of 8 Adaptive Tables | Section 3.2 | Rev 1.3.8 SCH-01 | Phase 0B |
| **FIND-DB-03** | Missing Composite Ownership FK | Section 3.3 | Rev 1.3.8 DB-02 | Phase 0B |
| **FIND-DB-04** | Multi-Process Write Lock Contention | Section 3.4 | Rev 1.3.8 DB-03 | Phase 0B |
| **FIND-DB-05** | Missing Alembic Migration Setup | Section 3.1 | Rev 1.3.8 MIG-01 | Phase 0B |
| **FIND-DB-06** | Deprecated `datetime.utcnow()` | Section 12.3 | Python 3.12 QA | Phase 0B / Phase 1 |
| **FIND-ML-01** | Cross-Fold Data Leakage in Fusion | Section 7.2 | Rev 1.3.8 ML-01 | Phase 0B / MLOps |
| **FIND-ML-02** | Synthetic Cross-Modal Pairing | Section 6.1 | Rev 1.3.8 ML-02 | Phase 0B / Phase 8 |
| **FIND-ML-03** | High Raw ML FRR (29.83%) | Section 6.3 | Rev 1.3.8 ML-03 | Phase 0A Docs |
| **FIND-ML-04** | Volume Feature Clamping Distortion | Section 2.1 | Rev 1.3.8 FEAT-01 | Phase 1 |
| **FIND-ML-05** | Missing Automated Drift Monitoring | Section 10.2 | Rev 1.3.8 ML-04 | Phase 8 |
| **FIND-ML-06** | Redundant / Fragmented Joblib Models | Section 7.1 | Rev 1.3.8 ART-01 | Phase 0B |
| **FIND-STAT-01** | Dataset Insufficient for 300 Impostors | Section 6.2 | Rev 1.3.8 STAT-01 | Phase 0A Scope Adj |
| **FIND-STAT-02** | BDS Single-Workstation Limitation | Section 6.1 | Rev 1.3.8 STAT-02 | Phase 0A Clarif |
| **FIND-STAT-03** | 10-Holdout FRR Statistical Scope | Section 6.4 | Rev 1.3.8 STAT-03 | Phase 0A Docs |
| **FIND-ARCH-01** | Missing Background Queue Daemon | Section 5.4 | Rev 1.3.8 ARCH-01 | Phase 0B / Phase 5 |
| **FIND-ARCH-02** | Missing Adaptive API Endpoints | Section 9.1 | Rev 1.3.8 API-01 | Phase 7 |
| **FIND-ARCH-03** | Missing Two-Phase Commit State Machine | Section 5.2 | Rev 1.3.8 2PC-01 | Phase 5 |
| **FIND-ARCH-04** | Missing Scoped Quarantine Logic | Section 8.3 | Rev 1.3.8 QR-01 | Phase 6 |
| **FIND-ARCH-05** | Missing Outbox Event Bus | Section 5.5 | Rev 1.3.8 EVT-01 | Phase 0B / Phase 7 |
| **FIND-TEST-01** | Zero Adaptive Unit/Integration Tests | Section 13.1 | Rev 1.3.8 TST-01 | Phases 0B–7 |
| **FIND-TEST-02** | Live E2E Tests Require Standalone Host | Section 13.3 | Rev 1.3.8 TST-02 | Phase 0B |
| **FIND-TEST-03** | Missing Latency SLA Benchmarks | Section 10.4 | Rev 1.3.8 PERF-01 | Phase 7 |

---

*End of Findings Register. This document is linked directly to the comprehensive Phase 0A Audit Report (`HBRIDGE_PHASE_0A_AUDIT_REPORT.md`).*
