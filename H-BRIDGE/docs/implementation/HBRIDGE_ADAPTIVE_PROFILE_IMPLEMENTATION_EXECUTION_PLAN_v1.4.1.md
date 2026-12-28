# H-BRIDGE — Adaptive Profile Implementation Execution Plan v1.4.1
## Reconciled Technical Specification & Phased Engineering Roadmap
### Document Reference: HBRIDGE-IMPL-PLAN-v1.4.1

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Document Version** | 1.4.1 (Reconciled Independent Engineering Baseline) |
| **Release Date** | 2026-11-17 |
| **Auditing Body** | Independent Senior Engineering Review Committee |
| **Status** | **PLANNING DOCUMENT — READY FOR COMMITTEE REVIEW** |
| **Authorization Verdict** | **Phase 0A Approved; Phase 0B and Phases 1–10 Blocked Pending Committee ADR Approvals** |

---

## 1. Executive Summary & Document Authority

This document defines the authoritative, mathematically reconciled engineering specification for implementing the adaptive behavioral profile system in H-BRIDGE. 

It synthesizes the primary research of the **Graduation Project Report**, incorporates the **Phase 0A Reconciled Audit Report (v1.1.0)**, codifies the **12 Architecture Decision Records (ADRs)**, and resolves all historical technical contradictions from execution plans v1.3.0 through v1.4.0.

### 1.1 Core Engineering Invariants
1. **Inference Contract Preservation**: The hybrid inference vector is frozen at **31 dimensions** (23 BHS + 8 BDS), preserving full compatibility with serialized champion models `hbridge_fusion_champion.joblib` and `hbridge_fusion_v2.joblib` (ADR-001).
2. **Raw vs Derived Metric Separation**: The adaptive profile database maintains statistical parameters exclusively for the **27 raw features** (21 BHS + 6 BDS). The 4 distance metrics are calculated ephemerally during inference and are never adapted directly (ADR-002).
3. **Non-Circular Positive Evidence**: A behavioral model must never prove its own training labels. Evidence transactions require independent high-assurance proof (Gate 1 cryptographic match + 21-day collection cycle + 72-hour fraud dispute maturation) before ingestion into the Welford accumulator (ADR-006).
4. **Bivariate Statistical Lineage & Forward Rollback**: Both feature means ($\mu$) and variances ($\sigma^2$) are tracked in lineage graphs. Rollbacks generate a new forward version ($V + 1$) restoring both clean mean and clean variance, preventing variance-inflation attacks (ADR-011).
5. **Maker-Checker Segregation of Duties**: Profile proposals must be reviewed and authorized by two distinct human operators (`proposer_id != approver_id`) with Ed25519 signature challenges (ADR-010).
6. **Durable Intent State Machine with Monotonic Fencing**: Distributed workers are fenced via monotonic leases, and profile cutovers execute through an atomic intent state machine with startup reconciliation (ADR-003, ADR-004).
7. **Decoupled Local Adaptation vs Global MLOps**: Local per-user profile adaptation (every 21 days + 72 hours) is strictly decoupled from quarterly global model retraining (ADR-009).
8. **Realistic Academic Timeline**: Reconciles historical staffing contradictions to a realistic academic team of 4–5 student engineers executing 1,480 development person-hours across 16–20 calendar weeks (ADR-012).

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
Derived metrics are calculated strictly in memory at inference time:
$$\text{bhs\_manhattan} = \sum_{i=0}^{20} |z_i|, \quad \text{bhs\_euclidean} = \sqrt{\sum_{i=0}^{20} z_i^2}$$
$$\text{bds\_manhattan} = \sum_{j=23}^{28} |z_j|, \quad \text{bds\_euclidean} = \sqrt{\sum_{j=23}^{28} z_j^2}$$

### 2.2 Neutral Z Missingness Policy (ADR-08 Honesty Policy)
For unmeasured, disabled, or unreadable hardware sensors, the system assigns a neutral Z-score:
$$z_j = 1.0 \quad (\text{Neutral Risk Sentinel, NEVER } 0.0)$$

---

## 3. Mathematical Specification: Parallel Weighted Welford Accumulator

