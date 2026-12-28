# H-BRIDGE — Architecture Decision Records (ADRs) v1.0.1
## Reconciled & Validated Engineering Decisions for Adaptive Gateway Engine
### Document Reference: HBRIDGE-ARCH-ADR-v1.0.1

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Document Version** | 1.0.1 (Independent Senior Engineering Review Baseline) |
| **Release Date** | 2026-11-17 |
| **Auditing Body** | Independent Senior Engineering Review Committee |
| **Status** | **TECHNICALLY_RECOMMENDED FOR COMMITTEE APPROVAL** |
| **Previous Version** | v1.0.0 (docs/architecture/HBRIDGE_ARCHITECTURE_DECISION_RECORDS_v1.0.0.md) |

---

## 1. Master Index of Architecture Decision Records

```
+---------------------------------------------------------------------------------------------------------+
|                                    ARCHITECTURE DECISION RECORDS INDEX                                  |
+---------+-------------------------------------------------------------+---------------------+-----------+
| ADR ID  | Decision Title                                              | Scope               | Status    |
+---------+-------------------------------------------------------------+---------------------+-----------+
| ADR-001 | Hybrid Fusion Classifier: Active GradientBoosting v2 + RF v1| Machine Learning    | MODIFIED  |
| ADR-002 | Feature Contract & Conservative Baseline Prior (Z=1.0)      | Feature Engineering | MODIFIED  |
| ADR-003 | Single-Host Interprocess Leased Background Worker           | Distributed Systems | MODIFIED  |
| ADR-004 | Database Engine: SQLite WAL with Dedicated Intent Session   | Database Durability | MODIFIED  |
| ADR-005 | Layered Cryptographic Trust Anchor: Test Mock vs Cloud KMS  | PKI & Security      | MODIFIED  |
| ADR-006 | Two-Tier Evidence Hierarchy: Independent Strong vs Passive  | Fraud & Legitimacy  | MODIFIED  |
| ADR-007 | Statistical Scope: Available N=88 Cohort vs N=300 Target    | Statistical Cert    | MODIFIED  |
| ADR-008 | Scoped Multi-Modal Quarantine Fallback & Step-Up Gating     | Fault Tolerance     | MODIFIED  |
| ADR-009 | Isolation of Local Adaptation from Global MLOps Retraining  | MLOps & Governance  | MODIFIED  |
| ADR-010 | Maker-Checker Dual-Authorization & Server-Derived Identities| Access Control & API| MODIFIED  |
| ADR-011 | Feature-Level Lineage & Variance Rollback Protection        | Lineage & Recovery  | MODIFIED  |
| ADR-012 | Reconciled Academic Staffing & Realistic Timeline           | Project Management  | MODIFIED  |
| ADR-013 | Epochal Cycle-Based Scheduling vs Rolling Sliding Windows   | Temporal Modeling   | **NEW**   |
| ADR-014 | Event-Level Monotonic Fencing Tokens in Leased Outbox       | Worker Fencing      | **NEW**   |
| ADR-015 | Welford Sufficient Statistics Adjustment on Variance Clamps | Numerical Stability | **NEW**   |
+---------+-------------------------------------------------------------+---------------------+-----------+
```

---

## 2. Reconciled Architecture Decision Records

---

### ADR-001: Hybrid Fusion Classifier: Active GradientBoosting v2 + RF v1
- **Status**: `ACCEPTED_WITH_MODIFICATIONS`
- **Context**: The graduation thesis investigated Random Forest and ExtraTrees as fusion classifiers. Step 3 introduced `fusion_service_v2.py` with Platt-calibrated Gradient Boosting (`hbridge_fusion_v2.joblib`).
- **Repository Verification**: Code inspection of `backend/app/api/verification.py:351, 579` proves that the active runtime calling path exclusively invokes **`fusion_service_v2.fuse_and_verify()`**. The v1 service (`fusion_service.py` loading `hbridge_fusion_champion.joblib`) is imported but retained only as a baseline comparator.
- **Modification from v1.0.0**: v1.0.0 claimed the system relies on Random Forest v1. We correct this finding: **`fusion_service_v2` (GradientBoostingClassifier + Platt Calibration) is the authoritative active production champion**, while v1 (RandomForest) is the secondary benchmark.
- **Decision**: Retain the 31-dimensional feature-level fusion architecture. The active runtime model is `fusion_service_v2`. Both models must be preserved in the model registry. Logistic Regression stacking is retained only as an experimental baseline.
- **Consequences**: Preserves full backward and forward compatibility with both serialized artifacts (`hbridge_fusion_v2.joblib` and `hbridge_fusion_champion.joblib`).
- **Required Tests**: `TC-ML-01` (31D vector compatibility), `TC-ML-02` (v2 inference determinism & Platt scaling).

