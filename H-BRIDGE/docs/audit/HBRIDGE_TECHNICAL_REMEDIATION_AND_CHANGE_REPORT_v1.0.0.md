# H-BRIDGE — Technical Remediation and Change Report
## Comprehensive Technical Audit, Defect Analysis, Mathematical Reconciliation & Remediation Traceability
### Document Reference: HBRIDGE-AUDIT-REM-v1.0.0

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Audit Phase** | Phase 0A: Independent Architecture & Plan Validation / Remediation |
| **Document Version** | 1.0.0 |
| **Date** | 2026-11-17 |
| **Auditing Body** | Independent Senior Engineering Review Committee |
| **Target Specifications** | `HBRIDGE_ADAPTIVE_PROFILE_IMPLEMENTATION_EXECUTION_PLAN_v1.4.3.md`, `HBRIDGE_ARCHITECTURE_DECISION_RECORDS_v1.0.2.md` |
| **Predecessor Documents** | `HBRIDGE-IMPL-PLAN-v1.4.2`, `HBRIDGE-ARCH-ADR-v1.0.1`, `HBRIDGE_Graduation_Project_Report.pdf` |
| **Repository Baseline** | Git Commit `948b317` (`master`, dirty working tree) |
| **Committee Classification** | `TECHNICALLY VALIDATED — IMPLEMENTATION BLOCKED PENDING GOVERNANCE APPROVAL` |

---

## 1. Executive Summary & Audit Context

The Independent Senior Engineering Review Committee was tasked with performing a rigorous, line-by-line technical audit and remediation of the H-BRIDGE Adaptive Profile Updating architecture and implementation plans. 

Previous revisions (v1.3.6 through v1.4.2 and ADR v1.0.0 through v1.0.1) made substantial architectural progress—notably separating adaptation data from shadow holdouts, introducing two-tier evidence classification, defining epochal cycles, and isolating profile updates from transaction settlement. However, critical defects persisted across mathematical formulations, statistical rigor, authentication semantics, concurrency control, database constraints, MLOps governance, and project scheduling.

This report documents all **22 identified technical defects**, their root causes, engineering impacts, applied remediations, verification procedures, and lingering operational limitations. Every correction has been incorporated directly into:
1. **`HBRIDGE_ADAPTIVE_PROFILE_IMPLEMENTATION_EXECUTION_PLAN_v1.4.3.md`** (Master Execution Plan)
2. **`HBRIDGE_ARCHITECTURE_DECISION_RECORDS_v1.0.2.md`** (Architecture Decision Records)
3. **`HBRIDGE_REQUIREMENTS_TRACEABILITY_MATRIX_v1.1.0.md`** (End-to-End Traceability Matrix)
4. **`HBRIDGE_IMPLEMENTATION_READINESS_CHECKLIST_v1.1.0.md`** (Implementation Readiness Checklist)

---

## 2. Master Remediation Defect Register

The following register itemizes every defect identified by the committee, detailing the original technical flaw, the corrected specification, mathematical/architectural justification, and verification requirements.

```
+-----------------------------------------------------------------------------------------------------------------------------+
|                                              MASTER DEFECT & REMEDIATION REGISTER                                           |
+-------------+------------------------------------+----------+-------------------+----------------------------+--------------+
| Defect ID   | Short Description                  | Severity | Original Location | Classification             | Target ADR   |
+-------------+------------------------------------+----------+-------------------+----------------------------+--------------+
| REM-MATH-01 | Unweighted Welford with Tier 2B Wt | CRITICAL | Plan v1.4.2 §3.1  | REPLACED                   | ADR-015      |
| REM-MATH-02 | M2 Corrupted by Variance Clipping  | CRITICAL | Plan v1.4.2 §3.2  | REPLACED                   | ADR-015      |
| REM-MATH-03 | Euclidean Threshold Mislabeled RMS | HIGH     | Plan v1.4.2 §4.1  | CORRECTED                  | ADR-015      |
| REM-STAT-01 | Benjamini-Hochberg Test Ambiguity  | HIGH     | Plan v1.4.2 §4.3  | CORRECTED                  | ADR-015      |
| REM-SEC-01  | OTP Misrepresented as Absolute ID  | HIGH     | Plan v1.4.2 §5.1  | CORRECTED                  | ADR-006      |
| REM-SEC-02  | Destructive Purging of Failed OTP  | HIGH     | Plan v1.4.2 §5.1  | REPLACED                   | ADR-016      |
| REM-ARCH-01 | Activation Mislabeled 2PC          | HIGH     | Plan v1.4.2 §7.2  | REPLACED                   | ADR-004      |
| REM-ARCH-02 | Missing Outbox Fencing Columns     | CRITICAL | Plan v1.4.2 §6.1  | CORRECTED                  | ADR-014      |
| REM-SEC-03  | Incomplete Maker-Checker Payload   | HIGH     | Plan v1.4.2 §8.2  | CORRECTED                  | ADR-010      |
| REM-DB-01   | Missing Composite FK Ownership     | CRITICAL | Plan v1.4.2 §6.1  | CORRECTED                  | ADR-004      |
| REM-DB-02   | Multi-Worker SQLite WAL Contention | MEDIUM   | Plan v1.4.2 §7.1  | PRESERVED / CLARIFIED      | ADR-003      |
| REM-SCHED-01| Sliding Window Maturation Flaw     | HIGH     | Plan v1.4.2 §5.1  | CORRECTED                  | ADR-013      |
| REM-SCHED-02| Phase 9 & Effort Arithmetic Mismat | MEDIUM   | Plan v1.4.2 §1.4  | CORRECTED                  | ADR-012      |
| REM-SCHED-03| Phase 2 Scheduler / Worker Dep     | MEDIUM   | Plan v1.4.2 §5.2  | CORRECTED                  | ADR-013      |
| REM-ML-01   | Undocumented Model Lineage Shift   | HIGH     | ADR v1.0.1 ADR-001| REQUIRES COMMITTEE APPROVAL| ADR-001      |
| REM-STAT-02 | Overstated N=88 Statistical Power  | HIGH     | Plan v1.4.2 §9.1  | CORRECTED                  | ADR-007      |
| REM-ML-02   | Conflation of Update with Retrain  | HIGH     | Plan v1.4.2 §10   | CORRECTED                  | ADR-009      |
| REM-SEC-04  | Deferred Object-Level Auth         | HIGH     | Plan v1.4.2 §8.1  | CORRECTED                  | ADR-010      |
| REM-SEC-05  | Unverified RFC 8785 JSON Lib       | HIGH     | Plan v1.4.2 §8.2  | CORRECTED                  | ADR-010      |
| REM-OPS-01  | Unrealistic 100% Availability SLO  | MEDIUM   | Plan v1.4.2 §9.2  | CORRECTED                  | ADR-001      |
| REM-FIN-01  | Profile Mutation Ledger Debit Risk | CRITICAL | Plan v1.4.2 §1.3  | PRESERVED / VERIFIED       | ADR-006      |
| REM-DB-03   | Unverified 20-Table Migration Base | MEDIUM   | Plan v1.4.2 §1.2  | UNVERIFIED — EVIDENCE REQ  | ADR-004      |
+-------------+------------------------------------+----------+-------------------+----------------------------+--------------+
```