Profile updates merge the baseline profile with the matured evidence batch using the **Parallel Weighted Welford Algorithm** ($ddof = 1$ sample variance).

### 3.1 Aggregation Equations
Given:
- Baseline profile: effective sample count $n_A = 30$, mean vector $\mu_A$, sum of squared differences $M_{2,A} = (n_A - 1) \sigma_A^2$.
- Matured evidence batch: sample count $n_B \ge 30$, sample mean $\mu_B$, sum of squared differences $M_{2,B} = (n_B - 1) \sigma_B^2$.

The merged sample count is:
$$n_{AB} = n_A + n_B$$

The merged mean vector is:
$$\mu_{AB} = \mu_A + \frac{n_B}{n_{AB}} (\mu_B - \mu_A)$$

The merged sum of squared differences is:
$$M_{2,AB} = M_{2,A} + M_{2,B} + \frac{n_A n_B}{n_{AB}} (\mu_B - \mu_A)^2$$

The merged sample variance is:
$$\sigma_{AB}^2 = \frac{M_{2,AB}}{n_{AB} - 1}$$

### 3.2 Variance Safety Floors and Ceilings
To prevent numerical collapse or runaway variance inflation, every feature variance is bounded:
$$\sigma_{\text{final}, i}^2 = \min\left(\sigma_{\max, i}^2, \; \max\left(\sigma_{\min, i}^2, \; \sigma_{AB, i}^2\right)\right)$$

---

## 4. Multi-Tier Statistical Drift Gating & FDR Control

### 4.1 Tier 1: Per-Cycle Update Displacement ($D_{\text{cycle}}$)
Measures the Mahalanobis displacement of the proposal mean $\mu_{\text{prop}}$ relative to the active baseline $(\mu_{\text{base}}, \sigma_{\text{base}})$:
$$D_{\text{cycle}} = \sqrt{\sum_{i=0}^{26} \left(\frac{\mu_{\text{prop}, i} - \mu_{\text{base}, i}}{\sigma_{\text{base}, i}}\right)^2}$$

- **Threshold Constraint**:
  $$D_{\text{cycle}} \le 0.40\sigma \quad (\text{Hard PASS Boundary})$$
  If $D_{\text{cycle}} > 0.40\sigma$, the proposal is rejected or escalated to supervisor review.

### 4.2 Tier 2: Cumulative Lifetime Drift ($D_{\text{life}}$) and Rolling 12-Month Drift ($D_{12\text{m}}$)
Measures cumulative displacement from the enrolled genesis profile $v_1$:
$$D_{\text{life}} = \sqrt{\sum_{i=0}^{26} \left(\frac{\mu_{\text{prop}, i} - \mu_{\text{genesis}, i}}{\sigma_{\text{genesis}, i}}\right)^2} \le 1.50\sigma$$
$$D_{12\text{m}} = \sqrt{\sum_{i=0}^{26} \left(\frac{\mu_{\text{prop}, i} - \mu_{12\text{m}, i}}{\sigma_{12\text{m}, i}}\right)^2} \le 1.00\sigma$$

### 4.3 Multiple-Testing Correction: Benjamini-Hochberg Procedure
When evaluating individual feature Z-test p-values across the 27 features, false discovery rate (FDR) is controlled at $q = 0.10$:
$$P_{(k)} \le \frac{k}{27} \times 0.10$$
*Statistical Note*: Benjamini-Hochberg controls FDR under positive regression dependency; it does not guarantee Family-Wise Error Rate (FWER) of 10%.

---

## 5. Database Schema: The 8 Adaptive Tables

The database architecture introduces 8 dedicated tables in Alembic Revision 002.

