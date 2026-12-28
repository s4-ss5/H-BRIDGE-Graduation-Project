# H-BRIDGE — Phase 2 Canonical Test Inventory (v1.0.1)
## Comprehensive Test Specifications, Security Invariants, Boundary Cases & Verification Matrix
### Document Reference: HBRIDGE-PHASE2-TEST-INVENTORY-v1.0.1

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Component** | Phase 2: Evidence Ingestion & Cycle Processing Subsystem |
| **Document Version** | 1.0.1 (Expanded to 23 Canonical Test Specifications) |
| **Date** | 2026-11-17 |
| **Authoring Body** | H-BRIDGE Quality Engineering & Security Verification Team |
| **Governing Plan** | Master Plan v1.4.5 / ADR-002, ADR-013, ADR-016 |
| **Execution Status** | **SPECIFIED (Execution Authorized upon Phase 2 Implementation Approval)** |

---

## 1. Master Test Suite Matrix (23 Canonical Tests)

```
+---------------+------------------------+------------------------------------+--------------------------+-----------------+
| Test ID       | Category               | Target Functional Scope            | Governing Invariant      | Execution Phase |
+---------------+------------------------+------------------------------------+--------------------------+-----------------+
| TC-CYCLE-01   | Cycle Lifecycle        | 21-day window transition (N>=15)   | ADR-013 Epoch Gating     | Phase 2         |
| TC-CYCLE-02   | Cycle Lifecycle        | 72-hour maturation cooling epoch   | ADR-013 Dispute Cooling  | Phase 2         |
| TC-CYCLE-03   | Cycle Lifecycle        | 21-day rollover on N < 15          | Low-Frequency Rollover   | Phase 2         |
| TC-ELIG-01    | Evidence Admission     | Server-verified Tier 2A admission  | ADR-002 Ground Truth     | Phase 2         |
| TC-ELIG-02    | Evidence Isolation     | Passive Tier 2B shadow isolation   | ADR-002 Tier Isolation   | Phase 2         |
| TC-ELIG-03    | Audit Retention        | Non-destructive exclusion storage  | ADR-016 Audit Trail      | Phase 2         |
| TC-ELIG-04    | Eligibility Gating     | Tier 2B excluded from N_min count  | ADR-013 Gating Invariant | Phase 2         |
| TC-DEDUP-01   | Deduplication          | Idempotent duplicate replay        | uq_evidence_tx           | Phase 2         |
| TC-DEDUP-02   | Anti-Tampering         | Payload change on same tx rejected | Integrity Digest Match   | Phase 2         |
| TC-SEC-01     | Security Verification  | Client forged step-up rejected     | Server-Side Truth        | Phase 2         |
| TC-SEC-02     | Security Verification  | Expired/replayed challenge rejected| Single-Use Challenge     | Phase 2         |
| TC-SEC-03     | Security Verification  | Cross-user evidence injection      | Composite FK Isolation   | Phase 2         |
| TC-CONC-01    | Concurrency            | Concurrent duplicate submission    | SQLite Write Serializ.   | Phase 2         |
| TC-CONC-02    | Concurrency            | Concurrent cycle provisioning      | uq_user_dev_cycle        | Phase 2         |
| TC-BOUND-01   | Timing & Skew          | Timestamp skew tolerance (+-300s)  | Clock Skew Window        | Phase 2         |
| TC-BOUND-02   | Timing & Skew          | Exact boundary millisecond checks  | Strict Epoch Millis      | Phase 2         |
| TC-VAL-01     | Numerical Validation   | NaN and +/-Infinity rejection      | Finite IEEE 754 Floats   | Phase 2         |
| TC-VAL-02     | Numerical Validation   | Missing/extra features handling    | 31D Serving Contract     | Phase 2         |
| TC-ACID-01    | Transactional Atomicity| Ingestion failure rolls back cycle | WAL Atomicity            | Phase 2         |
| TC-CRASH-01   | Crash Resilience       | Process crash during commit        | WAL Journal Replay       | Phase 2         |
| TC-CRASH-02   | Crash Resilience       | Hard SIGKILL recovery drill        | SQLite WAL Integrity     | Phase 2         |
| TC-INV-01     | Core Invariant         | Zero adaptive profile mutations    | Profile Immutability     | Phase 2         |
| TC-INV-02     | Core Invariant         | Zero banking ledger mutations      | Banking Conservation     | Phase 2         |
+---------------+------------------------+------------------------------------+--------------------------+-----------------+
```

