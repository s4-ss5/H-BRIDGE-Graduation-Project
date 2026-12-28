# H-BRIDGE — Phase 2 Canonical Test Inventory (v1.1.0)
## Test Specifications, Acceptance Criteria, Security Invariants & Pytest Mapping Matrix
### Document Reference: HBRIDGE-PHASE2-TEST-INVENTORY-v1.1.0

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Component** | Phase 2: Evidence Ingestion & Cycle Processing Subsystem |
| **Document Version** | 1.1.0 (Post-Audit Correction Pass) |
| **Date** | 2026-11-18 |
| **Authoring Body** | H-BRIDGE Quality Engineering & Security Verification Team |
| **Governing Plan** | Master Plan v1.4.5 § Required Tests / ADR-002, ADR-013, ADR-016 |
| **Total Canonical Tests** | 23 Canonical Tests |
| **Verification State** | **SPECIFICATION CORRECTED (Implementation Awaiting Authorization)** |

---

## 1. Master Test Suite Matrix (23 Canonical Tests)

```
+---------------+------------------------+------------------------------------+-----------------------------------+-------------------------------------------------------------+
| Test ID       | Category               | Target Functional Scope            | Target Pytest File                | Proposed Pytest Function Signature                          |
+---------------+------------------------+------------------------------------+-----------------------------------+-------------------------------------------------------------+
| TC-CYCLE-01   | Cycle Lifecycle        | 21-day window transition (N>=15)   | test_cycle_lifecycle.py           | test_tc_cycle_01_boundary_transition_n15()                  |
| TC-CYCLE-02   | Cycle Lifecycle        | 72-hour maturation cooling epoch   | test_cycle_lifecycle.py           | test_tc_cycle_02_maturation_cooling_epoch()                |
| TC-CYCLE-03   | Cycle Lifecycle        | 21-day rollover on N < 15          | test_cycle_lifecycle.py           | test_tc_cycle_03_low_frequency_rollover()                  |
| TC-ELIG-01    | Evidence Admission     | Server-verified Tier 2A admission  | test_evidence_ingestion.py        | test_tc_elig_01_tier_2a_stepup_verified_admission()        |
| TC-ELIG-02    | Evidence Isolation     | Passive Tier 2B shadow isolation   | test_evidence_ingestion.py        | test_tc_elig_02_tier_2b_passive_shadow_isolation()         |
| TC-ELIG-03    | Audit Retention        | Non-destructive exclusion storage  | test_evidence_ingestion.py        | test_tc_elig_03_non_destructive_exclusion_retained()       |
| TC-ELIG-04    | Eligibility Gating     | Tier 2B excluded from N_min count  | test_cycle_lifecycle.py           | test_tc_elig_04_tier_2b_excluded_from_nmin_gating()        |
| TC-DEDUP-01   | Deduplication          | Idempotent duplicate replay        | test_evidence_ingestion.py        | test_tc_dedup_01_idempotent_duplicate_replay()             |
| TC-DEDUP-02   | Anti-Tampering         | Payload change on same tx rejected | test_evidence_ingestion.py        | test_tc_dedup_02_altered_payload_rejection()               |
| TC-TAMPER-01  | Envelope Integrity     | Metadata tampering inside envelope | test_evidence_ingestion.py        | test_tc_tamper_01_metadata_tampering_rejected()            |
| TC-SEC-01     | Security Verification  | Client forged step-up rejected     | test_evidence_ingestion.py        | test_tc_sec_01_forged_stepup_claim_rejected()              |
| TC-SEC-02     | Security Verification  | Expired challenge rejection        | test_evidence_ingestion.py        | test_tc_sec_02_expired_challenge_rejected()                |
| TC-REPLAY-01  | Challenge Replay       | Cross-tx challenge reuse blocked   | test_evidence_ingestion.py        | test_tc_replay_01_cross_tx_challenge_reuse_blocked()       |
| TC-SEC-03     | Security Verification  | Cross-user evidence injection      | test_evidence_ingestion.py        | test_tc_sec_03_cross_user_submission_blocked()             |
| TC-CONC-01    | Concurrency            | Concurrent duplicate ingestion     | test_adaptive_security.py         | test_tc_conc_01_concurrent_duplicate_ingestion()           |
| TC-CONC-02    | Concurrency            | Concurrent cycle provisioning      | test_cycle_lifecycle.py           | test_tc_conc_02_concurrent_cycle_provisioning()            |
| TC-CONC-03    | Concurrency            | Concurrent boundary evaluation     | test_cycle_lifecycle.py           | test_tc_conc_03_concurrent_boundary_evaluation()           |
| TC-BOUND-01   | Timing & Skew          | Timestamp skew tolerance (+-300s)  | test_evidence_ingestion.py        | test_tc_bound_01_timestamp_skew_tolerance()                |
| TC-VAL-01     | Numerical Validation   | NaN and +/-Infinity rejection      | test_adaptive_security.py         | test_tc_val_01_nan_and_infinity_rejection()                |
| TC-VAL-02     | Numerical Validation   | Missing/extra features handling    | test_adaptive_security.py         | test_tc_val_02_missing_and_extra_features_contract()       |
| TC-ACID-01    | Atomic Rollback        | Ingestion failure rolls back cycle  | test_adaptive_security.py         | test_tc_acid_01_atomic_multi_table_rollback()               |
| TC-CRASH-01   | Crash Resilience       | Process crash during commit WAL     | test_adaptive_security.py         | test_tc_crash_01_process_crash_wal_recovery()               |
| TC-INV-01     | Core Invariant         | Zero adaptive profile mutations    | test_adaptive_security.py         | test_tc_inv_01_zero_adaptive_profile_mutations()            |
+---------------+------------------------+------------------------------------+-----------------------------------+-------------------------------------------------------------+
```