```sql
-- 1. Adaptive Profiles (Immutable Version Store)
CREATE TABLE adaptive_profiles (
    id VARCHAR(36) PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    device_identifier VARCHAR(64) NOT NULL,
    version INTEGER NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'INACTIVE', -- ACTIVE, SUPERSEDED, QUARANTINED
    raw_feature_means_json TEXT NOT NULL,          -- 27 raw feature means
    raw_feature_vars_json TEXT NOT NULL,           -- 27 raw feature variances
    effective_sample_count INTEGER NOT NULL DEFAULT 30,
    parent_version_id VARCHAR(36) REFERENCES adaptive_profiles(id),
    profile_signature VARCHAR(128) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    activated_at TIMESTAMP,
    CONSTRAINT uq_user_dev_ver UNIQUE (user_id, device_identifier, version)
);

-- 2. Evidence Transactions (Matured Evidence Store)
CREATE TABLE evidence_transactions (
    id VARCHAR(36) PRIMARY KEY,
    transaction_id INTEGER NOT NULL REFERENCES transactions(id),
    user_id INTEGER NOT NULL REFERENCES users(id),
    device_identifier VARCHAR(64) NOT NULL,
    raw_features_json TEXT NOT NULL,               -- 27 observed raw features
    status VARCHAR(20) NOT NULL DEFAULT 'COLLECTING', -- COLLECTING, MATURING, ELIGIBLE, INGESTED, DISPUTED
    observed_at TIMESTAMP NOT NULL,
    maturation_due_at TIMESTAMP NOT NULL,          -- observed_at + 21 days + 72 hours
    is_step_up_verified BOOLEAN NOT NULL DEFAULT 0,
    CONSTRAINT uq_evidence_tx UNIQUE (transaction_id)
);

-- 3. Adaptive Proposals (Maker-Checker Review Queue)
CREATE TABLE adaptive_proposals (
    id VARCHAR(36) PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    device_identifier VARCHAR(64) NOT NULL,
    base_profile_id VARCHAR(36) NOT NULL REFERENCES adaptive_profiles(id),
    candidate_profile_id VARCHAR(36) NOT NULL REFERENCES adaptive_profiles(id),
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING_APPROVAL', -- PENDING, APPROVED, REJECTED
    d_cycle_displacement FLOAT NOT NULL,
    d_lifetime_displacement FLOAT NOT NULL,
    holdout_frr FLOAT NOT NULL,
    maker_user_id INTEGER NOT NULL REFERENCES users(id),
    maker_signature VARCHAR(128) NOT NULL,
    checker_user_id INTEGER REFERENCES users(id),
    checker_signature VARCHAR(128),
    created_at TIMESTAMP NOT NULL,
    reviewed_at TIMESTAMP
);

-- 4. Proposal Evidence Mapping (Audit Provenance)
CREATE TABLE proposal_evidence_map (
    proposal_id VARCHAR(36) NOT NULL REFERENCES adaptive_proposals(id),
    evidence_id VARCHAR(36) NOT NULL REFERENCES evidence_transactions(id),
    PRIMARY KEY (proposal_id, evidence_id)
);

-- 5. Profile Activation Intent (Durable 2PC Trust Anchor)
CREATE TABLE profile_activation_intent (
    activation_id VARCHAR(36) PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    device_identifier VARCHAR(64) NOT NULL,
    candidate_version INTEGER NOT NULL,
    candidate_version_hash VARCHAR(64) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'PREPARED', -- PREPARED, COMMITTED_EXTERNAL_CAS, ACTIVE, ABORTED
    fencing_token INTEGER NOT NULL,
    created_at TIMESTAMP NOT NULL,
    committed_at TIMESTAMP
);

-- 6. Quarantine Records (Fine-Grained Modality Isolation)
CREATE TABLE quarantine_records (
    id VARCHAR(36) PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    device_identifier VARCHAR(64) NOT NULL,
    scope VARCHAR(20) NOT NULL,                    -- BHS_ONLY, BDS_ONLY, FULL
    reason VARCHAR(255) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT 1,
    enacted_at TIMESTAMP NOT NULL,
    cleared_at TIMESTAMP,
    cleared_by INTEGER REFERENCES users(id)
);

-- 7. Reconciliation Lease (Distributed Worker Fencing)
CREATE TABLE reconciliation_lease (
    lease_name VARCHAR(64) PRIMARY KEY,
    holder_instance_id VARCHAR(64) NOT NULL,
    fencing_token INTEGER NOT NULL,
    lease_acquired_at TIMESTAMP NOT NULL,
    lease_expires_at TIMESTAMP NOT NULL
);

-- 8. Outbox Events (Transactional Event Bus)
CREATE TABLE outbox_events (
    id VARCHAR(36) PRIMARY KEY,
    event_type VARCHAR(64) NOT NULL,
    payload_json TEXT NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING',  -- PENDING, PROCESSED, FAILED
    retry_count INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL,
    processed_at TIMESTAMP
);
```

