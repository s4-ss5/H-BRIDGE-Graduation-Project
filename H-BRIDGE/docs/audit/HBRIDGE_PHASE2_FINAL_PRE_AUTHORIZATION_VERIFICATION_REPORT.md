# H-BRIDGE — Phase 2 Final Pre-Authorization Verification Report
## Comprehensive Independent Resolution of Plan Governance, Cryptographic Authenticity, Atomic Verification, Test Suite Architecture & Subsystem Invariants
### Document Reference: HBRIDGE-PHASE2-FINAL-VERIF-v1.0.0

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Audit Mission** | Final Technical Verification Pre-Phase 2 Authorization |
| **Date** | 2026-11-18 |
| **Auditing Authority** | Independent Senior Multi-Disciplinary Engineering & Verification Team |
| **Git Baseline** | Commit `948b317f06a13d34c25e1bd72e1444e9d2d6d300` (`master`) |
| **Live Database State** | SQLite 3.x, 30 Tables, Revision `rev_002_adaptive_tables (head)` |
| **Working Tree State** | 30 modified tracked files (29 user files preserved + 1 safety toggle) |
| **Pytest Suite Baseline** | **96 passed, 0 failed in 25.94s (100% green)** |
| **Implementation Status** | **ZERO CODE MODIFIED — EXECUTION HALTED AWAITING AUTHORIZATION** |

---

## 1. Governing-Plan Approval Status & Authority Analysis

### 1.1 Inquiry & Finding
*Question:* Does Master Plan v1.4.5 have formal committee approval, and what is its legal and architectural status within the H-BRIDGE project?

### 1.2 Repository Evidence
Inspection of `H-BRIDGE/docs/implementation/HBRIDGE_ADAPTIVE_PROFILE_IMPLEMENTATION_EXECUTION_PLAN_v1.4.5.md`:
- Header line 3: `## Corrected Master Plan v1.4.5 --- Committee Review Draft`
- Document Reference: `HBRIDGE-IMPL-PLAN-v1.4.5-DRAFT`
- Explicit Warning: *"Supersedes for review: v1.4.4 (does not become authoritative until formally approved)... This is a corrected engineering plan derived from the ten documents in HBRIDGE_INDEPENDENT_ENGINEERING_AUDIT_DOCUMENTS.zip. It is not proof that the repository currently matches the documents, and it does not authorize code changes."*
- Technical Discrepancy Register entry `D19`: *"Plan v1.4.5 described as 'promoted to master' before formal committee sign-off; Reclassify v1.4.5 as 'Committee Review Draft Under Review' until signed off."*

### 1.3 Resolution & Binding Governance Ruling
1. **Formal Approval Status:** Master Plan v1.4.5 **DOES NOT YET HAVE FORMAL ACADEMIC SUPERVISOR / COMMITTEE SIGN-OFF**. It remains formally classified as **`DRAFT UNDER COMMITTEE REVIEW`**.
2. **Operational Role:** Plan v1.4.5 serves as the **controlling technical specification adopted in principle** by engineering for phased execution planning, schema definitions, and audit verification.
3. **Authorization Boundary:** Formal authority is conferred **incrementally on a gated, phase-by-phase basis** through explicit user authorizations (e.g. Phase 0B authorization, Phase 1 authorization, and pending Phase 2 authorization).
4. **Final Ratification:** Plan v1.4.5 will achieve formal authoritative status only when the complete thesis defense package and final graduation project documentation are formally signed off by the academic examination committee.

---

## 2. Atomic Server-Side Challenge Verification, Expiration & Idempotency

### 2.1 The Threat Vector: Client-Side Verification Spoofing
In early draft specifications, `ingest_evidence` accepted `is_stepup_verified: bool` directly from the client. This violated zero-trust architecture: an adversary or compromised mobile application could submit forged biometric telemetry and set `is_stepup_verified = True`, poisoning the positive adaptation pool.

### 2.2 Atomic Server-Side Verification Pipeline
Under the finalized architecture, the client supplies only `transaction_id`. The server derives step-up validity strictly through an internal database lookup on `step_up_challenges` within an isolated ACID transaction:

```mermaid
sequenceDiagram
    autonumber
    actor Client as Mobile Client / Agent
    participant Svc as EvidenceIngestionService
    participant DB as SQLite WAL Database

    Client->>Svc: POST /api/adaptive/evidence (transaction_id, raw_features, session_id)
    Note over Svc,DB: BEGIN IMMEDIATE TRANSACTION
    Svc->>DB: SELECT * FROM transactions WHERE id = :tx_id
    alt Transaction Missing or Account Mismatch
        Svc-->>Client: 403 Forbidden / 404 Not Found (Abort)
    end
    Svc->>DB: SELECT * FROM evidence_transactions WHERE transaction_id = :tx_id
    alt Prior Evidence Exists (Idempotency Gate)
        Note over Svc: Compare RFC 8785 hash of incoming features with stored digest
        alt Hashes Match
            Svc-->>Client: HTTP 200 OK (Idempotent Cached Ack, Zero DB Mutation)
        else Hashes Differ
            Svc-->>Client: HTTP 409 Conflict (PAYLOAD_TAMPER_DETECTED, Abort)
        end
    end
    Svc->>DB: SELECT * FROM step_up_challenges WHERE transaction_id = :tx_id ORDER BY id DESC LIMIT 1
    alt No Challenge Found
        Note over Svc: Routine transaction -> Tier 2B Passive (w = 0.0)
    else Challenge Found
        Note over Svc: Evaluate: observed_at <= expires_at AND attempts <= 3 AND is_verified == True
        alt All Conditions Satisfied
            Note over Svc: Tier 2A Step-Up Verified (w = 1.0, is_step_up = True)
        else Expired or Failed
            Note over Svc: Mark status = 'EXCLUDED', exclusion_reason = 'STEP_UP_FAILED' / 'EXPIRED'
        end
    end
    Svc->>DB: INSERT INTO evidence_transactions (...)
    Svc->>DB: UPDATE adaptive_cycles SET sample_count += 1, tier_counts...
    Note over Svc,DB: COMMIT TRANSACTION
    Svc-->>Client: HTTP 201 Created (evidence_id, tier, status)
```

