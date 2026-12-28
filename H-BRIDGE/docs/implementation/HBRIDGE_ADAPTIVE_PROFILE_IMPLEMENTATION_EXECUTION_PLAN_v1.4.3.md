# H-BRIDGE — Adaptive Profile Implementation Execution Plan v1.4.3
## Reconciled Technical Specification & Phased Engineering Roadmap
### Document Reference: HBRIDGE-IMPL-PLAN-v1.4.3

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Document Version** | 1.4.3 (Technical Remediation & Specification Correction Baseline) |
| **Release Date** | 2026-11-17 |
| **Auditing Body** | Independent Senior Engineering Review Committee |
| **Status** | **PLANNING DOCUMENT — READY FOR COMMITTEE REVIEW** |
| **Previous Versions** | v1.4.0, v1.4.1, v1.4.2 (docs/implementation/HBRIDGE_ADAPTIVE_PROFILE_IMPLEMENTATION_EXECUTION_PLAN_v1.4.2.md) |
| **Implementation Verdict**| **Phase 0A Approved; Phase 0B Recommended with Conditions; Phases 1–10 Strictly Blocked** |

---

## 1. Executive Summary & Architectural Invariants

This document defines the authoritative, mathematically corrected engineering specification for implementing the adaptive behavioral profile system in H-BRIDGE. It resolves all previously identified defects in statistical weighting, variance regularization, drift threshold calibration, authentication assumptions, evidence retention, database concurrency, and scheduling arithmetic.

### 1.1 Core Architectural Invariants
1. **Inference Contract Preservation (ADR-001)**: The hybrid inference vector is frozen at **31 dimensions** (23 BHS + 8 BDS). The active runtime model is `fusion_service_v2.py` (`hbridge_fusion_v2.joblib`, Gradient Boosting with Platt calibration), with `fusion_service.py` (`hbridge_fusion_champion.joblib`, Random Forest v1) preserved as the comparative research baseline.
2. **Raw vs Derived Metric Separation (ADR-002)**: The adaptive profile database maintains statistical parameters exclusively for the **27 raw features** (21 BHS + 6 BDS). The 4 distance metrics (`bhs_manhattan`, `bhs_euclidean`, `bds_manhattan`, `bds_euclidean`) are calculated ephemerally during inference and are never adapted directly.
3. **Decoupled Statistical Accumulators from Inference Variance (ADR-015)**: Raw statistical moments ($W, W_2, \mu_w, M_{2,w}$) are preserved without modification. Variance bounding (floors and ceilings) applies only when projecting parameters to the active inference vector.
4. **Conservative Initial Evidence Policy (ADR-006)**: **Tier 2A (Step-Up Verified Evidence)** is the sole authoritative evidence that can shift profile means. **Tier 2B (Weak Passive Evidence)** is monitoring-only in the initial baseline and does not adapt profile means.
5. **Non-Destructive Evidence Exclusion (ADR-016)**: Uncompleted or failed step-up challenges are marked `status = 'EXCLUDED'` with machine-readable reason codes, preserving 100% of audit provenance without tainting candidate profiles.
6. **Epochal Cycle-Based Scheduling (ADR-013)**: Fixed 21-day collection cycles closed as a single cohort, followed by a separate 72-hour maturation/dispute window, eliminating rolling sliding-window updates.
7. **Bivariate Statistical Lineage & Forward Rollback (ADR-011)**: Means and variances are tracked in lineage graphs. Rollbacks generate an immutable new forward version ($V_{\text{rollback}} = V_{\text{current}} + 1$) restoring both clean mean and clean variance from a verified clean ancestor.
8. **Server-Derived Maker-Checker Governance (ADR-010)**: Reviewer identities are strictly derived from authenticated JWT sessions (`proposal.maker_user_id != current_user.id`), eliminating caller-supplied actor spoofing.
9. **Durable Intent State Machine with Monotonic Fencing (ADR-003, ADR-014)**: Workers operate on a single host via SQLite WAL with monotonic fencing tokens and conditional SQL updates. Activation executes via a Durable Intent + External CAS + Reconciliation protocol (not distributed 2PC).
10. **Reconciled Timeline & Realistic Staffing (ADR-012)**: 1,480 development person-hours across 11 phases, executed by a multidisciplinary university team of 4–5 student engineers over 20.4 calendar weeks (143 calendar days).

---

## 2. Feature Contract & Dimensionality Architecture

