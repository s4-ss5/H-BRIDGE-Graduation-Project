# BHS Source Code Walkthrough & Component Map

**Audit Scope:** Comprehensive architectural inspection of all primary implementation files in the BHS workspace.

---

## 1. Component Architecture Map

```
Behaviour Biometrics Dataset/
├── apex_banking_server.py                 # Core HTTPS banking server & live BHS verifier
├── train_champion_bhs_model.py            # Universal verifier training & GroupKFold validation
├── train_enhanced_bhs_biometrics.py       # 21-feature benchmark pipeline & Extra Trees
├── generate_final_BHS_feature_table.py    # Raw event pairing & feature extraction engine
├── validate_final_BHS_dataset.py          # Data quality assurance & verification suite
├── test_champion_model_robustness.py      # Noise stress testing & parameter sensitivity
├── test_enrollment_pipeline.py            # Dynamic user enrollment & Excel/JSON export test
├── test_banking_portal.py                 # Full integration test of banking transactions
└── bhs_universal_verifier_champion.joblib # Serialized Random Forest model artifact
```

---

## 2. File-by-File Technical Inspection

### A. `apex_banking_server.py` (76 KB, 1,850 lines)
- **Role:** Production web banking application server, live biometric collector, and real-time decision engine.
- **Key Functions:**
  - `extract_bhs_features(session_data)` (lines 150-279): Extracts the 21 behavioral features from raw client JSON telemetry.
  - `verify_session_against_template(...)` (lines 280-365): Applies Empirical Bayes variance bounds, computes Z-scores, generates Manhattan/Euclidean distances, and queries the Champion Verifier.
  - `do_POST` `/api/enroll_custom_user` (lines 1653-1815): Ingests 3 enrollment sessions, builds baseline templates, appends data to CSV, and exports multi-sheet Excel files.
  - `do_POST` `/api/transfer` (lines 1490-1560): Enforces BHS score threshold ($P \ge 0.65$) before executing ledger debits.

### B. `train_champion_bhs_model.py` (17.4 KB)
- **Role:** Trains the Universal Template-Relative Random Forest Verifier.
- **Key Functions:**
  - `build_template_relative_dataset(...)` (lines 35-70): Computes relative deviations against enrollment baselines across all 88 users.
  - `run_champion_pipeline(...)` (lines 75-195): Executes 5-Fold GroupKFold cross-validation, evaluates ROC-AUC (0.9170), calculates Gini feature importance, and serializes the model to joblib format.

### C. `generate_final_BHS_feature_table.py` (9.1 KB)
- **Role:** Core feature extraction script converting raw JSON event streams into structured tabular CSV datasets.
- **Key Functions:**
  - `extract_keystroke_dwell_times(...)` (lines 38-59): Keystroke down-up pairing logic.
  - `extract_flight_times(...)` (lines 60-79): Successive keystroke transition timing.
  - `extract_mouse_trajectories(...)` (lines 80-115): Vectorized trajectory distance and velocity computations.