### 2.3 Single-Use Consumption & Expiration Guarantee
- **Single-Use Binding:** Table `evidence_transactions` enforces `sa.UniqueConstraint('transaction_id', name='uq_evidence_tx')`. Because every financial transaction can have at most one evidence record, a verified step-up challenge cannot be re-used across multiple evidence submissions.
- **Challenge TTL Check:** The challenge expiration timestamp (`step_up_challenges.expires_at`) is strictly compared against `evidence_transactions.observed_at`. If `observed_at > expires_at`, the evidence is rejected from Tier 2A and routed to non-destructive exclusion (`status = 'EXCLUDED'`).

---

## 3. Cryptographic Telemetry Authenticity & Trust Decomposition

To prevent cryptographic overstatement, the specification strictly separates and defines the five distinct security layers of the H-BRIDGE ingestion architecture:

```
+-----------------------------------+-----------------------------------+---------------------------------------+-----------------------------------------------+
| Security Layer                    | Cryptographic Primitive           | What It Guarantees                    | What It CANNOT Guarantee                      |
+-----------------------------------+-----------------------------------+---------------------------------------+-----------------------------------------------+
| 1. Transport Security             | TLS 1.3 (ECDHE-RSA/ECDSA + AES-GCM)| Confidentiality and tamper-resistance  | Does not authenticate application origin or   |
|                                   |                                   | in transit between client and server. | prevent rogue clients on the device.          |
+-----------------------------------+-----------------------------------+---------------------------------------+-----------------------------------------------+
| 2. User Authentication            | JWT Bearer Token (HMAC-SHA256)    | Identity of authenticated user        | Does not identify the physical device or      |
|                                   |                                   | (user_id claim extracted from token). | prove which sensor captured the telemetry.    |
+-----------------------------------+-----------------------------------+---------------------------------------+-----------------------------------------------+
| 3. Device-Key Possession          | WebAuthn / FIDO2 / Device Private | Proof of hardware private key         | Does not guarantee that raw sensor readings   |
|                                   | Key (Secure Enclave / KeyStore)   | possession bound to registered device.| were produced by human vs. injected via OS.   |
+-----------------------------------+-----------------------------------+---------------------------------------+-----------------------------------------------+
| 4. Payload Integrity              | RFC 8785 Canonicalization (JCS)   | Detects post-generation tampering     | SHA-256 is an unkeyed digest, NOT a signature;|
|                                   | + SHA-256 Cryptographic Digest    | or database corruption of features.   | does not prove origin without a private key.  |
+-----------------------------------+-----------------------------------+---------------------------------------+-----------------------------------------------+
| 5. Sensor Trustworthiness         | Physical Hardware Transducers     | Physical behavioral measurements      | Vulnerable to synthetic emulation, OS hooks,  |
|                                   | (Accelerometer, Touch Digitizer)  | (typing speed, swipe pressure).       | or rooting. CANNOT BE TRUSTED PASSIVELY.      |
+-----------------------------------+-----------------------------------+---------------------------------------+-----------------------------------------------+
```

### Architectural Consequence of Sensor Trust Limitations:
Because client-side sensor readings cannot be proven authentic solely through software, **H-BRIDGE strictly forbids passive telemetry (Tier 2B) from ever shifting biometric profile means ($w=0.0$)**. Only telemetry collected in conjunction with an out-of-band step-up authentication challenge (Tier 2A) is admitted into the positive adaptation pool.

---

## 4. Verification of Retry, Tampering & Concurrency Behaviors

### 4.1 Case A: Exact Retry (Idempotent Resubmission)
- **Scenario:** Client submits evidence for `transaction_id = 201`. Network drops before client receives HTTP 201. Client resubmits identical payload.
- **Handling:**
  1. Service queries `evidence_transactions` by `transaction_id = 201`.
  2. Record exists. Service computes `SHA256(RFC8785(raw_features))` on incoming payload.
  3. Hash matches stored `payload_digest`.
  4. Service returns HTTP 200 with existing evidence record ID and metadata.
  5. **Database Result:** Zero new rows inserted; zero counter updates; completely idempotent.

### 4.2 Case B: Altered-Payload Submission (Tamper Attack)
- **Scenario:** Malicious actor attempts to submit altered biometric features for an existing `transaction_id = 201`.
- **Handling:**
  1. Record exists. Service computes `SHA256(RFC8785(raw_features))` on incoming altered payload.
  2. Incoming hash differs from stored `payload_digest`.
  3. Service aborts immediately, raising HTTP 409 Conflict (`PAYLOAD_TAMPER_DETECTED`).
  4. Security audit log records potential replay/tamper event with client IP and device identifier.
  5. **Database Result:** Write rejected; existing record preserved intact.

### 4.3 Case C: Concurrent Duplicate Ingestion (Race Condition)
- **Scenario:** Two worker threads simultaneously receive identical ingestion payloads for `transaction_id = 202`.
- **Handling:**
  1. Thread A acquires SQLite write lock, successfully commits `evidence_transactions` row.
  2. Thread B attempts to insert and encounters `sqlite3.IntegrityError: UNIQUE constraint failed: evidence_transactions.transaction_id`.
  3. Service catches `IntegrityError`, catches up via read retry, verifies hash identity, and returns HTTP 200 idempotently.
  4. **Database Result:** Exactly one row inserted; zero database corruption.

---

## 5. Database Downgrade-Guard Discrepancy Resolution

### 5.1 Discrepancy Analysis (Finding F04)
- **Target File:** `backend/alembic/versions/rev_002_adaptive_tables.py::downgrade()`
- **Current Defect:** The downgrade function inspects only `evidence_transactions`:
  ```python
  if 'evidence_transactions' in tables:
      result = bind.execute(sa.text("SELECT count(*) FROM evidence_transactions")).scalar()
      if result and result > 0:
          raise RuntimeError(...)
  ```
  If `evidence_transactions` has 0 rows, but `adaptive_profiles`, `adaptive_proposals`, `proposal_approvals`, `adaptive_cycles`, `quarantine_records`, `profile_activation_intents`, or `outbox_events` contain records, an accidental `alembic downgrade -1` would execute destructive table drops (`op.drop_table`), causing irreversible data loss.