```
+---------------------------------------------------------------------------------------------------------+
|                                    31-DIMENSIONAL FEATURE VECTOR CONTRACT                               |
+-------+---------------------+-----------+----------+---------------+------------------+-----------------+
| Index | Feature Name        | Modality  | Type     | Unit          | Normalization    | Adaptive Status |
+-------+---------------------+-----------+----------+---------------+------------------+-----------------+
| 0     | dwell_mean          | BHS (Key) | Raw      | Seconds (s)   | Z-Score (vs User)| ADAPTIVE (Raw)  |
| 1     | dwell_std           | BHS (Key) | Raw      | Seconds (s)   | Z-Score (vs User)| ADAPTIVE (Raw)  |
| 2     | dwell_median        | BHS (Key) | Raw      | Seconds (s)   | Z-Score (vs User)| ADAPTIVE (Raw)  |
| 3     | dwell_iqr           | BHS (Key) | Raw      | Seconds (s)   | Z-Score (vs User)| ADAPTIVE (Raw)  |
| 4     | flight_mean         | BHS (Key) | Raw      | Seconds (s)   | Z-Score (vs User)| ADAPTIVE (Raw)  |
| 5     | flight_std          | BHS (Key) | Raw      | Seconds (s)   | Z-Score (vs User)| ADAPTIVE (Raw)  |
| 6     | flight_median       | BHS (Key) | Raw      | Seconds (s)   | Z-Score (vs User)| ADAPTIVE (Raw)  |
| 7     | flight_iqr          | BHS (Key) | Raw      | Seconds (s)   | Z-Score (vs User)| ADAPTIVE (Raw)  |
| 8     | zero_flight_ratio   | BHS (Key) | Raw      | Ratio [0, 1]  | Z-Score (vs User)| ADAPTIVE (Raw)  |
| 9     | key_rate            | BHS (Key) | Raw      | Keys / Sec    | Z-Score (vs User)| ADAPTIVE (Raw)  |
| 10    | total_key_time      | BHS (Key) | Raw (Vol)| Seconds (s)   | Z-Score (Clamp0.5| ADAPTIVE (Raw)  |
| 11    | dwell_flight_ratio  | BHS (Key) | Raw      | Ratio [0, 10] | Z-Score (vs User)| ADAPTIVE (Raw)  |
| 12    | traj_mean           | BHS (Mou) | Raw      | Px / Step     | Z-Score (vs User)| ADAPTIVE (Raw)  |
| 13    | traj_std            | BHS (Mou) | Raw      | Px / Step     | Z-Score (vs User)| ADAPTIVE (Raw)  |
| 14    | traj_sum            | BHS (Mou) | Raw (Vol)| Total Pixels  | Z-Score (Clamp0.5| ADAPTIVE (Raw)  |
| 15    | mouse_vel_mean      | BHS (Mou) | Raw      | Pixels / ms   | Z-Score (vs User)| ADAPTIVE (Raw)  |
| 16    | mouse_vel_std       | BHS (Mou) | Raw      | Pixels / ms   | Z-Score (vs User)| ADAPTIVE (Raw)  |
| 17    | mouse_straight_mean | BHS (Mou) | Raw      | Ratio [0, 1]  | Z-Score (vs User)| ADAPTIVE (Raw)  |
| 18    | movement_count      | BHS (Mou) | Raw (Vol)| Count         | Z-Score (Clamp0.5| ADAPTIVE (Raw)  |
| 19    | dwell_count         | BHS (Key) | Raw (Vol)| Count         | Z-Score (Clamp0.5| ADAPTIVE (Raw)  |
| 20    | flight_count        | BHS (Key) | Raw (Vol)| Count         | Z-Score (Clamp0.5| ADAPTIVE (Raw)  |
| 21    | bhs_manhattan       | BHS Comp  | Derived  | L1 Distance   | Ephemeral Sum    | NON-ADAPTIVE    |
| 22    | bhs_euclidean       | BHS Comp  | Derived  | L2 Distance   | Ephemeral Norm   | NON-ADAPTIVE    |
| 23    | cpu_temperature     | BDS (Tel) | Raw      | Celsius (°C)  | Z-Score (vs Dev) | ADAPTIVE (Raw)  |
| 24    | cpu_usage           | BDS (Tel) | Raw      | Percent [0,100| Z-Score (vs Dev) | ADAPTIVE (Raw)  |
| 25    | cpu_load            | BDS (Tel) | Raw      | Load [0, N]    | Z-Score (vs Dev) | ADAPTIVE (Raw)  |
| 26    | memory_usage        | BDS (Tel) | Raw      | Percent [0,100| Z-Score (vs Dev) | ADAPTIVE (Raw)  |
| 27    | battery_level       | BDS (Tel) | Raw      | Percent [0,100| Z-Score (vs Dev) | ADAPTIVE (Raw)  |
| 28    | cpu_power           | BDS (Tel) | Raw      | Watts (W)      | Z-Score (vs Dev) | ADAPTIVE (Raw)  |
| 29    | bds_manhattan       | BDS Comp  | Derived  | L1 Distance   | Ephemeral Sum    | NON-ADAPTIVE    |
| 30    | bds_euclidean       | BDS Comp  | Derived  | L2 Distance   | Ephemeral Norm   | NON-ADAPTIVE    |
+-------+---------------------+-----------+----------+---------------+------------------+-----------------+
```