---

## 2. Detailed Canonical Test Specifications

### TC-CYCLE-01: 21-Day Collection Window State Transition
- **Objective:** Verify open cycle transitions to `'MATURING'` at `closes_at` when $N_{\text{2A}} \ge 15$.
- **Preconditions:** Active cycle in `'COLLECTING'`, `tier_2a_count = 16`, `tier_2b_count = 30`.
- **Inputs:** Evaluation trigger at $T = \text{closes\_at} + 1\text{ s}$.
- **Acceptance Criteria & Assertions:**
  - Status updates from `'COLLECTING'` $\rightarrow$ `'MATURING'`.
  - `maturation_due_at` stamped as $\text{closes\_at} + 72\text{ hours}$ (259,200 seconds).
  - Cycle freezes evidence admission; subsequent ingestion triggers cycle $N+1$.
- **Pytest Target:** `backend/tests/test_cycle_lifecycle.py::test_tc_cycle_01_boundary_transition_n15`
- **Status:** **Specification Corrected**

### TC-CYCLE-02: 72-Hour Maturation Cooling Epoch Enforcement
- **Objective:** Ensure cycle cannot be evaluated prior to 72 hours cooling.
- **Preconditions:** Cycle in `'MATURING'` with `maturation_due_at = T_m`.
- **Inputs:** Call at $T = T_m - 30\text{ s}$ vs. $T = T_m + 1\text{ s}$.
- **Acceptance Criteria & Assertions:**
  - Premature call raises `MaturationWindowViolationException`; status remains `'MATURING'`.
  - Mature call succeeds; status transitions to `'EVALUATED'`.
- **Pytest Target:** `backend/tests/test_cycle_lifecycle.py::test_tc_cycle_02_maturation_cooling_epoch`
- **Status:** **Specification Corrected**

### TC-CYCLE-03: Low-Frequency 21-Day Rollover Extension Trigger
- **Objective:** Verify open cycle with $N_{\text{2A}} < 15$ extends collection by 21 days (max 2 extensions).
- **Preconditions:** Cycle in `'COLLECTING'`, `tier_2a_count = 9`, `extensions = 0`.
- **Inputs:** Evaluation trigger at $T = \text{closes\_at} + 1\text{ s}$.
- **Acceptance Criteria & Assertions:**
  - `closes_at` extended by $+21$ calendar days.
  - Extension counter increments to 1. Status remains `'COLLECTING'`.
  - At extension 2 (Day 63) with $N_{\text{2A}} < 15$: enters final 72h window, then closes as `'ABORTED'` with `INSUFFICIENT_EVIDENCE`.
- **Pytest Target:** `backend/tests/test_cycle_lifecycle.py::test_tc_cycle_03_low_frequency_rollover`
- **Status:** **Specification Corrected**