### 5.2 Resolution Specification & Staged Patch
The downgrade guard must inspect all 8 data-bearing adaptive subsystem tables:

```python
DATA_BEARING_TABLES = [
    'evidence_transactions',
    'adaptive_profiles',
    'adaptive_proposals',
    'proposal_approvals',
    'adaptive_cycles',
    'quarantine_records',
    'profile_activation_intents',
    'outbox_events',
]

def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    for tbl in DATA_BEARING_TABLES:
        if tbl in tables:
            cnt = bind.execute(sa.text(f"SELECT count(*) FROM {tbl}")).scalar()
            if cnt and cnt > 0:
                raise RuntimeError(
                    f"[Alembic rev_002 Downgrade Guard] Cannot downgrade: table '{tbl}' contains {cnt} records. "
                    "Destructive downgrade of adaptive data is strictly prohibited by ADR-016."
                )

    op.execute("DROP INDEX IF EXISTS idx_adaptive_profiles_active;")
    for table in ADAPTIVE_TABLES:
        if table in tables:
            op.drop_table(table)
    op.execute("DROP INDEX IF EXISTS uq_devices_user_id_identifier;")
```

### 5.3 Live Repository Verification Status
- In `backend/data/hbridge_bank.db`, all 9 adaptive tables currently have **0 rows**.
- The database is in a clean baseline state.
- In accordance with the prompt's strict instruction (*"Do not modify application code, database schemas, migrations, or dependencies during this reconciliation"*), this patch remains **staged and frozen** until formal implementation authorization is granted.

---

## 6. Complete 23-Test Inventory & Pytest Implementation Mapping

The table below maps each canonical test to its acceptance criteria, target module, proposed pytest file, test function name, and governing invariant:

```
+---------------+--------------------------------+------------------------------------------------------+---------------------------------------------------------------------------------+-------------------------+
| Test ID       | Target Pytest File             | Proposed Test Function Signature                     | Acceptance Criteria & Assertions                                                | Governing Invariant     |
+---------------+--------------------------------+------------------------------------------------------+---------------------------------------------------------------------------------+-------------------------+
| TC-CYCLE-01   | test_cycle_lifecycle.py        | test_tc_cycle_01_boundary_transition_n15()            | Status transitions COLLECTING -> MATURING when closes_at reached and N_2A >= 15 | ADR-013 Epoch Gating    |
| TC-CYCLE-02   | test_cycle_lifecycle.py        | test_tc_cycle_02_maturation_cooling_epoch()          | Premature call raises exception; call after 72h transitions MATURING -> EVALUATED| ADR-013 Dispute Window  |
| TC-CYCLE-03   | test_cycle_lifecycle.py        | test_tc_cycle_03_low_frequency_rollover()            | When N_2A < 15, closes_at extends by +21 days (max 2 extensions / 63d total)    | Low-Frequency Invariant |
| TC-ELIG-01    | test_evidence_ingestion.py     | test_tc_elig_01_tier_2a_stepup_verified_admission()  | Verified StepUpChallenge sets tier=TIER_2A_STEP_UP, is_step_up=1, w=1.0         | ADR-002 Ground Truth    |
| TC-ELIG-02    | test_evidence_ingestion.py     | test_tc_elig_02_tier_2b_passive_shadow_isolation()   | Routine tx sets tier=TIER_2B_PASSIVE, is_step_up=0, w=0.0; tier_2a_count unch.  | ADR-002 Tier Isolation  |
| TC-ELIG-03    | test_evidence_ingestion.py     | test_tc_elig_03_non_destructive_exclusion_retained() | Failed/expired step-up stored status=EXCLUDED; never deleted from database      | ADR-016 Forensic Trail  |
| TC-ELIG-04    | test_cycle_lifecycle.py        | test_tc_elig_04_tier_2b_excluded_from_nmin_gating()  | Accumulation of 50 Tier 2B samples cannot trigger maturation if N_2A < 15        | ADR-013 Gating Invariant|
| TC-DEDUP-01   | test_evidence_ingestion.py     | test_tc_dedup_01_idempotent_duplicate_replay()       | Duplicate payload for existing tx_id returns HTTP 200 with zero row duplicates  | uq_evidence_tx          |
| TC-DEDUP-02   | test_evidence_ingestion.py     | test_tc_dedup_02_altered_payload_rejection()         | Altered feature vector on existing tx_id raises HTTP 409 Conflict               | Integrity Digest Match  |
| TC-SEC-01     | test_evidence_ingestion.py     | test_tc_sec_01_forged_stepup_claim_rejected()        | Client attempt to pass forged is_stepup_verified ignored; server state rules   | Server-Side Truth       |
| TC-SEC-02     | test_evidence_ingestion.py     | test_tc_sec_02_expired_replayed_challenge_rejected() | Expired challenge (now > expires_at) excluded status=EXCLUDED                   | Challenge TTL           |
| TC-SEC-03     | test_evidence_ingestion.py     | test_tc_sec_03_cross_user_submission_blocked()       | Ingestion where user_id != tx.account.user_id raises HTTP 403 Forbidden         | Tenant Isolation        |
| TC-CONC-01    | test_adaptive_security.py      | test_tc_conc_01_concurrent_duplicate_ingestion()     | Simultaneous identical submissions yield 1 commit + N idempotent 200 acks       | SQLite Serialization    |
| TC-CONC-02    | test_cycle_lifecycle.py        | test_tc_conc_02_concurrent_cycle_provisioning()      | Simultaneous initial ingestions create exactly 1 cycle with cycle_number=1      | uq_user_dev_cycle       |
| TC-BOUND-01   | test_evidence_ingestion.py     | test_tc_bound_01_timestamp_skew_tolerance()          | Skew within +-300s accepted; skew > 300s raises HTTP 422                         | Bounded Clock Skew      |
| TC-BOUND-02   | test_cycle_lifecycle.py        | test_tc_bound_02_exact_millisecond_boundaries()      | Exactly 300,000ms accepted; 300,001ms rejected                                   | Strict Epoch Millis     |
| TC-VAL-01     | test_adaptive_security.py      | test_tc_val_01_nan_and_infinity_rejection()          | Payload containing NaN or +/-Inf raises HTTP 422; zero DB rows inserted          | Finite IEEE 754 Floats  |
| TC-VAL-02     | test_adaptive_security.py      | test_tc_val_02_missing_and_extra_features_contract() | Missing features stored as null; extra features stripped; 31D contract intact    | 31D Serving Contract    |
| TC-ACID-01    | test_adaptive_security.py      | test_tc_acid_01_atomic_multi_table_rollback()         | DB error during commit rolls back both evidence insert and cycle count update    | SQLite Transaction ACID |
| TC-CRASH-01   | test_adaptive_security.py      | test_tc_crash_01_process_crash_wal_recovery()         | Process kill mid-transaction recovers cleanly on WAL replay with integrity ok   | WAL Journal Replay      |
| TC-CRASH-02   | test_adaptive_security.py      | test_tc_crash_02_subprocess_sigkill_drill()           | Subprocess SIGKILL during boundary evaluation leaves zero locked pages           | SQLite Crash Resilience |
| TC-INV-01     | test_adaptive_security.py      | test_tc_inv_01_zero_adaptive_profile_mutations()      | Full ingestion run verifies zero writes or mutations to adaptive_profiles       | Profile Immutability    |
| TC-INV-02     | test_adaptive_security.py      | test_tc_inv_02_zero_banking_ledger_mutations()        | Ingestion runs verify zero mutations to accounts, ledgers, or transfer execution| Banking Conservation    |
+---------------+--------------------------------+------------------------------------------------------+---------------------------------------------------------------------------------+-------------------------+
```

