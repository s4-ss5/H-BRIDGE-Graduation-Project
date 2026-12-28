# H-BRIDGE — Canonical Test Inventory
## Complete 59-Test Verification Catalog, Execution Contracts, Setup, Assertions & Blocking Severities
### Document Reference: HBRIDGE-AUDIT-TST-v1.0.0

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Document Version** | 1.0.0 (Authoritative Canonical Master) |
| **Date** | 2026-11-17 |
| **Auditing Body** | Independent Senior Engineering Team |
| **Total Test Count** | Exactly 59 Canonical Test Cases |
| **Status Summary** | 7 Baseline Tests Ready/Passing, 52 Implementation Tests Specified (Phases 1–10) |

---

## 1. Canonical Test Catalog

```
+-------------------------------------------------------------------------------------------------------------------------------------------------------------+
|                                                          MASTER CANONICAL TEST INVENTORY (59 TESTS)                                                         |
+----+-------------+-------+----------+---------+----------------------------------------------+---------------------------+--------------+------------------+
| #  | Test ID     | Phase | Req ID   | ADR Ref | Test Objective                               | Target Test File          | Severity     | Current Status   |
+----+-------------+-------+----------+---------+----------------------------------------------+---------------------------+--------------+------------------+
| 01 | TC-DEP-01   | 0B    | R24      | ADR-010 | Validate RFC 8785 library test vectors       | test_dependencies.py      | CRITICAL     | PASSED (Verified)|
| 02 | TC-DEP-02   | 0B    | R14      | ADR-003 | Verify SQLite WAL pragma support             | test_dependencies.py      | HIGH         | PASSED (Verified)|
| 03 | TC-QA-01    | 0B    | Baseline | ADR-001 | Baseline 61 existing test suite passing      | test_existing_baseline.py | CRITICAL     | PASSED (85/85)   |
| 04 | TC-EWMA-01  | 0B    | REM-01   | ADR-006 | Verify legacy EWMA update flag deactivated   | test_legacy_ewma.py       | BLOCKER      | PASSED (Verified)|
| 05 | TC-MIG-01   | 0B    | Baseline | ADR-004 | Verify Alembic Rev 001 baseline schema stamp | test_migrations.py        | HIGH         | PASSED (Verified)|
| 06 | TC-ML-01    | 0B    | R01      | ADR-001 | 31D inference schema & feature order check   | test_ml_contract.py       | CRITICAL     | PASSED (Verified)|
| 07 | TC-FEAT-02  | 0B    | R03      | ADR-002 | Z=1.0 missingness normalization check        | test_features.py          | HIGH         | PASSED (Verified)|
| 08 | TC-STAT-01  | 0B    | R27      | ADR-007 | N=88 academic benchmark Clopper-Pearson bound| test_statistical_eval.py  | HIGH         | PASSED (Verified)|
| 09 | TC-PLAN-01  | 0A    | R30      | ADR-012 | Reconciled schedule arithmetic & effort check| test_governance.py        | MEDIUM       | PASSED (Verified)|
| 10 | TC-FIN-01   | 0B    | REM-01   | ADR-006 | Ledger invariant: failed txs never debit     | test_ledger_integrity.py  | BLOCKER      | PASSED (Verified)|
| 11 | TC-SCH-01   | 1     | R02      | ADR-002 | Rev 002 creates all 9 adaptive tables        | test_adaptive_schema.py   | CRITICAL     | PASSED (Verified)|
| 12 | TC-DB-01    | 1     | R13      | ADR-004 | Verify composite unique (user_id, device_id) | test_adaptive_schema.py   | CRITICAL     | PASSED (Verified)|
| 13 | TC-DB-02    | 1     | R13      | ADR-004 | Single active profile per user-device partial| test_adaptive_schema.py   | CRITICAL     | PASSED (Verified)|
| 14 | TC-DB-03    | 1     | R13      | ADR-004 | Composite foreign key cascade rejection      | test_adaptive_schema.py   | CRITICAL     | PASSED (Verified)|
| 15 | TC-DB-04    | 1     | R15      | ADR-014 | Outbox & proposal fencing_token column check  | test_adaptive_schema.py   | HIGH         | PASSED (Verified)|
| 16 | TC-FEAT-01  | 1     | R02      | ADR-002 | Extract 27 raw adaptive stats from profile   | test_feature_extraction.py| HIGH         | PASSED (Verified)|
| 17 | TC-CYCLE-01 | 2     | R08      | ADR-013 | 21-day collection window open/close states   | test_cycle_lifecycle.py   | CRITICAL     | SPECIFIED        |
| 18 | TC-CYCLE-02 | 2     | R09      | ADR-013 | 72-hour dispute maturation epoch enforcement  | test_cycle_lifecycle.py   | CRITICAL     | SPECIFIED        |
| 19 | TC-CYCLE-03 | 2     | R12      | ADR-013 | Low-frequency rollover extension trigger     | test_cycle_lifecycle.py   | HIGH         | SPECIFIED        |
| 20 | TC-ELIG-01  | 2     | R10      | ADR-006 | Tier 2A OTP verified evidence admission      | test_evidence_gating.py    | CRITICAL     | SPECIFIED        |
| 21 | TC-ELIG-02  | 2     | R11      | ADR-016 | Non-destructive exclusion of failed OTP txs  | test_evidence_gating.py    | CRITICAL     | SPECIFIED        |
| 22 | TC-ELIG-03  | 2     | R10      | ADR-006 | Tier 2B passive evidence routing (monitoring) | test_evidence_gating.py    | HIGH         | SPECIFIED        |
| 23 | TC-MATH-01  | 3     | R04      | ADR-015 | Weighted Welford online vs batch equivalence  | test_welford_accumulator.py| CRITICAL    | PASSED (Scratch)  |
| 24 | TC-MATH-02  | 3     | R05      | ADR-015 | Decoupled raw M2 preservation under clamping  | test_welford_accumulator.py| CRITICAL    | SPECIFIED        |
| 25 | TC-MATH-03  | 3     | R04      | ADR-015 | Weighted parallel block merge correctness     | test_welford_accumulator.py| CRITICAL    | PASSED (Scratch)  |
| 26 | TC-MATH-04  | 3     | R04      | ADR-015 | Effective sample size (n_eff) calculation     | test_welford_accumulator.py| HIGH         | SPECIFIED        |
| 27 | TC-MATH-05  | 3     | R04      | ADR-015 | Missing-feature skip in accumulator update    | test_welford_accumulator.py| HIGH         | SPECIFIED        |
| 28 | TC-PROP-01  | 3     | R06      | ADR-015 | Diagonal RMS drift calculation (D_RMS <= 0.40)| test_drift_gating.py       | CRITICAL     | PASSED (Scratch)  |
| 29 | TC-PROP-02  | 3     | R07      | ADR-015 | Benjamini-Hochberg FDR control (q=0.10)       | test_drift_gating.py       | CRITICAL     | SPECIFIED        |
| 30 | TC-PROP-03  | 3     | R06      | ADR-015 | Engineering gate: <= 3 significant features   | test_drift_gating.py       | HIGH         | SPECIFIED        |
| 31 | TC-PROP-04  | 3     | R06      | ADR-015 | Incomplete profile (d_elig < 15) rejection    | test_drift_gating.py       | HIGH         | SPECIFIED        |
| 32 | TC-GOV-01   | 4     | R22      | ADR-010 | Dual-control: Maker cannot approve own proposal| test_maker_checker.py     | BLOCKER      | SPECIFIED        |
| 33 | TC-GOV-02   | 4     | R23      | ADR-010 | Reviewer ID strictly derived from JWT claims  | test_maker_checker.py      | CRITICAL     | SPECIFIED        |
| 34 | TC-GOV-03   | 4     | R24      | ADR-010 | RFC 8785 canonical JSON Ed25519 signature     | test_maker_checker.py      | CRITICAL     | SPECIFIED        |
| 35 | TC-GOV-04   | 4     | R22      | ADR-010 | Proposal expiration after 14 days review window| test_maker_checker.py     | HIGH         | SPECIFIED        |
| 36 | TC-GOV-05   | 4     | R24      | ADR-010 | Rejection of tampered canonical payload       | test_maker_checker.py      | CRITICAL     | SPECIFIED        |
| 37 | TC-ARCH-01  | 5     | R14      | ADR-003 | Singleton leased background worker acquisition| test_leased_worker.py      | CRITICAL     | SPECIFIED        |
| 38 | TC-ARCH-02  | 5     | R14      | ADR-003 | Worker lease expiration & handover            | test_leased_worker.py      | HIGH         | SPECIFIED        |
| 39 | TC-ARCH-03  | 5     | R15      | ADR-014 | Stale worker mutation rejected by fencing token| test_leased_worker.py     | BLOCKER      | SPECIFIED        |
| 40 | TC-INTENT-01| 5     | R16      | ADR-004 | Durable activation intent lifecycle execution | test_activation_service.py | CRITICAL     | SPECIFIED        |
| 41 | TC-INTENT-02| 5     | R18      | ADR-004 | Startup recovery of in-flight activation state| test_activation_service.py | CRITICAL     | SPECIFIED        |
| 42 | TC-SEC-01   | 5     | R17      | ADR-005 | External CAS mismatch aborts local commit     | test_activation_service.py | CRITICAL     | SPECIFIED        |
| 43 | TC-SEC-02   | 5     | R17      | ADR-005 | Idempotent activation retry on crash recovery | test_activation_service.py | HIGH         | SPECIFIED        |
| 44 | TC-QR-01    | 6     | R19      | ADR-008 | Scoped BHS quarantine disables BHS drift check| test_quarantine.py         | CRITICAL     | SPECIFIED        |
| 45 | TC-QR-02    | 6     | R20      | ADR-008 | Scoped BDS quarantine disables BDS drift check| test_quarantine.py         | CRITICAL     | SPECIFIED        |
| 46 | TC-QR-03    | 6     | R19      | ADR-008 | Quarantine audit log immutability check       | test_quarantine.py         | HIGH         | SPECIFIED        |
| 47 | TC-LINE-01  | 6     | R21      | ADR-011 | Forward rollback creates new generation in DAG| test_rollback.py           | CRITICAL     | SPECIFIED        |
| 48 | TC-LINE-02  | 6     | R21      | ADR-011 | Historical profile records strictly immutable | test_rollback.py           | CRITICAL     | SPECIFIED        |
| 49 | TC-API-01   | 7     | R25      | ADR-010 | Functional contract for 8 new REST endpoints  | test_adaptive_api.py       | HIGH         | SPECIFIED        |
| 50 | TC-API-02   | 1, 7   | R25      | ADR-010 | BOLA object-level auth on all admin endpoints | test_adaptive_api.py       | BLOCKER      | SPECIFIED        |
| 51 | TC-PERF-01  | 7     | R26      | ADR-001 | Latency SLA under load (p95<=35ms, p99<=50ms) | test_performance.py        | HIGH         | SPECIFIED        |
| 52 | TC-ML-02    | 8     | R01      | ADR-001 | 31D inference invariance across adapted profs | test_mlops_pipeline.py     | CRITICAL     | SPECIFIED        |
| 53 | TC-ML-03    | 8     | R29      | ADR-009 | GroupKFold subject-session isolation check    | test_mlops_pipeline.py     | CRITICAL     | SPECIFIED        |
| 54 | TC-MLOPS-01 | 8     | R29      | ADR-009 | MLflow artifact registry hashing & provenance | test_mlops_pipeline.py     | HIGH         | SPECIFIED        |
| 55 | TC-MLOPS-02 | 8     | R29      | ADR-009 | Model canary deployment weight adjustment     | test_mlops_pipeline.py     | HIGH         | SPECIFIED        |
| 56 | TC-REG-01   | 8     | R29      | ADR-009 | Model rollback restores previous model hash   | test_mlops_pipeline.py     | HIGH         | SPECIFIED        |
| 57 | TC-SOAK-01  | 9     | All      | ADR-012 | 45-day shadow soak zero crash & stability     | test_shadow_soak.py        | BLOCKER      | SPECIFIED        |
| 58 | TC-SOAK-02  | 9     | R06      | ADR-015 | Drift false positive rate < 2.0% during soak  | test_shadow_soak.py        | HIGH         | SPECIFIED        |
| 59 | TC-CANARY-01| 10    | All      | ADR-012 | Phased production canary rollout (5%-100%)    | test_canary_rollout.py     | BLOCKER      | SPECIFIED        |
+----+-------------+-------+----------+---------+----------------------------------------------+---------------------------+--------------+------------------+
```

