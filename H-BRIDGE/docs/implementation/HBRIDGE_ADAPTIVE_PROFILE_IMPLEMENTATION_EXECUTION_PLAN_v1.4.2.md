# H-BRIDGE — Adaptive Profile Implementation Execution Plan v1.4.2
## Reconciled Technical Specification & Phased Engineering Roadmap
### Document Reference: HBRIDGE-IMPL-PLAN-v1.4.2

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Document Version** | 1.4.2 (Independent Senior Engineering Review Baseline) |
| **Release Date** | 2026-11-17 |
| **Auditing Body** | Independent Senior Engineering Review Committee |
| **Status** | **PLANNING DOCUMENT — READY FOR COMMITTEE REVIEW** |
| **Previous Version** | v1.4.1 (docs/implementation/HBRIDGE_ADAPTIVE_PROFILE_IMPLEMENTATION_EXECUTION_PLAN_v1.4.1.md) |
| **Implementation Verdict**| **Phase 0A Approved; Phase 0B and Phases 1–10 Blocked Pending Committee ADR Sign-Off** |

---

## 1. Executive Summary & Document Authority

This document defines the authoritative engineering specification for implementing the adaptive behavioral profile system in H-BRIDGE. 

It synthesizes the primary research of the **Graduation Project Report**, incorporates the **Phase 0A Reconciled Audit Report (v1.1.0)**, codifies the **15 Architecture Decision Records (ADRs v1.0.1)**, and eliminates all historical technical, mathematical, and scheduling contradictions from earlier drafts.

### 1.1 Core Engineering Invariants
1. **Inference Contract Preservation (ADR-001)**: The hybrid inference vector is frozen at **31 dimensions** (23 BHS + 8 BDS), preserving full compatibility with active champion model `hbridge_fusion_v2.joblib` (`fusion_service_v2.py`) and baseline comparator `hbridge_fusion_champion.joblib`.
2. **Raw vs Derived Metric Separation (ADR-002)**: The adaptive profile database maintains statistical parameters exclusively for the **27 raw features** (21 BHS + 6 BDS). The 4 distance metrics are calculated ephemerally during inference and are never adapted directly.
3. **Two-Tier Evidence Hierarchy & Non-Circular Evidence (ADR-006)**: A behavioral model must never prove its own training labels. Transactions are categorized into **Tier 2A (Strong Positive Identity Evidence)**, which requires verified Step-Up OTP authentication, and **Tier 2B (Weak Passive Evidence)**, which requires no disputes but cannot independently shift profile means.
4. **Epochal Cycle-Based Scheduling (ADR-013)**: Fixed 21-day collection cycles closed as a single cohort, followed by a separate 72-hour maturation/dispute window, eliminating the flawed sliding-window formula (`observed_at + 21d + 72h`).
5. **Bivariate Statistical Lineage & Forward Rollback (ADR-011)**: Both feature means ($\mu$) and variances ($\sigma^2$) are tracked in lineage graphs. Rollbacks generate an immutable new forward version ($V_{\text{rollback}} = V_{\text{current}} + 1$) restoring both clean mean and clean variance from a verified clean ancestor.
6. **Maker-Checker Segregation of Duties (ADR-010)**: Reviewer identities are strictly derived by the server from authenticated JWT sessions (`proposal.maker_id != current_user.id`), eliminating caller-supplied actor spoofing.
7. **Single-Host Interprocess Worker with Event-Level Fencing (ADR-003, ADR-014)**: Workers operate on a single host via SQLite WAL with monotonic fencing tokens and conditional SQL updates.
8. **Mathematical Precision in Drift Thresholds (ADR-015)**: The displacement threshold is defined as Root-Mean-Square displacement ($D_{\text{RMS}} \le 0.40$), preventing the 100% false rejection rate caused by the earlier raw Euclidean norm formula.
9. **Decoupled Local Adaptation vs Global MLOps (ADR-009)**: Local per-user profile adaptation (every 21 days + 72 hours) is strictly decoupled from quarterly global model retraining using `GroupKFold`.
10. **Reconciled Academic Staffing (ADR-012)**: Reconciles staffing to a realistic university team of 4–5 student engineers executing 1,480 development person-hours across 16–20 calendar weeks.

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
*Semantic Correction*: $Z=1.0$ is NOT "zero risk" or "risk-free". It corresponds to the 84th percentile of typical deviations ($1\sigma$). It adds a measured conservative penalty ($1.0$ to Manhattan distance and $1.0$ to squared Euclidean sum) without triggering an immediate catastrophic fraud rejection.