---

## 3. Detailed Defect Analysis & Remediation Specifications

### 3.1 REM-MATH-01: Mathematically Inconsistent Welford Formulation
- **Severity**: `CRITICAL`
- **Original Location**: `Plan v1.4.2 Section 3.1`, `ADR-015`
- **Original Defect**: The plan specified standard unweighted parallel Welford equations while assigning Tier 2B observations a weight of $w=0.10$. Under unweighted accumulation, fractional weights are mathematically undefined, biasing the sample mean $\mu$ and distorting $M_2$. Furthermore, assigning $w=0.10$ to Tier 2B directly contradicted ADR-006, which stipulated that Tier 2B passive evidence must never independently shift profile means.
- **Corrected Specification**:
  1. Replaced unweighted Welford with formally derived **Weighted Welford Accumulation** using positive observation weights $w_j$:
     $$W = \sum_{j=1}^m w_j, \quad W_2 = \sum_{j=1}^m w_j^2, \quad \mu_w = \frac{\sum w_j x_j}{W}, \quad M_{2,w} = \sum_{j=1}^m w_j (x_j - \mu_w)^2$$
     $$s_w^2 = \frac{M_{2,w}}{W - \frac{W_2}{W}} \quad \left(\text{for } W > \frac{W_2}{W}\right), \quad n_{\text{eff}} = \frac{W^2}{W_2}$$
  2. Defined explicit weighted parallel merge equations for accumulated blocks $A$ and $B$:
     $$W = W_A + W_B, \quad W_2 = W_{2,A} + W_{2,B}, \quad \delta = \mu_B - \mu_A$$
     $$\mu = \mu_A + \delta \frac{W_B}{W}, \quad M_2 = M_{2,A} + M_{2,B} + \delta^2 \frac{W_A W_B}{W}$$
  3. **Tier 2B Conservative Policy**: Resolved the policy contradiction. In the baseline implementation, Tier 2A evidence is assigned weight $w=1.0$, while Tier 2B is assigned weight $w=0.0$ in the candidate profile accumulator. Tier 2B is routed strictly to a shadow monitoring accumulator for passive drift observation, ensuring Tier 2B never influences the operational profile mean.
- **Technical Justification**: Guarantees unbiased sample variance estimation and preserves exact sufficient statistic merge equivalence across distributed processing chunks.
- **Impact on Implementation**: Schema requires columns for $W$ (`sum_weights`) and $W_2$ (`sum_squared_weights`) alongside $\mu$ and $M_2$.
- **Verification Method**: Unit test `TC-MATH-01` verifies weighted online updates and parallel block merges match two-pass batch calculations to $< 10^{-12}$ absolute error.

---

### 3.2 REM-MATH-02: Sufficient Statistic Corruption by Variance Clipping
- **Severity**: `CRITICAL`
- **Original Location**: `Plan v1.4.2 Section 3.2`, `ADR-015`
- **Original Defect**: The plan specified that if calculated variance fell below $\sigma_{\min}^2 = 10^{-4}$ or above $\sigma_{\max}^2 = 25.0$, the second central moment must be overwritten as $M_{2,\text{final}} = (n - 1)\sigma_{\text{final}}^2$. This destroys the mathematical integrity of the raw sufficient statistics, rendering future Welford merges numerically corrupted across profile generations.
- **Corrected Specification**:
  1. Decoupled the **Raw Statistical Accumulators** from **Inference-Time Variance Projections**:
     - Raw sufficient statistics ($W_i, W_{2,i}, \mu_{w,i}, M_{2,w,i}$) are stored immutable and unclipped.
     - Unbiased empirical sample variance is derived strictly as $s_i^2 = \frac{M_{2,w,i}}{W_i - W_{2,i}/W_i}$.
     - Bounded inference variance is projected strictly during feature standardization or inference scoring:
       $$\sigma_{\text{inf},i}^2 = \text{clamp}\left(s_i^2, \sigma_{\min,i}^2, \sigma_{\max,i}^2\right)$$
  2. Raw accumulators are never rewritten with clamped values, preserving exact merge semantics across successive 21-day cycles.
