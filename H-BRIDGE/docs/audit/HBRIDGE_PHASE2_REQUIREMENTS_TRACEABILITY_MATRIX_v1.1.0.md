# H-BRIDGE — Phase 2 Requirements Traceability Matrix (v1.1.0)
## Complete Bi-Directional Traceability: Findings F01–F06, Master Plan v1.4.5, Live DDL & 23 Canonical Tests
### Document Reference: HBRIDGE-PHASE2-RTM-v1.1.0

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Component** | Phase 2: Traceability & Governance Subsystem |
| **Document Version** | 1.1.0 (Post-Audit Correction Pass) |
| **Date** | 2026-11-18 |
| **Auditing Authority** | Independent Senior Multi-Disciplinary Engineering & Verification Team |
| **Verification State** | **SPECIFICATION CORRECTED (Implementation Awaiting Authorization)** |

---

## 1. Findings Traceability Matrix (F01 – F06)

```
+-----+-----------------------------------------+-----------------------------------+-----------------------------------+---------------------------------------------------+
| ID  | Finding Title & Description             | Corrected Specification Reference | Target Pytest Verification Units  | Verification Status & Implementation State        |
+-----+-----------------------------------------+-----------------------------------+-----------------------------------+---------------------------------------------------+
| F01 | Implementable Atomic Challenge          | HBRIDGE-PHASE2-SEC-REPLAY-v1.1.0  | test_tc_elig_01_stepup_verified   | SPECIFICATION CORRECTED                           |
|     | Consumption Specification               | Section 1.2 & 1.3                 | test_tc_acid_01_multi_rollback    | (Implementation Awaiting Written Authorization)   |
+-----+-----------------------------------------+-----------------------------------+-----------------------------------+---------------------------------------------------+
| F02 | Telemetry Sensor Trust Limitations      | HBRIDGE-PHASE2-SEC-REPLAY-v1.1.0  | test_tc_elig_02_passive_isolation | SPECIFICATION CORRECTED                           |
|     | & Tier 2A Scope Corrections             | Section 2.2 & 2.3                 | test_tc_val_01_nan_inf_rejection  | (Implementation Awaiting Written Authorization)   |
+-----+-----------------------------------------+-----------------------------------+-----------------------------------+---------------------------------------------------+
| F03 | Canonical Evidence Envelope (v1.1.0)    | HBRIDGE-PHASE2-SEC-REPLAY-v1.1.0  | test_tc_tamper_01_meta_tampering  | SPECIFICATION CORRECTED                           |
|     | & Server-Side Field Verification        | Section 3.1 & 3.2                 | test_tc_dedup_02_altered_payload  | (Implementation Awaiting Written Authorization)   |
+-----+-----------------------------------------+-----------------------------------+-----------------------------------+---------------------------------------------------+
| F04 | Downgrade Guard Resolution & Safe       | HBRIDGE-PHASE2-FINAL-VERIF-v1.0.0 | test_migrations.py (Alembic Guard)| SPECIFICATION CORRECTED                           |
|     | Hook Architecture (All 9 Tables)        | Section 5.2 (DATA_BEARING_TABLES) | Pre-Downgrade Hook Specification  | (Implementation Awaiting Written Authorization)   |
+-----+-----------------------------------------+-----------------------------------+-----------------------------------+---------------------------------------------------+
| F05 | Test Implementation Readiness & 23-Test | HBRIDGE-PHASE2-TEST-INVENTORY-v1.1| All 23 Canonical Tests across     | SPECIFICATION CORRECTED                           |
|     | Disambiguation & Pytest Mapping         | Complete Inventory                | 3 Pytest Test Suites              | (Implementation Awaiting Written Authorization)   |
+-----+-----------------------------------------+-----------------------------------+-----------------------------------+---------------------------------------------------+
| F06 | Cycle Lifecycle State Machine (21-Day,  | HBRIDGE-PHASE2-CYCLE-SPEC-v1.1.0  | test_tc_cycle_01_boundary_n15     | SPECIFICATION CORRECTED                           |
|     | N>=15 Gating, 72h Cooling, Rollover)    | Complete State Machine            | test_tc_cycle_03_rollover         | (Implementation Awaiting Written Authorization)   |
+-----+-----------------------------------------+-----------------------------------+-----------------------------------+---------------------------------------------------+
```