---

## 6. Asynchronous Leased Worker & Durable Activation Protocol

### 6.1 Worker Architecture (In-Process Leased Worker)
- Runs as an asynchronous background thread within the FastAPI process.
- Acquires an exclusive lease in `reconciliation_lease` with a 30-second TTL.
- Enforces conditional writes using `fencing_token`:
  ```sql
  UPDATE adaptive_proposals SET status = 'PROCESSING'
  WHERE id = :id AND fencing_token = :current_token;
  ```

### 6.2 Two-Phase Activation Protocol & Crash Recovery
```mermaid
sequenceDiagram
    participant Worker as Leased Worker
    participant DB as SQLite (PRAGMA sync=FULL)
    participant CAS as External CAS / Trust Anchor
    participant Engine as Runtime Gateway
    
    Worker->>DB: 1. INSERT Intent (status='PREPARED', fencing_token)
    Worker->>CAS: 2. Write Generation Anchor (CAS Conditional Write)
    alt CAS Success
        Worker->>DB: 3. UPDATE Intent status='COMMITTED_EXTERNAL_CAS'
        Worker->>DB: 4. UPDATE adaptive_profiles SET status='ACTIVE'
        Worker->>Engine: 5. Signal Cache Eviction
    else Crash Before Step 3
        Note over Worker,CAS: Host reboot executes Startup Reconciler
        Worker->>CAS: Query Active Generation Hash
        Worker->>DB: Reconcile Intent status to COMMITTED and ACTIVATE
    end
```

---

## 7. Administrative REST API Contracts

### 7.1 Summary of the 6 Lifecycle Endpoints

| Method | Path | Required Role | Purpose |
|---|---|---|---|
| `GET` | `/api/v1/adaptive/proposals` | `ROLE_SECOPS_MAKER` / `CHECKER` | Paginated listing of proposals |
| `GET` | `/api/v1/adaptive/proposals/{id}` | `ROLE_SECOPS_MAKER` / `CHECKER` | Detailed feature diffs & holdout scores |
| `POST` | `/api/v1/adaptive/proposals/{id}/approve` | `ROLE_SECOPS_CHECKER` | Dual-authorization approval |
| `POST` | `/api/v1/adaptive/proposals/{id}/reject` | `ROLE_SECOPS_CHECKER` | Proposal rejection with reason code |
| `GET` | `/api/v1/adaptive/profiles/{u}/{d}/active` | `ROLE_SECOPS_MAKER` / `CHECKER` | Active profile inspection |
| `GET` | `/api/v1/adaptive/profiles/{u}/{d}/history` | `ROLE_AUDITOR` | Full version & lineage inspection |

### 7.2 Approval Contract (`POST /api/v1/adaptive/proposals/{id}/approve`)
- **Headers**: `Authorization: Bearer <JWT>`, `Idempotency-Key: <UUID>`
- **Request Body**:
  ```json
  {
    "checker_signature": "hex-encoded-ed25519-signature",
    "timestamp": "2026-11-17T03:00:00Z"
  }
  ```
- **Response 200 OK**:
  ```json
  {
    "proposal_id": "prop-12345",
    "status": "APPROVED",
    "active_version": 2,
    "version_hash": "a1b2c3d4...",
    "approved_by": "checker-admin-42"
  }
  ```
- **Response 403 Forbidden**:
  ```json
  {
    "error": "Maker-Checker violation: Proposer cannot approve their own proposal"
  }
  ```

---

## 8. Statistical Certification & Testing Plan

