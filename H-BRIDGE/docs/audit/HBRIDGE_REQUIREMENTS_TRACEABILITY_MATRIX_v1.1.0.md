# H-BRIDGE — Requirements-to-Implementation Traceability Matrix v1.1
## Complete End-to-End Mapping: Requirements, ADRs, Execution Plan, Database Components, API Routes & Canonical Test Inventory
### Document Reference: HBRIDGE-AUDIT-TRC-v1.1.0

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Audit Phase** | Phase 0A: Independent Architecture & Plan Validation / Remediation |
| **Document Version** | 1.1.0 |
| **Date** | 2026-11-17 |
| **Auditing Body** | Independent Senior Engineering Review Committee |
| **Referenced Documents** | `HBRIDGE_ADAPTIVE_PROFILE_IMPLEMENTATION_EXECUTION_PLAN_v1.4.3.md`, `HBRIDGE_ARCHITECTURE_DECISION_RECORDS_v1.0.2.md`, `HBRIDGE_TECHNICAL_REMEDIATION_AND_CHANGE_REPORT_v1.0.0.md`, `HBRIDGE_Graduation_Project_Report.pdf` |
| **Target Baseline** | Git Commit `948b317` (`master`, dirty working tree) |
| **Governance Status** | `TECHNICALLY VALIDATED — IMPLEMENTATION BLOCKED PENDING GOVERNANCE APPROVAL` |

---

## 1. Executive Summary & Traceability Governance

This document establishes the authoritative, mathematically reconciled, and verified **Requirements-to-Implementation Traceability Matrix (Version 1.1.0)** for the H-BRIDGE Adaptive Profile Updating architecture.

Every architectural invariant, security control, mathematical formulation, and database entity across Requirements **R01 through R30** is mapped bidirectionally to:
1. **Architecture Decision Records (ADRs v1.0.2)**
2. **Implementation Execution Plan Sections (v1.4.3)**
3. **Target Implementation Phase (Phases 0A through 10)**
4. **Physical Database Table / Schema Entity**
5. **API Endpoint / Service Component**
6. **Canonical Test Case Identifier (TC-*)**
7. **Acceptance Evidence Artifact**
8. **Current Verification & Governance Status**

### 1.1 Summary of v1.1 Traceability Remediations
In accordance with committee findings, the following critical defects present in v1.0.0 have been corrected:
- **R06**: Redesignated from "Mahalanobis Norm Math" to **Diagonal Standardized RMS Distance ($D_{\text{RMS}} \le 0.40$)**; decoupled from full covariance.
- **R06 & R07**: Correctly mapped to **ADR-015** (Statistical Calibration & Hypothesis Testing), resolving the erroneous linkage to unweighted Welford.
- **R11**: Corrected from "Uncompleted OTP Purging" to **Non-Destructive Evidence Exclusion Policy (ADR-016)**; failed transactions are marked `EXCLUDED` to preserve complete financial audit trails.
- **R16**: Redesignated from "Intent 2PC Durability" to **Durable Activation Intent + External CAS + Reconciliation (ADR-004)**; accurately reflecting SQLite WAL and KMS capabilities.
- **R21**: Redesignated to **Bivariate Forward Rollback via Immutable Version DAG (ADR-011)**; clarifying DAG traversal mechanics.
- **R25**: Elevated from Phase 7 to **Phase 1 / Phase 4 Inception Gate**; object-level authorization is enforced on the very first administrative endpoint.
- **R26**: Latency SLA correctly scoped to **Operational Gateway Verification Latency SLA** under parameterized workloads.
- **Canonical Test Suite**: Unified and reconciled into a 59-test canonical catalog with explicit blocking severities.

---

## 2. Master Requirements-to-Implementation Traceability Matrix