### TC-ELIG-01: Server-Verified Tier 2A Evidence Admission
- **Objective:** Verify evidence backed by verified `StepUpChallenge` is admitted as Tier 2A.
- **Preconditions:** Transaction exists; `StepUpChallenge.is_verified == True`, `attempts <= 3`.
- **Inputs:** Ingestion request with valid `transaction_id` and canonical envelope.
- **Acceptance Criteria & Assertions:**
  - `evidence_transactions` row created with `evidence_tier = 'TIER_2A_STEP_UP'`, `is_step_up_verified = True`.
  - `adaptive_cycles.tier_2a_count` and `sample_count` increment by 1.
- **Pytest Target:** `backend/tests/test_evidence_ingestion.py::test_tc_elig_01_tier_2a_stepup_verified_admission`
- **Status:** **Specification Corrected**

### TC-ELIG-02: Passive Tier 2B Evidence Shadow Isolation
- **Objective:** Verify routine transaction telemetry is admitted as Tier 2B ($w=0.0$).
- **Preconditions:** Transaction exists; no `StepUpChallenge` record exists.
- **Inputs:** Ingestion request for routine transaction.
- **Acceptance Criteria & Assertions:**
  - Row created with `evidence_tier = 'TIER_2B_PASSIVE'`, `is_step_up_verified = False`.
  - `adaptive_cycles.tier_2b_count` increments by 1; `tier_2a_count` unchanged.
- **Pytest Target:** `backend/tests/test_evidence_ingestion.py::test_tc_elig_02_tier_2b_passive_shadow_isolation`
- **Status:** **Specification Corrected**

### TC-ELIG-03: Non-Destructive Exclusion for Failed / Expired Step-Up
- **Objective:** Verify failed step-up challenges are persisted with `status = 'EXCLUDED'` and never deleted.
- **Preconditions:** `StepUpChallenge` has `is_verified == False` or `attempts >= 3`.
- **Inputs:** Ingestion request for the failed transaction.
- **Acceptance Criteria & Assertions:**
  - Row persisted with `status = 'EXCLUDED'`, `exclusion_reason_code = 'STEP_UP_FAILED'`.
  - Zero rows deleted; table count increments.
- **Pytest Target:** `backend/tests/test_evidence_ingestion.py::test_tc_elig_03_non_destructive_exclusion_retained`
- **Status:** **Specification Corrected**

### TC-ELIG-04: Tier 2B Sample-Count Exclusion from Maturation Gating
- **Objective:** Prove accumulation of 50 Tier 2B passive samples cannot trigger maturation.
- **Preconditions:** Cycle in `'COLLECTING'`, `tier_2b_count = 50`, `tier_2a_count = 8` ($< 15$).
- **Inputs:** Evaluation trigger at $T = \text{closes\_at} + 1\text{ s}$.
- **Acceptance Criteria & Assertions:**
  - Status does NOT transition to `'MATURING'`; triggers 21-day rollover extension.
- **Pytest Target:** `backend/tests/test_cycle_lifecycle.py::test_tc_elig_04_tier_2b_excluded_from_nmin_gating`
- **Status:** **Specification Corrected**

### TC-DEDUP-01: Cryptographic Deduplication via Unique `transaction_id`
- **Objective:** Verify identical resubmission returns HTTP 200 without duplicate rows.
- **Preconditions:** Evidence record exists for `transaction_id = 101`.
- **Inputs:** Resubmit identical canonical envelope for `transaction_id = 101`.
- **Acceptance Criteria & Assertions:**
  - Returns HTTP 200 with existing evidence ID. Row count in `evidence_transactions` unchanged.
- **Pytest Target:** `backend/tests/test_evidence_ingestion.py::test_tc_dedup_01_idempotent_duplicate_replay`
- **Status:** **Specification Corrected**

### TC-DEDUP-02: Anti-Tampering Rejection on Altered Feature Payload
- **Objective:** Reject ingestion when client submits altered features for an existing transaction.
- **Preconditions:** Evidence exists for `transaction_id = 102`.
- **Inputs:** Submit altered feature vector for `transaction_id = 102`.
- **Acceptance Criteria & Assertions:**
  - Raises HTTP 409 Conflict (`PAYLOAD_TAMPER_DETECTED`). Write rejected.
- **Pytest Target:** `backend/tests/test_evidence_ingestion.py::test_tc_dedup_02_altered_payload_rejection`
- **Status:** **Specification Corrected**