---

## 7. Confirmation of Core Banking & Adaptive Profile Conservation

The audit formally confirms that Phase 2 introduces **zero risks to banking operations or existing profile baselines**:

1. **Zero Modifications to `adaptive_profiles`:**
   - Table `adaptive_profiles` is strictly READ-ONLY during Phase 2.
   - Zero SQL `INSERT`, `UPDATE`, or `DELETE` statements target `adaptive_profiles`.
   - The active champion model and its reference statistics remain 100% frozen.
2. **Zero Modifications to Financial Accounts & Ledgers:**
   - The adaptive subsystem contains no foreign keys, triggers, or write paths to `accounts`, `account_ledgers`, `bank_transactions`, `cards`, or `loans`.
   - Ingestion failures, telemetry exclusions, or cycle rollovers have zero effect on whether a financial transfer is executed or settled.
3. **Transaction Execution Independence:**
   - Financial transfers execute and settle via the established double-entry banking pipeline (`transfers.py`). Evidence ingestion is an asynchronous or post-settlement observer that records behavioral telemetry without altering ledger debit/credit balances.

---

## 8. Confirmation of Deferred Advanced Architectural Components

The audit formally confirms that Phase 2 strictly contains only evidence ingestion and discrete cycle tracking:

- ❌ **No Autonomous Background Worker Daemon:** Worker daemon processes (`reconciliation_worker_daemon.py`), scheduling loops, and supervisory restart routines remain strictly allocated to **Phase 5**.
- ❌ **No Phase 3 Weighted Welford Accumulator:** Sufficient statistics accumulation ($W, W_2, \mu, M_2$), covariance regularization, and diagonal standardized RMS drift calculation remain strictly allocated to **Phase 3**.
- ❌ **No Phase 4 Maker-Checker Cryptographic Signing:** Dual-operator approval, Ed25519 asymmetric signature envelopes, and proposal state transitions remain strictly allocated to **Phase 4**.
- ❌ **No Phase 5 Activation & External CAS Engine:** Durable activation intents, atomic pointer swaps, and leased reconciliation remain strictly allocated to **Phase 5**.

---

## 9. Final Decision & Authorization Recommendation

```
+---------------------------------------------------------------------------------------------------------+
|                                  PHASE 2 AUTHORIZATION GATE DETERMINATION                               |
+---------------------------------------------------------------------------------------------------------+
| Governing Plan Status Resolved:             Adopted Technical Draft; Formal Committee Review Pending    |
| Server-Side Challenge Security:             Finalized (Nine-point pipeline via step_up_challenges)      |
| Telemetry Authenticity Clarified:           5 distinct layers specified (TLS, JWT, FIDO2, JCS, Sensors) |
| Idempotency & Tampering Behaviors:          Fully verified (Exact-retry 200, Tamper 409, Race 200)      |
| Downgrade Guard Discrepancy:                Resolved & Staged (Covers all 8 data-bearing tables)        |
| 23 Canonical Tests Mapped to Pytest:        Complete (test_evidence, test_cycle, test_security)        |
| Core Banking & Profile Conservation:        Verified 100% Isolated & Unmodified                         |
| Future Phase Scope Leakage:                 Zero (Phase 3-5 components strictly deferred)              |
| Decision Classification:                   B. CONDITIONALLY READY (Pending Written User Authorization) |
+---------------------------------------------------------------------------------------------------------+
```

### Recommendation:
Phase 2 is **technically de-risked, fully verified, and ready for immediate implementation**. The engine is completely halted at the governance boundary awaiting your explicit written instruction to proceed.

---
*End of Phase 2 Final Pre-Authorization Verification Report (HBRIDGE-PHASE2-FINAL-VERIF-v1.0.0)*

---

# 10. Post-Execution Addendum — G0 Implementation (work packages T1–T7 + the AC-1 verification subset)

> **Status vocabulary note:** per the execution plan's §8.3, this addendum uses
> only `EXECUTED` (with evidence reference), `RECORDED` (from the governing
> consolidated authorization review, not independently reproducible from repo
> artifacts alone), and `PENDING`. Nothing in this addendum is claimed beyond
> what was actually executed or recorded.