---

## 2. Detailed Test Specifications

### TC-CYCLE-01: 21-Day Collection Window State Transition
- **Objective:** Verify that an open cycle with $\ge 15$ Tier 2A samples enters `'MATURING'` at `closes_at`.
- **Preconditions:** Registered user and device exist; cycle in status `'COLLECTING'`, `tier_2a_count = 18`, `tier_2b_count = 40`.
- **Inputs:** Evaluation trigger at $T = \text{closes\_at} + 1\text{ s}$.
- **Expected Results:** Status transitions to `'MATURING'`; `maturation_due_at` stamped as `closes_at + 72 hours`.
- **Database Assertions:** `SELECT status FROM adaptive_cycles WHERE id = :id` returns `'MATURING'`.
- **Security Invariant:** Only cycles meeting the $N_{\text{min}} = 15$ ground-truth threshold may mature.

### TC-CYCLE-02: 72-Hour Maturation Cooling Epoch Enforcement
- **Objective:** Ensure cycle cannot be evaluated before 72 hours have elapsed.
- **Preconditions:** Cycle in status `'MATURING'` with `maturation_due_at = T_m`.
- **Inputs:** Evaluation at $T = T_m - 60\text{ s}$ (premature) vs. $T = T_m + 1\text{ s}$ (mature).
- **Expected Results:** Premature evaluation raises `MaturationWindowViolationException`; mature evaluation succeeds, setting status to `'EVALUATED'`.
- **Database Assertions:** Premature call leaves status `'MATURING'`; valid call updates status to `'EVALUATED'`.

### TC-CYCLE-03: Low-Frequency 21-Day Rollover Extension Trigger
- **Objective:** Verify that an open cycle with $< 15$ Tier 2A samples extends collection by 21 days rather than aborting.
- **Preconditions:** Cycle in `'COLLECTING'`, `tier_2a_count = 8` ($< 15$), `extensions = 0`.
- **Inputs:** Evaluation trigger at $T = \text{closes\_at} + 1\text{ s}$.
- **Expected Results:** `closes_at` extended by $+21$ calendar days; cycle status remains `'COLLECTING'` (or `'ROLLED_OVER'`).
- **Database Assertions:** `adaptive_cycles.closes_at` increases by 1,814,400 seconds.

### TC-ELIG-01: Server-Verified Tier 2A Evidence Admission
- **Objective:** Verify that evidence backed by a verified `StepUpChallenge` (`is_verified = True`) is admitted as Tier 2A.
- **Preconditions:** Transaction exists; `StepUpChallenge` has `is_verified = True`, `attempts <= 3`, not expired.
- **Inputs:** Ingestion request with valid `transaction_id` and 27-dimensional feature vector.
- **Expected Results:** `evidence_transactions` row created with `evidence_tier = 'TIER_2A_STEP_UP'`, `is_step_up_verified = True`.
- **Database Assertions:** `adaptive_cycles.tier_2a_count` increments by 1; `sample_count` increments by 1.

### TC-ELIG-02: Passive Tier 2B Evidence Shadow Isolation
- **Objective:** Verify routine transaction telemetry without step-up is admitted as Tier 2B with zero statistical weight.
- **Preconditions:** Transaction exists; no `StepUpChallenge` record exists.
- **Inputs:** Ingestion request with routine `transaction_id`.
- **Expected Results:** Row created with `evidence_tier = 'TIER_2B_PASSIVE'`, `is_step_up_verified = False`.
- **Database Assertions:** `adaptive_cycles.tier_2b_count` increments by 1; `tier_2a_count` remains unchanged.

### TC-ELIG-03: Non-Destructive Exclusion for Failed / Expired Step-Up
- **Objective:** Verify failed step-up challenges are persisted with `status = 'EXCLUDED'` and never physically deleted.
- **Preconditions:** `StepUpChallenge` has `is_verified = False` or `attempts >= 3`.
- **Inputs:** Ingestion request for the failed transaction.
- **Expected Results:** Row persisted with `status = 'EXCLUDED'`, `exclusion_reason_code = 'STEP_UP_FAILED'`. Zero rows deleted.
- **Database Assertions:** `SELECT count(*) FROM evidence_transactions` increments.