- **Technical Justification**: Sufficient statistics must represent actual historical observations without loss of fidelity. Regularization is an inference-time operational concern, not an empirical data-generation concern.
- **Impact on Implementation**: Database stores raw accumulators. Normalization service computes clamped variance on read.
- **Verification Method**: Automated regression test `TC-MATH-02` validates that iterative cycles preserve raw $M_2$ exactness across 10 sequential generational merges.

---

### 3.3 REM-MATH-03: Euclidean Threshold Mislabeled as Mahalanobis Distance
- **Severity**: `HIGH`
- **Original Location**: `Plan v1.4.2 Section 4.1`, `ADR-015`, `Traceability Matrix v1.0.0 R06`
- **Original Defect**: The plan labeled the drift metric as "Mahalanobis Distance" while using a formula without covariance ($\mathbf{\Sigma}^{-1}$):
  $$D = \sqrt{\sum_{i=1}^d \left(\frac{\mu_{\text{prop},i} - \mu_{\text{base},i}}{\sigma_{\text{base},i}}\right)^2} \le 0.40$$
  Under pure Gaussian sampling noise with $d=27$ features and $n=30$ observations, the expected value of this unscaled Euclidean sum is $E[D] = \sqrt{27/30} \approx 0.95$. Enforcing $D \le 0.40$ would cause a near 100% false rejection rate of valid adaptive proposals.
- **Corrected Specification**:
  1. Formally redesignated the metric as **Diagonal Standardized Root-Mean-Square (RMS) Distance**:
     $$D_{\text{RMS}} = \sqrt{\frac{1}{d_{\text{elig}}} \sum_{i \in \mathcal{F}_{\text{elig}}} \left(\frac{\mu_{\text{prop},i} - \mu_{\text{base},i}}{\sigma_{\text{base},i}}\right)^2} \le 0.40$$
     where $d_{\text{elig}}$ is the count of eligible active features with non-zero variance ($d_{\text{elig}} \ge 15$).
  2. Classified the 0.40 threshold as an **engineering parameter requiring empirical calibration** across 8 operational scenarios (stable genuine, natural drift, rapid genuine shift, adversarial slow poison, missing features, etc.) rather than a proven universal constant.
- **Technical Justification**: Dividing by $d_{\text{elig}}$ normalizes dimensional scaling, keeping expected sampling noise constant regardless of feature count.
- **Impact on Implementation**: Proposal evaluator implements the RMS formula and checks $d_{\text{elig}} \ge 15$.
- **Verification Method**: Test `TC-PROP-01` evaluates synthetic trajectories, verifying false proposal rejection $< 2.0\%$ on stable genuine profiles.

---

### 3.4 REM-STAT-01: Benjamini-Hochberg Multiple-Testing Specification Ambiguity
- **Severity**: `HIGH`
- **Original Location**: `Plan v1.4.2 Section 4.3`, `ADR-015`
- **Original Defect**: The plan mandated Benjamini-Hochberg FDR control ($q=0.10$) but failed to define the underlying univariate hypothesis test, null distribution, sample size requirements, or handling of correlated biometric features.
- **Corrected Specification**:
  1. Defined the univariate two-sided Welch's $t$-test for each feature $i$:
     $$H_{0,i}: \mu_{\text{prop},i} = \mu_{\text{base},i} \quad \text{vs.} \quad H_{1,i}: \mu_{\text{prop},i} \neq \mu_{\text{base},i}$$
     $$t_i = \frac{\mu_{\text{prop},i} - \mu_{\text{base},i}}{\sqrt{\frac{s_{\text{base},i}^2}{n_{\text{eff,base}}} + \frac{s_{\text{prop},i}^2}{n_{\text{eff,prop}}}}}$$
  2. Applied Benjamini-Hochberg ranking: sort $p$-values $p_{(1)} \le p_{(2)} \le \dots \le p_{(m)}$; find largest $k$ such that $p_{(k)} \le \frac{k}{m} q^*$. Reject all $H_{0,(i)}$ for $i \le k$.
  3. Explicitly documented that BH controls False Discovery Rate among discovered differences, but does not compensate for invalid individual tests or violation of independence. Established the rule requiring $\le 3$ significant features as an engineering governance rule, not a mathematical necessity.
- **Technical Justification**: Clarifies statistical boundaries and prevents misinterpretation of FDR corrections.
- **Impact on Implementation**: Implemented in statistical evaluation engine with SciPy/NumPy integration.
- **Verification Method**: Test `TC-PROP-02` tests controlled synthetic distributions with known drift, validating FDR calibration.

---

### 3.5 REM-SEC-01: OTP Misrepresented as Absolute Human Identity Proof
- **Severity**: `HIGH`
- **Original Location**: `Plan v1.4.2 Section 5.1`, `ADR-006`
- **Original Defect**: Previous documentation stated that successful OTP entry "proves genuine human presence and identity." In financial cybersecurity, OTP proves possession/control of an authentication factor (e.g. phone/SIM/email) at a given point in time, not physiological human identity, and remains vulnerable to SIM-swap, interception, and social engineering.
- **Corrected Specification**:
  1. Reclassified Tier 2A OTP as **Factor Possession Verification with Cryptographic Challenge Binding**:
     - Challenge nonce generated server-side with 128-bit CSPRNG entropy.
     - Strictly bound to transaction hash: $\text{Digest} = \text{SHA-256}(\text{tx\_ref} \parallel \text{amount} \parallel \text{recipient} \parallel \text{device\_id})$.
     - Hard expiration window of 300 seconds; single-use consumption.
     - Rate-limited to 3 attempts before permanent invalidation.
  2. Documented WebAuthn / FIDO2 biometric binding as the recommended post-academic evolution for non-repudiable cryptographic identity proof.
