# H-BRIDGE — Phase 0A Evidence Inventory
## Source-of-Truth Artifact, Code, Dataset, and Test Catalog
### Document Reference: HBRIDGE-AUDIT-0A-EVD-v1.0.0

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Audit Phase** | Phase 0A: Controlled Read-Only Repository Audit |
| **Document Version** | 1.0.0 |
| **Creation Date** | 2026-11-17 |
| **Auditing Body** | Independent Senior Engineering Review Committee |
| **Repository Baseline** | Git Commit `948b317f06a13d34c25e1bd72e1444e9d2d6d300` |
| **Git Branch** | `master` (Dirty tree: 29 modified, 5 untracked) |

---

## 1. Executive Summary & Purpose

This Evidence Inventory establishes the formal cryptographic, behavioral, and structural baseline of the H-BRIDGE repository. Every finding, reconciliation decision, and architectural recommendation in Phase 0A is derived directly from the immutable evidence cataloged in this document. 

No assumptions, oral claims, or unverified secondary notes are treated as evidence. All file locations, code behavior, data shapes, model dimensions, and test statuses have been verified by deterministic, read-only inspection.

---

## 2. Repository Version Control & File System Inventory

### 2.1 Git Repository State
- **Root Working Directory**: `d:\College\Semester 7\Graduation project\H-BRIDGE`
- **Current Head Commit**: `948b317f06a13d34c25e1bd72e1444e9d2d6d300`
- **Commit Subject**: `fix(agent+ops): UTF-8-safe agent console, enroll URI parser method, honest API 404, WAL-at-rest checkpoint, admin-gated demo reset`
- **Active Branch**: `master`
- **Working Tree Cleanliness**: Dirty (29 modified tracked files, 5 untracked files/directories)

### 2.2 Complete List of Tracked Modified Files (29)
1. `agent/hardware.py`
2. `backend/app/api/agent.py`
3. `backend/app/api/enrollment.py`
4. `backend/app/api/transfers.py`
5. `backend/app/api/verification.py`
6. `backend/app/database/seed.py`
7. `backend/app/models/transaction.py`
8. `backend/app/services/profile_service.py`
9. `backend/app/verification/bhs_service.py`
10. `backend/app/verification/policy_engine.py`
11. `backend/data/hbridge_bank.db`
12. `backend/tests/test_phase5_agent_integration.py`
13. `backend/tests/test_step4_combined.py`
14. `backend/tests/test_step5_database.py`
15. `frontend/src/App.tsx`
16. `frontend/src/pages/EnrollmentPage.tsx`
17. `frontend/src/pages/LoginPage.tsx`
18. `frontend/src/pages/TransferPage.tsx`
19. `frontend/src/services/api.ts`
20. `frontend/src/types.ts`
21. `research/BDS/device_reference_profiles_v2.json`
22. `research/BHS/BHS_champion_model_report.txt`
23. `research/BHS/bhs_universal_verifier_champion.joblib`
24. `research/BHS/custom_user_templates.json`
25. `research/BHS/train_champion_bhs_model.py`
26. `research/evaluation/hbridge_multimodal_metrics.json`
27. `research/fusion/hbridge_fusion_champion.joblib`
28. `research/fusion/hbridge_fusion_v2.joblib`
29. `research/fusion/train_fusion_model.py`

### 2.3 Untracked Files and Directories
1. `docs/audit/` (Audit report and register deliverables)
2. `research/BHS/BHS_champion_model_results.csv`
3. `research/BHS/bhs_champion_confusion_matrices.png`
4. `research/BHS/bhs_champion_feature_importance.png`
5. `research/BHS/bhs_champion_roc_curve.png`

---

## 3. Cryptographic Artifacts & Checksum Ledger

The following SHA-256 cryptographic hashes were computed deterministically from the raw binary content of core repository assets on 2026-11-17:

