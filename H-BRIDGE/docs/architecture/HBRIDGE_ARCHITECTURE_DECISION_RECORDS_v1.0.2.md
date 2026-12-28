# H-BRIDGE — Architecture Decision Records (ADRs) v1.0.2
## Reconciled & Formally Validated Engineering Decisions for Adaptive Gateway Engine
### Document Reference: HBRIDGE-ARCH-ADR-v1.0.2

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Document Version** | 1.0.2 (Independent Technical Remediation Baseline) |
| **Release Date** | 2026-11-17 |
| **Auditing Body** | Independent Senior Engineering Review Committee |
| **Status** | **TECHNICALLY_RECOMMENDED FOR COMMITTEE FORMAL ACCEPTANCE** |
| **Previous Versions** | v1.0.0, v1.0.1 (docs/architecture/HBRIDGE_ARCHITECTURE_DECISION_RECORDS_v1.0.1.md) |

---

## 1. Master Index of Architecture Decision Records

```
+---------------------------------------------------------------------------------------------------------+
|                                    ARCHITECTURE DECISION RECORDS INDEX                                  |
+---------+-------------------------------------------------------------+---------------------+-----------+
| ADR ID  | Decision Title                                              | Scope               | Status    |
+---------+-------------------------------------------------------------+---------------------+-----------+
| ADR-001 | Hybrid Fusion Classifier: Active GradientBoosting v2 + RF v1| Machine Learning    | RECONCILED|
| ADR-002 | Feature Contract & Conservative Baseline Prior (Z=1.0)      | Feature Engineering | RECONCILED|
| ADR-003 | Single-Host Interprocess Leased Background Worker           | Distributed Systems | RECONCILED|
| ADR-004 | Database Engine: SQLite WAL with Dedicated Intent Session   | Database Durability | RECONCILED|
| ADR-005 | Layered Cryptographic Trust Anchor: Test Mock vs Cloud KMS  | PKI & Security      | RECONCILED|
| ADR-006 | Evidence Hierarchy: Strong Step-Up (2A) vs Passive (2B)     | Fraud & Legitimacy  | RECONCILED|
| ADR-007 | Statistical Scope: Available N=88 Cohort vs N=300 Target    | Statistical Cert    | RECONCILED|
| ADR-008 | Scoped Multi-Modal Quarantine Fallback & Step-Up Gating     | Fault Tolerance     | RECONCILED|
| ADR-009 | Isolation of Local Adaptation from Global MLOps Retraining  | MLOps & Governance  | RECONCILED|
| ADR-010 | Maker-Checker Dual-Authorization & Server-Derived Identities| Access Control & API| RECONCILED|
| ADR-011 | Bivariate Feature Lineage & Forward Rollback Protection     | Lineage & Recovery  | RECONCILED|
| ADR-012 | Reconciled Academic Staffing & 20.4-Week Timeline           | Project Management  | RECONCILED|
| ADR-013 | Epochal Cycle-Based Scheduling vs Rolling Sliding Windows   | Temporal Modeling   | RECONCILED|
| ADR-014 | Event-Level Monotonic Fencing Tokens in Leased Outbox       | Worker Fencing      | RECONCILED|
| ADR-015 | Raw Statistical Accumulators vs Inference Variance Bounding | Numerical Stability | RECONCILED|
| ADR-016 | Non-Destructive Exclusion of Ineligible Evidence            | Audit Provenance    | **NEW**   |
+---------+-------------------------------------------------------------+---------------------+-----------+
```

---

## 2. Reconciled Architecture Decision Records

---