### 2.1 Derived Distance Metrics Calculation
Derived metrics are calculated strictly in memory at inference time from the standardized deviation scores:
$$\text{bhs\_manhattan} = \sum_{i=0}^{20} |z_i|, \quad \text{bhs\_euclidean} = \sqrt{\sum_{i=0}^{20} z_i^2}$$
$$\text{bds\_manhattan} = \sum_{j=23}^{28} |z_j|, \quad \text{bds\_euclidean} = \sqrt{\sum_{j=23}^{28} z_j^2}$$

### 2.2 Missing Sensor Semantics (ADR-08 Conservative Baseline Prior Penalty)
In `backend/app/verification/bds_service.py:93, 103`, unmeasured, unavailable, or virtualized hardware sensors receive:
$$z_j = 1.0 \quad (\text{Conservative Baseline Prior Penalty Sentinel})$$
*Semantic Definition*: $Z=1.0$ is NOT "risk-free". It corresponds to the 84th percentile of deviations ($1\sigma$). It adds a measured conservative penalty ($1.0$ to Manhattan distance and $1.0$ to squared Euclidean sum) without triggering an immediate catastrophic fraud rejection.

---

## 3. Mathematical Specification: Weighted Statistical Accumulator

Profile updates calculate statistics across observations $x_j$ with positive observation weights $w_j$ per feature $i \in \{0, \dots, 26\}$.

### 3.1 Formal Weighted Accumulation Equations
For a set of observations with weights $w_j > 0$:
$$W = \sum_j w_j, \quad W_2 = \sum_j w_j^2$$
$$\mu_w = \frac{\sum_j w_j x_j}{W}$$
$$M_{2,w} = \sum_j w_j (x_j - \mu_w)^2$$

The unbiased weighted sample variance under independent observations is:
$$s_w^2 = \frac{M_{2,w}}{W - \frac{W_2}{W}} \quad \left(\text{where } W - \frac{W_2}{W} > 0\right)$$

The effective sample size is:
$$n_{\text{eff}} = \frac{W^2}{W_2}$$

### 3.2 Online Update and Group Merge Equations
When merging baseline group A with candidate batch B:
$$W = W_A + W_B, \quad W_2 = W_{2,A} + W_{2,B}$$
$$\delta = \mu_B - \mu_A$$
$$\mu = \mu_A + \delta \frac{W_B}{W}$$
$$M_{2,w} = M_{2,w,A} + M_{2,w,B} + \delta^2 \frac{W_A W_B}{W}$$

### 3.3 Separation of Raw Accumulators from Inference Variance (ADR-015)
To preserve mathematical consistency across future merges:
1. **Raw Accumulators**: Stored in `adaptive_profiles` as exact moments ($W_i, W_{2,i}, \mu_{w,i}, M_{2,w,i}$) and are NEVER modified by clipping.
2. **Inference Variance Projection**: Derived empirical variance $s_{w,i}^2$ is projected to the active inference parameter vector with regularized floors and ceilings:
   $$\sigma_{\text{infer}, i}^2 = \min\left(\sigma_{\max, i}^2, \; \max\left(\sigma_{\min, i}^2, \; s_{w,i}^2\right)\right)$$
3. Inference-time variance bounding does NOT feed back into the accumulated raw moments.

### 3.4 Conservative Initial Evidence Policy (ADR-006)
- **Tier 2A Evidence**: Assigned weight $w_j = 1.0$. Forms the sole basis for active profile adaptation.
- **Tier 2B Evidence**: In the initial production baseline, Tier 2B evidence is strictly **monitoring-only** ($w_j = 0.0$ in active Welford merge). It contributes to drift monitoring and statistical reporting but does NOT shift profile means.
- *Future Evolution*: Any weighted Tier 2B update policy ($w = 0.10$) is classified as an experimental disabled policy requiring separate committee approval.