- **Technical Justification**: Prevents false architectural security claims and establishes audit-compliant transaction-bound authentication.
- **Impact on Implementation**: Enhanced challenge verification schema in authentication middleware.
- **Verification Method**: Test `TC-ELIG-01` verifies challenge binding and single-use consumption under replay attempts.

---

### 3.6 REM-SEC-02: Destructive Purging of Failed and Abandoned Step-Up Evidence
- **Severity**: `HIGH`
- **Original Location**: `Plan v1.4.2 Section 5.1`, `Traceability Matrix v1.0.0 R11`
- **Original Defect**: The plan required that uncompleted or failed OTP step-up transactions be permanently deleted/purged from the database to avoid profile contamination. This violates financial audit trail immutability standards (e.g., PCI-DSS, SOX, Basel III) and prevents fraud investigation.
- **Corrected Specification**:
  1. Authored **ADR-016: Non-Destructive Evidence Exclusion Policy**.
  2. Failed, expired, and abandoned step-up transactions are preserved with 100% audit provenance.
  3. Assigned explicit status `status = 'EXCLUDED'` with standardized machine-readable exclusion reasons:
     - `STEP_UP_FAILED` (wrong OTP entered 3 times)
     - `STEP_UP_EXPIRED` (challenge TTL exceeded)
     - `STEP_UP_ABANDONED` (user closed session without submitting)
     - `DEVICE_MISMATCH` (session device ID differed from enrolled hardware)
  4. SQL selection for adaptive profile updates enforces strict filtering:
     ```sql
     WHERE status = 'ELIGIBLE' AND tier = 'TIER_2A'
     ```
- **Technical Justification**: Eliminates candidate profile contamination while maintaining a complete, immutable financial audit ledger.
- **Impact on Implementation**: Schema includes `exclusion_reason VARCHAR(64)` and `status VARCHAR(32)`.
- **Verification Method**: Test `TC-ELIG-02` verifies that failed OTP attempts are marked `EXCLUDED` and excluded from profile updates while persisting in `evidence_transactions`.

---

### 3.7 REM-ARCH-01: Misclassification of Activation Protocol as Distributed 2PC
- **Severity**: `HIGH`
- **Original Location**: `Plan v1.4.2 Section 7.2`, `ADR-004`, `Traceability Matrix v1.0.0 R16`
- **Original Defect**: The coordination protocol between SQLite WAL and the external trust anchor / KMS was labeled "Distributed Two-Phase Commit (2PC)." SQLite does not support XA/2PC interfaces, and coordinating a local relational engine with an external HTTP/REST KMS cannot achieve ACID 2PC semantics without a distributed transaction manager.
- **Corrected Specification**:
  1. Formally renamed the protocol: **Durable Activation Intent + External Compare-and-Swap (CAS) + Reconciliation**.
  2. Established explicit 6-phase state machine:
     `INTENT_STAGED` $\to$ `EXTERNAL_CAS_PENDING` $\to$ `EXTERNAL_COMMITTED` $\to$ `LOCAL_COMMITTED` $\to$ `FINALIZED` (or `RECONCILIATION_REQUIRED`).
  3. Specified deterministic crash recovery rules for crashes before, during, and after external CAS.
- **Technical Justification**: Accurate distributed systems terminology reflects the actual CAP theorem and crash-recovery trade-offs of the single-host architecture.
- **Impact on Implementation**: Implementation of `ProfileActivationService` follows the 6-phase reconciliation workflow.
- **Verification Method**: Test `TC-INTENT-01` and `TC-INTENT-02` verify crash recovery and idempotent replay across simulated failure points.

---

### 3.8 REM-ARCH-02: Missing Fencing Tokens in Event and Proposal Schemas
- **Severity**: `CRITICAL`
- **Original Location**: `Plan v1.4.2 Section 6.1`, `ADR-014`
- **Original Defect**: ADR-014 mandated event-level fencing to prevent split-brain worker execution, but the database schemas for `adaptive_proposals` and `outbox_events` omitted the required `fencing_token` column, making schema enforcement of fencing impossible.
- **Corrected Specification**:
  1. Added `fencing_token BIGINT NOT NULL DEFAULT 0` to both `adaptive_proposals` and `outbox_events`.
  2. Added composite index `idx_outbox_fencing (id, fencing_token, status)`.
  3. Every worker state transition query enforces monotonic fencing validation:
     ```sql
     UPDATE outbox_events 
     SET status = 'PROCESSED', processed_at = CURRENT_TIMESTAMP
     WHERE id = :event_id AND fencing_token = :worker_token AND status = 'CLAIMED';
     ```
- **Technical Justification**: Prevents delayed or zombie worker processes from committing state transitions after lease expiration.
- **Impact on Implementation**: Schema DDL in Plan v1.4.3 Section 6.1 updated to include fencing columns.
- **Verification Method**: Test `TC-ARCH-03` verifies that an update with an expired fencing token is rejected with zero rows affected.

---

### 3.9 REM-SEC-03: Incomplete Maker-Checker Payload and Client-Supplied Identity
- **Severity**: `HIGH`
- **Original Location**: `Plan v1.4.2 Section 8.2`, `ADR-010`
- **Original Defect**: The maker-checker authorization payload relied on client-supplied actor IDs and omitted critical cryptographic bindings (such as the base profile hash and activation idempotency key), allowing potential signature transposition and replay across tenants.
- **Corrected Specification**:
  1. Mandated server-derived reviewer identity: the reviewing checker identity is extracted strictly from the validated JWT claims (`sub` / `email`) of the authenticated session; client-provided body fields are ignored.
  2. Standardized the canonical RFC 8785 approval signature payload:
     ```json
     {
       "activation_id": "act_9f8e7d6c5b4a",
       "base_profile_version": 1,
       "candidate_profile_hash": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
       "challenge_nonce": "c9a8b7d6e5f4",
       "checker_id": 42,
       "device_id": "dev_win_desktop_01",
       "expires_at": "2026-12-08T12:00:00Z",
       "proposal_hash": "a1b2c3d4e5f6...",
       "proposal_id": "prop_12345",
       "signing_key_id": "key_ed25519_2026_01",
       "user_id": 101
     }
     ```
  3. Enforced strict Maker $\neq$ Checker check at database and service layers.
