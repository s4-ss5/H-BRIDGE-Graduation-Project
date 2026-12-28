# H-BRIDGE — Architecture Decision Records (ADRs)
## Formal Engineering Decisions for Adaptive Profile & Gateway Engine
### Document Reference: HBRIDGE-ARCH-ADR-v1.0.0

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Audit Phase** | Phase 0A: Controlled Read-Only Repository Audit |
| **Document Version** | 1.0.0 |
| **Date** | 2026-11-17 |
| **Author** | Independent Senior Engineering Review Committee |
| **Status** | TECHNICALLY_RECOMMENDED (Awaiting Committee Formal Acceptance) |

---

## 1. Index of Architecture Decision Records

| ADR ID | Decision Title | Status | Scope |
|---|---|:---:|---|
| **ADR-001** | Hybrid Fusion Classifier Architecture: Random Forest Preservation | TECHNICALLY_RECOMMENDED | Machine Learning |
| **ADR-002** | Dimensionality Contract: 31D Inference vs 27D Raw Adaptive Statistics | TECHNICALLY_RECOMMENDED | Feature Engineering |
| **ADR-003** | Asynchronous Background Processing: In-Process Transactional Leased Worker | TECHNICALLY_RECOMMENDED | Distributed Systems |
| **ADR-004** | Database Engine & Concurrency: SQLite WAL with Leased Fencing & Intent Pragma | TECHNICALLY_RECOMMENDED | Database & Persistence |
| **ADR-005** | Cryptographic Trust Anchor: Layered Interface with Mock CI & Hardware Drivers | TECHNICALLY_RECOMMENDED | Cybersecurity & PKI |
| **ADR-006** | Label Integrity: Non-Circular Independent Positive Behavioral Evidence | TECHNICALLY_RECOMMENDED | Security & Algorithms |
| **ADR-007** | Statistical Certification Strategy: Available 88-Cohort vs 300-Target | TECHNICALLY_RECOMMENDED | Statistical Validation |
| **ADR-008** | Multi-Modal Quarantine Fallback: Scoped Modality Isolation | TECHNICALLY_RECOMMENDED | Fault Tolerance |
| **ADR-009** | Decoupling Local Profile Adaptation from Global MLOps Retraining | TECHNICALLY_RECOMMENDED | MLOps & Governance |
| **ADR-010** | Governance & Access Control: Maker-Checker Dual-Authorization Enforcement | TECHNICALLY_RECOMMENDED | API & Security |
| **ADR-011** | Feature-Level Lineage & Variance Rollback Protection | TECHNICALLY_RECOMMENDED | Statistics & Recovery |
| **ADR-012** | Realistic Implementation Timeline & Student Team Resource Allocation | TECHNICALLY_RECOMMENDED | Project Management |

---

## 2. Architecture Decision Records

---

### ADR-001: Hybrid Fusion Classifier Architecture: Random Forest Preservation

- **Status**: TECHNICALLY_RECOMMENDED
- **Context**: The graduation thesis investigated feature-level fusion across behavioral keystroke dynamics (BHS) and hardware telemetry (BDS). Earlier draft execution plans proposed replacing the feature-level classifier with Logistic Regression stacking.
- **Problem**: Should the project replace the established Random Forest / Gradient Boosting fusion model with Logistic Regression stacking?
- **Constraints**: 
  - Preserves continuity with the primary research findings in `HBRIDGE_Graduation_Project_Report.pdf`.
  - Serialized models `hbridge_fusion_champion.joblib` and `hbridge_fusion_v2.joblib` are trained and operational.
  - Sub-50ms verification latency budget.
- **Alternatives Considered**:
  - *Alternative A*: Retain the Feature-Level Random Forest / Gradient Boosting model.
  - *Alternative B*: Replace with Logistic Regression stacking of independent unimodal scores.
  - *Alternative C*: Deep Multi-Layer Perceptron (MLP) fusion.