```
+------------------------------------------------------------------------------------------------------------------------------------------------------------------------------+
|                                                          MASTER END-TO-END TRACEABILITY MATRIX (v1.1.0)                                                                      |
+-----+---------------------------+---------+---------------+-------+-----------------------+---------------------+------------+---------------------+-------------------------+
| Req | Requirement Description   | ADR ID  | Plan Section  | Phase | Database Table/Field  | API Endpoint / SVC  | Test ID    | Evidence Artifact   | Governance Status       |
+-----+---------------------------+---------+---------------+-------+-----------------------+---------------------+------------+---------------------+-------------------------+
| R01 | 31D Hybrid Inference Input| ADR-001 | Plan Sec 2.1  | 0B    | In-Memory Feature Vec | POST /api/verify    | TC-ML-01   | Pytest Log & Report | TECHNICALLY VALIDATED   |
| R02 | 27D Raw Adaptive Stats    | ADR-002 | Plan Sec 2.1  | 1     | adaptive_profiles     | GET /profiles/active| TC-FEAT-01 | Migration Log Rev002| SPECIFIED (Blocked)     |
| R03 | Z=1.0 Missingness Sentinel| ADR-002 | Plan Sec 2.2  | 0B    | In-Memory Normalizer  | POST /telemetry/sub | TC-FEAT-02 | Pytest Assert Log   | TECHNICALLY VALIDATED   |
| R04 | Weighted Welford (ddof=1) | ADR-015 | Plan Sec 3.1  | 3     | adaptive_profiles.m2  | WelfordEngine       | TC-MATH-01 | Precision Test Log  | SPECIFIED (Blocked)     |
| R05 | Decoupled Accumulator Pres| ADR-015 | Plan Sec 3.2  | 3     | adaptive_profiles.vars| NormalizationEngine | TC-MATH-02 | Clamping Delta Log  | SPECIFIED (Blocked)     |
| R06 | Diagonal RMS Drift Gate   | ADR-015 | Plan Sec 4.1  | 3     | adaptive_proposals    | GET /proposals/{id} | TC-PROP-01 | Drift Simulation Log| SPECIFIED (Blocked)     |
| R07 | FDR Control (q=0.10)      | ADR-015 | Plan Sec 4.2  | 3     | adaptive_proposals    | StatisticalEvaluator| TC-PROP-02 | BH Ranking Log      | SPECIFIED (Blocked)     |
| R08 | 21-Day Epoch Collection   | ADR-013 | Plan Sec 5.1  | 2     | adaptive_cycles       | CycleStateMachine   | TC-CYCLE-01| Clock Advance Log   | SPECIFIED (Blocked)     |
| R09 | 72-Hour Maturation Epoch  | ADR-013 | Plan Sec 5.1  | 2     | adaptive_cycles       | DisputeStateManager | TC-CYCLE-02| Maturation Gate Log | SPECIFIED (Blocked)     |
| R10 | Two-Tier Evidence Gating  | ADR-006 | Plan Sec 5.1  | 2     | evidence_transactions | EvidenceFilter      | TC-ELIG-01 | Tier Filtering Log  | SPECIFIED (Blocked)     |
| R11 | Non-Destructive Exclusion | ADR-016 | Plan Sec 5.1  | 2     | evidence_transactions | EvidenceFilter      | TC-ELIG-02 | Exclusion Audit Log | SPECIFIED (Blocked)     |
| R12 | Low-Frequency Rollover    | ADR-013 | Plan Sec 5.1  | 2     | adaptive_cycles       | CycleStateMachine   | TC-CYCLE-03| Rollover State Log  | SPECIFIED (Blocked)     |
| R13 | Composite Ownership Binding| ADR-004 | Plan Sec 6.1  | 1     | All 9 Adaptive Tables | DB Engine (FK Check)| TC-DB-03   | SQLite Foreign Key  | SPECIFIED (Blocked)     |
| R14 | Single-Host Worker Lease  | ADR-003 | Plan Sec 7.1  | 5     | reconciliation_lease  | WorkerDaemon        | TC-ARCH-01 | Lock Contention Log | SPECIFIED (Blocked)     |
| R15 | Event Fencing Tokens      | ADR-014 | Plan Sec 7.1  | 5     | outbox_events         | OutboxProcessor     | TC-ARCH-03 | Stale Worker Drop   | SPECIFIED (Blocked)     |
| R16 | Durable Intent CAS Reconc | ADR-004 | Plan Sec 7.2  | 5     | profile_activation_int| ActivationService   | TC-INTENT-01| Crash Recovery Run  | SPECIFIED (Blocked)     |
| R17 | Trust Anchor CAS Interface| ADR-005 | Plan Sec 7.2  | 5     | profile_activation_int| MockTrustAnchor / KMS| TC-SEC-01  | CAS Rejection Assert| SPECIFIED (Blocked)     |
| R18 | Startup Crash Recovery    | ADR-004 | Plan Sec 7.2  | 5     | profile_activation_int| StartupReconciler   | TC-INTENT-02| Boot Diagnostic Log | SPECIFIED (Blocked)     |
| R19 | Scoped BHS Quarantine      | ADR-008 | Plan Sec 6.1  | 6     | quarantine_records    | POST /quarantine/ena| TC-QR-01   | Modality Bypass Assert| SPECIFIED (Blocked)   |
| R20 | Scoped BDS Quarantine      | ADR-008 | Plan Sec 6.1  | 6     | quarantine_records    | POST /quarantine/ena| TC-QR-02   | Modality Bypass Assert| SPECIFIED (Blocked)   |
| R21 | Forward Rollback via DAG   | ADR-011 | Plan Sec 6.1  | 6     | adaptive_profiles     | POST /profiles/rollb| TC-LINE-01  | DAG Traversal Log   | SPECIFIED (Blocked)     |
| R22 | Maker-Checker Review       | ADR-010 | Plan Sec 8.2  | 4     | adaptive_proposals    | POST /proposals/appr| TC-GOV-01   | Dual Control Log    | SPECIFIED (Blocked)     |
| R23 | Server-Derived Reviewer ID | ADR-010 | Plan Sec 8.2  | 4     | adaptive_proposals    | AuthMiddleware (JWT)| TC-GOV-02   | JWT Claim Override  | SPECIFIED (Blocked)     |
| R24 | RFC 8785 Canonical Signing | ADR-010 | Plan Sec 8.2  | 4     | adaptive_proposals    | CryptoService (JCS) | TC-GOV-03   | Test Vector Match   | SPECIFIED (Blocked)     |
| R25 | Object-Level Authorization | ADR-010 | Plan Sec 8.1  | 1, 4  | All Adaptive Tables   | SecurityDependency  | TC-API-02   | BOLA Exploit 403 Log| SPECIFIED (Blocked)     |
| R26 | Gateway Latency SLA        | ADR-001 | Plan Sec 9.2  | 7     | verification_attempts | POST /api/verify    | TC-PERF-01  | Histogram Latency Log| SPECIFIED (Blocked)    |
| R27 | Interim N=88 Academic Cert | ADR-007 | Plan Sec 9.1  | 0B    | Offline Benchmark CSV | Offline Benchmark   | TC-STAT-01  | Clopper-Pearson Run | TECHNICALLY VALIDATED   |
| R28 | Target Longitudinal N=3000 | ADR-007 | Plan Sec 9.1  | Comm  | Prospective Dataset   | Prospective Harness | TC-STAT-02  | Commercial Cert Log | SPECIFIED (Commercial)  |
| R29 | Decoupled MLOps Retraining | ADR-009 | Plan Sec 10   | 8     | Model Registry (MLflow| Offline ML Pipeline | TC-ML-03    | Artifact Hash & Log | SPECIFIED (Blocked)     |
| R30 | 1,480-Hour Resource Alloc  | ADR-012 | Plan Sec 10.1 | 0A-10 | Project Tracking Repo | PM Milestone Tracker| TC-PLAN-01  | Timesheet & Gate Log| TECHNICALLY VALIDATED   |
+-----+---------------------------+---------+---------------+-------+-----------------------+---------------------+------------+---------------------+-------------------------+
```