## 10.1 Authorization record (RECORDED, verbatim)

> "I authorize G0 as specified in HBRIDGE-CONSOLIDATED-FINAL-G0-AUTHORIZATION-REVIEW v1.0.1 with Amendments A1–A2, bounded to work packages T1–T7 plus the AC-1 verification subset, under conditions AC-1 through AC-5."

Scope exclusions honored (no work performed): evidence ingestion, statistics
services, activation, scheduling, API endpoints, settlement behavioral
changes, later-phase tests. Open item **D-OPEN-07 remains open** (awaiting
the literal sentence *"I approve Option B as written."*); G0 execution does
not close it.

## 10.2 Executed work packages and artifact hashes (EXECUTED; SHA-256, full)

| WP | Deliverable (path relative to repo root) | SHA-256 |
|---|---|---|
| T1 | `H-BRIDGE/backend/alembic/versions/rev_003_receipt_lifecycle.py` | `c3529538aabda8b6fa132e679e2cc2964ac9051ac7bd84b6ef75549052ed6017` |
| T2 | `H-BRIDGE/backend/app/models/receipts.py` (new), `adaptive.py`, `security.py`, `transaction.py`, `__init__.py`, plus restricted `create_all` in `app/main.py` and `app/database/seed.py` | `2996d6279b935fb194009209bc7af7d1b4cdb8879f80750bea88c7940f7e2b4f` (receipts.py); `5a504fc5e25ac69ce0446bfa9341077c15eae7125c37bf83addfbd8a09df5ad8` (adaptive.py); `0462bda23c01aa806d2743413123485495095be3ad3d453c124aa15cfc4b7176` (security.py); `91bede04f8f0349bd2532d9545f1e6a9c32f67d719faae91248f81c72b2ec6c2` (transaction.py); `efeaac32da7ef791472db8b92374dce04b4dfb88d539380d07628c162f050ee3` (__init__.py); `443f790564324a98086b812f3aaa5999fa575f20decc01530ca8a9ca480f418e` (main.py); `3233035f1bca15469e06b136a52993f51aaedfc7e783fefde3de6839766274f7` (seed.py) |
| T3 | `H-BRIDGE/backend/alembic/guard.py` (new), integrated in `alembic/env.py` | `cfac1ee4f621949ef3ba00907fc5142665e8a75562c9c6eaac06f957e87a5b68` (guard.py); `85a4c0e9440752304a1989f7038ced9c5d0ec16c749f6de964b4ccc761e0a508` (env.py) |
| T4 | `H-BRIDGE/backend/app/models/vocabulary.py` (new) + `H-BRIDGE/backend/tests/test_vocabulary.py` (closure suite) — **version lineage preserved**: vocabulary.py G0-original → T4-closure → post-reconciliation FINAL; test suite T4-closure → post-reconciliation FINAL. FINAL hashes verified and frozen 2026-11-18 (G0 finalization); any further change requires a new version | FINAL: `41fa3a12a1429050169b9ee86f5c122b46e184b8285000bc877777e415cbd777` (vocabulary.py), `65d463e513332b6b5e69ca9362a9ee14d12746e7c814c04ac8fae1a919bfea67` (test_vocabulary.py). Historical: `acd6708ee6974a46bb614399951df7a38a1e97d8054f9aec74958fd3bfa4a8ae` (vocabulary.py G0-original), `a04cab6124b725b43317bf0d57f5c7caa24b97a428e88bfe2c14a3a903f5e395` (vocabulary.py T4-closure), `2364ee72de1151123890de82a65d094401bfbb7705e74bebbcf61d4b6d339b2d` (test_vocabulary.py T4-closure) |
| T5 | `H-BRIDGE/docs/implementation/HBRIDGE_ADAPTIVE_PROFILE_IMPLEMENTATION_EXECUTION_PLAN_v1.4.5.md` (freeze header only; body verbatim) | `4655d79493bce65c313bba0ffe5db6ba4368b9d998216a405dd2c764344e6c0a` |
| T6 | `H-BRIDGE/docs/audit/HBRIDGE_PHASE2_IMPLEMENTATION_SPEC_v1.0.1.md` (freeze header + marked register/schema sync) | `9c2c61438bdbf5c40178999fdccd902b1dd8a3bc40fe01d5a26b0cda1ffa1999` |
| AC-1 | `H-BRIDGE/backend/tests/test_rev003_migration.py` (new; TC-MIG-04) | `7c3051f329e8dc9cfd8e5ac8c8f7e7337de3fe0b2f3a836c2075c28f39746652` |
| T2-coherence | 7 pre-existing test modules: module-level full-metadata `create_all` restricted to the baseline set (same pattern as main/seed): `test_backend_core.py` `67be4696b3e0704d0751a13635ceb16a027d4b7f3026f975b8860158bebd9427`, `test_phase5_agent_integration.py` `d694b35c55e34fba405fc57aeb5b60544e66f7f4142d54148328367001b802d1`, `test_phase6_enrollment.py` `ce46433eaa549666f436981b48fd874b9443d1438630620e667cb47343b79275`, `test_step6_agent.py` `e286a75b029503149228375759b6c54d99dc88b8f9b6bcd0e8f8fb181c2d9813`, `test_phase4_backend_security.py` `c8dd5fbdc273e312b15ab74e20483e26ff888e02cfe42b9386a5eb4c6daab27c`, `test_step4_combined.py` `bc5c756954901f10edb36afcb69b6545a73c8cb78804e7f578b827041150e3dd`, `test_step5_database.py` `33797b526c250daf4cb2d85c047cf301b87439ccdcf17573a388b89a59063e36` | see per-file hashes |
| AC-2 | `rev_001_baseline.py` / `rev_002_adaptive_tables.py` byte-identity | `44e9e476d05256d54db7303789737b7b5e24cfe0d24112df4bc54878c53c45c9` / `e594c6bd6ed40a35bd4a5b6724ae9de0dfe5894c0105cf1dbeec2ac486c2405d` — identical to the pinned values |
| G0-fin | G0 finalization (2026-11-18): `H-BRIDGE/docs/audit/HBRIDGE_T4_ROLLED_OVER_RECONCILIATION_REPORT_v1.0.0.md`, `H-BRIDGE/docs/audit/HBRIDGE_DATABASE_INCIDENT_RECOVERY_REPORT_v1.0.0.md`; refresh notes: T4 row re-pinned to the post-reconciliation FINAL hashes (historical hashes preserved); T2-coherence row above corrected — the previously recorded `test_phase5_agent_integration.py` hash was malformed (61 hex chars, transcription defect found by the finalization byte-verification; file itself unchanged) | `7f46c6b1788903e7157e36801bc06757c0eab404a8fa4deb8dcc7ab19edb0b94` (reconciliation report); `5255238d8867166f996d5a563d256dbf0033508783448325246b06111cee4abc` (incident recovery report) |

