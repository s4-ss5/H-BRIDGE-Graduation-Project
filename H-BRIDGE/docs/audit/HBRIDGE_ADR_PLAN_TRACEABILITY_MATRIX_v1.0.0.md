# H-BRIDGE — ADR and Implementation Plan Traceability Matrix
## End-to-End Requirement, Architecture, Implementation, and Test Verification Matrix
### Document Reference: HBRIDGE-AUDIT-TRC-v1.0.0

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Document Version** | 1.0.0 |
| **Date** | 2026-11-17 |
| **Auditing Body** | Independent Senior Engineering Review Committee |
| **Referenced Documents** | `HBRIDGE-ARCH-ADR-v1.0.1`, `HBRIDGE-IMPL-PLAN-v1.4.2`, `HBRIDGE_Graduation_Project_Report.pdf` |

---

## 1. Master Traceability Matrix

```
+------------------------------------------------------------------------------------------------------------------------------------------------------------+
|                                                          MASTER END-TO-END TRACEABILITY MATRIX                                                             |
+-----+---------------------------+-----------------------+---------+---------------+-----------------------+---------------------+------------+-------------+
| Req | Graduation Report Ref     | Repository Evidence   | ADR ID  | Plan Section  | Database Table / Field| API Endpoint        | Test ID    | Gate Phase  |
+-----+---------------------------+-----------------------+---------+---------------+-----------------------+---------------------+------------+-------------+
| R01 | 31D Hybrid Inference      | fusion_service_v2.py  | ADR-001 | Plan Sec 2    | N/A (In-Memory Vector)| POST /api/verify    | TC-ML-01   | Phase 0B    |
| R02 | 27D Raw Adaptive Stats    | bhs_service.py:285    | ADR-002 | Plan Sec 2    | adaptive_profiles     | GET /profiles/active| TC-FEAT-01 | Phase 1     |
| R03 | Z=1.0 Missingness Sentinel| bds_service.py:93     | ADR-002 | Plan Sec 2.2  | N/A (Inference Norm)  | POST /telemetry/sub | TC-FEAT-02 | Phase 0B    |
| R04 | Weighted Welford (ddof=1) | Welford Formulas      | ADR-015 | Plan Sec 3    | adaptive_profiles.m2  | N/A (Internal Engine| TC-MATH-01 | Phase 3     |
| R05 | Variance Clipping Adj     | Sufficient Stats Math | ADR-015 | Plan Sec 3.2  | adaptive_profiles.vars| N/A (Internal Engine| TC-MATH-02 | Phase 3     |
| R06 | D_RMS <= 0.40 Drift Gate  | Mahalanobis Norm Math | ADR-015 | Plan Sec 4.1  | adaptive_proposals    | GET /proposals/{id} | TC-PROP-01 | Phase 3     |
| R07 | FDR Control (q=0.10)      | Benjamini-Hochberg    | ADR-015 | Plan Sec 4.3  | adaptive_proposals    | GET /proposals/{id} | TC-PROP-02 | Phase 3     |
| R08 | 21-Day Epoch Collection   | Cycle State Machine   | ADR-013 | Plan Sec 5.1  | adaptive_cycles       | N/A (Worker State)  | TC-CYCLE-01| Phase 2     |
| R09 | 72-Hour Maturation Epoch  | Dispute State Machine | ADR-013 | Plan Sec 5.1  | adaptive_cycles       | N/A (Worker State)  | TC-CYCLE-02| Phase 2     |
| R10 | Two-Tier Evidence Gating  | Step-Up OTP Linkage   | ADR-006 | Plan Sec 5.1  | evidence_transactions | N/A (Worker State)  | TC-ELIG-01 | Phase 2     |
| R11 | Uncompleted OTP Purging   | Verification Routing  | ADR-006 | Plan Sec 5.1  | evidence_transactions | N/A (Worker State)  | TC-ELIG-02 | Phase 2     |
| R12 | Low-Frequency Rollover    | Cycle Rollover Logic  | ADR-013 | Plan Sec 5.1  | adaptive_cycles       | N/A (Worker State)  | TC-CYCLE-03| Phase 2     |
| R13 | Composite Ownership Binding| SQLite Foreign Keys  | ADR-004 | Plan Sec 6    | All Adaptive Tables   | All Adaptive Routes | TC-DB-03   | Phase 1     |
| R14 | Single-Host Worker Lease  | SQLite WAL Lease      | ADR-003 | Plan Sec 7.1  | reconciliation_lease  | N/A (Worker Thread) | TC-ARCH-01 | Phase 5     |
| R15 | Event-Level Fencing       | Conditional SQL Update| ADR-014 | Plan Sec 7.1  | outbox_events         | N/A (Worker Thread) | TC-ARCH-03 | Phase 5     |
| R16 | Intent 2PC Durability     | session.py FULL pragma| ADR-004 | Plan Sec 7.2  | profile_activation_int| N/A (Worker Engine) | TC-INTENT-01| Phase 5    |
| R17 | Trust Anchor CAS Interface| Abstract Trust Anchor | ADR-005 | Plan Sec 7.2  | profile_activation_int| N/A (Worker Engine) | TC-SEC-01  | Phase 5     |
| R18 | Startup Crash Recovery    | Startup Reconciler    | ADR-004 | Plan Sec 7.2  | profile_activation_int| N/A (Startup Task)  | TC-INTENT-02| Phase 5    |
| R19 | Scoped BHS Quarantine      | Modality Isolation    | ADR-008 | Plan Sec 6     | quarantine_records    | POST /quarantine/ena| TC-QR-01   | Phase 6     |
| R20 | Scoped BDS Quarantine      | Modality Isolation    | ADR-008 | Plan Sec 6     | quarantine_records    | POST /quarantine/ena| TC-QR-02   | Phase 6     |
| R21 | Bivariate Forward Rollback | Immutable Version DAG | ADR-011 | Plan Sec 6     | adaptive_profiles     | POST /profiles/rollb| TC-LINE-01  | Phase 6     |
| R22 | Maker-Checker Review       | JWT Authentication    | ADR-010 | Plan Sec 8.2  | adaptive_proposals    | POST /proposals/appr| TC-GOV-01   | Phase 4     |
| R23 | Server-Derived Reviewer IDs| Security Context      | ADR-010 | Plan Sec 8.2  | adaptive_proposals    | POST /proposals/appr| TC-GOV-02   | Phase 4     |
| R24 | RFC 8785 Canonical Signing | Canonical JSON Library| ADR-010 | Plan Sec 8.2  | adaptive_proposals    | POST /proposals/appr| TC-GOV-03   | Phase 4     |
| R25 | Object-Level Authorization | Tenant & Device Filter| ADR-010 | Plan Sec 8.1  | All Adaptive Tables   | All Adaptive Routes | TC-API-02   | Phase 7     |
| R26 | Verification Latency SLA   | time.perf_counter_ns  | ADR-001 | Plan Sec 9.2  | verification_attempts | POST /api/verify    | TC-PERF-01  | Phase 7     |
| R27 | Interim N=88 Certification | BHS CSV Dataset       | ADR-007 | Plan Sec 9.1  | N/A (Offline Benchmark| N/A (Research Run)  | TC-STAT-01  | Phase 0B    |
| R28 | Target N=300 Certification | External Protocol     | ADR-007 | Plan Sec 9.1  | N/A (External Protocol| N/A (Commercial Cert| TC-STAT-02  | Commercial  |
| R29 | GroupKFold Session Leakage | train_fusion_model.py | ADR-009 | Plan Sec 10    | Model Registry        | N/A (MLOps Pipeline)| TC-ML-03    | Phase 8     |
| R30 | 1,480-Hour Academic Schedule| Project Resource Table| ADR-012 | Plan Sec 10.1 | N/A (Management Plan) | N/A (Milestone Check| TC-PLAN-01  | Phase 0A    |
+-----+---------------------------+-----------------------+---------+---------------+-----------------------+---------------------+------------+-------------+
```

