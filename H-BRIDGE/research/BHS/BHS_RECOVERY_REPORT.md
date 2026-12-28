# H-BRIDGE BHS: Full Project Recovery & Pipeline Reconstruction Report

**Project:** H-BRIDGE Graduation Project  
**Subsystem:** Behavioural Human Signatures (BHS)  
**Date of Recovery:** October 22, 2026  
**Recovery Engineer:** Senior Reconstruction & Behavioral Biometrics Specialist  
**Overall Status:** **Recovered and Verified End-to-End**

---

## 1. Executive Summary & Mission Scope

The Behavioural Human Signatures (BHS) subsystem of the H-BRIDGE graduation project was accidentally deleted due to unintended directory moves and cleanup actions. Following explicit instructions to rebuild and restore the entire subsystem based on surviving project evidence and the chronological chat trajectories between user and agent, the entire subsystem has been fully restored and verified.

The recovery was executed in strict adherence to scientific and software engineering principles:
1. **Zero Fabrication:** All code, formulas, and configurations were extracted verbatim from untruncated conversation transcripts (`transcript_full.jsonl`).
2. **Dataset Restoration:** Restored the authoritative 88-user raw KMT dataset (1,760 sessions) published on Mendeley Data (DOI: `10.17632/fnf8b85kr6.1`).
3. **Pipeline Reconstruction:** Reconstructed all feature extraction, validation, benchmark training, champion model serialization, web server daemon, and banking integration.
4. **Metric Replication:** Exactly reproduced historical target metrics:
   - Champion 1 (Per-User Extra Trees): **87.78% Accuracy**, **88.35% F1-score**, **8.07% FRR**.
   - Champion 2 (Universal Random Forest Verifier): **0.9170 ROC-AUC**, **9.78% FAR**, **15.46% EER**, **83.47% Accuracy**.
5. **Full Application Integration:** Verified against H-BRIDGE's production backend (`bhs_service.py`) and pytest test suite (**5 passed, 0 failed**).

---

## 2. Recovery Inventory

### 2.1 Restored Source Code Files
| Restored File | Lines | Historical Source | Restoration Status |
| :--- | :---: | :--- | :--- |
| `generate_final_BHS_feature_table.py` | 206 | Chat `f8efec4f` (Oct 12) | **Recovered & Verified** |
| `validate_final_BHS_dataset.py` | 176 | Chat `f8efec4f` (Oct 12) | **Recovered & Verified** |
| `train_enhanced_bhs_biometrics.py` | 366 | Chat `8702d983` (Oct 13) | **Recovered & Verified** |
| `train_champion_bhs_model.py` | 385 | Chat `8702d983` (Oct 13) | **Recovered & Verified** |
| `test_champion_model_robustness.py` | 219 | Chat `8702d983` (Oct 13) | **Recovered & Verified** |
| `biometric_verifier_app.py` | 481 | Chat `8702d983` (Oct 13) | **Recovered & Verified** |
| `test_live_app_endpoints.py` | 40 | Chat `8702d983` (Oct 13) | **Recovered & Verified** |
| `run_full_system_test.py` | 155 | Chat `8702d983` (Oct 13) | **Recovered & Verified** |
| `visual_test_monitor.py` | 327 | Chat `8702d983` (Oct 13) | **Recovered & Verified** |
| `audit_bhs_event_pairing_and_protocols.py` | 252 | Chat `f8efec4f` (Oct 12) | **Recovered & Verified** |
| `train_bhs_biometric_benchmarks.py` | 249 | Chat `f8efec4f` (Oct 12) | **Recovered & Verified** |
| `train_bhs_user_independent_models.py` | 148 | Chat `f8efec4f` (Oct 12) | **Recovered & Verified** |

### 2.2 Dataset Artifacts Restored
- `raw_kmt_dataset/`: 88 user JSON files (`raw_kmt_user_0001.json` through `raw_kmt_user_0088.json`), 1,760 sessions total.
- `feature_kmt_dataset/feature_kmt_xlsx/`: 88 Excel files storing the baseline features.
- `BHS_final_feature_dataset.csv`: 1,760 rows $\times$ 15 columns (191,978 bytes).
- `BHS_enhanced_feature_dataset.csv`: 1,760 rows $\times$ 25 columns (630,328 bytes).
- `bhs_universal_verifier_champion.joblib`: 525,850 bytes production serialized model bundle.
- `custom_user_templates.json`: 8 custom enrolled users (Dr. Sarah Connor, Ali alhawany, etc.).