### ADR-001: Hybrid Fusion Classifier: Active GradientBoosting v2 + RF v1
- **Status**: `RECONCILED (TECHNICALLY_RECOMMENDED)`
- **Context**: The graduation thesis investigated Random Forest and ExtraTrees as fusion classifiers. Step 3 introduced `fusion_service_v2.py` with Platt-calibrated Gradient Boosting (`hbridge_fusion_v2.joblib`).
- **Repository Verification**: Verified in `backend/app/api/verification.py:351, 579`: The active production verification path exclusively calls **`fusion_service_v2.fuse_and_verify()`**. The legacy v1 model (`hbridge_fusion_champion.joblib`) is preserved in `fusion_service.py` as an untouched comparative baseline. Both consume the identical 31-dimensional feature vector.
- **Decision**: 
  1. Formally authorize `fusion_service_v2` (Gradient Boosting with Platt calibration) as the active champion model.
  2. Maintain `fusion_service.py` (Random Forest v1) as the baseline research comparator.
  3. Reject premature replacement with Logistic Regression stacking. Any classifier replacement requires an independent ADR and side-by-side empirical benchmark.
- **Consequences**: Preserves full backward and forward compatibility with existing serialized model bundles.
- **Required Tests**: `TC-ML-01` (31D vector compatibility), `TC-ML-02` (v2 inference determinism & Platt scaling).

---

### ADR-002: Feature Contract & Conservative Baseline Prior (Z=1.0)
- **Status**: `RECONCILED (TECHNICALLY_RECOMMENDED)`
- **Context**: The model consumes a 31D vector (23 BHS + 8 BDS). The adaptive profile parameterizes 27 raw features (21 BHS + 6 BDS).
- **Repository Verification**: In `backend/app/verification/bds_service.py:93, 103`, unmeasured or disabled sensors are scored as $Z=1.0$.
- **Decision**: 
  1. The adaptive database schema (`adaptive_profiles`) strictly stores statistics for the **27 raw features**.
  2. The 4 distance metrics are calculated ephemerally during inference from the standardized deviation scores and are never directly adapted.
  3. $Z=1.0$ is designated as the **ADR-08 Conservative Baseline Prior Penalty Sentinel**. It is NOT "zero risk" or "risk-free"; it charges exactly $1\sigma$ deviation penalty (the 84th percentile of typical deviations) to prevent absent sensors from receiving an unearned free pass ($Z=0$), while avoiding an immediate false rejection ($Z=3.0$).
- **Required Tests**: `TC-FEAT-01` (27-parameter raw vector serialization), `TC-FEAT-02` (Z=1.0 prior penalty verification).

---

### ADR-003: Single-Host Interprocess Leased Background Worker
- **Status**: `RECONCILED (TECHNICALLY_RECOMMENDED)`
- **Context**: Version 1.4.0 specified background worker processing with lease fencing.
- **Repository Verification**: SQLite 3 WAL mode operates via OS shared memory (`.db-shm`) and WAL logs (`.db-wal`). It is strictly a **single-host interprocess engine**. Using SQLite WAL across networked file systems (NFS/SMB) causes lock corruption.
- **Decision**: 
  1. The background worker is strictly scoped as a **single-host interprocess worker** coordinating local threads/processes on a single host.
  2. It must never be described as a multi-host distributed consensus engine.
  3. For commercial multi-host scaling, an abstract `TaskQueueInterface` defines the migration path to Redis/RQ or Celery.
- **Required Tests**: `TC-ARCH-01` (Single-host lease acquisition & TTL expiration), `TC-ARCH-02` (Worker fencing rejection).

---

### ADR-004: Database Engine: SQLite WAL with Dedicated Intent Session
- **Status**: `RECONCILED (TECHNICALLY_RECOMMENDED)`
- **Context**: Profile activation requires physical disk flushing to prevent trust-anchor desynchronization across host power loss.
- **Repository Verification**: `backend/app/database/session.py` configures `PRAGMA synchronous = NORMAL;`.
- **Decision**: 
  1. Standard banking transactions retain `PRAGMA synchronous = NORMAL;` to maintain high transaction throughput.
  2. A dedicated session factory (`IntentSessionFactory`) is established for `profile_activation_intent` and `reconciliation_lease` transactions, executing `PRAGMA synchronous = FULL;` prior to writing intent records.
  3. All write transactions execute `BEGIN IMMEDIATE` to acquire SQLite write locks upfront.
  4. Global `PRAGMA busy_timeout = 30000;` (30 seconds) is enforced on all connections.