---

## 4. Multi-Tier Statistical Drift Gating & Mathematical Calibration

### 4.1 Tier 1: Diagonal Standardized RMS Displacement ($D_{\text{RMS}}$)
The displacement between the proposed mean vector $\mu_{\text{prop}}$ and the active baseline $(\mu_{\text{base}}, \sigma_{\text{base}})$ is evaluated across the $d$ eligible observed features:
$$D_{\text{RMS}} = \sqrt{\frac{1}{d} \sum_{i=1}^d \left(\frac{\mu_{\text{prop}, i} - \mu_{\text{base}, i}}{\sigma_{\text{base}, i}}\right)^2} \quad (\text{where } d \le 27)$$

- **Terminology**: Explicitly designated as a **Diagonal Standardized RMS Distance** (NOT Mahalanobis distance, since covariance is diagonal).
- **Engineering Threshold**:
  $$D_{\text{RMS}} \le 0.40 \quad (\text{Proposed Engineering Threshold})$$
- **Calibration & Validation Protocol**:
  The 0.40 threshold must be empirically validated across an 8-scenario test suite prior to production cutover:
  1. Stable legitimate typing.
  2. Gradual legitimate behavioral change.
  3. Abrupt legitimate behavioral change (e.g. hand fatigue).
  4. Malicious gradual drift ("slow boiling frog" attack).
  5. Localized single-feature drift.
  6. Correlated multi-feature drift.
  7. Missing sensor telemetry.
  8. Device replacement or OS configuration update.

### 4.2 Tier 2: Cumulative Lifetime Drift ($D_{\text{life}}$) and Rolling 12-Month Drift ($D_{12\text{m}}$)
$$D_{\text{life, RMS}} = \sqrt{\frac{1}{d} \sum_{i=1}^d \left(\frac{\mu_{\text{prop}, i} - \mu_{\text{genesis}, i}}{\sigma_{\text{genesis}, i}}\right)^2} \le 1.50$$
$$D_{12\text{m, RMS}} = \sqrt{\frac{1}{d} \sum_{i=1}^d \left(\frac{\mu_{\text{prop}, i} - \mu_{12\text{m}, i}}{\sigma_{12\text{m}, i}}\right)^2} \le 1.00$$

### 4.3 Feature-Level Drift Gating: Benjamini-Hochberg Procedure
For each feature $i \in \{1, \dots, d\}$, a two-sample Z-test evaluates the null hypothesis of equal means:
$$H_0: \mu_{\text{prop}, i} = \mu_{\text{base}, i} \quad \text{vs} \quad H_1: \mu_{\text{prop}, i} \ne \mu_{\text{base}, i}$$
$$Z_i = \frac{\mu_{\text{prop}, i} - \mu_{\text{base}, i}}{\sqrt{\frac{\sigma_{\text{base}, i}^2}{n_{\text{eff, base}, i}} + \frac{s_{B, i}^2}{n_{\text{eff, batch}, i}}}}$$

Two-sided p-values $P_i = 2(1 - \Phi(|Z_i|))$ are ranked in ascending order $P_{(1)} \le P_{(2)} \le \dots \le P_{(d)}$. The Benjamini-Hochberg procedure controls the False Discovery Rate (FDR) at $q = 0.10$:
$$P_{(k)} \le \frac{k}{d} \times 0.10$$
*Statistical Definition*: Benjamini-Hochberg controls FDR under positive regression dependency; it does NOT guarantee a Family-Wise Error Rate (FWER) of 10%. As an independent engineering policy, if more than 3 individual features show statistically significant drift despite $D_{\text{RMS}} \le 0.40$, the proposal is flagged for supervisor review.

---

## 5. Temporal Model: The Epochal Collection Cycle (ADR-013)

```mermaid
stateDiagram-v2
    [*] --> COLLECTING: Cycle Opened (Day 0)
    COLLECTING --> MATURING: Day 21 Reached (N >= 30, Tier2A >= 10)
    COLLECTING --> COLLECTING: Day 21 Reached (N < 30) -> Cycle Rolled Over (+21d)
    MATURING --> EVALUATING: Day 24 Reached (72h Dispute Window Elapsed)
    EVALUATING --> PROPOSED: Welford Merge & Gating Passed
    EVALUATING --> REJECTED: Drift / Quality Gate Failed
    PROPOSED --> ACTIVE: Maker-Checker Approved & Intent Committed
    PROPOSED --> REJECTED: Maker-Checker Rejected
```