### TC-TAMPER-01: Canonical Envelope Metadata Tampering Rejection
- **Objective:** Reject ingestion if client tampers with metadata fields (`user_id`, `observed_at`, `challenge_id`) inside the canonical envelope.
- **Inputs:** Submit envelope where `provenance.user_id` or `observed_at` was altered after digest computation.
- **Acceptance Criteria & Assertions:**
  - Re-computed RFC 8785 digest does not match `integrity.payload_digest`.
  - Raises HTTP 422 Unprocessable Entity (`CANONICAL_DIGEST_MISMATCH`). Write rejected.
- **Pytest Target:** `backend/tests/test_evidence_ingestion.py::test_tc_tamper_01_metadata_tampering_rejected`
- **Status:** **Specification Corrected**

### TC-SEC-01: Client Forged Step-Up Claim Rejection
- **Objective:** Prove client attempts to pass forged step-up claims are overridden by server database truth.
- **Preconditions:** Transaction has no verified `StepUpChallenge`.
- **Inputs:** Client passes envelope claiming `event_type = "TRANSACTION_STEP_UP_VERIFIED"`.
- **Acceptance Criteria & Assertions:**
  - Server queries internal database; classifies record as `TIER_2B_PASSIVE` (`is_step_up_verified = False`).
- **Pytest Target:** `backend/tests/test_evidence_ingestion.py::test_tc_sec_01_forged_stepup_claim_rejected`
- **Status:** **Specification Corrected**

### TC-SEC-02: Challenge Expiration Rejection
- **Objective:** Reject challenge where `observed_at > expires_at`.
- **Preconditions:** `StepUpChallenge` has `observed_at > expires_at`.
- **Inputs:** Ingestion request for expired transaction.
- **Acceptance Criteria & Assertions:**
  - Row created with `status = 'EXCLUDED'`, `exclusion_reason_code = 'STEP_UP_EXPIRED'`.
- **Pytest Target:** `backend/tests/test_evidence_ingestion.py::test_tc_sec_02_expired_challenge_rejected`
- **Status:** **Specification Corrected**

### TC-REPLAY-01: Cross-Transaction Challenge Reuse Blocked
- **Objective:** Prevent an attacker from re-using `challenge_id` from transaction A to substantiate transaction B.
- **Preconditions:** Challenge 55 was verified for transaction A.
- **Inputs:** Submit evidence for transaction B attempting to reference challenge 55.
- **Acceptance Criteria & Assertions:**
  - Server verifies `step_up_challenges.transaction_id == tx_B.id`. Mismatch detected.
  - Raises HTTP 409 Conflict (`CHALLENGE_TRANSACTION_MISMATCH`).
- **Pytest Target:** `backend/tests/test_evidence_ingestion.py::test_tc_replay_01_cross_tx_challenge_reuse_blocked`
- **Status:** **Specification Corrected**

### TC-SEC-03: Cross-User Evidence Submission Rejection
- **Objective:** Prevent authenticated User A from submitting telemetry for User B's transaction.
- **Preconditions:** User A authenticated with JWT token.
- **Inputs:** Submission specifying `transaction_id` belonging to User B.
- **Acceptance Criteria & Assertions:**
  - Raises HTTP 403 Forbidden (`CrossUserViolationException`).
- **Pytest Target:** `backend/tests/test_evidence_ingestion.py::test_tc_sec_03_cross_user_submission_blocked`
- **Status:** **Specification Corrected**

### TC-CONC-01: Concurrent Duplicate Ingestion Race Condition
- **Objective:** Verify SQLite write serialization handles simultaneous identical submissions without race errors.
- **Inputs:** 10 threads submit identical ingestion request simultaneously.
- **Acceptance Criteria & Assertions:**
  - Exactly one thread inserts; 9 threads catch constraint and return idempotent HTTP 200. Exactly 1 row in DB.
- **Pytest Target:** `backend/tests/test_adaptive_security.py::test_tc_conc_01_concurrent_duplicate_ingestion`
- **Status:** **Specification Corrected**

### TC-CONC-02: Concurrent Initial Cycle Provisioning Race Condition
- **Objective:** Prevent concurrent threads from creating duplicate active cycles for the same user/device pair.
- **Preconditions:** User/device pair has zero existing cycles.
- **Inputs:** 5 concurrent threads ingest evidence simultaneously.
- **Acceptance Criteria & Assertions:**
  - Exactly 1 cycle provisioned with `cycle_number = 1`; `uq_user_dev_cycle` prevents duplicates.
- **Pytest Target:** `backend/tests/test_cycle_lifecycle.py::test_tc_conc_02_concurrent_cycle_provisioning`
- **Status:** **Specification Corrected**