---

## 2. Acceptance Gate Traceability

| Implementation Gate | Prerequisite Requirements | Required Tests Verified | Exit Criteria |
|---|---|---|---|
| **Phase 0A Exit Gate** | R01, R02, R03, R27, R30 | `TC-ML-01`, `TC-FEAT-02`, `TC-STAT-01`, `TC-PLAN-01` | All 15 ADRs accepted; v1.4.2 approved; zero code touched. |
| **Phase 0B Exit Gate** | R01, R03, R27 | `TC-DEP-01`, `TC-QA-01`, `TC-TEST-02` | `requirements.lock` generated; Alembic Rev 001; legacy EWMA killed. |
| **Phase 1 Exit Gate** | R02, R13 | `TC-SCH-01`, `TC-DB-03` | 9 adaptive tables created with composite ownership FKs. |
| **Phase 2 Exit Gate** | R08, R09, R10, R11, R12 | `TC-CYCLE-01`, `TC-CYCLE-02`, `TC-ELIG-01`, `TC-ELIG-02` | Epoch cycle state machine verified; uncompleted OTP purged. |
| **Phase 3 Exit Gate** | R04, R05, R06, R07 | `TC-MATH-01`, `TC-MATH-02`, `TC-PROP-01`, `TC-PROP-02` | Per-feature Welford with M2 adjustment; $D_{\text{RMS}} \le 0.40$ verified. |
| **Phase 4 Exit Gate** | R22, R23, R24 | `TC-GOV-01`, `TC-GOV-02`, `TC-GOV-03` | Server-derived Maker-Checker with RFC 8785 Ed25519 signing. |
| **Phase 5 Exit Gate** | R14, R15, R16, R17, R18 | `TC-ARCH-01`, `TC-ARCH-03`, `TC-INTENT-01`, `TC-INTENT-02` | Leased outbox worker with fencing tokens; crash recovery verified. |
| **Phase 6 Exit Gate** | R19, R20, R21 | `TC-QR-01`, `TC-QR-02`, `TC-LINE-01` | Scoped quarantine & bivariate forward rollback operational. |
| **Phase 7 Exit Gate** | R25, R26 | `TC-API-01`, `TC-API-02`, `TC-PERF-01` | 8 REST endpoints verified; $p95 \le 35\text{ ms}, p99 \le 50\text{ ms}$. |
| **Phase 8 Exit Gate** | R29 | `TC-ML-03`, `TC-MLOPS-01`, `TC-REG-01` | Model retraining with GroupKFold; model registry signed. |
| **Phase 9 Exit Gate** | Complete Engine Integration | `TC-SOAK-01` (45-Day Shadow Soak) | Zero unhandled exceptions; zero unanchored profiles; FAR/FRR stable. |
| **Phase 10 Exit Gate**| Phased Production Canary | `TC-CANARY-01` (5% -> 25% -> 100%) | Production deployment authorized by committee. |

---

*End of ADR and Implementation Plan Traceability Matrix.*