### 5.1 Lifecycle Windows & Evidence Rules
1. **Collection Epoch (21 Calendar Days)**: For each `(user_id, device_identifier)`, an active cycle is tracked in `adaptive_cycles`. Transactions during this 21-day epoch enter `evidence_transactions` in status `COLLECTING`.
2. **Maturation Epoch (72 Hours)**: At Day 21, the cycle closes as a single cohort. All transactions in the closed cycle transition to status `MATURING`. Bank chargebacks, customer fraud disputes, and out-of-band alerts are processed during this window. Disputed transactions are marked `DISPUTED` and excluded.
3. **Evaluation & Tiering (Day 24)**: At Day 24, all undisputed transactions are categorized:
   - **Tier 2A (Strong Positive Identity Evidence)**: Completed transaction-bound Step-Up OTP challenge (`is_step_up_verified == 1`).
   - **Tier 2B (Weak Passive Evidence)**: Passed Gate 1 and ML gates without dispute, but had no Step-Up OTP challenge (monitoring-only).
   - **Eligibility Gate**: A candidate proposal requires at least **10 Tier 2A transactions** and a total of **$\ge 30$ eligible transactions**.
4. **Low-Frequency User Rollover**: If a cycle reaches Day 21 with fewer than 30 samples, the cycle is extended for another 21 days without resetting history.

---

## 6. Complete Database Schema (The 9 Adaptive Tables)

The database schema introduces 9 dedicated tables in Alembic Revision 002:

```sql
-- 1. Adaptive Cycles (Epochal Collection State Machine)
CREATE TABLE adaptive_cycles (
    id VARCHAR(36) PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    device_identifier VARCHAR(64) NOT NULL,
    cycle_number INTEGER NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'COLLECTING', -- COLLECTING, MATURING, EVALUATED, ROLLED_OVER
    started_at TIMESTAMP NOT NULL,
    closes_at TIMESTAMP NOT NULL,                     -- started_at + 21 days
    maturation_due_at TIMESTAMP NOT NULL,             -- closes_at + 72 hours
    sample_count INTEGER NOT NULL DEFAULT 0,
    tier_2a_count INTEGER NOT NULL DEFAULT 0,
    CONSTRAINT uq_user_dev_cycle UNIQUE (user_id, device_identifier, cycle_number)
);

-- 2. Evidence Transactions (Matured Evidence Store with Non-Destructive Exclusion)
CREATE TABLE evidence_transactions (
    id VARCHAR(36) PRIMARY KEY,
    cycle_id VARCHAR(36) NOT NULL REFERENCES adaptive_cycles(id),
    transaction_id INTEGER NOT NULL REFERENCES transactions(id),
    user_id INTEGER NOT NULL REFERENCES users(id),
    device_identifier VARCHAR(64) NOT NULL,
    raw_features_json TEXT NOT NULL,                  -- 27 observed raw features
    evidence_tier VARCHAR(20) NOT NULL,               -- TIER_2A_STEP_UP, TIER_2B_PASSIVE
    status VARCHAR(20) NOT NULL DEFAULT 'COLLECTING', -- COLLECTING, MATURING, ELIGIBLE, EXCLUDED, DISPUTED
    exclusion_reason_code VARCHAR(40),                -- STEP_UP_FAILED, STEP_UP_ABANDONED, FRAUD_DISPUTED
    observed_at TIMESTAMP NOT NULL,
    is_step_up_verified BOOLEAN NOT NULL DEFAULT 0,
    CONSTRAINT uq_evidence_tx UNIQUE (transaction_id)
);

-- 3. Adaptive Profiles (Immutable Version Store with Bivariate Lineage & Raw Moments)
CREATE TABLE adaptive_profiles (
    id VARCHAR(36) PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    device_identifier VARCHAR(64) NOT NULL,
    version INTEGER NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'INACTIVE',    -- ACTIVE, SUPERSEDED, QUARANTINED
    raw_feature_means_json TEXT NOT NULL,             -- 27 raw feature means
    raw_feature_m2_json TEXT NOT NULL,                -- 27 raw second central moments (M2_w)
    raw_feature_w_json TEXT NOT NULL,                 -- 27 sum of weights (W_i)
    raw_feature_w2_json TEXT NOT NULL,                -- 27 sum of squared weights (W2_i)
    inference_variance_json TEXT NOT NULL,            -- 27 regularized inference variances
    effective_sample_count INTEGER NOT NULL DEFAULT 30,
    parent_version_id VARCHAR(36) REFERENCES adaptive_profiles(id),
    profile_signature VARCHAR(128) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    activated_at TIMESTAMP,
    CONSTRAINT uq_user_dev_ver UNIQUE (user_id, device_identifier, version)
);

-- 4. Adaptive Proposals (Maker-Checker Review Queue with Fencing)
CREATE TABLE adaptive_proposals (
    id VARCHAR(36) PRIMARY KEY,
    cycle_id VARCHAR(36) NOT NULL REFERENCES adaptive_cycles(id),
    user_id INTEGER NOT NULL REFERENCES users(id),
    device_identifier VARCHAR(64) NOT NULL,
    base_profile_id VARCHAR(36) NOT NULL REFERENCES adaptive_profiles(id),
    candidate_profile_id VARCHAR(36) NOT NULL REFERENCES adaptive_profiles(id),
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING_APPROVAL', -- PENDING_APPROVAL, APPROVED, REJECTED
    d_rms_displacement FLOAT NOT NULL,
    d_lifetime_displacement FLOAT NOT NULL,
    holdout_frr FLOAT NOT NULL,
    fencing_token INTEGER NOT NULL DEFAULT 0,
    maker_user_id INTEGER NOT NULL REFERENCES users(id),
    maker_signature VARCHAR(128) NOT NULL,
    checker_user_id INTEGER REFERENCES users(id),
    checker_signature VARCHAR(128),
    created_at TIMESTAMP NOT NULL,
    reviewed_at TIMESTAMP
);

-- 5. Proposal Evidence Mapping (Audit Provenance)
CREATE TABLE proposal_evidence_map (
    proposal_id VARCHAR(36) NOT NULL REFERENCES adaptive_proposals(id),
    evidence_id VARCHAR(36) NOT NULL REFERENCES evidence_transactions(id),
    PRIMARY KEY (proposal_id, evidence_id)
);

-- 6. Profile Activation Intent (Durable Intent State Machine)
CREATE TABLE profile_activation_intent (
    activation_id VARCHAR(36) PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    device_identifier VARCHAR(64) NOT NULL,
    candidate_version INTEGER NOT NULL,
    candidate_version_hash VARCHAR(64) NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'PREPARED',    -- PREPARED, COMMITTED_EXTERNAL_CAS, ACTIVE, ABORTED
    fencing_token INTEGER NOT NULL,
    created_at TIMESTAMP NOT NULL,
    committed_at TIMESTAMP
);

-- 7. Quarantine Records (Fine-Grained Modality Isolation)
CREATE TABLE quarantine_records (
    id VARCHAR(36) PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    device_identifier VARCHAR(64) NOT NULL,
    scope VARCHAR(20) NOT NULL,                       -- BHS_ONLY, BDS_ONLY, FULL
    reason VARCHAR(255) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT 1,
    enacted_at TIMESTAMP NOT NULL,
    cleared_at TIMESTAMP,
    cleared_by INTEGER REFERENCES users(id)
);

-- 8. Reconciliation Lease (Single-Host Worker Fencing)
CREATE TABLE reconciliation_lease (
    lease_name VARCHAR(64) PRIMARY KEY,
    holder_instance_id VARCHAR(64) NOT NULL,
    fencing_token INTEGER NOT NULL DEFAULT 1,
    lease_acquired_at TIMESTAMP NOT NULL,
    lease_expires_at TIMESTAMP NOT NULL
);

-- 9. Outbox Events (Transactional Leased Event Bus with Fencing)
CREATE TABLE outbox_events (
    id VARCHAR(36) PRIMARY KEY,
    event_type VARCHAR(64) NOT NULL,
    payload_json TEXT NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING',     -- PENDING, CLAIMED, PROCESSED, FAILED
    fencing_token INTEGER NOT NULL DEFAULT 0,
    claimed_by_instance_id VARCHAR(64),
    claimed_at TIMESTAMP,
    retry_count INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL,
    processed_at TIMESTAMP
);
```

---

## 7. Single-Host Leased Worker & Durable Activation Protocol

### 7.1 Single-Host Leased Worker (ADR-003, ADR-014)
- **Deployment Topology**: Single-host local background worker coordinating local threads/processes.
- **Lease Acquisition**: Worker acquires `reconciliation_lease` with a 30-second TTL and increments `fencing_token`.
- **Event-Level Fencing**: Every database update by a worker enforces conditional SQL matching:
  ```sql
  UPDATE outbox_events 
  SET status = 'PROCESSED', processed_at = :now
  WHERE id = :id AND fencing_token = :current_token;
  ```
  If row count is 0, the worker detects that its lease expired and safely aborts.

