# H-BRIDGE — Phase 2 Canonical Test Inventory
## Test Specifications, Preconditions, Assertions, Invariants & Execution Boundaries
### Document Reference: HBRIDGE-PHASE2-TEST-INVENTORY-v1.0.0

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Component** | Phase 2: Evidence Ingestion & Cycle Processing Subsystem |
| **Date** | 2026-11-17 |
| **Authoring Body** | H-BRIDGE Quality Engineering & Security Verification Team |
| **Controlling Plan** | H-BRIDGE Implementation Plan v1.4.5 / ADR-002, ADR-013, ADR-016 |
| **Total Test Cases** | 9 Canonical Tests |
| **Status** | **SPECIFIED (Execution Authorized upon Phase 2 Approval)** |

---

## 1. Test Suite Overview & Coverage Matrix

The Phase 2 canonical test suite verifies the integrity of the evidence ingestion pipeline, two-tier evidence isolation, non-destructive exclusion audit trails, discrete 21-day collection cycles, 72-hour maturation epochs, cryptographic deduplication, boundary timestamp tolerance, and crash recovery.

| Test ID | Test Category | Target Component | Governing Invariant | Key Assertion |
|---|---|---|---|---|
| **TC-CYCLE-01** | Cycle Lifecycle | `CycleLifecycleService` | ADR-013 Discrete Epochs | 21-day elapsed window with $N \ge 20$ transitions `OPEN` $\rightarrow$ `MATURING` |
| **TC-CYCLE-02** | Cycle Maturation | `CycleLifecycleService` | ADR-013 Cooling Epoch | Premature evaluation ($< 72\text{h}$) rejected; $\ge 72\text{h}$ transitions `MATURING` $\rightarrow$ `EVALUATED` |
| **TC-CYCLE-03** | Rollover Logic | `CycleLifecycleService` | Low-Frequency Handling | Elapsed 21 days with $N < 20$ triggers 7-day `EXTENDED` rollover state |
| **TC-ELIG-01** | Evidence Eligibility | `EvidenceIngestionService`| ADR-002 Tier Isolation | Successful step-up (OTP/FIDO2) admitted as Tier 2A ($w = 1.0$, `is_stepup = True`) |
| **TC-ELIG-02** | Evidence Isolation | `EvidenceIngestionService`| ADR-002 Tier Isolation | Passive telemetry isolated as Tier 2B ($w = 0.0$, `status = 'SHADOW'`) |
| **TC-ELIG-03** | Audit Trail Retention | `EvidenceIngestionService`| ADR-016 Non-Destructive | Failed/expired step-up stored with $w=0.0$, `status = 'EXCLUDED'`; never deleted |
| **TC-DEDUP-01**| Deduplication | `EvidenceIngestionService`| RFC 8785 Canonical Digest | Duplicate ingestion of exact session payload returns idempotent 200 without DB duplicate |
| **TC-BOUND-01**| Boundary Skew | `EvidenceIngestionService`| Timestamp Tolerance | Client timestamp skew $\le \pm 300\text{s}$ accepted; skew $> 300\text{s}$ rejected |
| **TC-CRASH-01**| Crash Recovery | `EvidenceIngestionService`| SQLite WAL ACID | Uncommitted transaction rollbacks cleanly; next ingestion resumes without corruption |

---

## 2. Canonical Test Specifications

### TC-CYCLE-01: 21-Day Collection Window State Transition
- **Objective:** Verify that an open collection cycle transitions to the `MATURING` state when both the 21-day duration requirement and the minimum sample threshold ($N \ge 20$) are met.
- **Preconditions:**
  - Registered user `usr_test_01` and device `dev_test_01` exist in baseline database.
  - Active cycle exists with `started_at = T_0`, `sample_count = 25`, and `status = 'OPEN'`.
- **Inputs:**
  - Evaluation timestamp: $T_{\text{eval}} = T_0 + 21\text{ days} + 1\text{ second}$.