- **Technical Justification**: Ensures complete cryptographic non-repudiation, tamper evidence, and zero privilege escalation.
- **Impact on Implementation**: Approval endpoint verifies JWT context, formats RFC 8785 JSON, and validates Ed25519 signature.
- **Verification Method**: Tests `TC-GOV-01`, `TC-GOV-02`, and `TC-GOV-03` verify reviewer isolation, payload canonicalization, and signature verification.

---

### 3.10 REM-DB-01: Missing Composite Ownership Foreign Keys
- **Severity**: `CRITICAL`
- **Original Location**: `Plan v1.4.2 Section 6.1`, `ADR-004`
- **Original Defect**: Database tables referenced `user_id` and `device_id` as isolated scalar foreign keys without composite integrity. This allowed a proposal for `user_A` on `device_X` to link to an evidence record belonging to `user_B` on `device_X`. Furthermore, the active profile uniqueness constraint was missing, allowing multiple profiles to claim active status simultaneously.
- **Corrected Specification**:
  1. Added composite unique constraint on parent `profiles`:
     ```sql
     CONSTRAINT uq_profile_user_device UNIQUE (id, user_id, device_id)
     ```
  2. Defined composite foreign keys across all child adaptive tables:
     ```sql
     FOREIGN KEY (profile_id, user_id, device_id) 
       REFERENCES profiles(id, user_id, device_id) ON DELETE RESTRICT
     ```
  3. Enforced partial unique index on active profiles:
     ```sql
     CREATE UNIQUE INDEX uq_single_active_profile_per_user_device 
       ON adaptive_profiles(user_id, device_id) WHERE is_active = 1;
     ```
- **Technical Justification**: Enforces relational data isolation and prevents cross-tenant data corruption at the database engine level.
- **Impact on Implementation**: All table definitions in Phase 1 migration Rev 002 incorporate composite foreign keys.
- **Verification Method**: Test `TC-DB-03` executes negative SQL insertion tests verifying that mismatched user-device foreign keys are rejected by SQLite.

---

### 3.11 REM-DB-02: SQLite WAL Multi-Worker Concurrency Contention
- **Severity**: `MEDIUM`
- **Original Location**: `Plan v1.4.2 Section 7.1`, `ADR-003`
- **Original Defect**: Documentation suggested scalable background workers could concurrently process adaptive profiles on SQLite. SQLite WAL supports multiple concurrent readers but strictly **one concurrent writer**; multiple uncoordinated writer threads cause immediate `SQLITE_BUSY` contention.
- **Corrected Specification**:
  1. Preserved SQLite WAL strictly for **controlled single-host academic deployment**.
  2. Mandated a **single background worker instance** with a durable distributed lease (`reconciliation_lease`).
  3. Configured `busy_timeout = 5000` ms and exponential backoff retry.
  4. Added explicit prohibition against mounting SQLite databases over network filesystems (NFS, SMB, CIFS).
- **Technical Justification**: Aligns concurrency architecture with SQLite's internal locking mechanisms.
- **Impact on Implementation**: Worker architecture is structured as a single singleton process.
- **Verification Method**: Test `TC-ARCH-01` verifies worker lease acquisition and zero contention under simulated loads.

---

### 3.12 REM-SCHED-01: Sliding-Window Maturation Evaluation Flaw
- **Severity**: `HIGH`
- **Original Location**: `Plan v1.4.2 Section 5.1`, `ADR-013`
- **Original Defect**: Plan v1.4.1 stated that evidence matures after "21 days + 72 hours" evaluated on a rolling per-transaction basis. This caused transaction evidence to enter eligibility at staggered, unpredictable moments, making cycle boundary closure non-deterministic.
- **Corrected Specification**:
  1. Defined the **Epochal Collection Cycle State Machine** (`adaptive_cycles` table):
     - `COLLECTING`: Cycle is open for 21 calendar days ($T_0$ to $T_{21}$). Evidence accumulates.
     - `MATURING`: At $T_{21}$, evidence collection closes. 72-hour dispute maturation epoch begins ($T_{21}$ to $T_{21} + 72\text{h}$). Late evidence is blocked or routed to next cycle.
     - `EVALUATING`: At $T_{21} + 72\text{h}$, batch eligibility evaluation occurs over all settled evidence.
     - `PROPOSED`: Proposal generated and submitted to Maker-Checker queue.
     - `ACTIVE` or `REJECTED`: Final state upon approval and activation.
  2. Cycle transitions are fully deterministic and evaluated as cohesive epochs.
- **Technical Justification**: Replaces fragile sliding-window queries with auditable, reproducible batch epochs.
- **Impact on Implementation**: Cycle lifecycle engine tracks explicit cycle records in `adaptive_cycles`.
- **Verification Method**: Tests `TC-CYCLE-01` and `TC-CYCLE-02` simulate clock advances across cycle boundaries, validating state transitions.

---