---

## 3. Mathematical Specification: Parallel Weighted Welford Accumulator

Profile updating merges the baseline profile with the matured evidence batch using the **Parallel Weighted Welford Algorithm** ($ddof = 1$ sample variance). Because individual feature availability may vary, all calculations are evaluated **per-feature $i \in \{0, \dots, 26\}$**.

### 3.1 Per-Feature Aggregation Equations
Given:
- Baseline profile: baseline sample count $n_{A,i} \ge 30$, baseline mean $\mu_{A,i}$, sum of squared differences $M_{2,A,i} = (n_{A,i} - 1) \sigma_{A,i}^2$.
- Matured evidence batch: observed sample count $n_{B,i} \ge 30$, batch sample mean $\mu_{B,i}$, sum of squared differences $M_{2,B,i} = (n_{B,i} - 1) \sigma_{B,i}^2$.

The merged sample count is:
$$n_{AB,i} = n_{A,i} + n_{B,i}$$

The merged mean is:
$$\mu_{AB,i} = \mu_{A,i} + \frac{n_{B,i}}{n_{AB,i}} (\mu_{B,i} - \mu_{A,i})$$

The merged second central moment is:
$$M_{2,AB,i} = M_{2,A,i} + M_{2,B,i} + \frac{n_{A,i} n_{B,i}}{n_{AB,i}} (\mu_{B,i} - \mu_{A,i})^2$$

The merged sample variance is:
$$\sigma_{AB,i}^2 = \frac{M_{2,AB,i}}{n_{AB,i} - 1}$$

### 3.2 Variance Safety Floors, Ceilings & Sufficient Statistics Adjustment (ADR-015)
To prevent numerical collapse or runaway variance inflation, every feature variance is bounded:
$$\sigma_{\text{final}, i}^2 = \min\left(\sigma_{\max, i}^2, \; \max\left(\sigma_{\min, i}^2, \; \sigma_{AB, i}^2\right)\right)$$

*Mathematical Consistency Invariant*: Whenever variance is clipped ($\sigma_{\text{final}, i}^2 \ne \sigma_{AB, i}^2$), the stored second central moment $M_2$ MUST be deterministically adjusted before database persistence:
$$M_{2,\text{final}, i} = (n_{AB, i} - 1) \times \sigma_{\text{final}, i}^2$$
This ensures that stored sufficient statistics $(\mu_i, M_{2,i}, n_i)$ remain strictly consistent for future Welford merges.

---

## 4. Multi-Tier Statistical Drift Gating & Mathematical Calibration

### 4.1 Tier 1: Per-Cycle Update Displacement ($D_{\text{RMS}}$)
The displacement between the proposed mean vector $\mu_{\text{prop}}$ and the active baseline $(\mu_{\text{base}}, \sigma_{\text{base}})$ is evaluated as the **Root-Mean-Square (RMS) Standardized Displacement**:
$$D_{\text{RMS}} = \sqrt{\frac{1}{27} \sum_{i=0}^{26} \left(\frac{\mu_{\text{prop}, i} - \mu_{\text{base}, i}}{\sigma_{\text{base}, i}}\right)^2}$$

- **Mathematical Derivation & Threshold Constraint**:
  Under the null hypothesis of zero true behavioral shift with $n_{\text{base}} = 30$ and $n_{\text{batch}} = 30$, each standardized difference has variance $\frac{1}{30} + \frac{1}{30} = 0.0667$. The expected total Euclidean norm is $\mathbb{E}[D_{\text{total}}] \approx \sqrt{27 \times 0.0667} \approx 1.34$.
  - **Threshold**:
    $$D_{\text{RMS}} \le 0.40 \quad (\text{Equivalent to Total Euclidean Displacement } D_{\text{total}} \le 2.08)$$
  - *Correction*: Setting a raw Euclidean threshold of $0.40$ on the sum of 27 features would cause a 100% false rejection rate. $D_{\text{RMS}} \le 0.40$ properly bounds the average per-feature shift while permitting normal estimation variance.