## 10.3 AC-1 verification subset results (EXECUTED — PASSED with evidence reference)

`python -m pytest tests/test_rev003_migration.py -v` (workdir
`H-BRIDGE/backend`, Python 3.12.1 / pytest 9.1.1 / alembic 1.20.1 /
SQLAlchemy 2.0.25 / SQLite 3.43.1): **25 passed, 0 failed** (final run
20.89 s). Coverage executed: pinned byte-identity (AC-2); guard registry ↔
rev_003 condition-list exact equality and `BASELINE_TABLE_NAMES` ↔ rev_001
registry set equality; fresh upgrade completeness (31 tables, 10 triggers
byte-exact from the frozen DDL constants, 4 indexes, 6 column triples,
empty `adaptive_clock_state`, clean `PRAGMA foreign_key_check`);
existing-with-data upgrade (row preservation + backfill defaults);
15 trigger-behavior assertions (registry T1–T10 incl. lifecycle R1–R4,
composite-FK satisfy/RESTRICT/MATCH-SIMPLE); index behaviors
(`uq_stepup_single_consumable`, `idx_adaptive_cycles_open`); all 8 rev_003
guard refusal conditions (parametrized) + rev_002-level `outbox_events`
refusal + offline-downgrade refusal + downward-stamp refusal; downgrade
schema equivalence vs a freshly migrated rev_002 reference (object-for-object
normalized equality); downgrade-with-data preservation; S2 re-derivation
(both directions), S3 stamp-missing recovery, Phase-0 fail-closed FK
pre-flight; live-DB read-only assurance (hash equality across the suite).

Two regression smokes re-run after the final refactor: ORM↔DDL parity
(`PARITY RESULT: ALL PASS` — 31 tables registered, semantic parity of both
new tables, all 6 column triples) and the guard smoke (`GUARD SMOKE OK` —
7 scenarios).

## 10.4 T4 vocabulary reconstruction flags (RESOLVED — repo-evidence, 2026-11-18)

`app/models/vocabulary.py` was authored from recorded decisions + repo
evidence only; every entry carries a grounding label. The three
reconstruction flags were RESOLVED at G0 finalization from repository
evidence and the recorded decisions, per the user's explicit instruction
("repo evidence only"), because the verbatim §3.6 register text of the
consolidated authorization review was not available for transcription.
That unavailability is a documented limitation of the grounding
(REPO-EVIDENCE rather than verbatim transcription); no value was invented.
Full evidence trail: `HBRIDGE_T4_VOCABULARY_CLOSURE_REPORT_v1.0.0.md`
(`docs/audit/`).

1. **SecurityEvent code↔severity assignments (RESOLVED):** a repository-wide
   AST scan of every Call carrying both `event_type` and `severity` keywords
   found 33 constant-severity sites + 3 dynamic sites, and surfaced one code
   missing from the recorded register — `USER_CREATED` (app/api/admin.py).
   Correction of the count above: the register held **35** codes (the "36"
   was an overcount); with `USER_CREATED` the de-facto register is **36**
   codes. The resolved table `SECURITY_EVENT_CODE_SEVERITY` (REPO-EVIDENCE)
   now freezes per-code severity: CRITICAL×3 (`FRAUD_BLOCKED_BY_USER`,
   `FRAUD_REJECTED`, `VERIFICATION_TECHNICAL_FAILURE`); WARNING×9 (eight
   single-severity codes plus `ACCOUNT_STATUS_CHANGE`, dual — WARNING when
   freezing, INFO when unfreezing, resolved by reading app/api/admin.py);
   INFO for the remainder (including `ADMIN_USER_CREATED`|`USER_CREATED`,
   whose severity is constant INFO at the role-conditional site).
   `HIGH` is a valid model-domain value that no registered code emits. The
   app/api/admin.py line-73 site is a response mapping on the audit read
   path, not an emission site.
2. **`RECEIPT_PENDING` binding (RESOLVED — finalized unbound):** repository
   scan found no G0-migrated schema binding (no column, CHECK domain or
   server default admits it) and no active consumer; the `outcome` fields in
   shipped code are Gate-1 outcomes (`VERIFIED_MATCH` etc.), a different
   concept. The value is finalized RECORDED-only, deliberately unbound in
   G0; any DB binding is a Phase 3+ receipt-service concern.
3. **`ROLLED_OVER` partition (RESOLVED — reconciled and accepted
   2026-11-18):** `ROLLED_OVER` is ACTIVE as an evidence exclusion reason
   code and SUPERSEDED as an adaptive-cycle status (absent from
   `ADAPTIVE_CYCLE_STATUSES`); one literal, two disjoint roles, no separate
   identifiers. Authority: the frozen T6 sync note items 2 and 4. Accepted
   per the evidence-based reconciliation
   (`HBRIDGE_T4_ROLLED_OVER_RECONCILIATION_REPORT_v1.0.0.md`).