- **Advantages & Disadvantages**:
  - *Alternative A (Retain RF)*: Captures complex non-linear interactions between keystroke rhythm and CPU load; perfectly aligns with thesis; proven sub-10ms inference latency; already serialized. Disadvantage: Harder to mathematically calibrate probability than logistic regression (mitigated by Platt scaling in v2).
  - *Alternative B (LR Stacking)*: Well-calibrated probabilities. Disadvantage: Completely discards cross-modal non-linear interaction features; contradicts thesis baseline; requires discarding serialized models.
- **Decision**: **Retain the Feature-Level Random Forest (v1) and Platt-calibrated Gradient Boosting (v2) architecture as the authoritative fusion classifier.** Logistic Regression stacking is retained only as an experimental research comparison branch.
- **Justification**: Replacing the core ML model without empirical superiority proof invalidates the academic thesis baseline and discards verified artifacts.
- **Failure Scenarios**: If tree splits overfit specific hardware types, the model might penalize new hardware architectures. Mitigated by Gate 1 hardware binding and neutral-Z missingness imputation.
- **Required Tests**: `TC-ML-01` (Inference feature vector verification), `TC-ML-02` (Random Forest decision determinism).

---

### ADR-002: Dimensionality Contract: 31D Inference vs 27D Raw Adaptive Statistics

- **Status**: TECHNICALLY_RECOMMENDED
- **Context**: The serialized model accepts 31 dimensions. The adaptive profile maintains user statistics.
- **Problem**: Does the adaptive database store 31 parameters or 27 parameters?
- **Constraints**: 
  - The model input vector requires 31 features (23 BHS + 8 BDS).
  - Distance metrics (Manhattan $L_1$ and Euclidean $L_2$) are deterministic functions of the raw deviation scores.
- **Alternatives Considered**:
  - *Alternative A*: Store 31 features in the adaptive profile (adapting distance metrics directly).
  - *Alternative B*: Store 27 raw features in the adaptive profile and compute the 4 distance metrics ephemerally in the inference pipeline.
- **Decision**: **Alternative B.** The adaptive database schema (`adaptive_profiles`, `adaptive_proposals`) exclusively stores statistics ($\mu, \sigma^2$) for the **27 raw features** (21 BHS + 6 BDS). The 4 distance metrics (`bhs_manhattan`, `bhs_euclidean`, `bds_manhattan`, `bds_euclidean`) are dynamically computed in memory during inference.
- **Justification**: Distance metrics are strictly derived properties ($L_1$ and $L_2$ norms). Adapting their mean and variance independently creates mathematical inconsistency and double-counts drift.
- **Required Tests**: `TC-FEAT-01` (27-parameter raw vector serialization), `TC-FEAT-02` (Ephemeral 31D expansion).

---

### ADR-003: Asynchronous Background Processing: In-Process Transactional Leased Worker

- **Status**: TECHNICALLY_RECOMMENDED
- **Context**: Version 1.4.0 mandates background asynchronous processing for 21-day maturation, Welford updates, and external KMS synchronization.
- **Problem**: What queue infrastructure should be used?
- **Constraints**: 
  - University graduation deployment and academic examination demonstration on a single host.
  - Zero loss of transactional consistency.
  - Avoid heavy external dependencies (Redis, Celery, Docker) that complicate student local evaluation.
- **Alternatives Considered**:
  - *Alternative A*: In-process background worker thread with SQLite `reconciliation_lease` optimistic locking and monotonic fencing tokens.
  - *Alternative B*: External Redis + RQ / Celery daemon.
  - *Alternative C*: PostgreSQL + pg_boss / Celery.
- **Decision**: **Alternative A for Prototype/Demonstration; Alternative B defined as the Production Deployment Target.** 
  The codebase will implement an in-process background worker using the SQLite `outbox_events` and `reconciliation_lease` tables with monotonic fencing. An abstract `TaskQueueInterface` will allow switching to Redis/Celery in production without altering business logic.