### 4.2 Tier 2: Cumulative Lifetime Drift ($D_{\text{life}}$) and Rolling 12-Month Drift ($D_{12\text{m}}$)
$$D_{\text{life, RMS}} = \sqrt{\frac{1}{27} \sum_{i=0}^{26} \left(\frac{\mu_{\text{prop}, i} - \mu_{\text{genesis}, i}}{\sigma_{\text{genesis}, i}}\right)^2} \le 1.50$$
$$D_{12\text{m, RMS}} = \sqrt{\frac{1}{27} \sum_{i=0}^{26} \left(\frac{\mu_{\text{prop}, i} - \mu_{12\text{m}, i}}{\sigma_{12\text{m}, i}}\right)^2} \le 1.00$$

### 4.3 Multiple-Testing Correction: Benjamini-Hochberg Procedure
Individual feature Z-test p-values across the 27 features are evaluated to detect localized anomalies while controlling the False Discovery Rate (FDR) at $q = 0.10$:
$$P_{(k)} \le \frac{k}{27} \times 0.10$$
*Statistical Reality*: The Benjamini-Hochberg procedure controls FDR under positive regression dependency; it does NOT guarantee a Family-Wise Error Rate (FWER) of 10%. If more than 3 individual features show statistically significant drift despite $D_{\text{RMS}} \le 0.40$, the proposal is flagged for supervisor review.

---

## 5. Temporal Model: The Epochal Collection Cycle (ADR-013)

```mermaid
stateDiagram-v2
    [*] --> COLLECTING: Cycle Opened (Day 0)
    COLLECTING --> MATURING: Day 21 Reached (N >= 30)
    COLLECTING --> COLLECTING: Day 21 Reached (N < 30) -> Cycle Rolled Over (+21d)
    MATURING --> EVALUATING: Day 24 Reached (72h Dispute Window Elapsed)
    EVALUATING --> PROPOSED: Welford Merge & Gating Passed
    EVALUATING --> REJECTED: Drift / Quality Gate Failed
    PROPOSED --> ACTIVE: Maker-Checker Approved & Intent Committed
    PROPOSED --> REJECTED: Maker-Checker Rejected
```

### 5.1 Lifecycle Windows
1. **Collection Epoch (21 Calendar Days)**: For each `(user_id, device_identifier)`, an active cycle is tracked in `adaptive_cycles`. Transactions during this 21-day epoch enter `evidence_transactions` in status `COLLECTING`.
2. **Maturation Epoch (72 Hours)**: At Day 21, the cycle closes as a coherent batch. All transactions in the closed cycle transition to status `MATURING`. Bank chargebacks, customer fraud disputes, and out-of-band alerts are processed during this window. Disputed transactions are marked `DISPUTED` and permanently excluded.
3. **Evaluation & Tiering (Day 24)**: At Day 24, all undisputed transactions are categorized:
   - **Tier 2A (Strong Positive Identity Evidence)**: Completed transaction-bound Step-Up OTP challenge (`is_step_up_verified == 1`).
   - **Tier 2B (Weak Passive Evidence)**: Passed Gate 1 and ML gates without dispute, but had no Step-Up OTP challenge.
   - **Gating Rule**: A candidate proposal requires at least **10 Tier 2A transactions** and a total of **$\ge 30$ eligible transactions**. Tier 2B transactions are assigned a discounted variance weight ($w = 0.10$).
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

-- 2. Evidence Transactions (Matured Evidence Store)
CREATE TABLE evidence_transactions (
    id VARCHAR(36) PRIMARY KEY,
    cycle_id VARCHAR(36) NOT NULL REFERENCES adaptive_cycles(id),
    transaction_id INTEGER NOT NULL REFERENCES transactions(id),
    user_id INTEGER NOT NULL REFERENCES users(id),
    device_identifier VARCHAR(64) NOT NULL,
    raw_features_json TEXT NOT NULL,                  -- 27 observed raw features
    evidence_tier VARCHAR(20) NOT NULL,               -- TIER_2A_STEP_UP, TIER_2B_PASSIVE
    status VARCHAR(20) NOT NULL DEFAULT 'COLLECTING', -- COLLECTING, MATURING, ELIGIBLE, INGESTED, DISPUTED
    observed_at TIMESTAMP NOT NULL,
    is_step_up_verified BOOLEAN NOT NULL DEFAULT 0,
    CONSTRAINT uq_evidence_tx UNIQUE (transaction_id)
);

