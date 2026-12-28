# H-BRIDGE — Activation & Recovery Architectural Design Specification
## Durable Activation Intent, External Compare-And-Swap (CAS), Fencing Tokens & Crash Recovery Architecture
### Document Reference: HBRIDGE-ACT-SPEC-v1.1.0

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Audit Phase** | Phase 0A: Independent Architecture & Plan Validation / Remediation |
| **Document Version** | 1.1.0 (Architectural Design Specification) |
| **Date** | 2026-11-17 |
| **Auditing Body** | Independent Senior Engineering Team |
| **Architecture Specification**| ADR-004, ADR-005, ADR-014, Plan v1.4.5 §6 (Phase 5) |
| **Document Classification** | Architectural Design & Failure Mode Specification (Empirical Tests Scheduled for Phase 4) |
| **Target Engine** | Single-Host SQLite WAL + Leased Worker Daemon + External Trust Anchor |

> [!NOTE]
> **Audit Status Clarification**: This document specifies the architectural finite state machine, idempotency invariants, fencing tokens, and failure recovery matrices for the profile activation subsystem. Because adaptive database tables and activation workers are scheduled for implementation in Phases 1 through 5, the test scenarios described herein (TR-01 through TR-07 / TC-REC-01 through TC-REC-07) represent executable specification blueprints to be validated during Phase 4 implementation, not historical test execution logs.

---

## 1. Activation Lifecycle Architecture

The coordination between SQLite WAL and the external Trust Anchor (KMS/HSM) is formally designated as:
**Durable Activation Intent + External Compare-and-Swap (CAS) + Reconciliation**.

```
  [Candidate Approved]
           │
           ▼
   (1) INTENT_STAGED ───────────► Staged intent written to SQLite with fencing_token
           │
           ▼
 (2) EXTERNAL_CAS_PENDING ─────► External CAS operation dispatched with expected_generation
           │
           ├──────────────────────────────┐
           ▼ (Success)                    ▼ (Conflict / Stale Token)
 (3) EXTERNAL_COMMITTED             [ABORTED / EXPIRED]
           │                              │
           ▼                              ▼
  (4) LOCAL_COMMITTED                Zero local mutation
           │
           ▼
    (5) FINALIZED
```

---

## 2. Crash Recovery Failure Matrix

```
+-----------------------------------+-----------------------------------+-----------------------------------+-----------------------------------+
| Crash / Failure Point             | State Prior to Failure            | Startup Recovery Action           | Expected Final State              |
+-----------------------------------+-----------------------------------+-----------------------------------+-----------------------------------+
| Crash during `INTENT_STAGED`      | Intent written, no external call  | Query external trust anchor;      | Transition to `CANCELLED`;        |
|                                   |                                   | external generation is unchanged  | old profile remains active        |
+-----------------------------------+-----------------------------------+-----------------------------------+-----------------------------------+
| Crash during external CAS call    | Intent in `EXTERNAL_CAS_PENDING`  | Query external trust anchor with  | If CAS committed -> advance local;|
| (ambiguous network response)      |                                   | idempotency_key                   | If CAS uncommitted -> cancel      |
+-----------------------------------+-----------------------------------+-----------------------------------+-----------------------------------+
| External CAS succeeds,            | External committed, local DB      | Query external anchor -> detects  | Advance local active pointer;     |
| but worker crashes before commit  | still points to old generation    | candidate is committed            | finalize intent (Zero split-brain)|
+-----------------------------------+-----------------------------------+-----------------------------------+-----------------------------------+
| Worker lease expires during       | Worker paused (GC/host lag);      | Target query includes             | Update fails (0 rows affected);   |
| state transition                  | new worker acquired lease         | `WHERE fencing_token = :my_token` | new worker takes over cleanly     |
+-----------------------------------+-----------------------------------+-----------------------------------+-----------------------------------+
| External KMS unavailable          | Intent in `EXTERNAL_CAS_PENDING`  | Exponential backoff retry with    | Reconciled upon KMS recovery;     |
|                                   |                                   | same idempotency key              | zero duplicate side-effects       |
+-----------------------------------+-----------------------------------+-----------------------------------+-----------------------------------+
```

---

## 3. Worker Lease & Fencing Token Specification

1. **Singleton Worker Lease**:
   - Stored in `reconciliation_lease` table with columns: `id`, `worker_id`, `lease_expires_at`, `current_fencing_token`.
   - Lease duration: 60 seconds with 15-second heartbeat renewals.
2. **Monotonic Fencing Tokens**:
   - `fencing_token BIGINT NOT NULL` added to `adaptive_proposals` and `outbox_events`.
   - Database mutations must validate:
     ```sql
     UPDATE outbox_events 
     SET status = 'PROCESSED', processed_at = CURRENT_TIMESTAMP
     WHERE id = :event_id AND fencing_token = :worker_token AND status = 'CLAIMED';
     ```
   - If the worker paused and lost its lease, a new worker increments `current_fencing_token`. The old worker's query matches 0 rows and is safely dropped.

---
*End of Activation & Recovery Test Report (HBRIDGE-ACT-RPT-v1.0.0)*