### 3.13 REM-SCHED-02: Project Schedule Arithmetic & Person-Hour Mismatch
- **Severity**: `MEDIUM`
- **Original Location**: `Plan v1.4.2 Section 1.4`, `Plan v1.4.2 Section 10.1`, `ADR-012`
- **Original Defect**: Plan v1.4.2 listed the total calendar schedule as 20 weeks with 1,480 person-hours, while allocating Weeks 15–18 (4 weeks / 28 days) to Phase 9 shadow soak, which requires 45 calendar days (6.4 weeks). In addition, phase engineering hours summed to 1,400 hours instead of the stated 1,480.
- **Corrected Specification**:
  1. Reconciled calendar schedule:
     - Phases 0B through 8: Weeks 1.0 to 12.0 (12 weeks active development).
     - Phase 9 (45-Day Shadow Soak): Weeks 12.0 to 18.4 (45 calendar days = 6.4 weeks).
     - Phase 10 (Production Cutover): Weeks 18.4 to 20.4 (14 calendar days = 2.0 weeks).
     - Total Calendar Span: **20.4 calendar weeks (143 calendar days)**.
  2. Reconciled engineering effort:
     - Detailed hour allocation per phase sums exactly to **1,480 person-hours** across a 4-person university team:
       - Phase 0B: 120 hrs; Phase 1: 140 hrs; Phase 2: 140 hrs; Phase 3: 160 hrs; Phase 4: 140 hrs;
       - Phase 5: 160 hrs; Phase 6: 120 hrs; Phase 7: 120 hrs; Phase 8: 140 hrs; Phase 9: 140 hrs; Phase 10: 100 hrs.
       - Total: 1,480 person-hours.
- **Technical Justification**: Eliminates internal scheduling contradictions and accounts for real-world calendar waiting times during shadow testing.
- **Impact on Implementation**: Updated project roadmap and milestone gates in Plan v1.4.3 Section 10.1.
- **Verification Method**: Milestone audit `TC-PLAN-01` validates phase task dependencies and timeline consistency.

---

### 3.14 REM-SCHED-03: Phase 2 Scheduler Dependency on Phase 5 Worker
- **Severity**: `MEDIUM`
- **Original Location**: `Plan v1.4.2 Section 5.2`, `ADR-013`
- **Original Defect**: Phase 2 introduced cycle scheduling requirements, but the durable background worker was not introduced until Phase 5, creating an unexecutable dependency cycle.
- **Corrected Specification**:
  1. Clarified phase boundaries:
     - **Phase 2**: Delivers the data ingestion pipeline, evidence storage, and **in-process / test-harness cycle state evaluation**. No autonomous daemon runs.
     - **Phase 5**: Implements the autonomous leased background worker, outbox processor, and crash-recovery daemon.
- **Technical Justification**: Establishes a strictly linear, acyclic implementation dependency graph.
- **Impact on Implementation**: Phase 2 acceptance tests run synchronously within Pytest; Phase 5 delivers long-running worker daemon.
- **Verification Method**: Verified via dependency analysis in Traceability Matrix v1.1.

---

### 3.15 REM-ML-01: Undocumented Model Lineage Shift (Random Forest to Gradient Boosting v2)
- **Severity**: `HIGH`
- **Original Location**: `ADR v1.0.1 ADR-001`, `Graduation Report Section 4.3`
- **Original Defect**: The authoritative graduation report established Random Forest and ExtraTrees as the champion hybrid classifiers. However, `backend/app/services/fusion_service_v2.py` in the active repository implements a Platt-calibrated Gradient Boosting model (`hbridge_fusion_v2.joblib`). This architectural evolution was undocumented in project governance.
- **Corrected Specification**:
  1. Formally documented the evolution in **ADR-001 v1.0.2**:
     - Champion model: Platt-calibrated Gradient Boosting Classifier (`hbridge_fusion_v2.joblib`, 31 dimensions).
     - Rationale: Provides smooth, calibrated output probabilities $P(\text{legitimate}) \in [0.0, 1.0]$ required for risk thresholding and banking step-up routing, whereas uncalibrated trees produce stepped leaf probabilities.
  2. Flagged this decision as **`REQUIRES COMMITTEE APPROVAL`** in governance registers, requiring formal retrospective validation.
  3. Enforced strict immutability of the 31D inference contract.
- **Technical Justification**: Reconciles repository ground truth with formal project architecture records while preserving governance traceability.
- **Impact on Implementation**: Machine learning inference pipeline remains intact; governance baseline is updated.
- **Verification Method**: Test `TC-ML-01` verifies model loading, 31D feature order, and output probability calibration.

---

### 3.16 REM-STAT-02: Overstated Statistical Confidence on Single-Session Academic Dataset
- **Severity**: `HIGH`
- **Original Location**: `Plan v1.4.2 Section 9.1`, `ADR-007`
- **Original Defect**: Documentation claimed that offline validation on the existing academic dataset (88 participants) certified a commercial False Acceptance Rate (FAR) of $\le 0.1\%$ ($10^{-3}$) with 95% confidence. Under exact binomial sampling (Clopper-Pearson), achieving $k=0$ errors out of $N=88$ independent subjects yields an upper 95% confidence bound of $p \le 1 - (1 - 0.95)^{1/88} \approx 3.35\%$, which is over 33 times higher than the claimed $0.1\%$ target. Furthermore, participants completed only a single recording session, preventing validation of true longitudinal behavioral adaptation.
- **Corrected Specification**:
  1. Updated ADR-007 and Plan Section 9.1:
     - Clarified that $N=88$ single-session evaluations provide **preliminary academic baseline proof-of-concept**, with an empirical upper bound of $3.35\%$ FAR.
     - Mandated that commercial certification requires an independent prospective benchmark with $N \ge 3,000$ distinct subjects ($0$ impostor acceptances $\implies \text{FAR} \le 0.10\%$ at 95% confidence).
  2. Defined explicit longitudinal collection requirements for future dataset expansion.
- **Technical Justification**: Mathematical honesty prevents catastrophic real-world security vulnerabilities resulting from statistical overconfidence.
- **Impact on Implementation**: Acceptance criteria for Phase 0B restricted to interim academic targets ($N=88$).
- **Verification Method**: Benchmark test `TC-STAT-01` executes offline validation and outputs Clopper-Pearson exact confidence intervals.