---

### ADR-002: Feature Contract & Conservative Baseline Prior (Z=1.0)
- **Status**: `ACCEPTED_WITH_MODIFICATIONS`
- **Context**: The model consumes a 31D vector (23 BHS + 8 BDS). The adaptive profile parameterizes 27 raw features (21 BHS + 6 BDS).
- **Repository Verification**: Inspected `backend/app/verification/bds_service.py:93, 103`. When a hardware sensor is unmeasured, disabled, or unavailable, `z = 1.0` is assigned.
- **Modification from v1.0.0**: Corrected the semantic misnomer that $Z=1.0$ is "risk-free" or "neutral free pass". In standard normal distributions, $Z=1.0$ corresponds to the 84th percentile of deviations. It is a **Conservative Baseline Prior Penalty Sentinel**: it charges a moderate deviation penalty ($1.0$ to $L_1$ norm and $1.0$ to squared $L_2$ sum) without triggering an immediate catastrophic fraud veto.
- **Decision**: 
  1. The adaptive database schema (`adaptive_profiles`) strictly stores statistics for the **27 raw features**.
  2. The 4 distance metrics are calculated ephemerally during inference.
  3. $Z=1.0$ is maintained as the ADR-08 conservative prior penalty sentinel for unmeasured BDS telemetry.
- **Required Tests**: `TC-FEAT-01` (27-parameter raw vector serialization), `TC-FEAT-02` (Z=1.0 penalty verification).

---

### ADR-003: Single-Host Interprocess Leased Background Worker
- **Status**: `ACCEPTED_WITH_MODIFICATIONS`
- **Context**: Version 1.4.0 specified background worker processing with lease fencing.
- **Repository Verification**: SQLite 3 WAL mode operates via OS shared memory (`.db-shm`) and WAL logs (`.db-wal`). It is strictly a **single-host interprocess engine**. Using SQLite WAL across networked file systems (NFS/SMB) causes lock corruption.
- **Modification from v1.0.0**: Explicitly clarify deployment topology: The leased background worker is a **single-host interprocess worker** (either an in-process FastAPI background thread or a separate local Python daemon on the same host). It does NOT imply multi-host distributed consensus.
- **Decision**: Implement a local leased worker using SQLite `reconciliation_lease` with monotonic integer fencing tokens. For commercial multi-host scaling, an abstract `TaskQueueInterface` defines the migration path to Redis/RQ or Celery.
- **Required Tests**: `TC-ARCH-01` (Single-host lease acquisition & TTL expiration), `TC-ARCH-02` (Monotonic fencing token rejection).

---

### ADR-004: Database Engine: SQLite WAL with Dedicated Intent Session
- **Status**: `ACCEPTED_WITH_MODIFICATIONS`
- **Context**: Intent durability requires physical disk flushing to prevent trust-anchor desynchronization across host power loss.
- **Repository Verification**: `backend/app/database/session.py` configures `PRAGMA synchronous = NORMAL;`.
- **Modification from v1.0.0**: `PRAGMA synchronous` is connection-specific in SQLite. Setting it globally to `FULL` would degrade normal read/write transfer throughput. 
- **Decision**: 
  1. High-throughput banking routes retain `PRAGMA synchronous = NORMAL;`.
  2. A dedicated session factory (`IntentSessionFactory`) is established for `profile_activation_intent` and `reconciliation_lease` transactions, executing `PRAGMA synchronous = FULL;` prior to writing intent records.
  3. All write transactions execute `BEGIN IMMEDIATE` to acquire SQLite write locks upfront.
  4. Global `PRAGMA busy_timeout = 30000;` (30 seconds) is enforced on all connections.