-- 3. Adaptive Profiles (Immutable Version Store with Bivariate Lineage)
CREATE TABLE adaptive_profiles (
    id VARCHAR(36) PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    device_identifier VARCHAR(64) NOT NULL,
    version INTEGER NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'INACTIVE',    -- ACTIVE, SUPERSEDED, QUARANTINED
    raw_feature_means_json TEXT NOT NULL,             -- 27 raw feature means
    raw_feature_vars_json TEXT NOT NULL,              -- 27 raw feature variances
    raw_feature_m2_json TEXT NOT NULL,                -- 27 raw second central moments (M2)
    per_feature_sample_counts_json TEXT NOT NULL,     -- 27 per-feature counts (n_i)
    effective_sample_count INTEGER NOT NULL DEFAULT 30,
    parent_version_id VARCHAR(36) REFERENCES adaptive_profiles(id),
    profile_signature VARCHAR(128) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    activated_at TIMESTAMP,
    CONSTRAINT uq_user_dev_ver UNIQUE (user_id, device_identifier, version)
);

-- 4. Adaptive Proposals (Maker-Checker Review Queue)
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

-- 6. Profile Activation Intent (Durable State Machine)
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

-- 9. Outbox Events (Transactional Leased Event Bus)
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

## 7. Single-Host Leased Worker & Crash-Safe Activation Protocol

### 7.1 Single-Host Leased Worker (ADR-003, ADR-014)
- **Deployment**: Local in-process background thread within FastAPI or separate local Python worker on the same host.
- **Concurrency Control**: Acquires exclusive lease in `reconciliation_lease` with a 30-second TTL and increments `fencing_token`.
- **Event-Level Fencing**:
  ```sql
  UPDATE outbox_events 
  SET status = 'PROCESSED', processed_at = :now
  WHERE id = :id AND fencing_token = :current_token;
  ```
  If row count is 0, the worker detects lease loss and aborts without side effects.

### 7.2 Recoverable Activation Intent Protocol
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

---

## 8. Administrative REST API Contracts & RBAC (ADR-010)

### 8.1 Administrative Routes

| Method | Path | Role Required | Purpose |
|---|---|---|---|
| `GET` | `/api/v1/adaptive/proposals` | `ROLE_SECOPS_MAKER` / `CHECKER` | Paginated proposals list |
| `GET` | `/api/v1/adaptive/proposals/{id}` | `ROLE_SECOPS_MAKER` / `CHECKER` | Proposal diffs, metrics & holdout |
| `POST` | `/api/v1/adaptive/proposals/{id}/approve` | `ROLE_SECOPS_CHECKER` | Maker-Checker approval |
| `POST` | `/api/v1/adaptive/proposals/{id}/reject` | `ROLE_SECOPS_CHECKER` | Rejection with reason code |
| `GET` | `/api/v1/adaptive/profiles/{u}/{d}/active` | `ROLE_SECOPS_MAKER` / `CHECKER` | Active profile inspection |
| `GET` | `/api/v1/adaptive/profiles/{u}/{d}/history` | `ROLE_AUDITOR` | Immutable version lineage |
| `POST` | `/api/v1/adaptive/quarantine/enact` | `ROLE_SECOPS_MAKER` | Scoped quarantine creation |
| `POST` | `/api/v1/adaptive/quarantine/clear` | `ROLE_SECOPS_CHECKER` | Dual-authorized quarantine clearance |

### 8.2 Approval Contract (`POST /api/v1/adaptive/proposals/{id}/approve`)
- **Headers**: `Authorization: Bearer <JWT>`, `Idempotency-Key: <UUID>`
- **Request Body**:
  ```json
  {
    "checker_signature": "hex-encoded-ed25519-signature",
    "timestamp": "2026-11-17T04:00:00Z"
  }
  ```
