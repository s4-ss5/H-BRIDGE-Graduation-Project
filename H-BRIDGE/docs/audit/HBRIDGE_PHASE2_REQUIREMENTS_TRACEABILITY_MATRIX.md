# H-BRIDGE — Phase 2 Requirements Traceability Matrix
## End-to-End Traceability: Graduation Thesis, Master Plan v1.4.5, Architecture Decision Records, DDL Constraints & Canonical Tests
### Document Reference: HBRIDGE-PHASE2-RTM-v1.0.0

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Component** | Phase 2: Evidence Ingestion & Cycle Processing Subsystem |
| **Document Version** | 1.0.0 |
| **Date** | 2026-11-17 |
| **Auditing Authority** | Independent Engineering Verification Group |
| **Status** | **VERIFIED TRACEABLE** |

---

## 1. Traceability Overview

This matrix establishes complete forward and backward traceability across the H-BRIDGE engineering lifecycle:
- **Level 1 (Thesis):** Graduation Project Report & Chapters 1–3
- **Level 2 (Plan):** Master Implementation Plan v1.4.5 & Controlling ADRs
- **Level 3 (Database):** Live Alembic DDL (`rev_002_adaptive_tables`)
- **Level 4 (Verification):** Phase 2 Canonical Test Suite (23 Canonical Tests)

---

## 2. Complete Traceability Mapping Matrix

```
+-------------------+---------------------------+-----------------------+-------------------------------+-----------------------+
| Thesis / Base Req | Master Plan & ADR Ref     | DDL Schema Invariant  | Canonical Test Case Mapping   | Verification Focus    |
+-------------------+---------------------------+-----------------------+-------------------------------+-----------------------+
| BHS 23D & BDS 8D  | ADR-002 (31D Contract)    | normalizer.py (31D)   | TC-VAL-02 (Missing/Extra Dim) | 31D inference vector  |
| 27 Raw Statistics | ADR-002, ADR-015          | raw_features_json     | TC-VAL-02 (27 raw moments)    | 21 BHS + 6 BDS raw    |
| RF Champion Model | ADR-001 (Model Lineage)   | fusion_service.py     | TC-INV-01 (Zero Model Drift)  | Model determinism     |
| EWMA Replacement  | ADR-013 (Epochal Cycles)  | adaptive_cycles       | TC-CYCLE-01 (21-Day Epoch)    | Discrete epoch window |
| 21-Day Collection | Plan v1.4.5 §Timing       | adaptive_cycles       | TC-CYCLE-01 (Boundary Close)  | closes_at timestamp   |
| 15-Sample Min     | Plan v1.4.5 §Timing       | tier_2a_count         | TC-CYCLE-01 (N >= 15 Gating)  | tier_2a_count >= 15   |
| 21-Day Rollover   | Plan v1.4.5, ADR-013      | closes_at, status     | TC-CYCLE-03 (Rollover Ext)    | Extension up to 63d   |
| 72-Hour Cooling   | Plan v1.4.5, ADR-013      | maturation_due_at     | TC-CYCLE-02 (Cooling Epoch)   | Dispute moratorium    |
| Two-Tier Evidence | ADR-002, ADR-016          | evidence_tier         | TC-ELIG-01, TC-ELIG-02        | Tier 2A vs Tier 2B    |
| Passive Isolation | ADR-002, ADR-015          | tier_2b_count (w=0)   | TC-ELIG-04 (Tier 2B Gating)   | Zero weight routing   |
| Step-Up Server Ver| ADR-016 (Audit Provenance)| step_up_challenges    | TC-SEC-01 (Server Truth)      | Client claim ignored  |
| Challenge Replay  | ADR-016, NIST AAL2/3      | step_up_challenges    | TC-SEC-02 (Single-Use Token)  | Reused challenge 409  |
| Cross-User Block  | ADR-004 (Composite FK)    | fk_evidence_user_dev  | TC-SEC-03 (Tenant Isolation)  | Cross-user block 403  |
| Non-Destructive   | ADR-016 (Forensic Trail)  | status = 'EXCLUDED'   | TC-ELIG-03 (Zero Purging)     | Rows never deleted    |
| Deduplication     | ADR-016, RFC 8785         | uq_evidence_tx        | TC-DEDUP-01 (Idempotent 200)  | 1:1 tx deduplication  |
| Anti-Tampering    | RFC 8785, SHA-256         | payload_digest        | TC-DEDUP-02 (Tamper Alert)    | Digest mismatch 409   |
| Concurrency Tx    | ADR-003 (SQLite WAL)      | SQLite WAL Locks      | TC-CONC-01 (Concurrent Ingest)| Write serialization   |
| Concurrency Cycle | ADR-003, ADR-013          | uq_user_dev_cycle     | TC-CONC-02 (Cycle Provision)  | Exactly 1 open cycle  |
| Bounded Skew      | ADR-013 (Deterministic)   | observed_at vs UTC    | TC-BOUND-01 (+-300s Skew)     | Replay prevention     |
| Numerical Bounds  | ADR-015 (IEEE 754)        | raw_features_json     | TC-VAL-01 (NaN / Inf Block)   | Reject non-finite     |
| ACID Rollback     | ADR-003 (WAL Journal)     | SQLite Transaction    | TC-ACID-01 (Atomic Rollback)  | Multi-table rollback  |
| WAL Crash Recovery| ADR-003 (Crash Invariant) | SQLite WAL Recovery   | TC-CRASH-01, TC-CRASH-02       | Clean replay on kill  |
| Profile Immutab.  | Plan v1.4.5 §Boundaries   | adaptive_profiles     | TC-INV-01 (Profile Read-Only) | Zero profile writes   |
| Banking Conserv.  | ADR-005, Plan §Invariants | accounts, ledgers     | TC-INV-02 (Ledger Invariant)  | Double-entry untouched|
+-------------------+---------------------------+-----------------------+-------------------------------+-----------------------+
```

---

## 3. Graduation Report Invariant Traceability Summary

1. **Biometric Dimensionality:** The thesis establishes 23 Behavioral Biometric Features (BHS) and 8 Device Static/Telemetry Features (BDS). The Phase 2 ingestion contract receives and validates these exact dimensions.
2. **Feature Normalization Prior:** The graduation project specified $z = 1.0$ as the neutral baseline prior for missing or disabled hardware sensors. This invariant is formally mapped to `TC-VAL-02`.
3. **Double-Entry Banking Conservation:** The core thesis requirement that transaction settlement is governed strictly by approved state and never corrupted by biometric updates is enforced by `TC-INV-02`.

---
*End of Phase 2 Requirements Traceability Matrix (HBRIDGE-PHASE2-RTM-v1.0.0)*