### TC-CONC-03: Concurrent Cycle Boundary Evaluation Race
- **Objective:** Prevent racing workers from double-extending or prematurely closing an open cycle at Day 21.
- **Inputs:** 4 concurrent threads execute `evaluate_cycle_boundary()` at Day 21.
- **Acceptance Criteria & Assertions:**
  - Exactly one thread applies the extension (+21 days); other 3 threads detect no-op. Extension count increments by exactly 1.
- **Pytest Target:** `backend/tests/test_cycle_lifecycle.py::test_tc_conc_03_concurrent_boundary_evaluation`
- **Status:** **Specification Corrected**

### TC-BOUND-01: Timestamp Skew Tolerance Window ($\pm 300\text{s}$)
- **Objective:** Verify telemetry with skew $\le \pm 300\text{s}$ is accepted; skew $> 300\text{s}$ is rejected.
- **Inputs:** Payloads at $T_{\text{server}} - 150\text{s}$ (accepted), $T_{\text{server}} - 350\text{s}$ (rejected).
- **Acceptance Criteria & Assertions:**
  - Ingestion succeeds for $\le 300\text{s}$; raises HTTP 422 for $> 300\text{s}$.
- **Pytest Target:** `backend/tests/test_evidence_ingestion.py::test_tc_bound_01_timestamp_skew_tolerance`
- **Status:** **Specification Corrected**

### TC-VAL-01: Numerical Floating-Point Validation (NaN and $\pm\infty$)
- **Objective:** Ensure feature dictionary containing NaN, $+\infty$, or $-\infty$ is rejected before database insertion.
- **Inputs:** Feature payload with `"bhs_dwell_time_mean": float('nan')`.
- **Acceptance Criteria & Assertions:**
  - Raises HTTP 422 Unprocessable Entity (`TelemetryValidationException`). Zero rows inserted.
- **Pytest Target:** `backend/tests/test_adaptive_security.py::test_tc_val_01_nan_and_infinity_rejection`
- **Status:** **Specification Corrected**

### TC-VAL-02: Feature Dimensionality & Missing/Extra Feature Contract
- **Objective:** Verify extra features are rejected/stripped and missing features map to null without violating the 31D contract.
- **Inputs:** Payload with 26 valid features + 1 missing + 2 unexpected extra features.
- **Acceptance Criteria & Assertions:**
  - Missing feature recorded as null; serving vector dynamically receives neutral prior $z=1.0$.
- **Pytest Target:** `backend/tests/test_adaptive_security.py::test_tc_val_02_missing_and_extra_features_contract`
- **Status:** **Specification Corrected**

### TC-ACID-01: Atomic Multi-Table Rollback on Operational Error
- **Objective:** Verify database error during commit rolls back both evidence insertion and cycle count updates.
- **Inputs:** Simulated database error injected during transaction commit.
- **Acceptance Criteria & Assertions:**
  - Both operations unwind; cycle `sample_count` does not increment; SQLite WAL remains clean.
- **Pytest Target:** `backend/tests/test_adaptive_security.py::test_tc_acid_01_atomic_multi_table_rollback`
- **Status:** **Specification Corrected**

### TC-CRASH-01: Process Crash & SQLite WAL Replay Resilience
- **Objective:** Ensure sudden process termination mid-ingestion leaves zero torn pages in SQLite WAL.
- **Inputs:** Uncommitted transaction active; simulate abrupt termination.
- **Acceptance Criteria & Assertions:**
  - Subsequent connection replays WAL safely; database passes `PRAGMA integrity_check` cleanly.
- **Pytest Target:** `backend/tests/test_adaptive_security.py::test_tc_crash_01_process_crash_wal_recovery`
- **Status:** **Specification Corrected**

### TC-INV-01: Zero Adaptive Profile Mutations Invariant
- **Objective:** Guarantee Phase 2 evidence ingestion performs strictly zero writes to `adaptive_profiles`.
- **Inputs:** Execute full Phase 2 ingestion suite (100 Tier 2A and Tier 2B transactions).
- **Acceptance Criteria & Assertions:**
  - `adaptive_profiles` table remains 100% byte-identical and unmodified.
- **Pytest Target:** `backend/tests/test_adaptive_security.py::test_tc_inv_01_zero_adaptive_profile_mutations`
- **Status:** **Specification Corrected**

---
*End of Phase 2 Canonical Test Inventory (HBRIDGE-PHASE2-TEST-INVENTORY-v1.1.0)*