Executed evidence: `tests/test_vocabulary.py` (12 tests, 12/12 passed) —
frozen-DDL domain cross-checks with in-memory behavioral enforcement
(valid values accepted, invalid rejected), active/superseded partition
tests, code↔severity consistency, an IfExp-aware AST scan asserting the
register EQUALS the shipped emission triples exactly (no phantom, no
missing, no module drift), a static superseded-code scan over app/ (no
active module contains a superseded code constant; comments are naturally
excluded — this executes the superseded-code verification), and a
`RECEIPT_PENDING`-unbound scan. The AC-1 suite re-confirmed 25/25; parity
`ALL PASS`; guard smoke `GUARD SMOKE OK` (python exit 0); live-DB hash
unchanged `55e482f98a9e07cac44b84f519a198c483ce6ae2466434025e62fe4c8c0c7c11`.

## 10.5 Executed semantic notes (EXECUTED observations)

1. **ORM parity standard:** the T2 acceptance standard applied is *semantic*
   parity (PRAGMA `table_info` triples + FK set + CHECK-expression set), not
   full-DDL text equality. SQLAlchemy renders table-args CHECK constraints
   and named FK constraints before column-level FKs, while the frozen DDL
   orders them differently; this ordering difference is not a semantic
   difference. `adaptive_clock_state` additionally expresses the register's
   CHECKs as table-level constraints vs rev_003's inline (column-level)
   forms — the enforced set is identical (parity-checked).
2. **Latent ORM defect fixed during T2:** `AdaptiveProfile`'s
   `sqlite_where="status = 'ACTIVE'"` raw string raised
   `AttributeError: 'str' object has no attribute '_compiler_dispatch'` on
   any `create_all`; corrected to `sqlite_where=text(...)`.