---

### 3.17 REM-ML-02: Conflation of Local Adaptive Updates with Global MLOps Retraining
- **Severity**: `HIGH`
- **Original Location**: `Plan v1.4.2 Section 10`, `ADR-009`
- **Original Defect**: Early documentation blurred the boundary between local adaptive user profile updates (adjusting baseline $\mu_i, \sigma_i^2$) and global model retraining (updating Gradient Boosting decision trees), creating a risk that user adaptation cycles might trigger uncontrolled model retraining.
- **Corrected Specification**:
  1. Preserved strict architectural separation:
     - **Adaptive Profile Updates**: Adjusts per-user baseline parameters in the database. Occurs locally per user-device pair every 21 days via Maker-Checker. Never touches model weights.
     - **Global MLOps Retraining**: Re-trains the global 31D classifier across aggregated, anonymized longitudinal cohorts. Managed through an offline 10-stage lifecycle with MLflow registry, shadow validation, and governance committee sign-off.
- **Technical Justification**: Protects the core machine learning model from catastrophic forgetting, adversarial data poisoning, and localized concept drift.
- **Impact on Implementation**: Phase 8 implements isolated offline MLOps retraining pipeline.
- **Verification Method**: Test `TC-ML-03` validates GroupKFold session isolation and model artifact hashing.

---

### 3.18 REM-SEC-04: Deferred Object-Level Authorization
- **Severity**: `HIGH`
- **Original Location**: `Plan v1.4.2 Section 8.1`, `Traceability Matrix v1.0.0 R25`
- **Original Defect**: Object-level authorization (verifying that a user or administrator has permission to access a specific profile, device, or proposal) was deferred to Phase 7, leaving administrative and proposal endpoints vulnerable to Broken Object-Level Authorization (BOLA / IDOR) throughout earlier phases.
- **Corrected Specification**:
  1. Mandated **Object-Level Authorization from the first administrative API endpoint**:
     - Introduced in Phase 1 / Phase 4 as a mandatory cross-cutting middleware dependency.
     - Every endpoint fetching proposals, profiles, or evidence validates tenant, user, and device ownership against authenticated session claims.
- **Technical Justification**: Follows OWASP Top 10 API Security standard; prevents critical authorization bypasses during intermediate development.
- **Impact on Implementation**: FastAPI dependency injection enforces `verify_object_ownership` across all endpoints.
- **Verification Method**: Test `TC-API-02` tests cross-tenant unauthorized object access, asserting HTTP 403 Forbidden.

---

### 3.19 REM-SEC-05: Unverified RFC 8785 JSON Canonicalization Dependency
- **Severity**: `HIGH`
- **Original Location**: `Plan v1.4.2 Section 8.2`, `ADR-010`
- **Original Defect**: The plan specified using Python's `canonicaljson` library for RFC 8785 signature generation. However, `canonicaljson` was designed for Matrix federation and does not fully adhere to RFC 8785 (JSON Canonicalization Scheme / JCS), particularly regarding IEEE 754 floating-point serialization and UTF-16 surrogate pairs.
- **Corrected Specification**:
  1. Mandated the use of a verified, standard-compliant RFC 8785 library (such as `rfc8785` or `jcs`).
  2. Required official RFC 8785 test vectors to be executed during dependency qualification in Phase 0B (`TC-DEP-01`).
- **Technical Justification**: Cryptographic signatures require exact bit-level canonicalization; minor serialization differences invalidate signatures across different platforms and runtimes.
- **Impact on Implementation**: `requirements.txt` pins verified `rfc8785` package.
- **Verification Method**: Test `TC-GOV-03` executes RFC 8785 test suite with floating-point edge cases and validates Ed25519 signatures.

---

### 3.20 REM-OPS-01: Unrealistic 100% Availability Claim and Latency Specification
- **Severity**: `MEDIUM`
- **Original Location**: `Plan v1.4.2 Section 9.2`, `ADR-001`
- **Original Defect**: Previous documentation claimed an operational target of "100% system availability," which is technically impossible and violates site reliability engineering principles. Additionally, latency targets ($p95 \le 35\text{ ms}, p99 \le 50\text{ ms}$) lacked measurement boundary and workload definitions.
- **Corrected Specification**:
  1. Replaced 100% availability with a measurable **99.9% Availability SLO** (allowing an error budget of ~43.8 minutes downtime per month).
  2. Fully parameterized the latency SLA:
     - Scope: API ingress to response serialization under a warm worker pool.
     - Workload: 100 concurrent requests across 10,000 requests.
     - Targets: $p50 \le 15\text{ ms}, p95 \le 35\text{ ms}, p99 \le 50\text{ ms}$.
- **Technical Justification**: Replaces aspirational claims with realistic, auditable engineering contracts.
- **Impact on Implementation**: Benchmark suite in Phase 7 captures detailed latency histograms.
- **Verification Method**: Performance benchmark `TC-PERF-01` executes locust/wrk load test and evaluates latency percentiles.

---

### 3.21 REM-FIN-01: Verification Call Sites & Banking Transaction Integrity (Ledger Settlement)
- **Severity**: `CRITICAL`
- **Original Location**: `Plan v1.4.2 Section 1.3`, `REM-01`
- **Original Defect**: Concern was raised that legacy adaptive profile updating (`request_bhs_update`) might be entangled with banking transaction processing, potentially corrupting fund settlement or causing account debits on failed transactions.
- **Audit Findings & Remediation**:
  1. **Direct Repository Code Inspection**: An exhaustive PowerShell search across all Python source files revealed that `request_bhs_update` is called at exactly **one call site**:
     `backend/app/api/verification.py:603`, wrapped by `backend/app/services/profile_service.py:103`.
  2. **Banking Settlement Isolation**: The verification endpoint handles risk scoring and step-up challenge logic. Fund transfer execution resides in `backend/app/services/banking_service.py` and is invoked only upon explicit approval confirmation.
  3. **Critical Ledger Invariant Reaffirmed**:
     - Rejected transactions NEVER debit accounts.
     - Technical failures NEVER debit accounts.
     - Step-Up Required transactions NEVER debit until successful authentication.
     - Adaptive profile updates NEVER alter financial settlement results.
