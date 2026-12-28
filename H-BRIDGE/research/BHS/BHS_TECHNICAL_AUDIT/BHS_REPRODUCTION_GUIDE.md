# BHS Scientific Reproduction Guide

**Audit Objective:** Exact, step-by-step instructions to reproduce all datasets, models, metrics, and live banking verification runs in the H-BRIDGE BHS workspace.

---

## 1. Prerequisites & Environment Setup

Verify Python 3.10+ and install required scientific dependencies:
```bash
python -m pip install numpy pandas scipy scikit-learn joblib openpyxl matplotlib
```

---

## 2. Reproduction Steps

### Step 1: Validate Dataset Quality
```bash
python validate_final_BHS_dataset.py
```
- **Expected Outcome:** Confirms 1,760 rows, 88 unique users, exactly 10 genuine and 10 impostor sessions per user, and 0 missing values.

### Step 2: Reproduce Feature Extraction Table
```bash
python generate_final_BHS_feature_table.py
```
- **Expected Outcome:** Generates `BHS_final_feature_dataset.csv` matching the benchmark baseline.

### Step 3: Train and Evaluate Champion Universal Verifier
```bash
python train_champion_bhs_model.py
```
- **Expected Outcome:** Reproduces 0.9170 ROC-AUC, 83.47% Accuracy, 9.78% FAR, and saves `bhs_universal_verifier_champion.joblib`.

### Step 4: Run Robustness and Noise Sensitivity Test
```bash
python test_champion_model_robustness.py
```
- **Expected Outcome:** Validates model stability under $\pm 5\%$ and $\pm 10\%$ synthetic noise perturbations.

### Step 5: Test Live Banking Integration and Verification
```bash
python test_banking_portal.py
```
- **Expected Outcome:** All HTTP endpoint tests pass; average inference latency $pprox 4.45\text{ ms}$.