- **Required Tests**: `TC-DB-01` (WAL mode verification), `TC-DB-02` (Intent session FULL pragma verification).

---

### ADR-005: Layered Cryptographic Trust Anchor: Test Mock vs Cloud KMS
- **Status**: `RECONCILED (TECHNICALLY_RECOMMENDED)`
- **Context**: Profile activations must be anchored in an immutable external trust anchor (CAS/KMS).
- **Decision**: Formally establish a four-tier cryptographic trust anchor hierarchy:
  1. `SoftwareMockTrustAnchor`: In-memory mock for automated unit/integration tests (`pytest`).
  2. `LocalDpapiTrustAnchor`: Windows DPAPI-sealed Ed25519 key store for local student demonstration and grading.
  3. `CloudKmsTrustAnchor`: Google Cloud KMS / AWS KMS driver for production cloud deployment.
  4. `Pkcs11HsmTrustAnchor`: FIPS 140-2 Level 3 hardware security module driver for commercial banking.
  *Governance Rule*: Software mocks must never be deployed in production environments.
- **Required Tests**: `TC-SEC-01` (Mock provider tests), `TC-SEC-02` (DPAPI signing and verification).

---

### ADR-006: Evidence Hierarchy: Strong Step-Up (2A) vs Passive (2B)
- **Status**: `RECONCILED (TECHNICALLY_RECOMMENDED)`
- **Context**: A behavioral model must never prove its own training labels. Undisputed transactions with Gate 1 hardware match prove device possession, NOT human identity.
- **Decision**: 
  1. Enforce a strict **Two-Tier Evidence Hierarchy**:
     - **Tier 2A (Strong Positive Identity Evidence)**: Transactions that successfully completed a fresh, transaction-bound Step-Up OTP challenge (`is_step_up_verified == True`) or WebAuthn/FIDO2. Only Tier 2A evidence is eligible to independently shift biometric profile parameters.
     - **Tier 2B (Weak Passive Evidence)**: Undisputed transactions with Gate 1 match and high ML score, but NO step-up OTP challenge. **In the initial production baseline, Tier 2B evidence is monitoring-only and MUST NOT shift profile means.**
  2. A candidate proposal requires at least **10 Tier 2A transactions** and a total of **$\ge 30$ eligible transactions**.
  3. Any future weighted Tier 2B update policy ($w = 0.10$) is classified as an experimental disabled feature requiring separate committee approval.
- **Required Tests**: `TC-ELIG-01` (Tier 2A vs 2B eligibility), `TC-ELIG-02` (Exclusion of unverified step-up challenges).

---

### ADR-007: Statistical Scope: Available N=88 Cohort vs N=300 Target
- **Status**: `RECONCILED (TECHNICALLY_RECOMMENDED)`
- **Context**: v1.4.0 demanded a 300-subject distinct impostor test. The repository holds data for only 88 human subjects.
- **Decision**:
  1. **Academic Interim Gate (Phase 0B / Phase 1)**: Formally calibrated to the available $N=88$ distinct subjects. With 0 false accepts, the exact one-sided Clopper-Pearson 95% bound is:
     $$U_{95} = 1 - 0.05^{1/88} \approx \mathbf{3.35\%}$$
  2. **Commercial Compliance Target**: Retain the 300-subject cohort ($U_{95} \approx 0.994\% < 1.0\%$) as an external commercial certification requirement requiring an independent dataset collection protocol.
- **Required Tests**: `TC-STAT-01` (Exact Clopper-Pearson bounds on N=88 cohort).

---

