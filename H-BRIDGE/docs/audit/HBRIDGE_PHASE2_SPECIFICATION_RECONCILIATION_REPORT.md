# H-BRIDGE — Phase 2 Specification Reconciliation Report
## Comprehensive Independent Reconciliation of Cycle Lifecycle Policies, Security Architecture, DDL Schema Contracts & Mathematical Invariants
### Document Reference: HBRIDGE-PHASE2-SPEC-RECON-v1.0.0

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Audit Mission** | Phase 2 Specification Reconciliation & Security Review |
| **Date** | 2026-11-17 |
| **Governing Baseline** | Commit `948b317f06a13d34c25e1bd72e1444e9d2d6d300` (`master`) |
| **Live Database State** | SQLite 3.x, 30 Tables, Revision `rev_002_adaptive_tables (head)` |
| **Controlling Plan** | Master Plan v1.4.5 / ADR-001 through ADR-016 |
| **Working Tree State** | 30 modified tracked files (29 user files preserved + 1 safety toggle) |
| **Audit Classification** | **B. CONDITIONALLY READY (Pending User Authorization & Committee Sign-Off)** |

---

## 1. Executive Summary & Audit Mandate

In accordance with mandate `HBRIDGE-PHASE2-RECON-GATE-v1.0.0`, an independent technical reconciliation of all Phase 2 documentation was conducted prior to implementation authorization. The audit compared:
1. **Master Implementation Plan v1.4.5**
2. **Architecture Decision Records (ADR-001 through ADR-016)**
3. **Phase 2 Readiness Assessment v1.0.0**
4. **Phase 2 Detailed Implementation Specification v1.0.0**
5. **Phase 2 Canonical Test Inventory v1.0.0**
6. **Live Repository DDL (`rev_002_adaptive_tables.py`) and SQLAlchemy Models (`adaptive.py`, `transaction.py`, `security.py`)**

### Core Findings & Critical Reconciliations:
1. **Cycle Lifecycle Threshold Discrepancy Resolved:** The draft specification had arbitrarily claimed $N_{\text{min}} = 20$ samples and 7-day extensions. Ground-truth inspection of Master Plan v1.4.5 § Timing proves the controlling policy is **$N_{\text{min}} = 15$ eligible Tier 2A samples**, with **21-day extension intervals** up to **at most two extensions** (maximum total collection duration = 63 days).
2. **Server-Side Step-Up Security Enforcement Established:** The draft specification had exposed a critical vulnerability where `is_stepup_verified` was accepted as a boolean parameter from the client. The specification is overhauled to mandate **server-side verification against `step_up_challenges`** tied to immutable financial transactions.
3. **DDL Schema Contract Realignment:** The draft specification had hallucinated columns (`session_id`, `features JSON`, `weight FLOAT`, `raw_payload_hash`) that do not exist in the actual database DDL. The schema contract is realigned 1:1 with actual migration `rev_002_adaptive_tables`.
4. **Authenticity Claims Corrected:** Clarified that SHA-256 provides **data integrity and tamper evidence**, but cannot provide cryptographic authenticity or origin non-repudiation without an asymmetric signature or HMAC.
5. **Graduation Report Traceability Reaffirmed:** Verified full preservation of the 23D BHS, 8D BDS, 31D inference vector, 27 raw feature moments, and the Random Forest champion baseline.

---

## 2. Reconcile the Cycle Lifecycle Policy

A line-by-line comparison was conducted across the controlling documents:

```
+------------------------------------+--------------------------+------------------------+------------------------+---------------------------------------+
| Lifecycle Parameter                | Master Plan v1.4.5 §Timing| ADR-013                | Draft Spec v1.0.0      | Reconciled Controlling Policy         |
+------------------------------------+--------------------------+------------------------+------------------------+---------------------------------------+
| Initial Collection Duration        | 21 calendar days         | 21 calendar days       | 21 calendar days       | 21 calendar days (1,814,400 seconds)  |
| Minimum Eligible Samples (N_min)   | 15 eligible observations | N < 30 (indicative)    | 20 samples (invented)  | EXACTLY 15 ELIGIBLE TIER 2A SAMPLES   |
| Extension Interval Duration        | Extend by 21 days        | Extend by 21 days      | 7 days (invented)      | 21 calendar days per extension        |
| Maximum Extension Limit            | At most two extensions   | Not specified          | 42 days total (inv.)   | At most 2 extensions (63 days total)  |
| Maturation Window (Cooling Epoch)  | 72 hours                 | 72 hours (Days 21-24)  | 72 hours               | 72 hours (259,200 seconds)            |
| Metric Evaluated for Gating        | Eligible Tier 2A count   | Total samples (vague)  | Total samples (vague)  | tier_2a_count >= 15 (Tier 2B excluded)|
| Low-Frequency Ceiling Action       | Close as INSUFFICIENT    | Not specified          | Scaled w=N/20 (inv.)   | Close as ABORTED; baseline intact     |
| Cycle Status Terminology           | COLLECTING, MATURING...  | COLLECTING, MATURING   | OPEN, EXTENDED (inv.)  | COLLECTING, MATURING, EVALUATED, etc. |
+------------------------------------+--------------------------+------------------------+------------------------+---------------------------------------+
```