### 7.2 Durable Activation Intent + External CAS + Reconciliation Protocol
```mermaid
sequenceDiagram
    participant Worker as Leased Worker
    participant DB as SQLite (IntentSession FULL sync)
    participant CAS as Trust Anchor (CAS / KMS)
    participant Gateway as Runtime Gateway Cache
    
    Worker->>DB: 1. INSERT Intent (status='PREPARED', fencing_token)
    Worker->>CAS: 2. Write Generation Anchor (CAS Conditional Write)
    alt CAS Success
        Worker->>DB: 3. UPDATE Intent status='COMMITTED_EXTERNAL_CAS'
        Worker->>DB: 4. UPDATE adaptive_profiles SET status='ACTIVE'
        Worker->>Gateway: 5. Evict Local Profile Cache
    else Host Crash Before Step 3
        Note over Worker,CAS: On reboot, Startup Reconciler queries CAS
        Worker->>CAS: Check Anchored Generation Hash
        Worker->>DB: Match detected: UPDATE Intent status='COMMITTED' & ACTIVATE
    end
```

### 7.3 Failure Matrix Across Activation Transitions

| Failure Transition | Durable State Before Crash | External CAS State | Startup Reconciliation Action | Final Result |
|---|---|---|---|---|
| **Crash 1**: Before Step 2 | `PREPARED` in SQLite | Previous Generation Active | Reconciler checks CAS; generation unchanged; marks Intent `ABORTED`. | Clean abort; active profile remains uncorrupted. |
| **Crash 2**: After Step 2, Before Step 3 | `PREPARED` in SQLite | New Generation Committed in CAS | Reconciler detects CAS has new hash; commits SQLite Intent $\rightarrow$ sets profile `ACTIVE`. | Automatic recovery; state synchronized. |
| **Crash 3**: After Step 3, Before Step 4 | `COMMITTED_EXTERNAL_CAS` | New Generation Committed in CAS | Reconciler finds `COMMITTED_EXTERNAL_CAS`; finishes setting profile `ACTIVE`. | Profile activation completed cleanly. |
| **Crash 4**: CAS Conflict / Stale Worker | `PREPARED` in SQLite | Conflicting Generation in CAS | CAS conditional write fails; worker marks Intent `ABORTED_CONFLICT`. | Stale worker rejected; zero state corruption. |

---

## 8. Administrative REST API Contracts & RBAC (ADR-010)

Object-level authorization is enforced across all administrative endpoints from Day 1:

| Method | Path | Required Role | Purpose |
|---|---|---|---|
| `GET` | `/api/v1/adaptive/proposals` | `ROLE_SECOPS_MAKER` / `CHECKER` | Paginated proposals list (tenant/device filtered) |
| `GET` | `/api/v1/adaptive/proposals/{id}` | `ROLE_SECOPS_MAKER` / `CHECKER` | Proposal diffs, metrics & holdout scores |
| `POST` | `/api/v1/adaptive/proposals/{id}/approve` | `ROLE_SECOPS_CHECKER` | Maker-Checker approval with Ed25519 signature |
| `POST` | `/api/v1/adaptive/proposals/{id}/reject` | `ROLE_SECOPS_CHECKER` | Rejection with machine-readable reason code |
| `GET` | `/api/v1/adaptive/profiles/{u}/{d}/active` | `ROLE_SECOPS_MAKER` / `CHECKER` | Active profile inspection |
| `GET` | `/api/v1/adaptive/profiles/{u}/{d}/history` | `ROLE_AUDITOR` | Immutable version lineage DAG |
| `POST` | `/api/v1/adaptive/quarantine/enact` | `ROLE_SECOPS_MAKER` | Scoped quarantine creation |
| `POST` | `/api/v1/adaptive/quarantine/clear` | `ROLE_SECOPS_CHECKER` | Dual-authorized quarantine clearance |

### 8.1 Approval Contract (`POST /api/v1/adaptive/proposals/{id}/approve`)
- **Headers**: `Authorization: Bearer <JWT>`, `Idempotency-Key: <UUID>`
- **Request Body**:
  ```json
  {
    "checker_signature": "hex-encoded-ed25519-signature",
    "timestamp": "2026-11-17T05:00:00Z"
  }
  ```