---

## 3. Canonical Test Inventory & Acceptance Suite

The H-BRIDGE verification framework defines **59 canonical test cases** structured across 11 sequential implementation phases. Every test defines an unambiguous execution contract and blocking severity.

```
+-----------------------------------------------------------------------------------------------------------------------------------------+
|                                                      CANONICAL TEST INVENTORY (59 TESTS)                                                |
+----+-------------+-------+----------+---------+----------------------------------------------+---------------------------+--------------+
| #  | Test ID     | Phase | Req ID   | ADR Ref | Test Objective                               | Target Test File          | Severity     |
+----+-------------+-------+----------+---------+----------------------------------------------+---------------------------+--------------+
| 01 | TC-DEP-01   | 0B    | R24      | ADR-010 | Validate RFC 8785 library test vectors       | test_dependencies.py      | CRITICAL     |
| 02 | TC-DEP-02   | 0B    | R14      | ADR-003 | Verify SQLite WAL pragma support             | test_dependencies.py      | HIGH         |
| 03 | TC-QA-01    | 0B    | Baseline | ADR-001 | Baseline 61 existing test suite passing      | test_existing_baseline.py | CRITICAL     |
| 04 | TC-EWMA-01  | 0B    | REM-01   | ADR-006 | Verify legacy EWMA update flag deactivated   | test_legacy_ewma.py       | BLOCKER      |
| 05 | TC-MIG-01   | 0B    | Baseline | ADR-004 | Verify Alembic Rev 001 baseline schema stamp | test_migrations.py        | HIGH         |
| 06 | TC-ML-01    | 0B    | R01      | ADR-001 | 31D inference schema & feature order check   | test_ml_contract.py       | CRITICAL     |
| 07 | TC-FEAT-02  | 0B    | R03      | ADR-002 | Z=1.0 missingness normalization check        | test_features.py          | HIGH         |
| 08 | TC-STAT-01  | 0B    | R27      | ADR-007 | N=88 academic benchmark Clopper-Pearson bound| test_statistical_eval.py  | HIGH         |
| 09 | TC-PLAN-01  | 0A    | R30      | ADR-012 | Reconciled schedule arithmetic & effort check| test_governance.py        | MEDIUM       |
| 10 | TC-FIN-01   | 0B    | REM-01   | ADR-006 | Ledger invariant: failed txs never debit     | test_ledger_integrity.py  | BLOCKER      |
| 11 | TC-SCH-01   | 1     | R02      | ADR-002 | Rev 002 creates all 9 adaptive tables        | test_adaptive_schema.py   | CRITICAL     |
| 12 | TC-DB-01    | 1     | R13      | ADR-004 | Verify composite unique (user_id, device_id) | test_adaptive_schema.py   | CRITICAL     |
| 13 | TC-DB-02    | 1     | R13      | ADR-004 | Single active profile per user-device partial| test_adaptive_schema.py   | CRITICAL     |
| 14 | TC-DB-03    | 1     | R13      | ADR-004 | Composite foreign key cascade rejection      | test_adaptive_schema.py   | CRITICAL     |
| 15 | TC-DB-04    | 1     | R15      | ADR-014 | Outbox & proposal fencing_token column check  | test_adaptive_schema.py   | HIGH         |
| 16 | TC-FEAT-01  | 1     | R02      | ADR-002 | Extract 27 raw adaptive stats from profile   | test_feature_extraction.py| HIGH         |
| 17 | TC-CYCLE-01 | 2     | R08      | ADR-013 | 21-day collection window open/close states   | test_cycle_lifecycle.py   | CRITICAL     |
| 18 | TC-CYCLE-02 | 2     | R09      | ADR-013 | 72-hour dispute maturation epoch enforcement  | test_cycle_lifecycle.py   | CRITICAL     |
| 19 | TC-CYCLE-03 | 2     | R12      | ADR-013 | Low-frequency rollover extension trigger     | test_cycle_lifecycle.py   | HIGH         |
| 20 | TC-ELIG-01  | 2     | R10      | ADR-006 | Tier 2A OTP verified evidence admission      | test_evidence_gating.py    | CRITICAL     |
| 21 | TC-ELIG-02  | 2     | R11      | ADR-016 | Non-destructive exclusion of failed OTP txs  | test_evidence_gating.py    | CRITICAL     |
| 22 | TC-ELIG-03  | 2     | R10      | ADR-006 | Tier 2B passive evidence routing (monitoring) | test_evidence_gating.py    | HIGH         |
| 23 | TC-MATH-01  | 3     | R04      | ADR-015 | Weighted Welford online vs batch equivalence  | test_welford_accumulator.py| CRITICAL    |
| 24 | TC-MATH-02  | 3     | R05      | ADR-015 | Decoupled raw M2 preservation under clamping  | test_welford_accumulator.py| CRITICAL    |
| 25 | TC-MATH-03  | 3     | R04      | ADR-015 | Weighted parallel block merge correctness     | test_welford_accumulator.py| CRITICAL    |
| 26 | TC-MATH-04  | 3     | R04      | ADR-015 | Effective sample size (n_eff) calculation     | test_welford_accumulator.py| HIGH         |
| 27 | TC-MATH-05  | 3     | R04      | ADR-015 | Missing-feature skip in accumulator update    | test_welford_accumulator.py| HIGH         |
| 28 | TC-PROP-01  | 3     | R06      | ADR-015 | Diagonal RMS drift calculation (D_RMS <= 0.40)| test_drift_gating.py       | CRITICAL     |
| 29 | TC-PROP-02  | 3     | R07      | ADR-015 | Benjamini-Hochberg FDR control (q=0.10)       | test_drift_gating.py       | CRITICAL     |
| 30 | TC-PROP-03  | 3     | R06      | ADR-015 | Engineering gate: <= 3 significant features   | test_drift_gating.py       | HIGH         |
| 31 | TC-PROP-04  | 3     | R06      | ADR-015 | Incomplete profile (d_elig < 15) rejection    | test_drift_gating.py       | HIGH         |
| 32 | TC-GOV-01   | 4     | R22      | ADR-010 | Dual-control: Maker cannot approve own proposal| test_maker_checker.py     | BLOCKER      |
| 33 | TC-GOV-02   | 4     | R23      | ADR-010 | Reviewer ID strictly derived from JWT claims  | test_maker_checker.py      | CRITICAL     |
| 34 | TC-GOV-03   | 4     | R24      | ADR-010 | RFC 8785 canonical JSON Ed25519 signature     | test_maker_checker.py      | CRITICAL     |
| 35 | TC-GOV-04   | 4     | R22      | ADR-010 | Proposal expiration after 14 days review window| test_maker_checker.py     | HIGH         |
| 36 | TC-GOV-05   | 4     | R24      | ADR-010 | Rejection of tampered canonical payload       | test_maker_checker.py      | CRITICAL     |
| 37 | TC-ARCH-01  | 5     | R14      | ADR-003 | Singleton leased background worker acquisition| test_leased_worker.py      | CRITICAL     |
| 38 | TC-ARCH-02  | 5     | R14      | ADR-003 | Worker lease expiration & handover            | test_leased_worker.py      | HIGH         |
| 39 | TC-ARCH-03  | 5     | R15      | ADR-014 | Stale worker mutation rejected by fencing token| test_leased_worker.py     | BLOCKER      |
| 40 | TC-INTENT-01| 5     | R16      | ADR-004 | Durable activation intent lifecycle execution | test_activation_service.py | CRITICAL     |
| 41 | TC-INTENT-02| 5     | R18      | ADR-004 | Startup recovery of in-flight activation state| test_activation_service.py | CRITICAL     |
| 42 | TC-SEC-01   | 5     | R17      | ADR-005 | External CAS mismatch aborts local commit     | test_activation_service.py | CRITICAL     |
| 43 | TC-SEC-02   | 5     | R17      | ADR-005 | Idempotent activation retry on crash recovery | test_activation_service.py | HIGH         |
| 44 | TC-QR-01    | 6     | R19      | ADR-008 | Scoped BHS quarantine disables BHS drift check| test_quarantine.py         | CRITICAL     |
| 45 | TC-QR-02    | 6     | R20      | ADR-008 | Scoped BDS quarantine disables BDS drift check| test_quarantine.py         | CRITICAL     |
| 46 | TC-QR-03    | 6     | R19      | ADR-008 | Quarantine audit log immutability check       | test_quarantine.py         | HIGH         |
| 47 | TC-LINE-01  | 6     | R21      | ADR-011 | Forward rollback creates new generation in DAG| test_rollback.py           | CRITICAL     |
| 48 | TC-LINE-02  | 6     | R21      | ADR-011 | Historical profile records strictly immutable | test_rollback.py           | CRITICAL     |
| 49 | TC-API-01   | 7     | R25      | ADR-010 | Functional contract for 8 new REST endpoints  | test_adaptive_api.py       | HIGH         |
| 50 | TC-API-02   | 1, 7   | R25      | ADR-010 | BOLA object-level auth on all admin endpoints | test_adaptive_api.py       | BLOCKER      |
| 51 | TC-PERF-01  | 7     | R26      | ADR-001 | Latency SLA under load (p95<=35ms, p99<=50ms) | test_performance.py        | HIGH         |
| 52 | TC-ML-02    | 8     | R01      | ADR-001 | 31D inference invariance across adapted profs | test_mlops_pipeline.py     | CRITICAL     |
| 53 | TC-ML-03    | 8     | R29      | ADR-009 | GroupKFold subject-session isolation check    | test_mlops_pipeline.py     | CRITICAL     |
| 54 | TC-MLOPS-01 | 8     | R29      | ADR-009 | MLflow artifact registry hashing & provenance | test_mlops_pipeline.py     | HIGH         |
| 55 | TC-MLOPS-02 | 8     | R29      | ADR-009 | Model canary deployment weight adjustment     | test_mlops_pipeline.py     | HIGH         |
| 56 | TC-REG-01   | 8     | R29      | ADR-009 | Model rollback restores previous model hash   | test_mlops_pipeline.py     | HIGH         |
| 57 | TC-SOAK-01  | 9     | All      | ADR-012 | 45-day shadow soak zero crash & stability     | test_shadow_soak.py        | BLOCKER      |
| 58 | TC-SOAK-02  | 9     | R06      | ADR-015 | Drift false positive rate < 2.0% during soak  | test_shadow_soak.py        | HIGH         |
| 59 | TC-CANARY-01| 10    | All      | ADR-012 | Phased production canary rollout (5%-100%)    | test_canary_rollout.py     | BLOCKER      |
+----+-------------+-------+----------+---------+----------------------------------------------+---------------------------+--------------+
```