- **Required Tests**: `TC-DB-01` (WAL mode verification), `TC-DB-02` (Intent session FULL pragma verification).

---

### ADR-005: Layered Cryptographic Trust Anchor: Test Mock vs Cloud KMS
- **Status**: `ACCEPTED_WITH_MODIFICATIONS`
- **Context**: Profile activations must be anchored in an immutable external trust anchor (CAS/KMS).
- **Modification from v1.0.0**: A software mock must never be confused with or deployed as a production trust anchor.
- **Decision**: Define an explicit four-layer cryptographic architecture:
  1. `SoftwareMockTrustAnchor`: Ephemeral in-memory mock for automated unit/integration tests (`pytest`).
  2. `LocalDpapiTrustAnchor`: Windows DPAPI-sealed Ed25519 key store for local student demonstration and grading.
  3. `CloudKmsTrustAnchor`: Google Cloud KMS / AWS KMS driver for production cloud deployment.
  4. `Pkcs11HsmTrustAnchor`: FIPS 140-2 Level 3 hardware security module driver for commercial on-premises banking.
- **Required Tests**: `TC-SEC-01` (Mock provider tests), `TC-SEC-02` (DPAPI signing and verification).

---

### ADR-006: Two-Tier Evidence Hierarchy: Independent Strong vs Passive
- **Status**: `ACCEPTED_WITH_MODIFICATIONS`
- **Context**: A behavioral model must never prove its own training labels. Existing code updates profiles on single approved transactions (FIND-SEC-02 / FIND-NEW-01).
- **Modification from v1.0.0**: An undisputed transaction with Gate 1 hardware match is NOT proof of human identity. It only proves device possession.
- **Decision**: Enforce a strict **Two-Tier Evidence Hierarchy**:
  - **Tier 2A (Strong Positive Identity Evidence)**: Transactions that successfully completed a fresh, transaction-bound Step-Up OTP challenge (`is_step_up_verified == True`) or WebAuthn/FIDO2 hardware proof. Only Tier 2A evidence is eligible to independently shift biometric profile parameters.
  - **Tier 2B (Weak Passive Evidence)**: Undisputed transactions with Gate 1 hardware match and high ML score, but NO step-up OTP challenge. Tier 2B evidence CANNOT independently adapt the profile; it is stored for passive monitoring or assigned a heavily discounted variance weight ($w \le 0.10$) only after surviving multiple dispute cycles.
  - Transactions resulting in `STEP_UP_REQUIRED` that were abandoned or failed OTP verification are permanently purged.
- **Required Tests**: `TC-ELIG-01` (Tier 2A vs 2B eligibility), `TC-ELIG-02` (Purge of uncompleted step-up challenges).

---

### ADR-007: Statistical Scope: Available N=88 Cohort vs N=300 Target
- **Status**: `ACCEPTED_WITH_MODIFICATIONS`
- **Context**: v1.4.0 demanded a 300-subject distinct impostor test. The repository holds data for only 88 human subjects.
- **Modification from v1.0.0**: Emphasize that multiple sessions from the same subject are not independent. An impostor test across 88 subjects has an effective sample size of $N=88$ independent trials.
- **Decision**:
  1. **Academic Interim Gate (Phase 0B / Phase 1)**: Formally calibrated to the available $N=88$ distinct subjects. With 0 false accepts, the exact one-sided Clopper-Pearson 95% bound is:
     $$U_{95} = 1 - 0.05^{1/88} \approx 3.35\%$$
  2. **Commercial Compliance Target**: Retain the 300-subject cohort ($U_{95} \approx 0.994\% < 1.0\%$) as a post-defense commercial certification requirement requiring an external dataset collection protocol.