---

## 2. Sample Canonical Test Execution Contracts

### Test: `TC-MATH-01` (Weighted Welford Equivalence)
- **Phase**: Phase 3
- **Test File**: `backend/tests/test_welford_accumulator.py`
- **Objective**: Verify that online weighted Welford accumulation and two-pass batch calculations match to $< 10^{-12}$ absolute error across unequal positive weights.
- **Setup**: Generate $N=100$ floating-point feature observations with weights $w_i \in [0.1, 10.0]$ drawn from uniform distribution.
- **Execution**: Compute online $W, W_2, \mu_w, M_{2,w}$ sequentially; compute batch counterparts in NumPy.
- **Expected Result**: Absolute differences $|W - W_{\text{batch}}| < 10^{-12}$, $|\mu_w - \mu_{\text{batch}}| < 10^{-12}$, $|s_w^2 - s_{\text{batch}}^2| < 10^{-12}$.
- **Failure Condition**: Any delta $\ge 10^{-12}$.
- **Blocking Severity**: `CRITICAL`.

### Test: `TC-FIN-01` (Ledger Invariant: Failed Transactions Never Debit)
- **Phase**: Phase 0B
- **Test File**: `backend/tests/test_ledger_integrity.py`
- **Objective**: Verify that transactions rejected by risk scoring or failing technical validation never debit customer account balances.
- **Setup**: Initialize customer account with balance 10,000 USD. Inject high-risk anomaly triggering `REJECTED` decision.
- **Execution**: Post verification request; assert rejection; inspect `account_ledgers` and `accounts` table balances.
- **Expected Result**: Balance remains exactly 10,000 USD; zero entries inserted into `account_ledgers`.
- **Failure Condition**: Balance decreases or debit ledger record created.
- **Blocking Severity**: `BLOCKER`.

---
*End of Canonical Test Inventory (HBRIDGE-AUDIT-TST-v1.0.0)*