### TC-ELIG-04: Tier 2B Sample-Count Exclusion from Maturation
- **Objective:** Prove that an accumulation of 50 Tier 2B passive samples cannot trigger cycle maturation.
- **Preconditions:** Cycle in `'COLLECTING'`, `tier_2b_count = 50`, `tier_2a_count = 5` ($< 15$).
- **Inputs:** Evaluation trigger at $T = \text{closes\_at} + 1\text{ s}$.
- **Expected Results:** Cycle is NOT transitioned to `'MATURING'`; 21-day extension triggered.
- **Database Assertions:** Status remains `'COLLECTING'` / `'ROLLED_OVER'`.

### TC-DEDUP-01: Cryptographic Deduplication via Unique `transaction_id`
- **Objective:** Verify exact duplicate ingestion calls return idempotent HTTP 200 without creating duplicate database rows.
- **Preconditions:** Evidence record already committed for `transaction_id = 101`.
- **Inputs:** Resubmit identical feature payload for `transaction_id = 101`.
- **Expected Results:** Returns HTTP 200 with existing evidence record ID; no database exception leaked.
- **Database Assertions:** Row count in `evidence_transactions` remains exactly 1.

### TC-DEDUP-02: Anti-Tampering Rejection on Altered Payload
- **Objective:** Reject ingestion when client attempts to submit different feature telemetry for an already-ingested transaction.
- **Preconditions:** Evidence committed for `transaction_id = 102`.
- **Inputs:** Submit modified feature vector for `transaction_id = 102`.
- **Expected Results:** Raises HTTP 409 Conflict (`PAYLOAD_TAMPER_DETECTED`).
- **Database Assertions:** Existing evidence record and stored digest remain unaltered.

### TC-SEC-01: Client Forged Step-Up Claim Rejection
- **Objective:** Prove that client claims of step-up verification are ignored; server database state governs.
- **Preconditions:** Transaction has no verified `StepUpChallenge`.
- **Inputs:** Client passes forged payload attempting to claim Tier 2A.
- **Expected Results:** Server validates database; classifies record as `TIER_2B_PASSIVE` (`is_step_up_verified = False`).
- **Security Invariant:** Client cannot elevate evidence privilege.

### TC-SEC-02: Challenge Replay & Expired Challenge Rejection
- **Objective:** Ensure expired or previously consumed step-up challenges cannot grant Tier 2A status.
- **Preconditions:** `StepUpChallenge` has `observed_at > expires_at`.
- **Inputs:** Ingestion request for expired transaction.
- **Expected Results:** Classified as `status = 'EXCLUDED'`, `exclusion_reason_code = 'STEP_UP_EXPIRED'`.
- **Security Invariant:** Expired authentication tokens are completely invalidated.

### TC-SEC-03: Cross-User Evidence Submission Rejection
- **Objective:** Prevent an authenticated user from ingesting telemetry for another user's account or device.
- **Preconditions:** User A authenticated with JWT token.
- **Inputs:** Submission specifying `user_id = User_B` or `transaction_id` belonging to User B.
- **Expected Results:** Raises HTTP 403 Forbidden (`CrossUserViolationException`).
- **Security Invariant:** Strict tenant and identity isolation.

### TC-CONC-01: Concurrent Duplicate Ingestion Race Condition
- **Objective:** Verify SQLite write serialization handles simultaneous identical submissions without duplicate rows or corrupt state.
- **Preconditions:** Fresh transaction.
- **Inputs:** 10 threads submit identical ingestion request simultaneously.
- **Expected Results:** Exactly one thread performs initial insert; 9 threads receive idempotent success; 0 deadlocks.
- **Database Assertions:** Exactly 1 row in `evidence_transactions`.

### TC-CONC-02: Concurrent Initial Cycle Provisioning Race Condition
- **Objective:** Prevent concurrent threads from creating duplicate active cycles for the same user/device pair.
- **Preconditions:** User/device pair has zero existing cycles.
- **Inputs:** 5 concurrent threads ingest evidence simultaneously.
- **Expected Results:** Exactly 1 cycle provisioned with `cycle_number = 1`; unique constraint `uq_user_dev_cycle` prevents duplicates.
- **Database Assertions:** Exactly 1 row in `adaptive_cycles`.

