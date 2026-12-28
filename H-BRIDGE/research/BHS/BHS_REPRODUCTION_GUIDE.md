# H-BRIDGE BHS: System Reproduction & Execution Guide

This guide provides the exact commands, execution sequence, working directories, and expected outputs to reproduce the entire **Behavioural Human Signatures (BHS)** pipeline from raw dataset files to trained champion models, web server dashboards, and banking integration.

---

## 1. Environment Setup

### Prerequisites
- Python 3.12 (or 3.10+) on Windows / Linux / macOS
- Packages: `numpy`, `pandas`, `scikit-learn`, `joblib`, `xgboost`, `matplotlib`, `seaborn`, `openpyxl`, `pytest`

### Installation Commands
Run in PowerShell / Bash:
```powershell
pip install numpy pandas scikit-learn joblib xgboost matplotlib seaborn openpyxl pytest
```

---

## 2. Directory Structure & Verification

Primary Workspace Working Directory:
```text
d:\College\Semester 7\project research\data sets\right datasets BHS\Behaviour Biometrics Dataset\Behaviour Biometrics Dataset
```

Verify that the raw dataset files are present:
```powershell
python -c "from pathlib import Path; files = list(Path('raw_kmt_dataset').glob('raw_kmt_user_*.json')); print(f'Raw JSON files: {len(files)}/88')"
```
**Expected Output:** `Raw JSON files: 88/88`

---

## 3. Dataset Feature Table Generation

Generates `BHS_final_feature_dataset.csv` and `BHS_final_feature_summary.csv` directly from the 88 raw KMT session files:

```powershell
python generate_final_BHS_feature_table.py
```
**Expected Output:**
- Rows: `1,760`
- Users: `88` (20 sessions per user: 10 genuine, 10 impostor)
- Verified closed-path and open-path Euclidean trajectory calculations.
- Output file created: `BHS_final_feature_dataset.csv` (191 KB)

---

## 4. Dataset Validation & Concordance Test

Validates structural integrity, 0 NaNs, class balance, mathematical invariants, and 100% concordance with the published baseline:

```powershell
python validate_final_BHS_dataset.py
```
**Expected Output:**
- Total rows: `1,760` (Expected: 1,760)
- Missing / NaN values: `0` across all 15 columns
- Excel baseline concordance: `1760/1760`
- `All 1,760 sessions successfully validated.`

---

## 5. Rich Biometric Feature Extraction & Benchmark Suite

Extracts 21 multi-dimensional keystroke dynamics and mouse kinematic features, saves `BHS_enhanced_feature_dataset.csv`, and runs 8-algorithm benchmarks:

```powershell
python train_enhanced_bhs_biometrics.py
```
**Expected Output:**
- `Extraction completed in ~6s. Shape: (1760, 25)`
- `Saved enhanced feature dataset to: BHS_enhanced_feature_dataset.csv`
- Evaluates Decision Tree, Random Forest, Extra Trees, SVM (RBF & Linear), Logistic Regression, KNN, and XGBoost.
- Saves: `BHS_enhanced_ml_benchmark_summary.csv` and `BHS_enhanced_ml_benchmark_report.txt`

---

## 6. Champion Model Training & Production Serialization

Trains Champion 1 (Per-User Extra Trees) and Champion 2 (Template-Relative Universal Random Forest Verifier), performs feature importance, generates publication plots, and serializes the production bundle:

```powershell
python train_champion_bhs_model.py
```
**Expected Output:**
- Champion 1 (Extra Trees): `87.78% Accuracy`, `88.35% F1-score`, `8.07% FRR`
- Champion 2 (Universal RF Verifier): `0.9170 ROC-AUC`, `9.78% FAR`, `15.46% EER`, `83.47% Accuracy`
- Serialized bundle: `bhs_universal_verifier_champion.joblib` (525 KB)
- High-res figures: `bhs_champion_feature_importance.png`, `bhs_champion_confusion_matrices.png`, `bhs_champion_roc_curve.png`
- Results report: `BHS_champion_model_report.txt`

---

## 7. Model Robustness & Stress Testing Battery

Executes the 6 rigorous QA robustness batteries:

```powershell
python test_champion_model_robustness.py
```
**Expected Output:**
- Battery 1: Artifact & schema integrity &rarr; `PASSED`
- Battery 2: Batch inference on all 1,760 sessions &rarr; `0 errors, 100% stable`
- Battery 3: Latency & throughput &rarr; `Mean latency: 6.305 ms (< 10 ms SLA), Throughput: 158.6 tx/s`
- Battery 4: Noise resilience &rarr; `Graceful degradation up to 35% Gaussian noise`
- Battery 5: Edge cases &rarr; `Zero features, micro-cadence, and extreme latency safely BLOCKED`
- Battery 6: Security threshold sweep &rarr; `FAR drops to 0.23% at threshold 0.80`
- `OVERALL QA VERDICT: ALL 6 TEST BATTERIES PASSED`

---

## 8. Launching the Interactive FinTech Dashboard & Test Server

Starts the standalone lightweight HTTP server on port 8055:

```powershell
python biometric_verifier_app.py
```
Access in browser: `http://127.0.0.1:8055`
- Interactive Glassmorphic UI with live meters, user selectors, and real-time transaction scoring.
- API Endpoints:
  - `GET /api/users` &rarr; JSON list of 88 enrolled users
  - `GET /api/session?user_id=1&type=true&test_num=10` &rarr; Session raw telemetry
  - `POST /api/verify` &rarr; Live scoring with sub-10ms response
  - `POST /api/run_qa` &rarr; Runs 200 random session QA batch

---

## 9. Live System & REST API Test Execution

With `biometric_verifier_app.py` running, test the live HTTP endpoints:

```powershell
python test_live_app_endpoints.py
python run_full_system_test.py
```
**Expected Output:**
- REST API verification for authentic cardholders &rarr; `[PASSED - AUTHENTIC]` (74.8% – 88.5% confidence)
- REST API verification for impostor attacks &rarr; `[BLOCKED - FRAUD]` (1.0% – 4.9% confidence)
- Batch test &rarr; `Tested 200 random sessions. Errors: 0. Mean Latency: 6.865 ms.`

---

## 10. H-BRIDGE Full Banking Application Integration Testing

Test the backend integration directly within H-BRIDGE:

```powershell
pytest "D:\College\Graduation project\H-BRIDGE\backend\tests" -v
```
**Expected Output:**
- `5 passed in ~4.5s`
- Confirms JWT authentication, account transfers, BHS verification service, multimodal fusion, and atomic fraud rejection.