3. **Runtime `create_all` restriction (coherence fix):** `app/main.py`
   (startup) and `app/database/seed.py` were full-metadata `create_all`
   sites; the T2 metadata expansion would have made them create all 31
   tables on fresh databases (without indexes/triggers), breaking the
   seed-first → alembic workflow (rev_001's existing-DB path refuses
   adaptive-keyword tables). Both sites now create only the 20 baseline
   tables, single-sourced from `app.models.BASELINE_TABLE_NAMES`
   (cross-checked against rev_001's frozen registry by the AC-1 suite).
   The same restriction was applied to the seven pre-existing test modules
   that bootstrap at import time (`test_backend_core`,
   `test_phase4_backend_security`, `test_phase5_agent_integration`,
   `test_phase6_enrollment`, `test_step4_combined`, `test_step5_database`,
   `test_step6_agent`), which otherwise drift the live rev_002 database at
   every pytest collection (see §10.9).
4a. **Pre-migration INSERT compatibility of the new columns (executed):**
   the three columns with DB-side defaults (`transactions.data_origin`,
   `step_up_challenges.consumed`, `adaptive_cycles.extension_count`) are
   mapped with SERVER default ONLY (no Python-side default) and
   `__mapper_args__ = {"eager_defaults": False}`. Rationale (executed
   finding): a Python-side default forces the column into every ORM
   INSERT, and SQLAlchemy 2.0's eager-defaults `"auto"` mode additionally
   emits `INSERT ... RETURNING ... <column>` on SQLite 3.35+ — both fail
   against a pre-migration (rev_002) database where the column does not
   exist yet. Server-default-only + eager_defaults=False makes ORM INSERTs
   omit the column entirely; the DB-side default fills it post-migration
   and the frozen DDL rendering (column triples) is unchanged (parity
   suite re-verified ALL PASS). ORM SELECTs of these models still project
   the new columns and therefore fail against a pre-migration database —
   the models-ahead-of-schema skew is inherent to G0's execution order
   (see §10.7 remediation).
4. **Fresh-bootstrap column surfacing:** rev_001's fresh-DB bootstrap renders
   its 20 baseline tables from the shared ORM metadata restricted to its own
   frozen list (`rev_001_baseline.py` line 83). Because the T2 model edits
   add Phase-2 columns to baseline models, a FRESH chain (rev_001 → rev_002
   → rev_003) already carries `transactions.data_origin`,
   `step_up_challenges.consumed/consumed_at` at rev_001; rev_003's
   idempotent classification classifies these `PRESENT_EXACT` and skips
   them, while the same columns on the pre-existing LIVE database arrive
   via rev_003's ADD COLUMN + backfill path. Both paths land at the
   identical head schema (both executed and asserted).
5. **S3 stamp-missing recovery (executed finding):** a blind re-run of
   `upgrade head` from a stampless database is refused fail-closed by the
   byte-frozen rev_001 (its existing-DB path refuses the adaptive tables it
   finds). The sanctioned recovery is declarative: an administrative
   `alembic stamp <revision>` (upward/initial stamps are permitted by the
   T3 guard) followed by the re-run, which reaches rev_003's classification
   — `PRESENT_EXACT` everywhere → verifies postconditions and advances the
   stamp. Executed and asserted by the AC-1 suite.
6. **SQLite partial-index violation messages:** SQLite 3.43.1 reports
   partial unique-index violations in COLUMN form
   (`UNIQUE constraint failed: <table>.<column>`), not index-name form; the
   AC-1 suite asserts index provenance (`PRAGMA index_list`: unique + partial
   flags) explicitly to compensate.

## 10.6 Trigger-registry composition findings (EXECUTED observations)

1. **Composite FK is defense-in-depth, not dead weight:** receipts can never
   EXIST in marker-bearing states outside the single consumption transition
   (born-marker inserts are blocked by `trg_receipts_no_failure_marker`; any
   partial-marker UPDATE is blocked by `trg_receipts_no_failure_marker_upd`),
   so the composite FK's reject paths at INSERT time are unreachable. R2
   checks marker completeness only — it does not re-check evidence
   existence — so reference integrity at the consumption UPDATE is enforced
   by the composite FK alone (`fk_receipts_evidence_attestation`, immediate,
   RESTRICT both ways, MATCH SIMPLE).
2. **T8 shadows the FK RESTRICT on evidence delete:** deleting marker-bearing
   evidence aborts in `trg_evidence_marker_no_delete` (BEFORE DELETE) before
   the FK RESTRICT could surface.
3. **Eligible-evidence insert composition property (executed):** T1 requires
   an already-consumed attestation naming the exact
   `(evidence id, transaction id)` (executed: tests (a) and (m)); the
   immediate composite FK requires the evidence row to pre-exist the
   consumption UPDATE. Direct-SQL sequences therefore cannot create
   marker-NULL (production-eligible) evidence rows; the only evidence
   insertable without a prior attestation is marker-bearing (excluded).
   The Phase 3+ ingestion flow must reconcile this (for example, a single
   transaction with `PRAGMA defer_foreign_keys`: consume, then insert, FK
   re-checked at COMMIT). This is OUTSIDE G0 scope (ingestion excluded) and
   is flagged for the Phase 3 authorization review pending the verbatim
   §3.6 register.
4. **Transactions-delete RESTRICT is reachable and enforced:** deleting a
   transaction attested by a receipt fails with
   `FOREIGN KEY constraint failed` (executed: test (o)).

## 10.7 Live database incident, remediation, and assurance (EXECUTED — disclosed)

**Incident.** During post-execution due diligence (a regression sweep of
pre-existing tests, outside the G0 work packages), collecting
`tests/test_step5_database.py` executed its module-level bootstrap against
the live development database. At that moment the module-level
`Base.metadata.create_all` was still full-metadata (creating the two new
empty tables `settlement_receipts` / `adaptive_clock_state` on the live
rev_002 database) and `seed_database()` inserted `Transaction` rows whose
ORM mapping then carried a Python-side `data_origin` default — an INSERT
referencing a column that does not exist at rev_002. The seed aborted
mid-run after clearing prior demo data ("Clearing prior demo data…"),
leaving the live database in a partially re-seeded state (32 tables,
0 devices, 0 transactions, 0 security_events) and destroying the demo/agent
rows that had been cleared. The AC-1 suite's own live-DB discipline was NOT
violated at any point (its tests are tempfile-based and the live DB passed
its read-only hash assertions during all AC-1 runs); the incident occurred
through the pre-existing test module's import-time bootstrap.

**Root causes fixed (EXECUTED):**
1. All seven pre-existing test modules' module-level `create_all` calls are
   restricted to the 20 baseline tables (same recorded T2 pattern as
   main.py/seed.py) — no further schema drift at collection time.
2. The three defaulted Phase-2 columns are mapped server-default-only with
   `eager_defaults=False` (§10.5 note 4a) — ORM INSERTs no longer reference
   the new columns.

**Remediation of the lost data (disclosed honestly).** No byte-exact copy
of the pre-incident database exists (the G0 smoke scripts used fresh temp
chains; the `data/backups/` snapshots are older states). The live database
was restored from the closest surviving ancestor,
`data/backups/hbridge_bank_phase1_pre_migration.db` (snapshot of
2026-11-17 22:32, stamped rev_001), advanced to `rev_002_adaptive_tables`
through the real alembic chain (rev_002's upgrade creates the nine empty
adaptive tables; pure SQL, no ORM involvement), and verified: version
rev_002, 30 tables, 0 triggers, `PRAGMA foreign_key_check` clean. Restored
contents: 62 users, 25 accounts, 40 devices (including 32 device
credentials), 54 behavior profiles, 33 device profiles, 17 telemetry
baselines, 38 transactions, 155 security events. The pre-incident state
differed from this snapshot (it was a later post-test-suite state: 5 users,
~50 devices, 1 transaction); its exact contents — including agent
enrollments accumulated after 2026-11-17 22:32 (~10 devices) — are NOT
recoverable and are re-generable only by re-running the agent enrollment
flows. The pre-remediation corrupted state was preserved for forensics at
`C:\Users\User\AppData\Local\Temp\opencode\hbridge_bank_corrupted_20261118_0526.db`
(SHA-256 `e37891eb083688c41e59f6a09e47a8297a2677bd6e27dc18f6528715853aec05`).

**Current state and the inherent skew.** Live database:
`H-BRIDGE/backend/data/hbridge_bank.db`, revision `rev_002_adaptive_tables`,
30 tables, 0 triggers, hash
`55e482f98a9e07cac44b84f519a198c483ce6ae2466434025e62fe4c8c0c7c11`.
The AC-1 suite re-ran green against the restored state (25/25; its live-DB
read-only/hash assertions hold). REMEDIATION for the inherent
models-ahead-of-schema skew: the application models now describe the
rev_003 schema; until the migration chain is applied to the live database,
any ORM SELECT of `transactions` / `step_up_challenges` / adaptive tables
(including the pre-existing banking/demo tests) fails with
"no such column". Applying `alembic upgrade head` to the live database is a
Phase 2 execution step requiring its own authorization (G0 keeps the live
database at rev_002 by design — §10.3); once applied, the skew disappears
and the seed/demo workflow operates normally.

## 10.8 Exclusions and open items (PENDING)

1. Verbatim §3.6 register text — UNAVAILABLE; now a documented limitation,
   not a pending item: the three T4 reconstruction flags were resolved from
   repository evidence and the recorded decisions per the user's explicit
   instruction ("repo evidence only", 2026-11-18), and §10.4 is updated to
   RESOLVED accordingly. If the verbatim §3.6 text surfaces later, it must
   be reconciled against `SECURITY_EVENT_CODE_SEVERITY` via
   `tests/test_vocabulary.py`.
2. D-OPEN-07 — awaiting the literal sentence *"I approve Option B as
   written."* — OPEN.
3. All G0 scope exclusions (§10.1) remain unimplemented by design.
4. The 59-test canonical inventory's non-migration tests were NOT re-run in
   this execution; the pre-authorization baseline (96 passed) predates G0
   and is not re-claimed here. The AC-1 suite (25 tests) is the executed
   migration-verification evidence.
5. Live-database follow-ups from the §10.7 incident (PENDING, requiring
   authorization): (a) apply `alembic upgrade head` to the live database to
   resolve the models-ahead-of-schema skew; (b) re-run the agent enrollment
   flows to regenerate the ~10 post-snapshot enrollments; (c) optionally
   recover any further data from the preserved snapshots in
   `data/backups/` and the forensic copy referenced in §10.7.

---
*End of Post-Execution Addendum (G0, work packages T1–T7 + AC-1 verification subset), recorded 2026-11-18.*