- **Required Tests**: `TC-STAT-01` (Exact Clopper-Pearson bounds on N=88 cohort).

---

### ADR-008: Scoped Multi-Modal Quarantine Fallback & Step-Up Gating
- **Status**: `ACCEPTED_WITH_MODIFICATIONS`
- **Context**: Detecting typing anomaly must not force total account lockout, nor should it allow unverified bypass.
- **Decision**: Implement Scoped Quarantine with strict security controls:
  - `BHS_QUARANTINE`: User has a hand injury or typing impediment. BHS scoring is disabled. **Mandatory Step-Up OTP authentication is enforced on every sensitive transaction.** Hardware Gate 1 is required but never treated as human proof.
  - `BDS_QUARANTINE`: User workstation has abnormal thermal or CPU load. BDS telemetry is disabled. System relies on Gate 1 Static Hash + Gate 2 BHS Dynamics.
  - `FULL_QUARANTINE`: Multiple indicators compromised. All automated transfers blocked; administrative clearance required.
- **Required Tests**: `TC-QR-01` (BHS quarantine forces step-up OTP), `TC-QR-02` (BDS quarantine isolation).

---

### ADR-009: Isolation of Local Adaptation from Global MLOps Retraining
- **Status**: `ACCEPTED_WITH_MODIFICATIONS`
- **Context**: Distinguishing per-user parameter updating from quarterly model retraining.
- **Decision**: 
  - **Local Adaptation**: Runs per user-device pair every 21 days + 72 hours via the Parallel Weighted Welford accumulator. Updates only user profile parameters ($\mu_i, \sigma_i^2$). Does NOT alter ML models.
  - **Global MLOps Retraining**: Runs quarterly across the full population dataset. Enforces subject-level `GroupKFold` by `user_id` to prevent cross-fold session leakage. Generates signed model artifacts with SHA-256 manifests.
- **Required Tests**: `TC-MLOPS-01` (GroupKFold session leakage test), `TC-MLOPS-02` (Signed model manifest validation).

---

### ADR-010: Maker-Checker Dual-Authorization & Server-Derived Identities
- **Status**: `ACCEPTED_WITH_MODIFICATIONS`
- **Context**: Administrative routes must enforce segregation of duties.
- **Modification from v1.0.0**: Identified critical API flaw where caller-supplied `maker_id` in request body permitted actor spoofing.
- **Decision**:
  1. The server strictly derives the reviewer identity from the cryptographically validated JWT session (`current_user.id`), ignoring any caller-supplied ID in the request body.
  2. Segregation of duties is strictly enforced: `proposal.maker_id != current_user.id`.
  3. Approvals require an Ed25519 signature challenge over the canonical RFC 8785 JSON representation of the proposal diff.
- **Required Tests**: `TC-GOV-01` (Maker-Checker self-approval rejection), `TC-GOV-02` (Server-derived identity enforcement).

---

### ADR-011: Feature-Level Lineage & Variance Rollback Protection
- **Status**: `ACCEPTED_WITH_MODIFICATIONS`
- **Context**: Rolling back only feature means leaves variance inflated by attacker keystrokes.
- **Decision**: 
  1. The database stores full bivariate statistical lineage ($\mu_i, \sigma_i^2, M_{2,i}, n_i$) for all 27 raw features.
  2. Rollback generates an immutable forward version ($V_{\text{rollback}} = V_{\text{current}} + 1$).
  3. The forward version restores both clean means and clean variances from the designated pre-contamination ancestor profile.
- **Required Tests**: `TC-LINEAGE-01` (Variance restoration on forward rollback).

---

### ADR-012: Reconciled Academic Staffing & Realistic Timeline
- **Status**: `ACCEPTED_WITH_MODIFICATIONS`
- **Context**: v1.4.0 contained a mathematical contradiction claiming 12 dedicated FTEs and 240 hours.
- **Decision**:
  - Total implementation effort is structured as **1,480 Core Engineering Person-Hours**.
  - Staffing is modeled as a core multidisciplinary team of **4 to 5 Student Engineers / Researchers** working ~20–25 hours/week over **16 to 20 Calendar Weeks**.
  - Phase 9 (45-day shadow soak) is an automated observation run requiring ~5 hours/week of monitoring and analysis (total 240 hours), eliminating the corporate 24/7 continuous shift assumption.
