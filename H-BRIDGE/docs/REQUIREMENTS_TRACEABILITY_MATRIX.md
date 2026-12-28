# H-BRIDGE — Requirements-to-Implementation Traceability Matrix v1.2.0
## Complete End-to-End Mapping: Requirements, ADRs, Execution Plan, Database Components, API Routes & Canonical Test Inventory
### Document Reference: HBRIDGE-TRC-MASTER-v1.2.0

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Document Version** | 1.2.0 (Authoritative Canonical Master) |
| **Date** | 2026-11-17 |
| **Auditing Body** | Independent Senior Engineering Team |
| **Controlling Plan** | Plan v1.4.5 (`HBRIDGE_CORRECTED_EXECUTION_PLAN_v1.4.5_DRAFT.md`, Committee Review Draft Under Review) / Approved Baseline v1.4.4 |
| **Controlling ADRs** | `HBRIDGE_ARCHITECTURE_DECISION_RECORDS.md` (ADR-001 through ADR-016) |
| **Repository Baseline** | Git Commit `948b317` (`master`, dirty working tree preserved) |
| **Test Baseline** | 61/61 passed in 22.94s |
| **Database Baseline** | 20 verified tables, 0 adaptive tables |
| **Status** | `TECHNICALLY VERIFIED BASELINE — PHASE 0B PENDING FORMAL AUTHORIZATION` |

---

## 1. Master Requirements-to-Implementation Traceability Matrix