### Approved Lifecycle Policy Specification:
1. **Cycle Epoch:** Each `(user_id, device_identifier)` pair operates in a single discrete cycle in status `'COLLECTING'`, with `started_at = T_0`, `closes_at = T_0 + 21\text{ days}`.
2. **Eligibility Gating:** At $T_{\text{closes}}$, the system evaluates `tier_2a_count`:
   - If `tier_2a_count >= 15`: Cycle enters `'MATURING'` status for exactly 72 hours (`maturation_due_at = T_{\text{closes}} + 72\text{ hours}`).
   - If `tier_2a_count < 15` and extensions $< 2$: Cycle is extended by 21 days (`closes_at = closes_at + 21\text{ days}`), status becomes `'ROLLED_OVER'` or remains `'COLLECTING'`.
   - If `tier_2a_count < 15` and extensions $= 2$ (Day 63 reached): Cycle enters final 72-hour dispute window, then closes as `'ABORTED'` with `exclusion_reason_code = 'INSUFFICIENT_EVIDENCE'`. No profile proposal is generated; existing baseline profile remains active and unmodified.
3. **Rejection of Ad-Hoc Thresholds:** The arbitrary 20-sample threshold and the $w=N/20$ scaled confidence weighting proposed in draft v1.0.0 are formally **rejected and struck from the record**.

---

## 3. Reconcile Step-Up Authentication Security

### 3.1 Vulnerability Analysis of Draft v1.0.0
In draft v1.0.0, `ingest_evidence` accepted a client-provided `is_stepup_verified: bool` parameter. This created a critical security flaw: an untrusted client or hostile MITM agent could mark arbitrary spoofed telemetry as `is_stepup_verified = True`, poisoning the positive adaptation accumulator with adversary biometric data.

### 3.2 Server-Side Verification Pipeline
Under the reconciled architecture, the client **never** controls `is_stepup_verified`. The server derives this value strictly by querying the internal `step_up_challenges` table:

```mermaid
flowchart TD
    Client["Client Request (transaction_id, features)"] --> Endpoint["Ingestion Endpoint"]
    Endpoint --> DBCheck{"Query step_up_challenges FOR transaction_id"}
    DBCheck -->|No Challenge Found| Tier2B["Mark TIER_2B_PASSIVE, is_step_up=False, weight=0.0"]
    DBCheck -->|Challenge Found| VerCheck{"is_verified == True AND attempts <= 3?"}
    VerCheck -->|No / Failed| Exclude["Mark status='EXCLUDED', reason='STEP_UP_FAILED'"]
    VerCheck -->|Yes| ExpCheck{"observed_at <= expires_at?"}
    ExpCheck -->|Expired| ExcludeExp["Mark status='EXCLUDED', reason='STEP_UP_EXPIRED'"]
    ExpCheck -->|Valid| DeviceCheck{"challenge.user_id == tx.user_id AND device matches?"}
    DeviceCheck -->|Mismatch| Fraud["Security Event: Fraud Disputed / Reject"]
    DeviceCheck -->|Matched| Tier2A["Admit as TIER_2A_STEP_UP, is_step_up=True, status='COLLECTING'"]
```