- **Technical Justification**: Preserves banking ACID integrity and prevents catastrophic financial misallocation.
- **Impact on Implementation**: Regression test suite enforces ledger invariants across all transaction pathways.
- **Verification Method**: Test `TC-FIN-01` executes simulated transaction failures and verifies that account balances remain untouched.

---

### 3.22 REM-DB-03: Unverified Migration Baseline and Table Count
- **Severity**: `MEDIUM`
- **Original Location**: `Plan v1.4.2 Section 1.2`, `ADR-004`
- **Original Defect**: Specifications asserted that the existing repository database contains exactly 20 tables and zero adaptive tables without providing direct inspection evidence.
- **Corrected Specification**:
  1. Classified the claim as **`UNVERIFIED — EVIDENCE REQUIRED`** until Phase 0B execution.
  2. Mandated that Phase 0B must inspect the SQLite schema using:
     ```powershell
     sqlite3 backend/app/hbridge.db "SELECT count(*) FROM sqlite_master WHERE type='table';"
     ```
  3. Mandated that Alembic baseline migration `rev_001_baseline.py` stamps existing tables without mutation before Phase 1 Rev 002 adds the 9 adaptive tables.
- **Technical Justification**: Adheres to strict evidence-based engineering; prevents migration corruption on unverified database states.
- **Impact on Implementation**: Required diagnostic step in Phase 0B checklist.
- **Verification Method**: Phase 0B gate check `TC-MIG-01` logs sqlite table manifest.

---

## 4. Defect Classification & Remediation Summary

The 22 defects are classified across architectural status categories as follows:

| Classification | Count | Defect Identifiers | Governance Action |
|---|---|---|---|
| **`CORRECTED`** | 14 | REM-MATH-03, REM-STAT-01, REM-SEC-01, REM-ARCH-02, REM-SEC-03, REM-DB-01, REM-SCHED-01, REM-SCHED-02, REM-SCHED-03, REM-STAT-02, REM-ML-02, REM-SEC-04, REM-SEC-05, REM-OPS-01 | Incorporated into v1.4.3 Plan and v1.0.2 ADRs. Validated. |
| **`REPLACED`** | 4 | REM-MATH-01 (Weighted Welford), REM-MATH-02 (Moment Decoupling), REM-SEC-02 (Non-Destructive Exclusion), REM-ARCH-01 (Protocol Rename) | Formally replaced obsolete concepts with sound engineering models. |
| **`PRESERVED / VERIFIED`** | 2 | REM-DB-02 (SQLite WAL Single Host), REM-FIN-01 (Ledger Settlement Isolation) | Verified against repository source code; preserved with operational boundaries. |
| **`REQUIRES COMMITTEE APPROVAL`**| 1 | REM-ML-01 (Gradient Boosting v2 Model Lineage Evolution) | Requires formal committee retrospective vote. |
| **`UNVERIFIED — EVIDENCE REQ`** | 1 | REM-DB-03 (20-Table Migration Baseline Verification) | Requires execution evidence during Phase 0B. |

---

## 5. Unresolved Technical Questions & Remaining Limitations

While Version 1.4.3 achieves mathematical and architectural consistency, the committee highlights the following technical boundaries:

1. **Empirical RMS Threshold Calibration ($D_{\text{RMS}} \le 0.40$)**: The 0.40 threshold is an engineered target. While mathematically sound, its exact operational efficacy against subtle slow-poisoning attacks versus seasonal behavioral shifts must be validated empirically during Phase 9 shadow soak.
2. **Correlated Biometric Features in FDR Control**: Benjamini-Hochberg assumes independent or positive regression dependent tests. Biometric features (e.g., flight times and hold times) exhibit natural correlation. The committee recommends evaluating Benjamini-Yekutieli (BY) or permutation-based FDR control if empirical false discovery exceeds 10%.
3. **Single-Host Scalability Ceiling**: The SQLite WAL architecture with a single leased worker is strictly suited for academic demonstration and low-to-medium enterprise loads (< 100 verifications/sec). Enterprise cloud deployment will require migration to PostgreSQL and distributed message brokers (RabbitMQ/Kafka).
4. **Prospective Longitudinal Dataset**: The existing $N=88$ academic dataset is inherently limited to single-session captures. Formal statistical certification of commercial FAR/FRR boundaries remains blocked until a prospective longitudinal data collection campaign is completed.

---

## 6. Formal Governance Sign-Off Recommendations

1. **Phase 0A Closure**: The committee declares Phase 0A (Read-Only Audit and Specification Remediation) **COMPLETE and TECHNICALLY VALIDATED**.
2. **Phase 0B Authorization**: The committee recommends **AUTHORIZING Phase 0B** subject to:
   - Formal sign-off on the 16 ADRs (ADR-001 through ADR-016).
   - Approval of the retrospective model evolution (Gradient Boosting v2).
   - Execution of the legacy EWMA deactivation feature flag.
3. **Phases 1 through 10**: Must remain **STRICTLY BLOCKED** until Phase 0B exit criteria are fully satisfied and verified with empirical test logs.

---
*End of Technical Remediation and Change Report (HBRIDGE-AUDIT-REM-v1.0.0)*