- **Justification**: Adding Redis and Celery creates substantial operational friction for university defense while providing zero architectural benefit on a single-node deployment.
- **Failure Scenarios**: Process termination midway through batch Welford aggregation. Mitigated by lease timeout expiration (`lease_expires_at`) and monotonic fencing tokens.
- **Required Tests**: `TC-ARCH-01` (Lease acquisition & expiration), `TC-ARCH-02` (Monotonic fencing token rejection).

---

### ADR-004: Database Engine & Concurrency: SQLite WAL with Leased Fencing & Intent Pragma

- **Status**: TECHNICALLY_RECOMMENDED
- **Context**: The backend uses SQLite 3 in WAL mode. v1.4.0 requires high durability for profile activation intents.
- **Problem**: Is SQLite WAL mode adequate, and how should durability and write contention be managed?
- **Constraints**:
  - Single-node application host.
  - Multiple concurrent FastAPI async worker threads and background task runners.
- **Alternatives Considered**:
  - *Alternative A*: Retain SQLite WAL with `PRAGMA busy_timeout = 30000`, `BEGIN IMMEDIATE`, and dedicated connection sessions with `PRAGMA synchronous = FULL` for intent writes.
  - *Alternative B*: Migrate the entire project to PostgreSQL immediately.
- **Decision**: **Alternative A.** Retain SQLite WAL mode. Configure `PRAGMA busy_timeout = 30000;` on all connections. Use `BEGIN IMMEDIATE` for write transactions. Configure a dedicated session factory for `profile_activation_intent` that sets `PRAGMA synchronous = FULL;`.
- **Justification**: SQLite WAL mode supports up to hundreds of concurrent read transactions and serialized write transactions with microsecond latency. The graduation project does not require a distributed multi-node database cluster.
- **Failure Scenarios**: Unhandled database lock exceptions during simultaneous transfers and Welford updates. Mitigated by `busy_timeout` and serializing background lease acquisition.
- **Required Tests**: `TC-DB-01` (WAL mode verification), `TC-DB-02` (Intent durability pragma verification).

---

### ADR-005: Cryptographic Trust Anchor: Layered Interface with Mock CI & Hardware Drivers

- **Status**: TECHNICALLY_RECOMMENDED
- **Context**: Profile activations must be anchored in an immutable external trust anchor (CAS/KMS).
- **Problem**: How can the project satisfy banking cryptographic requirements without requiring physical HSM hardware for grading and CI?
- **Constraints**:
  - The project must run and pass tests in automated CI/CD and on evaluator laptops without physical YubiHSM/PKCS#11 hardware.
  - Production banking requires FIPS 140-2 Level 3 HSM key isolation.
- **Alternatives Considered**:
  - *Alternative A*: Require physical HSM / Cloud KMS directly (blocks local testing and grading).
  - *Alternative B*: Implement a layered `TrustAnchorInterface` with:
    1. `SoftwareMockTrustAnchor` (Ed25519 in-memory / local key for testing and student defense).
    2. `CloudKmsTrustAnchor` (Google Cloud KMS / AWS KMS for production).
    3. `Pkcs11HsmTrustAnchor` (Hardware HSM for enterprise).
- **Decision**: **Alternative B.**
- **Justification**: Provides production-grade architecture while allowing fully functional, reproducible automated testing in offline environments.
- **Required Tests**: `TC-SEC-01` (Software mock trust anchor verification), `TC-SEC-02` (Signature mismatch rejection).

---

### ADR-006: Label Integrity: Non-Circular Independent Positive Behavioral Evidence

- **Status**: TECHNICALLY_RECOMMENDED
- **Context**: Existing code updates biometric profiles whenever `decision == "APPROVED"`.
- **Problem**: An ML model cannot prove the validity of its own training data without creating an exploitable circular feedback loop (slow boiling frog attack).
- **Constraints**:
  - Fraudsters who gain partial access to an enrolled machine must not be able to pull the profile mean toward their typing pattern.