### 8.1 Dual-Track Certification Strategy
1. **Academic Interim Certification (Track A)**:
   - Evaluated strictly against the available repository cohort ($N=88$ distinct BHS subjects).
   - Exact Clopper-Pearson 95% one-sided confidence upper limit:
     $$\text{FAR}_{\text{upper}} = 1 - 0.05^{1/88} \approx 3.35\%$$
   - Required for university thesis defense.
2. **Commercial Compliance Certification (Track B)**:
   - Requires external data collection of 212 additional distinct human subjects ($N=300$).
   - Target Clopper-Pearson bound:
     $$\text{FAR}_{\text{upper}} = 1 - 0.05^{1/300} \approx 0.994\% < 1.0\%$$
   - Deferred to commercial post-defense deployment.

### 8.2 Inventory of 59 Adaptive Test Cases
All 59 test cases are cataloged across 8 functional test suites:
- `test_migrations.py` (8 tests): Table creation, foreign keys, rollback.
- `test_welford.py` (10 tests): Merged means, sample variances, floors, ceilings.
- `test_evidence.py` (8 tests): 21-day + 72-hour window, dispute exclusion.
- `test_proposals.py` (7 tests): $D_{\text{cycle}}$, $D_{\text{life}}$, FDR correction.
- `test_maker_checker.py` (6 tests): Segregation of duties, signature challenges.
- `test_activation_intent.py` (8 tests): 2PC intent, CAS reconciliation, crash recovery.
- `test_quarantine.py` (6 tests): Scoped quarantine, forward rollback.
- `test_adaptive_api.py` (6 tests): Pagination, IDOR protection, latency SLA.

---

## 9. Phased Implementation Roadmap & Resource Allocation

### 9.1 Phase-by-Phase Roadmap (11 Phases)

```
+---------------------------------------------------------------------------------------------------------+
|                                    11-PHASE IMPLEMENTATION ROADMAP                                      |
+-------+---------------------------------------------+--------------------+------------------+-----------+
| Phase | Title / Objective                           | Primary Deliverable| Calendar Span    | Status    |
+-------+---------------------------------------------+--------------------+------------------+-----------+
| 0A    | Controlled Read-Only Audit & Reconciliation | Audit Reports, ADRs| Week 0 (Done)    | COMPLETED |
| 0B    | Environment, Lockfiles & Alembic Baseline   | requirements.lock  | Week 1 (40 hrs)  | READY     |
| 1     | Database Migrations (The 8 Adaptive Tables) | Alembic Rev 002    | Week 2 (80 hrs)  | BLOCKED   |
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
```

### 9.2 Reconciled Resource Allocation (ADR-012)
- **Core Engineering Staffing**: Multidisciplinary university engineering team of **4 to 5 Student Engineers / Researchers**.
- **Total Development Effort**: **1,480 Person-Hours**.
- **Elapsed Calendar Timeline**: **20.0 Calendar Weeks** (including the 45-day shadow soak).
- **Shadow Soak Effort**: The 45-day soak in Phase 9 is an **automated shadow monitoring run** consuming ~5 hours/week of oversight, eliminating the impossible 24/7 corporate shift staffing assumption.

---

## 10. Risk Register & Fallback Matrix

| Risk ID | Description | Severity | Likelihood | Mitigation Strategy |
|---|---|:---:|:---:|---|
| **RSK-01** | Impostor slow-boiling profile poisoning | CRITICAL | Low | Enforce 21-day + 72-hour dispute maturation and Gate 1 proof (ADR-006). |
| **RSK-02** | Contamination variance inflation | HIGH | Medium | Record bivariate statistical lineage ($\mu, \sigma^2$) and restore variance on rollback (ADR-011). |
| **RSK-03** | Stale leased worker split-brain commit | HIGH | Medium | Conditional SQL writes enforcing monotonic `fencing_token` (ADR-003). |
| **RSK-04** | Trust-anchor desynchronization upon crash | HIGH | Low | Two-phase activation intent with automatic startup reconciler (ADR-004). |
| **RSK-05** | Write lock contention in SQLite WAL mode | MEDIUM | Medium | Set `busy_timeout = 30000;` and serialize background worker leases (ADR-004). |

---

*End of Adaptive Profile Implementation Execution Plan v1.4.1.*
