# H-BRIDGE — Implementation Readiness Checklist
## Phased Verification Gates, Security Prerequisites & Implementation Authorization
### Document Reference: HBRIDGE-AUDIT-CHK-v1.0.0

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Audit Phase** | Phase 0A: Independent Architecture & Implementation Plan Validation |
| **Document Version** | 1.0.0 |
| **Date** | 2026-11-17 |
| **Auditing Body** | Independent Senior Engineering Review Committee |
| **Target Specification** | `HBRIDGE_ADAPTIVE_PROFILE_IMPLEMENTATION_EXECUTION_PLAN_v1.4.2.md` |
| **Current Authorization** | **Phase 0A Formally Closed; Phase 0B Recommended with Conditions; Phases 1–10 Strictly Blocked** |

---

## 1. Governance Principles & Gate Policy

1. **Evidence-Based Gate Passage**: A phase is NEVER marked `PASSED` or `READY` merely because documentation exists. Passage requires empirical verification, automated test execution, and deterministic cryptographic manifests.
2. **Strict Sequential Dependencies**: No phase may begin until the preceding phase has satisfied all exit criteria and received formal written authorization from the engineering oversight board.
3. **Four Distinct Governance States**:
   - **`DOCUMENTED`**: Specification authored and peer-reviewed.
   - **`TECHNICALLY_READY`**: Code, schemas, and tests authored in staging branch.
   - **`COMMITTEE_APPROVED`**: Review committee sign-off on gate criteria.
   - **`AUTHORIZED_TO_EXECUTE`**: Formal operational authorization granted to run in target environment.

---

## 2. Master Implementation Readiness Checklist

```
+---------------------------------------------------------------------------------------------------------+
|                                    MASTER IMPLEMENTATION READINESS GATES                                |
+-------+----------------------------------+---------------------+-------------------+--------------------+
| Phase | Scope Description                | Technical Status    | Committee Verdict | Implementation Auth|
+-------+----------------------------------+---------------------+-------------------+--------------------+
| 0A    | Read-Only Audit & Baseline       | FULLY VERIFIED      | APPROVED          | COMPLETE (Closed)  |
| 0B    | Dependencies, Lockfiles & Baseline| READY TO PROCEED    | RECOMMENDED W/COND| PENDING CONDITIONS |
| 1     | Database Migrations (9 Tables)   | SPECIFIED (No Code) | BLOCKED           | NOT AUTHORIZED     |
| 2     | Evidence Pipeline & Cycles       | SPECIFIED (No Code) | BLOCKED           | NOT AUTHORIZED     |
| 3     | Parallel Welford & Drift Gating  | SPECIFIED (No Code) | BLOCKED           | NOT AUTHORIZED     |
| 4     | Maker-Checker & Governance API   | SPECIFIED (No Code) | BLOCKED           | NOT AUTHORIZED     |
| 5     | Durable Intent & Leased Worker   | SPECIFIED (No Code) | BLOCKED           | NOT AUTHORIZED     |
| 6     | Scoped Quarantine & Rollback DAG | SPECIFIED (No Code) | BLOCKED           | NOT AUTHORIZED     |
| 7     | Administrative REST APIs & SLA   | SPECIFIED (No Code) | BLOCKED           | NOT AUTHORIZED     |
| 8     | Decoupled MLOps Retraining       | SPECIFIED (No Code) | BLOCKED           | NOT AUTHORIZED     |
| 9     | 45-Day Shadow Soak Validation    | SPECIFIED (No Code) | BLOCKED           | NOT AUTHORIZED     |
| 10    | Production Cutover & Phased Roll | SPECIFIED (No Code) | BLOCKED           | NOT AUTHORIZED     |
+-------+----------------------------------+---------------------+-------------------+--------------------+
```

---

## 3. Detailed Phase-by-Phase Verification Checklists

### 3.1 Phase 0A: Controlled Read-Only Audit (Current Phase — READY TO CLOSE)
- [x] Git repository state verified (Commit `948b317`, branch `master`, dirty tree cataloged).
- [x] Zero application source code, databases, migrations, or dependencies modified.
- [x] Live SQLite database inspected (20 tables; 0 adaptive tables exist).
- [x] Serialized model artifacts cataloged and SHA-256 hashes computed.
- [x] Active runtime calling path confirmed (`fusion_service_v2.py` with Platt calibration).
- [x] Baseline test suite executed (61 tests collected and passing).
- [x] Research datasets inspected (88 BHS subjects, 1 BDS workstation).
- [x] All 28 original findings audited and reconciled (Findings Register v1.1.0).
- [x] 6 newly discovered defects documented (`FIND-NEW-01` through `FIND-NEW-06`).
- [x] 15 Architecture Decision Records authored (`HBRIDGE-ARCH-ADR-v1.0.1`).
- [x] Reconciled Execution Plan authored (`HBRIDGE-IMPL-PLAN-v1.4.2`).
- **Gate Exit Determination**: **PHASE 0A CLOSED & APPROVED.**