- **Alternatives Considered**:
  - *Alternative A*: Accept all `APPROVED` transactions as training evidence (Insecure - existing flaw).
  - *Alternative B*: Require independent high-assurance evidence:
    1. Cryptographic Gate 1 hardware match (`VERIFIED_MATCH` with Ed25519 DPAPI signature), AND
    2. Successful step-up OTP challenge, OR out-of-band banking authorization, OR absence of fraud disputes across a 21-day collection cycle + 72-hour maturation period.
- **Decision**: **Alternative B.** `evidence_transactions` records will be marked `POSITIVE_ELIGIBLE` only after completing the 21-day + 72-hour dispute window without fraud disputes. Transactions that resulted in `STEP_UP_REQUIRED` that were never completed, or transactions flagged `DISPUTED`, are permanently excluded.
- **Justification**: Completely eliminates the circular profile poisoning vulnerability.
- **Required Tests**: `TC-ELIG-01` (Disputed transaction exclusion), `TC-ELIG-02` (21-day + 72-hour maturation gate).

---

### ADR-007: Statistical Certification Strategy: Available 88-Cohort vs 300-Target

- **Status**: TECHNICALLY_RECOMMENDED
- **Context**: v1.4.0 demands a 300-subject distinct-subject impostor test. The repository holds only 88 distinct BHS subjects and 1 BDS workstation.
- **Problem**: How to resolve the statistical certification requirement when the existing dataset has only 88 subjects?
- **Constraints**:
  - Mathematical integrity: The Rule of Three on $N=88$ gives an upper bound of $3.41\%$, which cannot mathematically prove a sub-1% False Acceptance Rate.
  - Reality: We cannot invent subjects or sessions.
- **Alternatives Considered**:
  - *Alternative A*: Block implementation until an external 300-subject cohort is recruited and recorded.
  - *Alternative B*: Formally calibrate the Phase 0B and Phase 1 offline gate to the available $N=88$ distinct subjects (exact Clopper-Pearson 95% bound $[0.0\%, 3.35\%]$) for academic defense, while defining a formal 300-subject acquisition protocol required prior to commercial production licensing.
- **Decision**: **Alternative B.**
- **Justification**: Allows the academic project to proceed with rigorous, honest statistical bounds, without fabricating data or halting progress.
- **Required Tests**: `TC-STAT-01` (Clopper-Pearson exact binomial evaluation on 88 cohort).

---

### ADR-008: Multi-Modal Quarantine Fallback: Scoped Modality Isolation

- **Status**: TECHNICALLY_RECOMMENDED
- **Context**: When anomaly or drift is detected, existing logic either deactivates the entire user profile or ignores the drift.
- **Problem**: How should the system respond when only one modality (e.g. typing) drifts while hardware remains fully trusted?
- **Decision**: Implement fine-grained **Scoped Quarantine**:
  - `BHS_QUARANTINE`: User has an injured hand or temporary typing impediment. BHS scoring is disabled. System relies on Gate 1 Hardware Trust + Mandatory Step-Up Authentication (OTP).
  - `BDS_QUARANTINE`: User is operating under abnormal thermal/load conditions. BDS scoring is disabled. System relies on Gate 1 Static Hash + Gate 2 BHS Dynamics.
  - `FULL_QUARANTINE`: Multiple indicators compromised. All automated transfers blocked; supervisor clearance required.
- **Justification**: Prevents total denial of service for cardholders experiencing temporary behavioral changes while preserving financial security.
- **Required Tests**: `TC-QR-01` (BHS scoped quarantine enforcement), `TC-QR-02` (Mandatory step-up during scoped quarantine).

---

### ADR-009: Decoupling Local Profile Adaptation from Global MLOps Retraining