| Artifact / File Path | Size (Bytes) | SHA-256 Cryptographic Checksum | Purpose / Description |
|---|:---:|---|---|
| `research/fusion/hbridge_fusion_champion.joblib` | 1,817,830 | `bcbe475b78985bc8df43baf64d0bd118c6ab2bcbddee7bf3be9581008a2ad3d8` | Champion Random Forest Fusion Model (150 trees, depth 7, 31 dims) |
| `research/fusion/hbridge_fusion_v2.joblib` | 1,817,911 | `2dd4c6c246eefb7854b5023b734f6f0f9e361d2f600efc669d5d86d218353bb1` | Champion Gradient Boosting Fusion Model v2 (Platt-calibrated, 31 dims) |
| `research/BHS/bhs_universal_verifier_champion.joblib` | 522,650 | `2a95bfffc5eb2154e058314acb7f0316c80cb6f464b100c433e7c9947c65336b` | Champion BHS Universal Verifier (ExtraTrees/RF, 23 dims) |
| `research/BDS/bds_verifier_champion.joblib` | 703,236 | `b22d11188743606cad0b392c6b285cd91af1aa35ab6200351364b38792d4d8fe` | Champion BDS Telemetry Verifier (Random Forest, 8 dims) |
| `research/BHS/BHS_enhanced_feature_dataset.csv` | 630,328 | `778a039a052ca4341c00d603c742b76a0d5c4b77f24c9eca90eecc7dd434ea1c` | 88 human subjects, 1,760 total typing session records |
| `research/BDS/bds_device_telemetry_sample.csv` | 4,184,393 | `d9cbb506a22725962d9675eaade25e1f5a98ac8668893aa0fd84151a71737405` | 29,432 system telemetry samples (100% workstation `"pc1"`) |
| `backend/data/hbridge_bank.db` | 552,960 | `a7615a59a68c3041c6fb2734b0e808918a3ce4e76faff05cd4c5090f895b29b3` | SQLite live banking database (WAL mode, 20 tables) |

---

## 4. Machine Learning Model Artifacts & Evaluation Evidence

### 4.1 Champion Model Manifest & Parameters
- **Champion Fusion Model v1** (`hbridge_fusion_champion.joblib`):
  - Model Type: `sklearn.ensemble.RandomForestClassifier`
  - Hyperparameters: `n_estimators=150`, `max_depth=7`, `random_state=42`, `n_jobs=-1`
  - Total Features: 31 (23 BHS + 8 BDS)
  - Raw BHS Features: 21 features
  - Derived BHS Metrics: 2 features (`bhs_manhattan`, `bhs_euclidean`)
  - Raw BDS Features: 6 features
  - Derived BDS Metrics: 2 features (`bds_manhattan`, `bds_euclidean`)
- **Champion Fusion Model v2** (`hbridge_fusion_v2.joblib`):
  - Model Type: `sklearn.ensemble.GradientBoostingClassifier` + `sklearn.linear_model.LogisticRegression` (Platt Calibrator)
  - Hyperparameters: `n_estimators=200`, `max_depth=3`, `learning_rate=0.05`
  - Calibrator: Platt scaling fitted on dedicated calibration partition.

### 4.2 Raw Champion Metrics JSON (`research/evaluation/hbridge_multimodal_metrics.json`)
The exact performance evaluation metrics serialized from the research training pipeline:
```json
{
  "bhs_only": {
    "accuracy": 0.7248068997576579,
    "precision": 0.8235294117647058,
    "recall": 0.5568181818181818,
    "f1": 0.664406779661017,
    "roc_auc": 0.7894235889694089,
    "far": 0.16812227074235808,
    "frr": 0.4431818181818182
  },
  "bds_only": {
    "accuracy": 0.5721389524670001,
    "precision": 0.5988188976377953,
    "recall": 0.38011363636363634,
    "f1": 0.4650639847285223,
    "roc_auc": 0.6306306239105477,
    "far": 0.30541484716157206,
    "frr": 0.6198863636363636
  },
  "hybrid_fusion": {
    "accuracy": 0.8108420379052369,
    "precision": 0.8765432098765432,
    "recall": 0.7017045454545454,
    "f1": 0.7794321766561514,
    "roc_auc": 0.901308363717281,
    "far": 0.11965065502183406,
    "frr": 0.29829545454545453
  }
}
```

### 4.3 Training Pipeline Implementation Inspection
- **Script**: `research/fusion/train_fusion_model.py`
- **Data Leakage Evidence** (Lines 195–205):
  ```python
  skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
  for train_idx, test_idx in skf.split(X_data, y_data):
      clf = clf_builder()
      clf.fit(X_data[train_idx], y_data[train_idx])
  ```
  *Finding*: Row-level `StratifiedKFold` allows multiple sessions from the same `user_id` to appear simultaneously in both train and test splits, causing cross-fold session leakage.