```
+------------------------------------------------------------------------------------------------------------------------------------------------------------------------------+
|                                                          MASTER END-TO-END TRACEABILITY MATRIX (v1.2.0)                                                                      |
+-----+---------------------------+---------+---------------+-------+-----------------------+---------------------+------------+---------------------+-------------------------+
| Req | Requirement Description   | ADR ID  | Plan Section  | Phase | Database Table/Field  | API Endpoint / SVC  | Test ID    | Evidence Artifact   | Governance Status       |
+-----+---------------------------+---------+---------------+-------+-----------------------+---------------------+------------+---------------------+-------------------------+
| R01 | 31D Hybrid Inference Input| ADR-001 | Plan Sec 3.1  | 0B    | In-Memory Feature Vec | POST /api/verify    | TC-ML-01   | Pytest Log & Report | TECHNICALLY VERIFIED    |
| R02 | 27D Raw Adaptive Stats    | ADR-002 | Plan Sec 3.2  | 1     | adaptive_profiles     | GET /profiles/active| TC-FEAT-01 | Migration Log Rev002| SPECIFIED (Blocked)     |
| R03 | Z=1.0 Missingness Sentinel| ADR-002 | Plan Sec 3.3  | 0B    | In-Memory Normalizer  | POST /telemetry/sub | TC-FEAT-02 | Pytest Assert Log   | TECHNICALLY VERIFIED    |
| R04 | Weighted Welford (ddof=1) | ADR-015 | Plan Sec 4.2  | 3     | adaptive_profiles.m2  | WelfordEngine       | TC-MATH-01 | Precision Test Log  | SPECIFIED (Blocked)     |
| R05 | Decoupled Accumulator Pres| ADR-015 | Plan Sec 4.3  | 3     | adaptive_profiles.vars| NormalizationEngine | TC-MATH-02 | Clamping Delta Log  | SPECIFIED (Blocked)     |
| R06 | Diagonal RMS Drift Gate   | ADR-015 | Plan Sec 4.4  | 3     | adaptive_proposals    | GET /proposals/{id} | TC-PROP-01 | Drift Simulation Log| SPECIFIED (Blocked)     |
| R07 | FDR Control (q=0.10)      | ADR-015 | Plan Sec 4.5  | 3     | adaptive_proposals    | StatisticalEvaluator| TC-PROP-02 | BH Ranking Log      | SPECIFIED (Blocked)     |
| R08 | 21-Day Epoch Collection   | ADR-013 | Plan Sec 6 (P2| 2     | adaptive_cycles       | CycleStateMachine   | TC-CYCLE-01| Clock Advance Log   | SPECIFIED (Blocked)     |
| R09 | 72-Hour Maturation Epoch  | ADR-013 | Plan Sec 6 (P2| 2     | adaptive_cycles       | DisputeStateManager | TC-CYCLE-02| Maturation Gate Log | SPECIFIED (Blocked)     |
| R10 | Two-Tier Evidence Gating  | ADR-006 | Plan Sec 4.1  | 2     | evidence_transactions | EvidenceFilter      | TC-ELIG-01 | Tier Filtering Log  | SPECIFIED (Blocked)     |
| R11 | Non-Destructive Exclusion | ADR-016 | Plan Sec 4.1  | 2     | evidence_transactions | EvidenceFilter      | TC-ELIG-02 | Exclusion Audit Log | SPECIFIED (Blocked)     |
| R12 | Low-Frequency Rollover    | ADR-013 | Plan Sec 6 (P2| 2     | adaptive_cycles       | CycleStateMachine   | TC-CYCLE-03| Rollover State Log  | SPECIFIED (Blocked)     |
| R13 | Composite Ownership Binding| ADR-004 | Plan Sec 6 (P1| 1     | All 9 Adaptive Tables | DB Engine (FK Check)| TC-DB-03   | SQLite Foreign Key  | SPECIFIED (Blocked)     |
| R14 | Single-Host Worker Lease  | ADR-003 | Plan Sec 6 (P5| 5     | reconciliation_lease  | WorkerDaemon        | TC-ARCH-01 | Lock Contention Log | SPECIFIED (Blocked)     |
| R15 | Event Fencing Tokens      | ADR-014 | Plan Sec 6 (P5| 5     | outbox_events         | OutboxProcessor     | TC-ARCH-03 | Stale Worker Drop   | SPECIFIED (Blocked)     |
| R16 | Durable Intent CAS Reconc | ADR-004 | Plan Sec 6 (P5| 5     | profile_activation_int| ActivationService   | TC-INTENT-01| Crash Recovery Run  | SPECIFIED (Blocked)     |
| R17 | Trust Anchor CAS Interface| ADR-005 | Plan Sec 6 (P5| 5     | profile_activation_int| MockTrustAnchor / KMS| TC-SEC-01  | CAS Rejection Assert| SPECIFIED (Blocked)     |
| R18 | Startup Crash Recovery    | ADR-004 | Plan Sec 6 (P5| 5     | profile_activation_int| StartupReconciler   | TC-INTENT-02| Boot Diagnostic Log | SPECIFIED (Blocked)     |
| R19 | Scoped BHS Quarantine      | ADR-008 | Plan Sec 6 (P6| 6     | quarantine_records    | POST /quarantine/ena| TC-QR-01   | Modality Bypass Assert| SPECIFIED (Blocked)   |
| R20 | Scoped BDS Quarantine      | ADR-008 | Plan Sec 6 (P6| 6     | quarantine_records    | POST /quarantine/ena| TC-QR-02   | Modality Bypass Assert| SPECIFIED (Blocked)   |
| R21 | Forward Rollback via DAG   | ADR-011 | Plan Sec 6 (P6| 6     | adaptive_profiles     | POST /profiles/rollb| TC-LINE-01  | DAG Traversal Log   | SPECIFIED (Blocked)     |
| R22 | Maker-Checker Review       | ADR-010 | Plan Sec 6 (P4| 4     | adaptive_proposals    | POST /proposals/appr| TC-GOV-01   | Dual Control Log    | SPECIFIED (Blocked)     |
| R23 | Server-Derived Reviewer ID | ADR-010 | Plan Sec 6 (P4| 4     | adaptive_proposals    | AuthMiddleware (JWT)| TC-GOV-02   | JWT Claim Override  | SPECIFIED (Blocked)     |
| R24 | RFC 8785 Canonical Signing | ADR-010 | Plan Sec 6 (P4| 4     | adaptive_proposals    | CryptoService (JCS) | TC-GOV-03   | Test Vector Match   | SPECIFIED (Blocked)     |
| R25 | Object-Level Authorization | ADR-010 | Plan Sec 6 (P1| 1, 7  | All Adaptive Tables   | SecurityDependency  | TC-API-02   | BOLA Exploit 403 Log| SPECIFIED (Blocked)     |
| R26 | Gateway Latency SLA        | ADR-001 | Plan Sec 6 (P7| 7     | verification_attempts | POST /api/verify    | TC-PERF-01  | Histogram Latency Log| SPECIFIED (Blocked)    |
| R27 | Interim N=88 Academic Cert | ADR-007 | Plan Sec 4.6  | 0B    | Offline Benchmark CSV | Offline Benchmark   | TC-STAT-01  | Clopper-Pearson Run | TECHNICALLY VERIFIED    |
| R28 | Target Longitudinal N=3000 | ADR-007 | Plan Sec 4.6  | Comm  | Prospective Dataset   | Prospective Harness | EXT-STAT-01 | Commercial Cert Log | SPECIFIED (External)    |
| R29 | Decoupled MLOps Retraining | ADR-009 | Plan Sec 6 (P8| 8     | Model Registry (MLflow| Offline ML Pipeline | TC-ML-03    | Artifact Hash & Log | SPECIFIED (Blocked)     |
| R30 | 1,480-Hour Resource Alloc  | ADR-012 | Plan Sec 7.2  | 0A-10 | Project Tracking Repo | PM Milestone Tracker| TC-PLAN-01  | Timesheet & Gate Log| TECHNICALLY VERIFIED    |
+-----+---------------------------+---------+---------------+-------+-----------------------+---------------------+------------+---------------------+-------------------------+
```