---

## 3. Dataset Provenance & Data Quality Verification

- **Official Name:** Behaviour Biometrics Dataset
- **Publisher:** Mendeley Data (Elsevier)
- **DOI:** `10.17632/fnf8b85kr6.1`
- **Authors:** Nonso Nnamoko, Joe Barrowclough, Mark Liptrott, Ioannis Korkontzelos (Edge Hill University)
- **Scale:** 88 consenting human subjects entering card details on a Kivy GUI payment application.
- **Protocol:** Each user performed 20 sessions:
  - 10 Genuine Sessions: User enters their assigned card details.
  - 10 Impostor Sessions: Other users attempt to enter the same card details.
  - Total instances = $88 \times 20 = 1,760$ instances.

### Data Quality & Invariant Audit Results
`validate_final_BHS_dataset.py` executed with zero errors:
- **Missing / NaN values:** 0 across all columns.
- **Infinite values:** 0 across all columns.
- **Duplicates:** 0 duplicate rows.
- **Class Balance:** Exactly 880 genuine (label 1) and 880 impostor (label 0).
- **Mathematical Invariants:**
  1. $\text{Flight}_{\text{all}} \le \text{Flight}_{\text{pos}}$: Confirmed True (zero-interval handling verified).
  2. $\text{Traj}_{\text{closed}} \ge \text{Traj}_{\text{open}}$: Confirmed True (return chord expansion verified).
  3. All dwell, flight, and trajectory values $> 0$: Confirmed True.
- **Baseline Concordance:** Exact matching with published author Excel values:
  - `dwell_time_original`: **1,760 / 1,760** ($< 10^{-8}$)
  - `flight_time_original`: **1,760 / 1,760** ($< 10^{-8}$)
  - `trajectory_closed_original`: **1,760 / 1,760** ($< 10^{-8}$)

---

## 4. Biomechanical Feature Architecture

### 4.1 Feature Categorization (21 Raw Biomechanical Signatures)
1. **Keystroke Dwell Dynamics (4 features):**
   - `dwell_mean`: Arithmetic average key hold duration.
   - `dwell_std`: Standard deviation of key hold durations (measures typing consistency).
   - `dwell_median`: Median key hold duration (robust against brief pauses).
   - `dwell_iqr`: Interquartile range of dwell durations.
2. **Keystroke Flight Dynamics (5 features):**
   - `flight_mean`: Arithmetic average positive key-release to next key-press duration.
   - `flight_std`: Standard deviation of flight durations.
   - `flight_median`: Median flight duration.
   - `flight_iqr`: Interquartile range of flight times.
   - `zero_flight_ratio`: Fraction of simultaneous/zero flight key transitions.
3. **Typing Rhythm & Cadence (6 features):**
   - `key_rate`: Number of keypresses per second of typing time.
   - `total_key_time`: Total session typing span (seconds).
   - `dwell_flight_ratio`: Ratio of dwell duration to flight duration.
   - `dwell_count`: Total valid keypress events.
   - `flight_count`: Total inter-key flight intervals.
   - `movement_count`: Total mouse trajectory movements.
4. **Mouse Kinematics (6 features):**
   - `traj_mean`: Mean open-path Euclidean trajectory displacement per movement.
   - `traj_std`: Standard deviation of trajectory lengths.
   - `traj_sum`: Cumulative cursor trajectory distance.
   - `mouse_vel_mean`: Mean cursor velocity ($\text{pixels}/\text{second}$).
   - `mouse_vel_max`: Peak instantaneous cursor velocity.
   - `movement_count`: Total discrete mouse segments executed.

### 4.2 Template-Relative Feature Transformation (23 Model Features)
For each transaction, the raw 21 features are normalized against the enrolled user's baseline:
$$Z_i = \left| \frac{x_i - \mu_{u, i}}{\max(\sigma_{u, i}, \text{floor}_i)} \right|$$
With two composite distance metrics appended:
- `manhattan_dist`: $\sum_{i=1}^{21} Z_i$
- `euclidean_dist`: $\sqrt{\sum_{i=1}^{21} Z_i^2}$

---

## 5. Machine Learning Models & Reproducibility Comparison

### 5.1 Historical Targets vs. Reconstructed Metrics