- **Status**: TECHNICALLY_RECOMMENDED
- **Context**: The project combines local user profile updates with global model training.
- **Decision**: Formally isolate the two engineering pipelines:
  - **Local Adaptation (Per-User)**: Executes every 21 days + 72 hours via the Parallel Weighted Welford accumulator. Updates only user-level profile vectors ($\mu_i, \sigma_i^2$) in the database. Does not retrain ML models.
  - **Global MLOps Retraining (Population-Wide)**: Executes quarterly. Collects population-wide datasets, fits normalization parameters strictly within cross-validation training partitions (`GroupKFold` by `user_id`), retrains decision tree ensembles, evaluates ROC-AUC, and publishes signed model bundles to the model registry.
- **Justification**: Eliminates architectural confusion and prevents data leakage between user adaptation and model training.
- **Required Tests**: `TC-MLOPS-01` (Subject-independent GroupKFold validation), `TC-MLOPS-02` (Model bundle hash registry verification).

---

### ADR-010: Governance & Access Control: Maker-Checker Dual-Authorization Enforcement

- **Status**: TECHNICALLY_RECOMMENDED
- **Context**: Current admin routes allow a single administrator to unilaterally execute profile modifications.
- **Decision**: Enforce strict **Maker-Checker Dual Authorization**:
  - A proposal must be initiated by an actor with `ROLE_SECOPS_MAKER`.
  - The proposal must be reviewed and approved by a distinct actor with `ROLE_SECOPS_CHECKER` (`proposer_id != approver_id`).
  - Both actions must generate cryptographic Ed25519 signature challenges recorded in `adaptive_proposals`.
  - Emergency rollbacks require either dual administrative authorization or a cryptographic break-glass token that generates a high-severity security audit event.
- **Justification**: Satisfies core banking segregation-of-duties compliance (SOX, PCI-DSS, Basel III).
- **Required Tests**: `TC-GOV-01` (Proposer cannot approve own proposal), `TC-GOV-02` (Dual cryptographic signature verification).

---

### ADR-011: Feature-Level Lineage & Variance Rollback Protection

- **Status**: TECHNICALLY_RECOMMENDED
- **Context**: Traditional profile rollback restores only the feature mean vector ($\mu$), ignoring the variance vector ($\sigma^2$).
- **Problem**: If an attacker conducts an injection attack that inflates feature variance, rolling back only the mean leaves the variance artificially inflated, permanently widening the acceptance window for future attacks.
- **Decision**: The system must record **full bivariate statistical lineage** ($\mu_i, \sigma_i^2, n_i$) and per-feature masks in `profile_history` and `adaptive_proposals`. Forward rollback versions ($V + 1$) must restore both the clean mean and the clean variance from the pre-contamination ancestor.
- **Justification**: Prevents hidden residual vulnerability from variance inflation attacks.
- **Required Tests**: `TC-LINEAGE-01` (Variance restoration on forward rollback).

---

### ADR-012: Realistic Implementation Timeline & Student Team Resource Allocation

- **Status**: TECHNICALLY_RECOMMENDED
- **Context**: Execution Plan v1.4.0 contained a mathematical contradiction claiming "12 Dedicated FTEs covering 240 person-hours across 45 calendar days".
- **Problem**: Reconciling staffing and hours to match the actual reality of an academic graduation project team.
- **Decision**:
  - Total implementation effort is structured as **1,480 Core Engineering Person-Hours**.
  - Staffing is modeled as a core multidisciplinary team of **4 to 5 Student Engineers / Researchers** working part-time (~20–25 hours/week per person) over an elapsed calendar span of **16 to 20 weeks**.
  - The 45-day runtime observation period (Phase 9) is an **automated shadow soak** requiring ~2 reviewer-hours/day of monitoring, rather than 24/7 continuous shifts of 5 full-time commercial analysts.
- **Justification**: Eliminates impossible corporate staffing assumptions while maintaining an accurate, defensible project schedule for academic evaluation.
- **Required Tests**: `TC-PLAN-01` (Resource-task dependency consistency).

---

*End of Architecture Decision Records.*