- **Cross-Modal Pairing Evidence** (Lines 128–129, 142–179):
  ```python
  bds_genuine_vectors = [build_bds_vector(row) for _, row in bds_legit_df.sample(len(bhs_genuine_vectors), replace=True, random_state=42).iterrows()]
  bds_anomalous_vectors = [build_bds_vector(row) for _, row in bds_anom_df.sample(len(bhs_impostor_vectors), replace=True, random_state=42).iterrows()]
  ```
  *Finding*: BHS and BDS samples were gathered independently; multimodal observations were created via artificial random pairing (synthetic Cartesian cross-product).

---

## 5. Dataset Structure & Physical Constraints

### 5.1 BHS Behavioral Dataset (`research/BHS/BHS_enhanced_feature_dataset.csv`)
- **Total Records**: 1,760 rows
- **Columns (25)**: `user_id`, `label`, `test`, `section`, `dwell_mean`, `dwell_std`, `dwell_median`, `dwell_iqr`, `flight_mean`, `flight_std`, `flight_median`, `flight_iqr`, `zero_flight_ratio`, `key_rate`, `total_key_time`, `dwell_flight_ratio`, `traj_mean`, `traj_std`, `traj_sum`, `mouse_vel_mean`, `mouse_vel_std`, `mouse_straight_mean`, `movement_count`, `dwell_count`, `flight_count`.
- **Subject Count**: Exactly **88 distinct subjects** (`user_id` 1 through 88).
- **Session Count per Subject**: Exactly **20 sessions** per subject ($88 \times 20 = 1,760$).
- **Statistical Feasibility**: The dataset cannot support a 300-subject distinct impostor evaluation.

### 5.2 BDS Hardware Telemetry Dataset (`research/BDS/bds_device_telemetry_sample.csv`)
- **Total Records**: 29,432 rows
- **Columns (9)**: `timestamp`, `cpu_temperature`, `cpu_usage`, `cpu_load`, `memory_usage`, `battery_level`, `cpu_power`, `anomaly`, `identifier`.
- **Machine Identifier**: 100% of rows (29,432) carry `identifier == "pc1"`.
- **Class Balance**:
  - Genuine / Normal Telemetry (`anomaly == 0.0`): 14,466 rows (49.15%)
  - Simulated Stress / Anomaly (`anomaly == 1.0`): 14,966 rows (50.85%)
- **Hardware Heterogeneity**: Zero. All records reflect a single workstation.

---

## 6. Live Database Schema Evidence

### 6.1 Database Connection & Pragmas (`backend/app/database/session.py`)
- SQLite database location: `backend/data/hbridge_bank.db`
- Active pragmas:
  - `PRAGMA foreign_keys = ON;`
  - `PRAGMA journal_mode = WAL;`
  - `PRAGMA synchronous = NORMAL;`
- Pragma synchronous assessment: `NORMAL` guarantees WAL consistency across process crashes, but does not flush WAL headers to disk on every transaction, risking trust-anchor desynchronization upon host power loss.

### 6.2 Table Inventory (20 Live Tables)
1. `users`
2. `accounts`
3. `account_ledgers`
4. `transactions`
5. `transaction_challenges`
6. `step_up_challenges`
7. `beneficiaries`
8. `devices`
9. `device_credentials`
10. `device_profiles`
11. `device_static_profiles`
12. `device_telemetry_baselines`
13. `indicator_records`
14. `bhs_profiles`
15. `behavior_profiles`
16. `profile_update_ledger`
17. `enrollment_challenges`
18. `verification_attempts`
19. `sessions`
20. `security_events`

### 6.3 Missing Adaptive Tables (8 Mandated Tables)
Zero of the 8 adaptive tables exist in `hbridge_bank.db`:
- `adaptive_profiles`: Absent
- `adaptive_proposals`: Absent
- `evidence_transactions`: Absent
- `proposal_evidence_map`: Absent
- `profile_activation_intent`: Absent
- `quarantine_records`: Absent
- `reconciliation_lease`: Absent
- `outbox_events`: Absent

---

## 7. Security & Governance Implementation Evidence

### 7.1 JWT Hardcoded Fallback
- **File**: `backend/app/auth/jwt.py`
- **Lines 14–16**:
  ```python
  JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "hbridge-secret-super-secure-key-graduation-2026")
  ALGORITHM = "HS256"
  ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24
  ```