- **Required Tests**: `TC-PLAN-01` (Phase effort and calendar schedule consistency).

---

### ADR-013: Epochal Cycle-Based Scheduling vs Rolling Sliding Windows
- **Status**: `ACCEPTED (NEW)`
- **Context**: v1.4.1 defined `maturation_due_at = observed_at + 21 days + 72 hours`, applying the maturation delay individually to each transaction and creating continuous rolling sliding updates.
- **Problem**: Rolling sliding updates trigger unpredictable, fragmented profile proposals and undermine fixed-epoch batch Welford aggregation.
- **Decision**: Replace rolling per-transaction dates with an **Epochal Collection Cycle State Machine**:
  1. For each `(user_id, device_identifier)`, an active cycle is created with fixed calendar boundaries: `cycle_started_at = T_0`, `cycle_closes_at = T_0 + 21 days`.
  2. All transactions during this 21-day epoch belong to `cycle_id` in status `COLLECTING`.
  3. At Day 21, the cycle closes as a single batch.
  4. The closed batch enters a **72-hour Maturation Window** (Days 21–24) in status `MATURING`.
  5. At Day 24, all undisputed transactions in the cycle are evaluated for Welford proposal generation.
  6. Low-frequency users with $N < 30$ samples at Day 21 have their cycle extended by an additional 21 days without resetting history.
- **Consequences**: Deterministic, scheduled batch updates with zero fragmented proposals.
- **Required Tests**: `TC-CYCLE-01` (Epoch cycle boundary enforcement), `TC-CYCLE-02` (Low-frequency user rollover).

---

### ADR-014: Event-Level Monotonic Fencing Tokens in Leased Outbox
- **Status**: `ACCEPTED (NEW)`
- **Context**: Distributed leased workers can experience pauses (garbage collection, disk stalls) that cause their lease to expire while processing.
- **Problem**: If a worker resumes after lease expiration, it can execute stale side effects or commit out-of-order updates.
- **Decision**:
  1. `reconciliation_lease` maintains an integer `fencing_token` incremented monotonically on every lease acquisition.
  2. `outbox_events` and `adaptive_proposals` schemas include `fencing_token` and `claimed_by_instance_id`.
  3. Every database update by a worker must include a conditional SQL predicate:
     ```sql
     UPDATE adaptive_proposals SET status = 'PROCESSING'
     WHERE id = :id AND fencing_token = :current_token;
     ```
  4. If the row count is 0, the worker detects that its lease was lost and safely aborts without committing side effects.
- **Required Tests**: `TC-ARCH-03` (Stale worker conditional update rejection).

---

### ADR-015: Welford Sufficient Statistics Adjustment on Variance Clamps
- **Status**: `ACCEPTED (NEW)`
- **Context**: Merged sample variances $\sigma_{AB,i}^2$ are subject to safety floors ($\sigma_{\min,i}^2$) and ceilings ($\sigma_{\max,i}^2$).
- **Problem**: If variance is clipped but the sum of squared differences $M_{2,AB,i}$ is left unadjusted, subsequent Welford updates will merge mathematically inconsistent sufficient statistics.
- **Decision**: Whenever a feature variance is clipped:
  $$\sigma_{\text{final},i}^2 = \min\left(\sigma_{\max,i}^2, \; \max\left(\sigma_{\min,i}^2, \; \sigma_{AB,i}^2\right)\right)$$
  The stored second central moment $M_2$ MUST be deterministically adjusted prior to database persistence:
  $$M_{2,\text{final},i} = (n_{AB,i} - 1) \times \sigma_{\text{final},i}^2$$
- **Consequences**: Guarantees exact numerical consistency across multi-generation Welford merges.
- **Required Tests**: `TC-MATH-01` (Welford M2 sufficient statistics adjustment test).

---

*End of Architecture Decision Records v1.0.1.*