---

## 2. Canonical Test Traceability to DDL & Architectural Invariants

```
+---------------+-----------------------+-----------------------------------+-------------------------------+-----------------------------------+
| Canonical Test| Target Pytest Suite   | Governing Invariant               | Live Schema Constraint / DDL  | Verification Status               |
+---------------+-----------------------+-----------------------------------+-------------------------------+-----------------------------------+
| TC-CYCLE-01   | test_cycle_lifecycle  | ADR-013 Epoch Boundary Gating     | adaptive_cycles.closes_at     | Specification Corrected           |
| TC-CYCLE-02   | test_cycle_lifecycle  | ADR-013 Dispute Cooling Epoch     | maturation_due_at             | Specification Corrected           |
| TC-CYCLE-03   | test_cycle_lifecycle  | Low-Frequency User Rollover       | closes_at += 21d              | Specification Corrected           |
| TC-ELIG-01    | test_evidence_ingest  | ADR-002 Ground Truth Admission    | step_up_challenges.is_verified| Specification Corrected           |
| TC-ELIG-02    | test_evidence_ingest  | ADR-002 Tier 2B Shadow Isolation  | tier_2b_count (w=0.0)         | Specification Corrected           |
| TC-ELIG-03    | test_evidence_ingest  | ADR-016 Non-Destructive Retention | status = 'EXCLUDED'           | Specification Corrected           |
| TC-ELIG-04    | test_cycle_lifecycle  | ADR-013 N_min Gating Invariant    | tier_2a_count >= 15           | Specification Corrected           |
| TC-DEDUP-01   | test_evidence_ingest  | RFC 8785 Idempotent Replay        | uq_evidence_tx                | Specification Corrected           |
| TC-DEDUP-02   | test_evidence_ingest  | Integrity Digest Anti-Tamper      | payload_digest match          | Specification Corrected           |
| TC-TAMPER-01  | test_evidence_ingest  | Canonical Envelope Integrity      | RFC 8785 constant-time cmp    | Specification Corrected           |
| TC-SEC-01     | test_evidence_ingest  | Server-Authoritative Truth        | step_up_challenges query      | Specification Corrected           |
| TC-SEC-02     | test_evidence_ingest  | Challenge Expiration / TTL        | observed_at <= expires_at     | Specification Corrected           |
| TC-REPLAY-01  | test_evidence_ingest  | Cross-Tx Replay Defense           | challenge.transaction_id == tx| Specification Corrected           |
| TC-SEC-03     | test_evidence_ingest  | Multi-Tenant Tenant Isolation     | tx.account.user_id == user_id | Specification Corrected           |
| TC-CONC-01    | test_adaptive_security| SQLite Write Serialization         | SQLite WAL Transaction Lock   | Specification Corrected           |
| TC-CONC-02    | test_cycle_lifecycle  | Unique Open Cycle Invariant       | uq_user_dev_cycle             | Specification Corrected           |
| TC-CONC-03    | test_cycle_lifecycle  | Concurrent Boundary Evaluation    | Conditional SQL UPDATE        | Specification Corrected           |
| TC-BOUND-01   | test_evidence_ingest  | Timestamp Skew Window (+-300s)    | datetime.now(timezone.utc)    | Specification Corrected           |
| TC-VAL-01     | test_adaptive_security| Finite IEEE 754 Floating-Point    | math.isfinite() check         | Specification Corrected           |
| TC-VAL-02     | test_adaptive_security| 31D Serving Vector Contract       | normalizer.py prior z=1.0     | Specification Corrected           |
| TC-ACID-01    | test_adaptive_security| SQLite WAL Transactional Atomicity | db.rollback() multi-table     | Specification Corrected           |
| TC-CRASH-01   | test_adaptive_security| SQLite Crash Resilience / Replay   | PRAGMA integrity_check == ok  | Specification Corrected           |
| TC-INV-01     | test_adaptive_security| Adaptive Profile Immutability     | adaptive_profiles READ-ONLY   | Specification Corrected           |
+---------------+-----------------------+-----------------------------------+-------------------------------+-----------------------------------+
```

---
*End of Phase 2 Requirements Traceability Matrix (HBRIDGE-PHASE2-RTM-v1.1.0)*