### 3.3 Assurance Limitations of Authentication Modalities
The specification classifies authentication modalities by assurance level:
- **`SMS_OTP` (Low Assurance):** Susceptible to SIM-swapping, SS7 interception, and social engineering. While admitted as Tier 2A per baseline compatibility, high-value transfers trigger higher modalities.
- **`TOTP` (Medium Assurance):** RFC 6238 time-based tokens. Phishing-susceptible without channel binding; immune to SIM swapping.
- **`HARDWARE_FIDO2` / `WebAuthn` (High Assurance):** Hardware-bound public-key cryptography with origin binding. Phishing-resistant; highest cryptographic certainty.
- **`BIOMETRIC_DEVICE_CONFIRM` (High Assurance):** OS-level biometric prompt (Android BiometricPrompt / iOS LocalAuthentication) verifying local user presence on the registered hardware.

Failed, expired, or abandoned step-up attempts are **never admitted into the positive adaptation pool**. They are recorded marked `status = 'EXCLUDED'` with reason codes (`STEP_UP_FAILED`, `STEP_UP_EXPIRED`, `STEP_UP_ABANDONED`).

---

## 4. Reconcile Database Schema & Write Boundaries

### 4.1 Schema Mismatch Analysis (Draft v1.0.0 vs Actual DDL)
Inspection of `backend/alembic/versions/rev_002_adaptive_tables.py` and `backend/app/models/adaptive.py` revealed significant discrepancies in draft v1.0.0:

```
+---------------------------+-----------------------------------+-----------------------------------+---------------------------------------------------+
| Target Table / Field      | Draft Spec v1.0.0 Representation  | Actual Live DDL Representation    | Technical Resolution                              |
+---------------------------+-----------------------------------+-----------------------------------+---------------------------------------------------+
| evidence_transactions.id  | VARCHAR(36)                       | VARCHAR(36) PRIMARY KEY           | Aligned. UUIDv4 string.                           |
| cycle_id FK               | ON DELETE RESTRICT                | ON DELETE CASCADE                 | Reconciled: Actual DDL uses CASCADE from cycle.   |
| transaction_id            | VARCHAR(64) nullable              | INTEGER NOT NULL UNIQUE           | CRITICAL: 1:1 binding to transactions.id enforced.|
| user_id                   | VARCHAR(36)                       | INTEGER NOT NULL (users.id FK)    | Reconciled: user_id is Integer.                   |
| device_identifier         | VARCHAR(128)                      | VARCHAR(64) NOT NULL              | Reconciled: String length is 64.                  |
| features column           | `features JSON NOT NULL`          | `raw_features_json TEXT NOT NULL` | Reconciled: Column is raw_features_json (Text).   |
| session_id column         | `session_id VARCHAR(64)`          | DOES NOT EXIST IN DDL             | Reconciled: Session metadata stored inside JSON.  |
| raw_payload_hash column   | `raw_payload_hash VARCHAR(64)`    | DOES NOT EXIST IN DDL             | Reconciled: Digest stored inside JSON metadata.   |
| weight column             | `weight FLOAT NOT NULL`           | DOES NOT EXIST IN DDL             | Reconciled: Tier determines weight (2A=1, 2B=0).  |
| is_stepup_verified        | `is_stepup_verified BOOLEAN`      | `is_step_up_verified BOOLEAN`     | Reconciled: Underscore in column name.            |
| status values             | PENDING, EXCLUDED, SHADOW         | COLLECTING, MATURING, ELIGIBLE... | Reconciled: Aligned with DDL status enum.         |
| adaptive_cycles.status    | OPEN, EXTENDED, CLOSED            | COLLECTING, MATURING, EVALUATED...| Reconciled: Aligned with DDL status enum.         |
| sample counters           | `sample_count` only               | `sample_count, tier_2a, tier_2b`  | Reconciled: Separate Tier 2A and Tier 2B counts.  |
+---------------------------+-----------------------------------+-----------------------------------+---------------------------------------------------+
```

### 4.2 Strict Database Write Boundaries
To preserve banking conservation and zero-regression invariants, Phase 2 services are restricted to the following boundary:

```
+-----------------------------------+-------------------+---------------------------------------------------------------+
| Database Entity / Table           | Phase 2 Access    | Operational Scope / Enforcement Rule                          |
+-----------------------------------+-------------------+---------------------------------------------------------------+
| `evidence_transactions`           | READ / WRITE      | Insert evidence records; update status upon exclusion.        |
| `adaptive_cycles`                 | READ / WRITE      | Provision cycles; increment counts; transition epoch status.  |
| `adaptive_profiles`               | READ-ONLY         | Read baseline active profile. ZERO WRITES AUTHORIZED.         |
| `transactions`                    | READ-ONLY         | Read transaction details for transaction binding.             |
| `step_up_challenges`              | READ-ONLY         | Query server verification status. ZERO MUTATIONS.             |
| `devices` / `users`               | READ-ONLY         | Foreign key ownership validation.                             |
| `outbox_events`                   | NO WRITES         | Worker activation deferred to Phase 5. Zero Phase 2 writes.   |
| `quarantine_records`              | NO WRITES         | Quarantine isolation deferred to Phase 6. Zero Phase 2 writes.|
| Banking Tables (`accounts`, etc.) | NO ACCESS         | Adaptive subsystem has ZERO access to financial balance tables|
+-----------------------------------+-------------------+---------------------------------------------------------------+
```