- **Evidence**: String fallback literal exists directly in the repository code.

### 7.2 Immediate EWMA Profile Mutation
- **File**: `backend/app/services/profile_governance_service.py`
- **Lines 147–155, 210–218**:
  ```python
  candidate_val = float((1.0 - cls._alpha()) * float(val) + cls._alpha() * x)
  ...
  if max_shift_sigma <= MEAN_DELTA_BOUND:
      candidate.update_reason_code = "ADAPTIVE_EWMA_APPROVED_TX"
      candidate.is_active = True
      active.is_active = False
      db.add(candidate)
      ...
  ```
- **Trigger**: `backend/app/api/verification.py:602-608` calls `request_bhs_update` immediately upon `decision == "APPROVED"`.
- **Evidence**: Any single approved transaction shifting $\le 1.0\sigma$ mutates and activates the user profile in real-time.

### 7.3 Financial Double-Entry Settlement Invariant
- **File**: `backend/app/services/banking_service.py`
- **Lines 75–115**:
  ```python
  if tx.status != "APPROVED":
      raise HTTPException(status_code=400, detail="Cannot settle unapproved transaction")
  ...
  # Debit sender
  sender_account.balance_encrypted = crypto_service.encrypt_balance(sender_bal - amount)
  # Credit recipient
  recip_account.balance_encrypted = crypto_service.encrypt_balance(recip_bal + amount)
  ```
- **Evidence**: Financial settlement executes strictly within a single atomic SQLAlchemy transaction, debiting and crediting identical amounts, only if transaction status is `APPROVED`.

---

## 8. Automated Test Suite Inventory

### 8.1 Test Collection Output
Pytest test collection executed on `backend/tests/` discovered **61 unit and integration tests**:
- `test_backend_core.py` (5 tests): Health, models, auth, transfers, impostor rejection.
- `test_phase4_backend_security.py` (6 tests): Challenge token, canonical digest, double-entry ledger, replay rejection, tampered digest, supervisor governance.
- `test_phase5_agent_integration.py` (4 tests): Protocol URI parser, DPAPI Ed25519 signing, hardware telemetry, submission integration.
- `test_phase6_enrollment.py` (3 tests): Keystroke enrollment, device pairing, telemetry baseline.
- `test_step4_combined.py` (15 tests): Gate 1 outcomes, corrupt profile fail-closed, policy override table, keystroke impostor, anomalous device, honest telemetry, neutral Z missingness.
- `test_step5_database.py` (12 tests): Device trust revocation, new beneficiary trust, balance encryption, profile HMAC, tampered static profile, two-key custody, update rate limit, bounded delta pending supervisor, admin role checks.
- `test_step6_agent.py` (16 tests): Challenge-response, wrong signature rejection, challenge pickup, submission happy path, tampered signature, replay blocked, expired challenge, digest mismatch, foreign static hardware, extreme telemetry.

### 8.2 Adaptive Profile Test Suite Status
- Proposed tests in v1.4.0: **59 tests**
- Existing tests in repository: **0 tests**
- Status: 100% of adaptive profile test cases remain to be implemented.

---

## 9. Dependency Manifest & Packaging Evidence

### 9.1 `backend/requirements.txt` Inventory
```
fastapi>=0.110.0
uvicorn>=0.28.0
sqlalchemy>=2.0.25
pydantic>=2.6.0
pyjwt>=2.8.0
passlib[bcrypt]>=1.7.4
joblib>=1.3.2
numpy>=1.26.0
pandas>=2.1.0
scikit-learn>=1.3.0
pytest>=8.0.0
httpx>=0.26.0
python-multipart>=0.0.9
```

### 9.2 Critical Missing Packages
- `cryptography`: Imported in `agent/crypto.py:15`, absent from `requirements.txt`.
- `psutil`: Imported in `agent/hardware.py:29`, absent from `requirements.txt`.
- `canonicaljson` / `jcs`: Required for RFC 8785 JSON canonicalization, absent.
- `scipy`: Required for exact statistical and Welford calculations, absent.
- `alembic`: Required for database migration tracking, absent.

---

*End of Phase 0A Evidence Inventory. All evidence cataloged above is verified against Git commit `948b317`.*