- **Expected Results & Assertions:**
  - Cycle status updates from `'OPEN'` to `'MATURING'`.
  - `maturation_starts_at` is stamped with $T_{\text{eval}}$.
  - Database row in `adaptive_cycles` reflects `status = 'MATURING'`.
  - Subsequent ingestion into this specific cycle is rejected; next evidence provisions new cycle.
- **Database Invariant Tag:** `INV-CYCLE-01 (Discrete 21-Day Epoch)`

---

### TC-CYCLE-02: 72-Hour Maturation Epoch Enforcement
- **Objective:** Verify that a cycle in `MATURING` cannot be evaluated before the full 72-hour cooling epoch has elapsed, and transitions to `EVALUATED` once 72 hours are satisfied.
- **Preconditions:**
  - Cycle in `MATURING` state with `maturation_starts_at = T_m`.
- **Inputs:**
  - Premature evaluation call at $T_{\text{early}} = T_m + 71\text{ hours } 59\text{ minutes}$.
  - Valid evaluation call at $T_{\text{valid}} = T_m + 72\text{ hours } 1\text{ minute}$.
- **Expected Results & Assertions:**
  - Premature call raises `MaturationWindowViolationException`; cycle status remains `'MATURING'`.
  - Valid call succeeds; cycle status transitions to `'EVALUATED'`.
  - Zero modifications to active profiles during maturation.
- **Database Invariant Tag:** `INV-CYCLE-02 (72-Hour Cooling Epoch)`

---

### TC-CYCLE-03: Low-Frequency Rollover Extension Trigger
- **Objective:** Verify that an open cycle with fewer than 20 samples at day 21 is not aborted, but extends its window by entering the `EXTENDED` rollover state.
- **Preconditions:**
  - Cycle has `started_at = T_0`, `sample_count = 12` ($N < 20$), and `status = 'OPEN'`.
- **Inputs:**
  - Evaluation timestamp: $T_{\text{eval}} = T_0 + 21\text{ days} + 1\text{ second}$.
- **Expected Results & Assertions:**
  - Cycle transitions from `'OPEN'` to `'EXTENDED'`.
  - Evidence continues to be admitted into this extended cycle.
  - If samples reach 20 during extension, cycle transitions to `'MATURING'`.
  - If ceiling of 42 days is reached with $N \ge 10$, cycle transitions to `'MATURING'` with scaled confidence; if $N < 10$, transitions to `'ABORTED'`.
- **Database Invariant Tag:** `INV-CYCLE-03 (Low-Frequency Rollover Invariant)`

---

### TC-ELIG-01: Tier 2A Step-Up Challenge Verification & Admission
- **Objective:** Verify that biometric evidence backed by successful step-up authentication is admitted as Tier 2A evidence with full statistical weight.
- **Preconditions:**
  - User and device exist in database; active cycle is `OPEN`.
- **Inputs:**
  - Telemetry payload containing valid 27-dimensional feature dictionary.
  - `is_stepup_verified = True`, `stepup_type = 'SMS_OTP'`.
- **Expected Results & Assertions:**
  - Record written to `evidence_transactions` with `status = 'PENDING'`, `weight = 1.0`, `is_stepup_verified = 1`.
  - `adaptive_cycles.sample_count` incremented by 1.
  - Return HTTP 200 with generated evidence ID.
- **Database Invariant Tag:** `INV-ELIG-01 (Tier 2A Statistical Ground Truth)`

---

### TC-ELIG-02: Tier 2B Passive Evidence Isolation & Weight Zero Routing
- **Objective:** Verify that passive routine transaction telemetry is strictly isolated with weight $w=0.0$ and excluded from candidate profile mean shifts.
- **Preconditions:**
  - User and device exist in database; active cycle is `OPEN`.
- **Inputs:**
  - Routine transaction telemetry payload with `is_stepup_verified = False`, `stepup_type = None`.