### ADR-008: Scoped Multi-Modal Quarantine Fallback & Step-Up Gating
- **Status**: `RECONCILED (TECHNICALLY_RECOMMENDED)`
- **Context**: Detecting typing anomaly must not force total account lockout, nor should it allow unverified bypass.
- **Decision**: Implement Scoped Quarantine with strict security controls:
  - `BHS_QUARANTINE`: User has a hand injury or typing impediment. BHS scoring is disabled. **Mandatory Step-Up OTP authentication is enforced on every sensitive transaction.** Hardware Gate 1 is required but never treated as human proof.
  - `BDS_QUARANTINE`: User workstation has abnormal thermal or CPU load. BDS telemetry is disabled. System relies on Gate 1 Static Hash + Gate 2 BHS Dynamics.
  - `FULL_QUARANTINE`: Multiple indicators compromised. All automated transfers blocked; administrative clearance required.
- **Required Tests**: `TC-QR-01` (BHS quarantine forces step-up OTP), `TC-QR-02` (BDS quarantine isolation).

---

### ADR-009: Isolation of Local Adaptation from Global MLOps Retraining
- **Status**: `RECONCILED (TECHNICALLY_RECOMMENDED)`
- **Context**: Distinguishing per-user parameter updating from quarterly model retraining.
- **Decision**: 
  - **Local Adaptation**: Runs per user-device pair every 21 days + 72 hours via the Weighted Welford accumulator. Updates only user profile parameters ($\mu_i, \sigma_i^2$). Does NOT alter ML models.
  - **Global MLOps Retraining**: Runs quarterly across the full population dataset. Enforces subject-level `GroupKFold` by `user_id` to prevent cross-fold session leakage. Generates signed model artifacts with SHA-256 manifests.
- **Required Tests**: `TC-MLOPS-01` (GroupKFold session leakage test), `TC-MLOPS-02` (Signed model manifest validation).

---

### ADR-010: Maker-Checker Dual-Authorization & Server-Derived Identities
- **Status**: `RECONCILED (TECHNICALLY_RECOMMENDED)`
- **Context**: Administrative routes must enforce segregation of duties without relying on client-supplied identities.
- **Decision**:
  1. The server strictly derives the reviewer identity from the cryptographically validated JWT session (`current_user.id`), ignoring any caller-supplied ID in the request body.
  2. Segregation of duties is strictly enforced: `proposal.maker_user_id != current_user.id`.
  3. Approvals require an Ed25519 signature challenge over the canonical RFC 8785 JSON representation of the proposal diff.
- **Required Tests**: `TC-GOV-01` (Maker-Checker self-approval rejection), `TC-GOV-02` (Server-derived identity enforcement).

---

### ADR-011: Bivariate Feature Lineage & Forward Rollback Protection
- **Status**: `RECONCILED (TECHNICALLY_RECOMMENDED)`
- **Context**: Rolling back only feature means leaves variance inflated by attacker keystrokes.
- **Decision**: 
  1. The database stores full bivariate statistical lineage ($\mu_i, \sigma_i^2, M_{2,i}, n_i$) for all 27 raw features.
  2. Rollback generates an immutable forward version ($V_{\text{rollback}} = V_{\text{current}} + 1$).
  3. The forward version restores both clean means and clean variances from the designated pre-contamination ancestor profile.
- **Required Tests**: `TC-LINEAGE-01` (Variance restoration on forward rollback).

---

### ADR-012: Reconciled Academic Staffing & 20.4-Week Timeline
- **Status**: `RECONCILED (TECHNICALLY_RECOMMENDED)`
- **Context**: Resolving historical contradictions between FTE counts and calendar durations.
- **Decision**:
  - Total implementation effort is structured as **1,480 Core Engineering Person-Hours**.
  - Staffing is modeled as a core multidisciplinary team of **4 to 5 Student Engineers / Researchers** working ~20–25 hours/week over **20.4 Calendar Weeks** (143 calendar days).
  - Phase 9 (45-day shadow soak) is an automated observation run requiring ~5 hours/week of monitoring and analysis (total 240 hours), eliminating corporate 24/7 continuous shift assumptions.
- **Required Tests**: `TC-PLAN-01` (Phase effort and calendar schedule consistency).

---