### TC-BOUND-01: Timestamp Skew Tolerance Window ($\pm 300\text{s}$)
- **Objective:** Verify telemetry with timestamp skew within $\pm 300\text{ seconds}$ is accepted; skew $> 300\text{ seconds}$ is rejected.
- **Inputs:** Test payloads at $T_{\text{server}} - 150\text{s}$ (accepted), $T_{\text{server}} + 150\text{s}$ (accepted), $T_{\text{server}} - 350\text{s}$ (rejected).
- **Expected Results:** Ingestion succeeds for $\le 300\text{s}$; raises HTTP 422 for $> 300\text{s}$.

### TC-BOUND-02: Exact Boundary Millisecond Checks
- **Objective:** Verify boundary precision at exactly 300,000 ms.
- **Inputs:** $T_{\text{server}} - 300,000\text{ ms}$ (accepted); $T_{\text{server}} - 300,001\text{ ms}$ (rejected).
- **Expected Results:** Exact boundary compliance verified without floating-point edge distortion.

### TC-VAL-01: Numerical Floating-Point Validation (NaN and $\pm\infty$)
- **Objective:** Ensure feature dictionary containing NaN, $+\infty$, or $-\infty$ is rejected before database insertion.
- **Inputs:** Feature payload with `"keystroke_dwell_time": float('nan')`.
- **Expected Results:** Raises HTTP 422 Unprocessable Entity (`TelemetryValidationException`).
- **Database Assertions:** Zero rows inserted.

### TC-VAL-02: Feature Dimensionality & Missing/Extra Feature Handling
- **Objective:** Verify unknown extra features are rejected/stripped and missing features are mapped to null without violating the 31D inference vector contract.
- **Inputs:** Payload with 26 valid features + 1 missing + 2 unexpected extra features.
- **Expected Results:** Missing feature recorded as null; extra features rejected or stripped; serving vector retains 31D neutral sentinel $z=1.0$.

### TC-ACID-01: Atomic Multi-Table Rollback on Operational Error
- **Objective:** Verify that database lock or operational exception rolls back both evidence insertion and cycle count updates.
- **Preconditions:** Simulated database error injected during transaction commit.
- **Expected Results:** Complete rollback; cycle `sample_count` does not increment; `PRAGMA integrity_check` returns `ok`.

### TC-CRASH-01: Process Crash & SQLite WAL Replay Resilience
- **Objective:** Ensure sudden process termination mid-ingestion leaves no torn pages or partial rows in SQLite WAL.
- **Preconditions:** Uncommitted database transaction active in worker process.
- **Inputs:** Terminate process abruptly (`os._exit(1)`).
- **Expected Results:** Subsequent connection replays WAL safely; database passes `PRAGMA integrity_check` cleanly.

### TC-CRASH-02: Subprocess Hard SIGKILL Recovery Drill
- **Objective:** Empirical verification of recovery from hard process kill during cycle boundary evaluation.
- **Preconditions:** In-process cycle evaluation running.
- **Inputs:** Issue hard kill command to subprocess.
- **Expected Results:** Database lock released after timeout; recovery script executes cleanly without manual repair.

### TC-INV-01: Zero Adaptive Profile Mutations Invariant
- **Objective:** Guarantee that Phase 2 evidence ingestion performs strictly zero writes to `adaptive_profiles`.
- **Preconditions:** Record SHA-256 and row count of `adaptive_profiles` before test suite run.
- **Inputs:** Execute full Phase 2 ingestion workflow (100 Tier 2A and Tier 2B transactions).
- **Expected Results:** `adaptive_profiles` table remains 100% byte-identical and unmodified.

### TC-INV-02: Zero Banking Ledger Mutations Invariant
- **Objective:** Guarantee that adaptive evidence ingestion has zero side effects on financial account balances or double-entry ledgers.
- **Preconditions:** Record account balances and ledger entries.
- **Inputs:** Ingest successful and failed evidence transactions.
- **Expected Results:** All account balances and double-entry conservation equations remain exact and unmodified.

---
*End of Phase 2 Canonical Test Inventory (HBRIDGE-PHASE2-TEST-INVENTORY-v1.0.1)*
