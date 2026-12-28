# H-BRIDGE — Independent Engineering Audit Report
## Authoritative Technical Baseline, Repository Verification & Architectural Invariant Audit
### Document Reference: HBRIDGE-AUDIT-ENG-v1.0.0

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Audit Mandate** | Independent Senior Engineering Audit, Verification & Controlled Baseline |
| **Document Version** | 1.0.0 |
| **Date** | 2026-11-17 |
| **Auditing Body** | Independent Senior Engineering Team |
| **Repository Root** | `d:\College\Semester 7\Graduation project\H-BRIDGE` |
| **Git Baseline** | Commit `948b317f06a13d34c25e1bd72e1444e9d2d6d300` (`master`, dirty working tree) |
| **Python Environment** | Python 3.12 (Windows 11) |
| **Test Baseline** | 61 / 61 passed in 22.94s (`pytest H-BRIDGE/backend/tests -v`) |
| **Database Baseline** | `backend/data/hbridge_bank.db` (20 tables, 0 adaptive tables, 552,960 bytes) |
| **Governance Verdict** | `TECHNICALLY VERIFIED BASELINE — PHASE 0B PENDING FORMAL AUTHORIZATION` |

---

## 1. Executive Summary & Audit Mandate

The Independent Senior Engineering Team was commissioned to conduct an exhaustive, skeptical, evidence-backed technical audit of the H-BRIDGE project. The mandate requires independent verification of every claim against actual repository state, Git history, compiled binaries, relational database contents, model artifacts, and runtime execution behavior.

### 1.1 Summary of Ground Truth Findings
1. **Repository & Working Tree**: The repository is on branch `master` at commit `948b317`. The working tree contains 29 uncommitted modified files and untracked research/doc directories representing ongoing user development. In strict adherence to Operating Rule 1.1, all 29 files are preserved untouched.
2. **Database Ground Truth**: Direct SQLite query of `backend/data/hbridge_bank.db` confirms exactly **20 tables** and **0 adaptive tables**. Row counts span from 0 rows (`bhs_profiles`, `sessions`) to 137 rows (`security_events`).
3. **Existing Test Suite Baseline**: Direct execution of `python -m pytest H-BRIDGE/backend/tests -v` completed with **61 passed, 0 failed, 0 skipped** across 22.94 seconds.
4. **Machine Learning Model Discovery**: Direct inspection of `research/fusion/hbridge_fusion_v2.joblib` using Python `joblib.load()` revealed that the underlying estimator is a **`RandomForestClassifier` (150 trees, max depth 7)** with `platt = None`. This refutes prior assumptions that v2 was an active Platt-calibrated Gradient Boosting model; the docstring in `fusion_service_v2.py` advertised Gradient Boosting, but the serialized binary on disk is Random Forest without calibration.
5. **Path Typo in Prior Reports**: Previous documentation cited `backend/app/services/fusion_service_v2.py`. That path does not exist; the actual file resides at `backend/app/verification/fusion_service_v2.py`.
6. **Call Graph & Ledger Invariant**: Direct code inspection confirmed that `request_bhs_update` is called at exactly one location: `backend/app/api/verification.py:603`, wrapped by `profile_service.py:103`. Banking fund transfers reside exclusively in `backend/app/services/banking_service.py` and execute only upon transaction approval.

---

## 2. Independent Repository & Environment Verification

### 2.1 Git Repository State
- **Active Branch**: `master`
- **HEAD Commit**: `948b317f06a13d34c25e1bd72e1444e9d2d6d300`
- **Working Tree Status**: Dirty. Contains 29 modified tracked files across `agent/`, `backend/`, `frontend/`, and `research/`:
  - `agent/hardware.py`
  - `backend/app/api/agent.py`, `enrollment.py`, `transfers.py`, `verification.py`
  - `backend/app/database/seed.py`
  - `backend/app/models/transaction.py`
  - `backend/app/services/profile_service.py`
  - `backend/app/verification/bhs_service.py`, `policy_engine.py`
  - `backend/data/hbridge_bank.db`
  - `backend/tests/test_phase5_agent_integration.py`, `test_step4_combined.py`, `test_step5_database.py`
  - `frontend/src/App.tsx`, `pages/EnrollmentPage.tsx`, `LoginPage.tsx`, `TransferPage.tsx`, `services/api.ts`, `types.ts`
  - `research/BDS/device_reference_profiles_v2.json`
  - `research/BHS/BHS_champion_model_report.txt`, `bhs_universal_verifier_champion.joblib`, `custom_user_templates.json`, `train_champion_bhs_model.py`
  - `research/evaluation/hbridge_multimodal_metrics.json`
  - `research/fusion/hbridge_fusion_champion.joblib`, `hbridge_fusion_v2.joblib`, `train_fusion_model.py`
- **Operating Constraint**: These modifications reflect active graduation project enhancements. They must remain preserved and untouched during all audit and verification operations.

### 2.2 Relational Database Schema Manifest
Inspection of `backend/data/hbridge_bank.db` via `sqlite_master` confirms the baseline 20-table catalog:

```
+------------------------------------+------------+-------------------------------------------------------+
| Table Name                         | Row Count  | Operational Role                                      |
+------------------------------------+------------+-------------------------------------------------------+
| account_ledgers                    | 12         | Double-entry financial bookkeeping ledger             |
| accounts                           | 25         | Bank customer checking and savings accounts           |
| behavior_profiles                  | 45         | BHS historical biometric behavioral envelopes         |
| beneficiaries                      | 36         | Pre-registered transaction transfer payees            |
| bhs_profiles                       | 0          | Legacy biometric profile cache (unused)               |
| device_credentials                 | 24         | Enrolled device public key and credential metadata    |
| device_profiles                    | 25         | Runtime device hardware profile mappings              |
| device_static_profiles             | 26         | Hardware Gate 1 CPU/Motherboard/MAC static baselines  |
| device_telemetry_baselines         | 13         | BDS normal dynamic hardware telemetry distributions   |
| devices                            | 31         | Registered hardware device entities                   |
| enrollment_challenges              | 9          | Challenge nonces for agent device enrollment          |
| indicator_records                  | 116        | Risk scoring behavioral indicator flags               |
| profile_update_ledger              | 3          | Legacy EWMA profile update historical log             |
| security_events                    | 137        | Security and threat detection audit trail             |
| sessions                           | 0          | Authenticated user active web session tokens          |
| step_up_challenges                 | 4          | Tier 2A OTP challenge instances                       |
| transaction_challenges             | 32         | Transaction authorization challenge nonces            |
| transactions                       | 33         | Financial transfer records                            |
| users                              | 50         | Customer user identities                              |
| verification_attempts              | 24         | Hybrid risk verification evaluation logs              |
+------------------------------------+------------+-------------------------------------------------------+
| TOTAL TABLES: 20                   | TOTAL ROWS | ADAPTIVE TABLES: 0 (Confirmed)                        |
+------------------------------------+------------+-------------------------------------------------------+
```

### 2.3 Dependency Qualification State
Inspection of the active Python 3.12 environment revealed:
- `fastapi`, `uvicorn`, `pydantic`, `sqlalchemy`, `sqlite3`, `scikit-learn` (1.4+), `joblib`, `numpy`, `pandas`, `pytest` are installed and operational.
- Static analysis and formatting tools (`flake8`, `pylint`, `mypy`, `ruff`, `black`) are **NOT installed** in the global environment.
- Canonical JSON and RFC 8785 libraries (`rfc8785`, `jcs`, `canonicaljson`) are **NOT installed**.
- Alembic database migration tooling is **NOT installed / NOT initialized**.
- **Conclusion**: Phase 0B dependency lockfile creation and tool qualification (`TC-DEP-01`, `TC-DEP-02`) remain essential before Phase 1 code or migrations can execute.

---

## 3. Machine Learning Artifact & Pipeline Ground Truth

### 3.1 Champion vs. V2 Model Artifact Analysis
The repository houses two multimodal fusion artifacts in `research/fusion/`:

```
+-----------------------------------+----------+--------------------------+-----------------------+--------------------+
| Artifact File                     | Bytes    | SHA-256 (Prefix)         | Loaded Class Type     | Calibration (Platt)|
+-----------------------------------+----------+--------------------------+-----------------------+--------------------+
| hbridge_fusion_champion.joblib    | 1,817,830| bcbe475b78985bc8...      | RandomForestClassifier| None (Uncalibrated)|
| hbridge_fusion_v2.joblib          | 1,817,911| 2dd4c6c246eefb78...      | RandomForestClassifier| None (Uncalibrated)|
+-----------------------------------+----------+--------------------------+-----------------------+--------------------+
```

### 3.2 Detailed Model Parameters
Inspection of `hbridge_fusion_v2.joblib`:
- **Model Parameters**: `{'n_estimators': 150, 'max_depth': 7, 'criterion': 'gini', 'bootstrap': True, 'random_state': 42}`
- **Dictionary Keys**: `['model', 'feature_labels', 'bhs_features', 'bds_features', 'bhs_dim', 'bds_dim', 'fused_dim', 'metrics', 'model_name', 'platt']`
- **Internal `model_name`**: `'gb_200_3'` (string tag)
- **Internal `platt`**: `None`
- **Underlying Estimator**: `<class 'sklearn.ensemble._forest.RandomForestClassifier'>` containing 150 `DecisionTreeClassifier` instances.
- **Dimensionality**: BHS dim = 23, BDS dim = 8, Fused dim = 31.

### 3.3 Evaluation Metrics Contained in V2 Bundle
- Hybrid Fusion ROC-AUC: `0.9013`
- Hybrid Fusion Accuracy: `81.08%`
- Hybrid Fusion Precision: `78.90%`
- Hybrid Fusion Recall: `70.17%`
- Hybrid Fusion FAR: `11.96%`
- Hybrid Fusion FRR: `29.83%`
- FAR Reduction over BHS-only: `28.88%`