---

## 4. Phase-by-Phase Acceptance Gate Mapping

```
+---------------------------------------------------------------------------------------------------------------------------------------+
|                                                      PHASE ACCEPTANCE GATE TRACEABILITY                                               |
+-------+-------------------------+----------------------+-----------------------------------+------------------------------------------+
| Phase | Scope Description       | Prerequisite Req IDs | Mandatory Tests Required          | Gate Exit Criteria                       |
+-------+-------------------------+----------------------+-----------------------------------+------------------------------------------+
| 0A    | Architecture Audit      | R01, R02, R27, R30   | TC-QA-01, TC-STAT-01, TC-PLAN-01  | 16 ADRs drafted; v1.4.3 plan ready.      |
| 0B    | Baseline Stabilization  | R01, R03, R24, R27   | TC-DEP-01, TC-DEP-02, TC-EWMA-01, | EWMA flag deactivated; rev_001 baseline; |
|       |                         |                      | TC-MIG-01, TC-ML-01, TC-FIN-01    | 61 tests green; requirements.lock pinned.|
| 1     | Database Migrations     | R02, R13, R15, R25   | TC-SCH-01, TC-DB-01, TC-DB-02,    | 9 adaptive tables created in SQLite;     |
|       |                         |                      | TC-DB-03, TC-DB-04, TC-FEAT-01    | composite foreign keys & indexes active. |
| 2     | Evidence Ingestion      | R08, R09, R10, R11,  | TC-CYCLE-01, TC-CYCLE-02,         | Cycle state machine; 72h dispute window; |
|       |                         | R12                  | TC-CYCLE-03, TC-ELIG-01,          | failed OTP non-destructively excluded.   |
|       |                         |                      | TC-ELIG-02, TC-ELIG-03            |                                          |
| 3     | Welford & Drift Engine  | R04, R05, R06, R07   | TC-MATH-01, TC-MATH-02, TC-MATH-03| Weighted Welford ddof=1; M2 decoupled;   |
|       |                         |                      | TC-MATH-04, TC-PROP-01, TC-PROP-02| D_RMS <= 0.40; BH FDR q=0.10.            |
| 4     | Maker-Checker Governance| R22, R23, R24, R25   | TC-GOV-01, TC-GOV-02, TC-GOV-03,  | Dual control enforced; server JWT review;|
|       |                         |                      | TC-GOV-04, TC-GOV-05, TC-API-02   | RFC 8785 Ed25519 signature validated.    |
| 5     | Worker & Activation CAS | R14, R15, R16, R17,  | TC-ARCH-01, TC-ARCH-02, TC-ARCH-03| Leased worker daemon; fencing tokens;    |
|       |                         | R18                  | TC-INTENT-01, TC-INTENT-02,       | Durable intent + external CAS verified.  |
|       |                         |                      | TC-SEC-01, TC-SEC-02              |                                          |
| 6     | Quarantine & Rollback   | R19, R20, R21        | TC-QR-01, TC-QR-02, TC-QR-03,     | Scoped BHS/BDS quarantine isolation;     |
|       |                         |                      | TC-LINE-01, TC-LINE-02            | forward rollback via immutable DAG.      |
| 7     | REST API & Latency SLA  | R25, R26             | TC-API-01, TC-API-02, TC-PERF-01  | 8 REST routes live; BOLA blocked;        |
|       |                         |                      |                                   | p95 <= 35ms, p99 <= 50ms verified.       |
| 8     | Decoupled MLOps Pipeline| R01, R29             | TC-ML-02, TC-ML-03, TC-MLOPS-01,  | Model retraining isolated from profiles; |
|       |                         |                      | TC-MLOPS-02, TC-REG-01            | GroupKFold leakage prevented; MLflow reg.|
| 9     | 45-Day Shadow Soak      | Complete Integration | TC-SOAK-01, TC-SOAK-02            | 45-day continuous execution in shadow;   |
|       |                         |                      |                                   | zero unanchored profiles; FPR < 2.0%.     |
| 10    | Production Cutover      | Final Authorization  | TC-CANARY-01                      | Canary deployment (5% -> 25% -> 100%);   |
|       |                         |                      |                                   | executive committee authorization sign-off|
+-------+-------------------------+----------------------+-----------------------------------+------------------------------------------+
```

---

## 5. Governance Reconciliation Across Planning Documents

To eliminate contradictions between review reports, architecture decision records, execution plans, and readiness checklists, the committee establishes the following reconciled governance baseline:

1. **Phase 0A Status**: `TECHNICALLY VALIDATED (Closed)`. Audit is complete; documents are aligned; zero code was modified. Formal committee minutes recording sign-off remain an administrative prerequisite.
2. **Phase 0B Status**: `RECOMMENDED FOR AUTHORIZATION WITH CONDITIONS`. May proceed ONLY upon:
   - Written committee sign-off on ADR-001 through ADR-016.
   - Retrospective approval of Gradient Boosting v2 model lineage.
   - Immediate deactivation of the legacy EWMA update mechanism.
3. **Phases 1 through 10 Status**: `STRICTLY BLOCKED / NOT AUTHORIZED`. No implementation or schema alteration is permitted until preceding phase gates are formally certified with empirical test evidence.

---
*End of Requirements-to-Implementation Traceability Matrix v1.1.0*