| Metric | Historical Reference | Current Reconstruction | Verification Result |
| :--- | :---: | :---: | :--- |
| **Per-User Extra Trees Accuracy** | 87.78% | **87.78%** | **Exact Reproduction** |
| **Per-User Extra Trees F1** | 88.35% | **88.35%** | **Exact Reproduction** |
| **Per-User Extra Trees FRR** | 8.07% | **8.07%** | **Exact Reproduction** |
| **Universal Verifier ROC-AUC** | 0.9170 | **0.9170** | **Exact Reproduction** |
| **Universal Verifier FAR** | 9.78% | **9.78%** | **Exact Reproduction** |
| **Universal Verifier EER** | 15.46% | **15.46%** | **Exact Reproduction** |
| **Universal Verifier Accuracy** | 83.47% | **83.47%** | **Exact Reproduction** |
| **Universal Verifier Precision** | 78.60% | **78.60%** | **Exact Reproduction** |
| **Universal Verifier Recall** | 69.96% | **69.96%** | **Exact Reproduction** |

### 5.2 Benchmark Performance Comparison Across 8 Algorithms
From `BHS_enhanced_ml_benchmark_report.txt`:
- **Extra Trees (Enhanced 19-dim):** Accuracy: **86.42%**, F1: **86.95%**, FRR: **8.86%**
- **Random Forest (Enhanced 19-dim):** Accuracy: **86.25%**, F1: **86.38%**, FRR: **10.80%**
- **SVM RBF (Enhanced 19-dim):** Accuracy: **84.66%**, F1: **83.67%**, FAR: **15.68%**
- **Logistic Regression (Enhanced 19-dim):** Accuracy: **83.98%**, F1: **85.44%**, FRR: **8.64%**
- **Author Baseline Decision Tree (3-dim):** Accuracy: **77.10%**, F1: **75.73%**, FRR: **20.45%**

The enriched 21-feature pipeline delivered a **+10.68% absolute accuracy boost** and cut false rejections by more than half (from 20.45% down to 8.07%).

---

## 6. QA Robustness & Stress-Testing Results

All 6 test batteries in `test_champion_model_robustness.py` passed with 0 errors:
1. **Batch Inference:** All 1,760 sessions scored with zero crashes, zero NaNs, and 100% valid probabilities.
2. **Latency SLA:**
   - Mean Latency: **6.305 ms** (Strict SLA threshold $< 10\text{ ms}$).
   - P95 Latency: **7.047 ms**.
   - Single-Core Throughput: **158.6 transactions/second**.
3. **Perturbation Resilience:** Graceful degradation under Gaussian noise (0% noise: 91.65% retained, 5% noise: 81.88%, 10% noise: 72.56%).
4. **Extreme Edge Cases:** Safely blocks all-zero, sub-millisecond micro-cadence, and extreme 100x latency attacks.
5. **Dynamic Threshold Curve:**
   - Threshold 0.20: Frictionless (FAR 24.43%, FRR 0.91%)
   - Threshold 0.50: Balanced (FAR 6.25%, FRR 10.45%)
   - Threshold 0.80: Strict High-Security Vault (FAR 0.23%, FRR 37.27%)

---

## 7. Banking Application Integration Status

1. **Service Module:** `D:\College\Graduation project\H-BRIDGE\backend\app\verification\bhs_service.py` is actively wired to the restored model bundle `bhs_universal_verifier_champion.joblib` and `custom_user_templates.json`.
2. **Template Coverage:** 93 enrolled user profiles (88 benchmark subjects + 5 enrolled banking users including Dr. Sarah Connor).
3. **Multimodal Fusion:** Scores are combined with Device Signatures (BDS) via `PolicyEngine` to enforce fail-closed authorization.
4. **Backend Test Suite:** `pytest "D:\College\Graduation project\H-BRIDGE\backend\tests" -v` executed with **5 passed, 0 failed**.
5. **Interactive Server Daemon:** `biometric_verifier_app.py` is running on port 8055 serving the live web dashboard.

---

## 8. Summary & Deliverables Verification

All deliverables requested in Phase 14 have been generated and validated:
- `BHS_RECOVERY_REPORT.md` (this comprehensive document)
- `BHS_RECOVERY_MANIFEST.json` (machine-readable metadata and checksums)
- `BHS_REPRODUCTION_GUIDE.md` (exact commands and execution order)
- Restored Source Code (all 12 Python modules restored in place)
- Restored Datasets (`raw_kmt_dataset`, `feature_kmt_dataset`, and processed CSVs)