- **Server Enforcement**:
  - The server strictly derives `current_user.id` from authenticated JWT session.
  - Enforces `proposal.maker_user_id != current_user.id` (HTTP 403 Forbidden).
  - Validates `checker_signature` against the reviewer's enrolled public key over the **RFC 8785 canonical JSON** representation of the proposal diff.

### 8.2 Operational Service Level Objectives (SLOs)
- **API Availability**: $\ge 99.9\%$ monthly uptime (error budget: 43.8 minutes/month). Claims of 100% availability are rejected.
- **Verification Latency SLA**: $p95 \le 35\text{ ms}$, $p99 \le 50\text{ ms}$ under sustained load of 50 concurrent transactions. Measured from HTTP request arrival to response return on reference quad-core host.

---

## 9. Legacy EWMA Containment & Transaction Integrity

### 9.1 Containment Plan for Legacy EWMA (Phase 0B)
1. In `backend/app/api/verification.py:602-608`, comment out or feature-flag `profile_governance_service.request_bhs_update()`.
2. In `backend/app/services/profile_service.py:96-104`, deprecate `adaptively_update_bhs_profile()`.
3. Verify that normal banking settlement in `banking_service.execute_settlement()` operates completely independently of profile updates.

### 9.2 Banking Ledger Invariant
- Ledger debits occur strictly within an ACID transaction upon `tx.status == "APPROVED"`.
- Transactions resulting in `REJECTED`, `TECHNICAL_FAILURE`, or uncompleted `STEP_UP_REQUIRED` NEVER debit balances.

---

## 10. Phased Implementation Roadmap & Reconciled Resources

### 10.1 Authoritative Resource Allocation (ADR-012)
- **Staffing Model**: Core multidisciplinary university project team of **4 to 5 Student Engineers / Researchers** working part-time (~20–25 hours/week per student).
- **Total Development Effort**: **1,480 Person-Hours**.
- **Elapsed Calendar Timeline**: **20.4 Calendar Weeks** (143 calendar days).
- **Phase 2 Scheduler Dependency**: Phase 2 evidence ingestion is implemented as a passive hook in `/verify`. Background leased workers are introduced in Phase 5. Phase 2 tests execute via CLI/test fixtures.

```
+---------------------------------------------------------------------------------------------------------+
|                                    11-PHASE IMPLEMENTATION ROADMAP                                      |
+-------+---------------------------------------------+--------------------+------------------+-----------+
| Phase | Title / Objective                           | Primary Deliverable| Calendar Span    | Status    |
+-------+---------------------------------------------+--------------------+------------------+-----------+
| 0A    | Controlled Read-Only Audit & Reconciliation | Audit Reports, ADRs| Week 0 (Done)    | COMPLETED |
| 0B    | Environment, Lockfiles & Alembic Baseline   | requirements.lock  | Week 1 (40 hrs)  | READY     |
| 1     | Database Migrations (The 9 Adaptive Tables) | Alembic Rev 002    | Week 2 (80 hrs)  | BLOCKED   |
| 2     | Evidence Ingestion & Maturation Pipeline    | Ingestion Engine   | Week 3-4 (120 h) | BLOCKED   |
| 3     | Weighted Welford & Multi-Tier Drift Gates   | Accumulator Module | Week 5-6 (160 h) | BLOCKED   |
| 4     | Maker-Checker Governance & Signing API      | Dual Auth Router   | Week 7-8 (120 h) | BLOCKED   |
| 5     | Durable Intent CAS & Leased Outbox Worker   | Background Worker  | Week 9-10 (140 h)| BLOCKED   |
| 6     | Scoped Quarantine & Forward Rollback Engine | Rollback DAG Engine| Week 11 (100 h)  | BLOCKED   |
| 7     | Administrative REST APIs & SLA Benchmarks   | Adaptive API Router| Week 12 (160 h)  | BLOCKED   |
| 8     | Decoupled MLOps Retraining & GroupKFold     | Model Registry     | Week 13-14(160 h)| BLOCKED   |
| 9     | 45-Day Shadow Soak & Operational Validation | Shadow Soak Report | Weeks 15-18(240h)| BLOCKED   |
| 10    | Production Cutover & Phased Canary Rollout  | Final Deployment   | Weeks 19-20(80 h)| BLOCKED   |
+-------+---------------------------------------------+--------------------+------------------+-----------+
| TOTAL | Multidisciplinary University Project Team   | 1,480 Person-Hours | 20.4 Elapsed Wks |           |
+-------+---------------------------------------------+--------------------+------------------+-----------+
```

---

*End of Adaptive Profile Implementation Execution Plan v1.4.3.*