---

### 3.2 Phase 0B: Environment, Lockfiles & Baseline Migration (RECOMMENDED WITH CONDITIONS)

#### Mandatory Preconditions Before Authorizing Phase 0B Execution:
- [ ] **Condition 1**: Formal written committee sign-off on `HBRIDGE-ARCH-ADR-v1.0.1` (all 15 ADRs).
- [ ] **Condition 2**: Explicit authorization of Emergency Containment Action: deactivating `apply_approved_transfer_update` in `backend/app/services/profile_governance_service.py` to kill active EWMA circular poisoning.
- [ ] **Condition 3**: Formal confirmation that **zero adaptive tables will be created in Phase 0B** (schema creation reserved strictly for Phase 1).

#### Phase 0B Task Checklist (To be executed upon authorization):
- [ ] Generate pinned `requirements.lock` with deterministic SHA-256 hashes using `pip-compile --generate-hashes`.
- [ ] Add missing packages to manifest: `cryptography`, `psutil`, `canonicaljson`, `scipy`, `alembic`.
- [ ] Initialize Alembic (`alembic init alembic`) and baseline existing 20 tables as `Revision 001_baseline.py`.
- [ ] Eliminate hardcoded fallback secret in `backend/app/auth/jwt.py` (fail closed if `JWT_SECRET_KEY` is missing or $< 32$ bytes).
- [ ] Refactor live E2E tests into standard pytest `TestClient` fixtures.
- [ ] Run test suite verifying 61 baseline tests pass with zero deprecation warnings.
- **Phase 0B Exit Gate**: Authorized to transition to Phase 1 only when all items above pass.

---

### 3.3 Phase 1: Database Migrations (The 9 Adaptive Tables) — BLOCKED
- [ ] Author Alembic `Revision 002_adaptive_tables.py` creating:
  1. `adaptive_cycles`
  2. `evidence_transactions`
  3. `adaptive_profiles`
  4. `adaptive_proposals`
  5. `proposal_evidence_map`
  6. `profile_activation_intent`
  7. `quarantine_records`
  8. `reconciliation_lease`
  9. `outbox_events`
- [ ] Verify composite foreign keys binding `(user_id, device_identifier)`.
- [ ] Verify `fencing_token` exists on `adaptive_proposals`, `reconciliation_lease`, and `outbox_events`.
- [ ] Execute migration upgrade and downgrade tests against an ephemeral SQLite database.
- **Phase 1 Exit Gate**: Database schema upgrade verified; downgrade cleanly leaves 20 baseline tables intact.

---

### 3.4 Phase 2: Evidence Ingestion & Epochal Cycle Pipeline — BLOCKED
- [ ] Implement `adaptive_cycles` epochal state machine (21-day collection epoch + 72-hour maturation).
- [ ] Implement Two-Tier Evidence Hierarchy (Tier 2A Step-Up Verified vs Tier 2B Passive Undisputed).
- [ ] Enforce permanent exclusion of uncompleted or failed step-up transactions (`FIND-NEW-02`).
- [ ] Implement low-frequency user cycle rollover ($N < 30$ samples extends cycle).
- [ ] Execute unit tests `TC-CYCLE-01` through `TC-ELIG-02`.
- **Phase 2 Exit Gate**: Undisputed Tier 2A/2B evidence correctly staged in `evidence_transactions`.

---

### 3.5 Phase 3: Parallel Weighted Welford & Statistical Drift Gating — BLOCKED
- [ ] Implement Parallel Weighted Welford accumulator per-feature ($i \in \{0, \dots, 26\}$) with $ddof = 1$.
- [ ] Implement variance clipping with sufficient statistics adjustment ($M_{2,\text{final},i} = (n_{AB,i} - 1) \sigma_{\text{final},i}^2$) per ADR-015.
- [ ] Implement Root-Mean-Square displacement gating ($D_{\text{RMS}} \le 0.40$).
- [ ] Implement Benjamini-Hochberg FDR control ($q = 0.10$).
- [ ] Execute unit tests `TC-MATH-01`, `TC-MATH-02`, `TC-PROP-01`, `TC-PROP-02`.
- **Phase 3 Exit Gate**: Welford math and RMS drift gating pass deterministic boundary tests.

---