### ADR-013: Epochal Cycle-Based Scheduling vs Rolling Sliding Windows
- **Status**: `RECONCILED (TECHNICALLY_RECOMMENDED)`
- **Context**: The formula `maturation_due_at = observed_at + 21 days + 72 hours` created fragmented, continuous rolling updates.
- **Decision**: Replace rolling per-transaction dates with an **Epochal Collection Cycle State Machine**:
  1. For each `(user_id, device_identifier)`, an active cycle is created with fixed calendar boundaries: `started_at = T_0`, `closes_at = T_0 + 21 days`.
  2. All transactions during this 21-day epoch belong to `cycle_id` in status `COLLECTING`.
  3. At Day 21, the cycle closes as a single batch and enters a **72-hour Maturation Window** (Days 21–24) in status `MATURING`.
  4. At Day 24, all undisputed transactions in the cycle are evaluated for Welford proposal generation.
  5. Low-frequency users with $N < 30$ samples at Day 21 have their cycle extended by an additional 21 days without resetting history.
- **Required Tests**: `TC-CYCLE-01` (Epoch cycle boundary enforcement), `TC-CYCLE-02` (Low-frequency user rollover).

---

### ADR-014: Event-Level Monotonic Fencing Tokens in Leased Outbox
- **Status**: `RECONCILED (TECHNICALLY_RECOMMENDED)`
- **Context**: Distributed leased workers can experience pauses (GC, I/O stalls) causing lease expiration while processing.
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

### ADR-015: Raw Statistical Accumulators vs Inference Variance Bounding
- **Status**: `RECONCILED (TECHNICALLY_RECOMMENDED)`
- **Context**: Rewriting $M_{2,\text{final}} = (n-1)\sigma_{\text{final}}^2$ when variance is clipped corrupts the raw Welford sufficient statistics across multi-generation merges.
- **Decision**: Formally decouple the **raw statistical accumulators** from the **inference variance parameters**:
  1. **Raw Accumulators**: The database stores exact Welford moments ($W_i, W_{2,i}, \mu_{w,i}, M_{2,w,i}$) per feature $i$. These raw statistics are NEVER altered or overwritten by clipping.
  2. **Inference Variance**: Derived empirical sample variance $s_{w,i}^2 = \frac{M_{2,w,i}}{W_i - W_{2,i}/W_i}$ is projected to the active inference parameter vector with regularized floors and ceilings:
     $$\sigma_{\text{infer},i}^2 = \min\left(\sigma_{\max,i}^2, \; \max\left(\sigma_{\min,i}^2, \; s_{w,i}^2\right)\right)$$
  3. Inference-time variance bounding does NOT feed back into the accumulated raw moments.
- **Required Tests**: `TC-MATH-01` (Raw moment preservation under inference bounding).

---

### ADR-016: Non-Destructive Exclusion of Ineligible Evidence
- **Status**: `ACCEPTED (NEW) — TECHNICALLY_RECOMMENDED`
- **Context**: Earlier drafts specified that uncompleted or failed step-up challenges should be destructively purged from the database.
- **Problem**: Destructive purging destroys financial audit trails, prevents security forensics, and violates banking compliance standards.
- **Decision**:
  1. Uncompleted, expired, or failed step-up transactions are NEVER deleted from `evidence_transactions`.
  2. Instead, they are marked `status = 'EXCLUDED'` or `'INELIGIBLE'` with a machine-readable `exclusion_reason_code` (`STEP_UP_FAILED`, `STEP_UP_ABANDONED`, `STEP_UP_EXPIRED`, `FRAUD_DISPUTED`).
  3. The Welford evidence query strictly filters `WHERE status = 'ELIGIBLE' AND is_step_up_verified = 1`, preserving 100% of audit provenance while strictly preventing tainted evidence from entering candidate profiles.
- **Required Tests**: `TC-ELIG-03` (Non-destructive evidence exclusion and audit provenance retention).

---

*End of Architecture Decision Records v1.0.2.*