- **Expected Results & Assertions:**
  - Record written to `evidence_transactions` with `status = 'SHADOW'`, `weight = 0.0`, `is_stepup_verified = 0`.
  - Query for candidate profile aggregation (`WHERE is_stepup_verified = 1 AND weight > 0`) returns zero rows for this record.
  - Transaction settled successfully in banking ledger without profile mutation.
- **Database Invariant Tag:** `INV-ELIG-02 (Tier 2B Shadow Isolation)`

---

### TC-ELIG-03: Non-Destructive Exclusion for Failed / Expired Step-Up
- **Objective:** Verify that failed, expired, or abandoned step-up attempts are retained permanently in the audit trail as `EXCLUDED` and never physically deleted.
- **Preconditions:**
  - User initiates step-up challenge but enters incorrect OTP or exceeds timeout.
- **Inputs:**
  - Exclusion call with `reason_code = 'EXCL_001_OTP_INCORRECT'`.
- **Expected Results & Assertions:**
  - Row created in `evidence_transactions` with `status = 'EXCLUDED'`, `weight = 0.0`.
  - Audit trail preserved; zero records deleted (`SELECT count(*) FROM evidence_transactions` increments).
  - Excluded from candidate profile statistical accumulation.
- **Database Invariant Tag:** `INV-AUDIT-01 (ADR-016 Non-Destructive Audit Trail)`

---

### TC-DEDUP-01: Cryptographic Deduplication via Invariant Payload Hash
- **Objective:** Verify that duplicate submissions of identical evidence payloads are detected via RFC 8785 canonical hash and handled idempotently without database duplication.
- **Preconditions:**
  - Evidence transaction $E_1$ ingested successfully with payload hash $H_1$.
- **Inputs:**
  - Submit identical payload with same session ID and feature dictionary.
- **Expected Results & Assertions:**
  - Application catches duplicate before or via unique constraint `idx_evidence_tx_dedup`.
  - Returns HTTP 200 acknowledging original transaction ID $E_1$.
  - Row count in `evidence_transactions` remains unchanged (no duplicate rows created).
- **Database Invariant Tag:** `INV-DEDUP-01 (RFC 8785 Idempotent Deduplication)`

---

### TC-BOUND-01: Boundary Timestamp & Clock Skew Tolerance
- **Objective:** Verify that evidence submission timestamps are validated against an acceptable skew window ($\pm 300\text{ s}$) to prevent replay attacks and clock anomalies.
- **Preconditions:**
  - Server UTC time is $T_{\text{server}}$.
- **Inputs:**
  - Payload A: `timestamp = T_server - 120s` (within tolerance).
  - Payload B: `timestamp = T_server + 450s` (future skew violation).
  - Payload C: `timestamp = T_server - 600s` (expired/replay violation).
- **Expected Results & Assertions:**
  - Payload A accepted and ingested.
  - Payloads B and C rejected with `TelemetryValidationException` (HTTP 422).
  - No corrupted or out-of-order evidence committed to database.
- **Database Invariant Tag:** `INV-TIME-01 (Bounded Clock Skew)`

---

### TC-CRASH-01: Process Termination & Idempotent Ingestion Resumption
- **Objective:** Verify that sudden process termination or database lock during ingestion triggers clean rollback without orphaned records or partial state corruption.
- **Preconditions:**
  - Ingestion transaction begins writing to `evidence_transactions`.
- **Inputs:**
  - Simulate unhandled exception or process termination before commit.
- **Expected Results & Assertions:**
  - Transaction rolls back completely via SQLite WAL rollback mechanics.
  - Cycle `sample_count` is not incremented.
  - Subsequent ingestion attempt succeeds cleanly.
  - `PRAGMA integrity_check` returns `ok`.
- **Database Invariant Tag:** `INV-ACID-01 (SQLite WAL Transactional Atomicity)`

---
*End of Phase 2 Canonical Test Inventory (HBRIDGE-PHASE2-TEST-INVENTORY-v1.0.0)*
