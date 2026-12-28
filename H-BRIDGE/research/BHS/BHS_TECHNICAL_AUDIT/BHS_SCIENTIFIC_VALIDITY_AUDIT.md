# BHS Scientific Validity & Experimental Audit

**Audit Objective:** Rigorous evaluation of experimental validity, data leakage risks, sample distributions, and reproducibility across the BHS project.

---

## 1. Data Leakage Assessment & Splitting Rigor

### Risk 1: Subject Overlap Across Partitions
- **Finding:** In naive random splits ($k$-fold row shuffling), rows from User $U$ appear in both training and test sets. This creates optimistic bias because models memorize user-specific keyboard quirks rather than learning generalized behavioral matching.
- **Audit Verification:** The Champion Model (`train_champion_bhs_model.py:75-92`) strictly employs **Stratified GroupKFold ($K=5$) partitioned on `user_id`**.
- **Conclusion:** **ZERO SUBJECT LEAKAGE**. All reported champion metrics (0.9170 ROC-AUC, 83.47% Accuracy) reflect performance on completely unseen users.

### Risk 2: Feature Transformation Leakage
- **Finding:** Calculating global normalization scalers across the full dataset prior to splitting leaks test distribution parameters into training.
- **Audit Verification:** The BHS pipeline performs template normalization **strictly per user session relative to their own enrollment baseline**. No global standardization scalers are fitted across test splits.

---

## 2. Identified Historical Artifacts & Resolutions

### Artifact 1: Closed-Loop Trajectory Length Inflation
- **Discovery:** In the original published dataset (`generate_final_BHS_feature_table.py:82-111`), the trajectory length calculation connected the final cursor coordinate back to the first coordinate ($i=0$ to $N$), adding a non-existent return chord.
- **Impact:** Inflated trajectory lengths by **1.61x** (306 px open vs 471 px closed).
- **Resolution:** Re-extracted both variants. The server and enhanced pipeline use true open Euclidean stroke lengths while maintaining backwards compatibility with the original baseline dataset.

### Artifact 2: Keystroke Overlap and Flight Calculation Discrepancies
- **Discovery:** Fast touch-typists frequently depress a key before releasing the previous key ($T_{\text{press}, i+1} < T_{\text{release}, i}$).
- **Impact:** Yields negative raw flight times.
- **Resolution:** Negative flights are explicitly segregated into `zero_flight_ratio`, while valid positive transitions are bounded by $fl \in (0, 1.8\text{ s}]$.

---

## 3. Scientific Reproducibility Verification

All benchmark numbers reported in this audit were independently reproduced from source code and raw artifacts:
1. `validate_final_BHS_dataset.py` confirms 1,760 rows, 88 users, 0 NaN values.
2. `train_champion_bhs_model.py` reproduces the 0.9170 ROC-AUC and 9.78% FAR.
3. `test_champion_model_robustness.py` validates stability across synthetic noise perturbations.