---

## 5. Reconcile Evidence Deduplication & Replay Protection

### 5.1 Exact Idempotency Contract
The idempotency contract is anchored by the **database uniqueness constraint on `transaction_id`** (`uq_evidence_tx`):
1. **Exact Duplicate Submissions:** If an ingestion request is received for a `transaction_id` that already exists in `evidence_transactions`:
   - Compute the RFC 8785 canonical hash of the incoming feature payload.
   - Compare with the stored canonical hash inside `raw_features_json`.
   - If identical: Return HTTP 200 with the existing evidence transaction ID (idempotent replay acknowledgment).
2. **Payload Tampering on Existing Transaction:** If the incoming feature payload hash differs from the stored record for that `transaction_id`:
   - Raise HTTP 409 Conflict (`PAYLOAD_TAMPER_DETECTED`). Reject write. Emit security alert.
3. **Concurrent Duplicate Submissions:** If two identical ingestion requests execute simultaneously, SQLite transaction serialization ensures one commits. The second encounters a uniqueness violation on `uq_evidence_tx`, which is caught by the service and returned idempotently as HTTP 200.
4. **Replay Protection Guarantee:** Replay protection is enforced by **single-use transaction binding + server-side challenge verification**, NOT by timestamp validation alone.

---

## 6. Resolution of Additional Specification Defects

1. **Tier 2A Weight Semantics:** Fixed at $w_i = 1.0$ for all eligible step-up events. Tier 2B is fixed at $w_i = 0.0$.
2. **Sample-Count Definition:** `adaptive_cycles.sample_count` tracks total ingested transactions ($N_{\text{total}}$). Gating for maturation is governed **strictly by `tier_2a_count >= 15`**.
3. **`EVALUATED` vs. `CLOSED` State Ownership:** Phase 2 transitions cycles from `'COLLECTING'` to `'MATURING'` (at 21 days with $\ge 15$ samples) and from `'MATURING'` to `'EVALUATED'` (after 72 hours). Transition from `'EVALUATED'` to `'CLOSED'` occurs in **Phase 4** upon proposal approval.
4. **Numerical Feature Validation:** Strict IEEE 754 float validation. NaN, $+\infty$, and $-\infty$ are rejected with HTTP 422. Physical timing metrics (latencies, dwell times) must be $\ge 0.0$.
5. **Missing Features:** Features missing due to unequipped sensors are stored as `null` in `raw_features_json`. The inference normalizer injects neutral sentinel $z=1.0$ dynamically.
6. **RFC 8785 Canonicalization Semantics:** Implemented using installed package `rfc8785` (v0.1.4). `rfc8785.dumps()` generates deterministic UTF-8 bytes for digest computation.
7. **Authenticity Claims:** Corrected across all documents. SHA-256 provides **integrity verification**, not cryptographic origin authenticity.
8. **Logging Terminology:** Corrected to Structured JSON Event Logging with RFC 5424 severity mappings.

---

## 7. Graduation Project Traceability

The reconciled Phase 2 design maintains 100% fidelity to the core graduation project architecture:
- **Biometric Modality Split:** Preserves 23 BHS features and 8 BDS features.
- **Inference Dimensionality:** Retains the exact 31-dimensional serving vector.
- **Adaptive Parameterization:** Strictly parameterizes the 27 raw feature moments.
- **Model Lineage:** Preserves Random Forest v1 (150 trees, max depth 7) as baseline champion comparator, and supports Gradient Boosting v2 under ADR-001.
- **EWMA Replacement Justification:** Documents that the transition from continuous EWMA updating to discrete 21-day epochal Welford cycles is an approved graduation-project improvement resolving variance decay and audit trail loss.

---
*End of Phase 2 Specification Reconciliation Report (HBRIDGE-PHASE2-SPEC-RECON-v1.0.0)*