- **Server Enforcement**:
  - The server extracts `current_user.id` from JWT session.
  - Rejects if `proposal.maker_user_id == current_user.id` (HTTP 403 Forbidden).
  - Validates `checker_signature` against the reviewer's enrolled public key over the RFC 8785 canonical JSON of the proposal.

---

## 9. Statistical Certification & Testing Strategy

### 9.1 Dual-Track Certification Strategy
1. **Academic Interim Certification (Track A)**:
   - Evaluated strictly against the repository cohort ($N=88$ distinct subjects).
   - Exact one-sided Clopper-Pearson 95% upper limit with 0 errors:
     $$U_{95} = 1 - 0.05^{1/88} \approx 3.35\%$$
   - Required for university thesis examination.
2. **Commercial Compliance Target (Track B)**:
   - Requires external data collection of 212 additional distinct subjects ($N=300$).
   - Target Clopper-Pearson bound:
     $$U_{95} = 1 - 0.05^{1/300} \approx 0.994\% < 1.0\%$$
   - Deferred to post-defense commercial production certification.

### 9.2 Test Suite Matrix (59 Test Cases Across 8 Suites)
- `tests/unit/test_migrations.py` (8 tests): Table creation, foreign keys, rollback.
- `tests/unit/test_welford.py` (10 tests): Per-feature sample counts, sufficient statistics adjustment, floors, ceilings.
- `tests/unit/test_evidence.py` (8 tests): Cycle closure, 72-hour dispute window, Tier 2A vs Tier 2B eligibility.
- `tests/unit/test_proposals.py` (7 tests): $D_{\text{RMS}}$ threshold, $D_{\text{life}}$, Benjamini-Hochberg FDR.
- `tests/unit/test_maker_checker.py` (6 tests): Server-derived identities, signature verification, segregation of duties.
- `tests/integration/test_activation_intent.py` (8 tests): Durable intent, CAS state machine, crash reconciliation.
- `tests/unit/test_quarantine.py` (6 tests): Scoped quarantine, mandatory step-up OTP gating, forward rollback.
- `tests/integration/test_adaptive_api.py` (6 tests): Pagination, IDOR protection, latency SLA benchmarks.

---

## 10. Phased Implementation Roadmap & Reconciled Resources

### 10.1 Authoritative Resource Allocation (ADR-012)
- **Staffing Model**: Core multidisciplinary team of **4 to 5 Student Engineers / Researchers** working part-time (~20–25 hours/week per student).
- **Total Development Effort**: **1,480 Person-Hours**.
- **Elapsed Calendar Timeline**: **20.0 Calendar Weeks** (including the 45-day shadow soak).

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
| 3     | Parallel Welford & Multi-Tier Drift Gates   | Accumulator Module | Week 5-6 (160 h) | BLOCKED   |
| 4     | Maker-Checker Governance & Signing API      | Dual Auth Router   | Week 7-8 (120 h) | BLOCKED   |
| 5     | Durable Intent 2PC & Leased Outbox Worker   | Background Worker  | Week 9-10 (140 h)| BLOCKED   |
| 6     | Scoped Quarantine & Forward Rollback Engine | Rollback DAG Engine| Week 11 (100 h)  | BLOCKED   |
| 7     | Administrative REST APIs & SLA Benchmarks   | Adaptive API Router| Week 12 (160 h)  | BLOCKED   |
| 8     | Decoupled MLOps Retraining & GroupKFold     | Model Registry     | Week 13-14(160 h)| BLOCKED   |
| 9     | 45-Day Shadow Soak & Operational Validation | Shadow Soak Report | Weeks 15-18(240h)| BLOCKED   |
| 10    | Production Cutover & Phased Canary Rollout  | Final Deployment   | Weeks 19-20(80 h)| BLOCKED   |
+-------+---------------------------------------------+--------------------+------------------+-----------+
| TOTAL | Multidisciplinary University Project Team   | 1,480 Person-Hours | 20 Elapsed Weeks |           |
+-------+---------------------------------------------+--------------------+------------------+-----------+
```

---

*End of Adaptive Profile Implementation Execution Plan v1.4.2.*