### 3.6 Phase 4: Maker-Checker Governance & Signing API — BLOCKED
- [ ] Implement `ROLE_SECOPS_MAKER` and `ROLE_SECOPS_CHECKER` RBAC.
- [ ] Enforce server-derived reviewer identities (`proposal.maker_user_id != current_user.id`).
- [ ] Implement RFC 8785 canonical JSON serialization challenge.
- [ ] Implement Ed25519 signature challenge verification.
- [ ] Execute unit tests `TC-GOV-01`, `TC-GOV-02`, `TC-GOV-03`.
- **Phase 4 Exit Gate**: Dual administrative authorization verified; self-approval strictly rejected.

---

### 3.7 Phase 5: Durable Intent Engine & Single-Host Leased Outbox Worker — BLOCKED
- [ ] Implement dedicated `IntentSessionFactory` with `PRAGMA synchronous = FULL;`.
- [ ] Implement `profile_activation_intent` state machine (`PREPARED`, `COMMITTED_EXTERNAL_CAS`, `ACTIVE`, `ABORTED`).
- [ ] Implement single-host interprocess worker acquiring `reconciliation_lease` with monotonic `fencing_token`.
- [ ] Implement event-level conditional updates on `outbox_events` and `adaptive_proposals`.
- [ ] Implement startup crash reconciler resolving uncommitted intents after host reboot.
- [ ] Execute integration tests `TC-ARCH-01`, `TC-ARCH-03`, `TC-INTENT-01`, `TC-INTENT-02`.
- **Phase 5 Exit Gate**: Leased worker and crash recovery verified under simulated process kill.

---

### 3.8 Phase 6: Scoped Quarantine & Forward Rollback Engine — BLOCKED
- [ ] Implement Scoped Quarantine (`BHS_ONLY`, `BDS_ONLY`, `FULL`) stored in `quarantine_records`.
- [ ] Enforce mandatory Step-Up OTP challenge on all transfers during `BHS_QUARANTINE`.
- [ ] Implement forward-only rollback ($V_{\text{rollback}} = V_{\text{current}} + 1$) restoring bivariate mean and variance.
- [ ] Execute unit tests `TC-QR-01`, `TC-QR-02`, `TC-LINE-01`.
- **Phase 6 Exit Gate**: Scoped quarantine forces step-up authentication; forward rollback cleanly restores variance.

---

### 3.9 Phase 7: Administrative REST APIs & SLA Benchmarks — BLOCKED
- [ ] Implement the 8 administrative REST endpoints under `/api/v1/adaptive/*`.
- [ ] Implement object-level authorization (tenant and device ownership filters).
- [ ] Implement monotonic nanosecond latency instrumentation (`time.perf_counter_ns()`).
- [ ] Execute benchmark test asserting verification latency $p95 \le 35\text{ ms}$, $p99 \le 50\text{ ms}$.
- [ ] Execute integration tests `TC-API-01`, `TC-API-02`, `TC-PERF-01`.
- **Phase 7 Exit Gate**: Administrative API endpoints pass IDOR checks and meet latency SLA.

---

### 3.10 Phase 8: Decoupled MLOps Retraining Pipeline — BLOCKED
- [ ] Refactor `research/fusion/train_fusion_model.py` to use subject-level `GroupKFold` by `user_id`.
- [ ] Fit normalization parameters strictly within cross-validation training partitions to eliminate data leakage.
- [ ] Implement signed model artifact registry with SHA-256 verification at startup.
- [ ] Execute MLOps tests `TC-ML-03`, `TC-MLOPS-01`, `TC-REG-01`.
- **Phase 8 Exit Gate**: Leak-free model retraining verified; signed model bundle validated.

---

### 3.11 Phase 9: 45-Day Shadow Soak & Operational Validation — BLOCKED
- [ ] Deploy system to isolated staging environment alongside shadow traffic logger.
- [ ] Execute continuous 45-day shadow soak (automated monitoring + ~5 hrs/week review).
- [ ] Monitor zero unhandled exceptions, zero database lock aborts, zero unanchored intents.
- [ ] Validate False Acceptance Rate and False Rejection Rate stability over time.
- [ ] Produce `SHADOW_SOAK_COMPLIANCE_REPORT.md`.
- **Phase 9 Exit Gate**: 45-day soak completed with 100% availability and zero security regressions.

---

### 3.12 Phase 10: Production Cutover & Phased Canary Rollout — BLOCKED
- [ ] Formal committee sign-off on Phase 9 soak report.
- [ ] Canary deployment to production: 5% $\rightarrow$ 25% $\rightarrow$ 100% traffic allocation.
- [ ] Commercial compliance gate: Complete external 300-subject distinct dataset acquisition protocol.
- **Phase 10 Exit Gate**: Full production cutover authorized.

---

*End of Implementation Readiness Checklist.*