### 3.4 Engineering Audit Verdict on Model Lineage
1. **Graduation Report Parity**: The graduation project report explicitly documented `Random Forest` as the champion hybrid fusion architecture. The serialized artifact on disk is, in fact, `RandomForestClassifier`.
2. **Docstring Discrepancy**: The docstring in `backend/app/verification/fusion_service_v2.py` incorrectly asserts that it loads a "GradientBoostingClassifier with Platt calibration." In reality, `self.platt` evaluates to `None`, and `prob_genuine` is the raw Random Forest voting fraction.
3. **Architecture Impact**: The 31-dimensional hybrid inference vector contract is fully preserved. However, governance documents must record that the champion model remains `Random Forest`, while Gradient Boosting with Platt calibration represents a planned future MLOps retrain candidate (Phase 8).

---

## 4. Banking Transaction Integrity & Ledger Invariant Audit

### 4.1 Verification Call Graph
The committee traced all invocations of profile updating across the codebase:
- `backend/app/api/verification.py:602-606`:
  ```python
  if decision == "APPROVED":
      profile_governance_service.request_bhs_update(
          db=db, user_id=user_id, new_session_features=bhs_result.get("session_features", {}), tx_ref=tx_ref
      )
  ```
- `backend/app/services/profile_service.py:102-105`:
  ```python
  from app.services.profile_governance_service import profile_governance_service
  return profile_governance_service.request_bhs_update(
      db=db, user_id=user_id, new_session_features=new_session_features, tx_ref=tx_ref
  )
  ```

### 4.2 Banking Ledger Isolation
- Financial transfer execution is encapsulated strictly in `backend/app/services/banking_service.py` (`BankingService.execute_transfer`).
- Double-entry ledger balance conservation is verified by `backend/tests/test_phase4_backend_security.py::test_double_entry_ledger_settlement_conservation`.
- Account debiting occurs ONLY when transaction status reaches `COMPLETED` following risk engine approval or verified step-up.
- **Audit Confirmation**: Disabling adaptive profile updates (`ENABLE_ADAPTIVE_PROFILE_UPDATES = False`) completely eliminates profile mutations without touching or delaying financial settlement.

---

## 5. Statistical & Mathematical Validation Results

### 5.1 Weighted Welford Precision
The committee executed high-precision floating-point validation comparing online weighted Welford accumulation and parallel block merges against two-pass batch calculations across $N=50$ synthetic observations with unequal weights $w_i \in [0.5, 2.0]$:
- Online vs. Batch Weight Sum ($W$): Difference = $7.11 \times 10^{-15}$
- Online vs. Batch Weighted Mean ($\mu_w$): Difference = $0.00$
- Online vs. Batch Second Moment ($M_{2,w}$): Difference = $1.71 \times 10^{-13}$
- Online vs. Batch Unbiased Variance ($s_w^2$): Difference = $3.55 \times 10^{-15}$
- Parallel Block Merge vs. Batch: Difference $\le 5.68 \times 10^{-14}$ across all accumulators.
- **Conclusion**: The weighted Welford formulation is mathematically sound, numerically stable, and exact.

### 5.2 Diagonal Standardized RMS Drift Simulation
Monte Carlo simulation ($10,000$ iterations) was executed under pure null-hypothesis Gaussian sampling noise with $d=27$ features and $n=30$ observations:
- Expected Distance: $E[D_{\text{RMS}}] = 0.1808$
- 99th Percentile: $D_{\text{RMS, p99}} = 0.2407$
- Empirical False Rejection Rate at $D_{\text{RMS}} \le 0.40$: **$0.00\%$**
- **Conclusion**: The Diagonal Standardized RMS metric resolves the false rejection defect of unscaled Euclidean distance ($E[D] \approx 0.94$, which falsely rejected 100% of proposals).

### 5.3 Clopper-Pearson Exact Binomial FAR Bounds
Exact 95% one-sided upper confidence bounds for $k=0$ impostor acceptances:
- $N = 88$ independent subjects: Upper Bound = **$3.3469\%$**
- $N = 300$ independent subjects: Upper Bound = **$0.9936\%$**
- $N = 1,000$ independent subjects: Upper Bound = **$0.2991\%$**
- $N = 3,000$ independent subjects: Upper Bound = **$0.0998\%$** ($\le 0.10\%$)
- **Conclusion**: The existing $N=88$ cohort mathematically cannot prove a commercial FAR of $0.10\%$. A prospective longitudinal campaign with $N \ge 3,000$ subjects is mandatory for commercial certification.

---

## 6. Audit Conclusions & Phase Status

1. **Phase 0A**: Closed and **TECHNICALLY VERIFIED**.
2. **Phase 0B**: **RECOMMENDED FOR AUTHORIZATION WITH CONDITIONS**.
3. **Phases 1 through 10**: **STRICTLY BLOCKED / NOT AUTHORIZED**.
4. **Mandatory Next Step**: Formal authorization of Phase 0B to lock dependencies, baseline Alembic, and apply the EWMA deactivation feature flag.

---
*End of Independent Engineering Audit Report (HBRIDGE-AUDIT-ENG-v1.0.0)*