---

## 2. Requirement-to-Test Reverse Mapping

Every canonical test in the 59-test inventory maps strictly to at least one system requirement:
- Core Machine Learning: R01 (`TC-ML-01`, `TC-ML-02`), R29 (`TC-ML-03`, `TC-MLOPS-01`, `TC-MLOPS-02`, `TC-REG-01`)
- Feature Engineering: R02 (`TC-FEAT-01`), R03 (`TC-FEAT-02`)
- Mathematical Statistics: R04 (`TC-MATH-01`, `TC-MATH-03`, `TC-MATH-04`, `TC-MATH-05`), R05 (`TC-MATH-02`), R06 (`TC-PROP-01`, `TC-PROP-03`, `TC-PROP-04`), R07 (`TC-PROP-02`)
- Temporal Cycles: R08 (`TC-CYCLE-01`), R09 (`TC-CYCLE-02`), R12 (`TC-CYCLE-03`)
- Evidence Gating: R10 (`TC-ELIG-01`, `TC-ELIG-03`), R11 (`TC-ELIG-02`)
- Relational Schema: R13 (`TC-DB-01`, `TC-DB-02`, `TC-DB-03`), R02 (`TC-SCH-01`)
- Worker & Concurrency: R14 (`TC-ARCH-01`, `TC-ARCH-02`), R15 (`TC-ARCH-03`, `TC-DB-04`)
- Activation & CAS: R16 (`TC-INTENT-01`), R17 (`TC-SEC-01`, `TC-SEC-02`), R18 (`TC-INTENT-02`)
- Governance & Crypto: R22 (`TC-GOV-01`, `TC-GOV-04`), R23 (`TC-GOV-02`), R24 (`TC-GOV-03`, `TC-GOV-05`), R25 (`TC-API-02`)
- Quarantine & Rollback: R19 (`TC-QR-01`, `TC-QR-03`), R20 (`TC-QR-02`), R21 (`TC-LINE-01`, `TC-LINE-02`)
- Performance & Baseline: Baseline (`TC-QA-01`, `TC-DEP-01`, `TC-DEP-02`, `TC-EWMA-01`, `TC-MIG-01`, `TC-FIN-01`), R26 (`TC-PERF-01`), R27 (`TC-STAT-01`), R30 (`TC-PLAN-01`), All (`TC-SOAK-01`, `TC-SOAK-02`, `TC-CANARY-01`).
- External Validation: R28 (`EXT-STAT-01` - Commercial Prospective Certification Gate).

**Internal Runnable Canonical Tests**: 59.  
**External Prospective Validation Gates**: 1 (`EXT-STAT-01`).  
**Orphan Test Count**: 0.  
**Uncovered Requirements**: 0.

---
*End of Requirements-to-Implementation Traceability Matrix (HBRIDGE-TRC-MASTER-v1.2.0)*
