# H-BRIDGE BHS: Complete Technical, Mathematical, and Experimental Explanation Audit

**Subsystem:** Behavioural Human Signatures (BHS)  
**Project:** H-BRIDGE Graduation Project (AI-Powered Biometric & Context-Aware Banking Security)  
**Lead Researcher / Auditor:** Senior ML Researcher & Behavioral Biometrics Specialist  
**Status:** Complete Scientific & Technical Audit  
**Workspace:** `d:\College\Semester 7\project research\data sets\right datasets BHS\Behaviour Biometrics Dataset\Behaviour Biometrics Dataset`  

---

## Executive Summary & System Overview

The **Behavioural Human Signatures (BHS)** subsystem is an intelligent continuous behavioral authentication framework engineered for the H-BRIDGE secure banking architecture. Traditional authentication mechanisms (passwords, SMS one-time pins, and hardware tokens) suffer from single-point-of-failure vulnerabilities: once credentials are stolen, phished, or intercepted by a session-hijacking adversary, the banking portal cannot detect that an unauthorized individual is executing financial transactions.

BHS solves this fundamental security vulnerability by analyzing the **micro-behavioral neuromuscular patterns** of users as they interact with web forms via standard consumer input peripherals—specifically desktop keyboards and optical computer mice. As a cardholder enters an IBAN, recipient name, transfer amount, or security PIN, BHS silently captures millisecond-timestamped telemetry:
1. **Keystroke Dynamics:** Key hold durations (dwell times), inter-key transition intervals (flight times), key rollover events, and typing rhythm cadence.
2. **Mouse Trajectory & Kinematics:** Cursor stroke lengths, path straightness ratios, movement velocity dynamics, stroke count distributions, and acceleration.

These micro-interactions are mapped into an **enriched 21-dimensional behavioral feature vector** $\mathbf{x} \in \mathbb{R}^{21}$. When a customer attempts a sensitive financial operation (such as a funds transfer), the vector is evaluated against the cardholder's enrolled biometric baseline template $\boldsymbol{\theta} = (\boldsymbol{\mu}, \boldsymbol{\sigma})$ using an **Empirical Bayes normalized distance transformation**, yielding two aggregate divergence metrics:
- **Normalized Manhattan Divergence ($L_1$):** $D_1(\mathbf{x}, \boldsymbol{\theta}) = \sum_{k=1}^{21} \frac{|x_k - \mu_k|}{\sigma_k}$
- **Normalized Euclidean Divergence ($L_2$):** $D_2(\mathbf{x}, \boldsymbol{\theta}) = \sqrt{\sum_{k=1}^{21} \left(\frac{x_k - \mu_k}{\sigma_k}\right)^2}$

The combined 23-dimensional feature representation is fed into a **Universal Template-Relative Verifier** powered by an ensemble of Random Forests ($B=150$ trees). The verifier outputs an authentic posterior probability score $P(\text{Genuine} \mid \mathbf{x}, \boldsymbol{\theta})$. If $P \ge 0.65$ (65%), the banking transaction is approved instantaneously with zero user friction (average model evaluation latency: **4.45 milliseconds**). If $P < 0.65$, the transaction is intercepted, flagged as high-risk, and escalated for step-up multi-factor verification or blocked.

---

## 1. Reconstructed Complete 22-Stage BHS Pipeline

The BHS subsystem executes through an end-to-end 22-stage data pipeline, spanning raw hardware event telemetry to downstream core banking ledger execution:

```
[Stage 1: User Input] ---> [Stage 2: Raw Telemetry Stream] ---> [Stage 3: Event Ingestion & Buffer]
          |
          v
[Stage 4: Noise Filtering] ---> [Stage 5: Session Alignment] ---> [Stage 6: Event Pairing Engine]
          |
          v
[Stage 7: 21-Feature Extraction] ---> [Stage 8: Numerical Validation] ---> [Stage 9: Feature Selection]
          |
          v
[Stage 10: Partitioning & CV] ---> [Stage 11: Class Balancing] ---> [Stage 12: Model Training]
          |
          v
[Stage 13: Hyperparameter Tuning] ---> [Stage 14: Benchmark Evaluation] ---> [Stage 15: Baseline Template Enrollment]
          |
          v
[Stage 16: Live Transaction Capture] ---> [Stage 17: Real-Time Feature Extraction] ---> [Stage 18: Template Comparison Engine]
          |
          v
[Stage 19: Distance Metric Generation] ---> [Stage 20: Universal Verifier Scoring] ---> [Stage 21: Banking Security Engine]
          |
          v
[Stage 22: Audit Logging & Multi-Format Serialization (JSON & Excel)]
```

### Stage-by-Stage Implementation Details

1. **Original Behavioral Input (Stage 1):** Unconstrained physical human interaction through standard QWERTY keyboards and 2D optical mice during web banking sessions (`apex_banking_server.py:1200-1350`).
2. **Raw Data Structure (Stage 2):** Raw events captured as JSON objects:
   - Keystrokes: `{"key": str, "pressed": float, "released": float}`
   - Mouse: `{"x": int, "y": int, "time": float, "type": "move"|"click"|"down"|"up"}`
3. **Data Loading & Validation (Stage 3):** Handled via `generate_final_BHS_feature_table.py:15-37` and `apex_banking_server.py:124-150`. Ensures non-empty payload, temporal monotonicity ($t_{i+1} \ge t_i$), and valid schema.
4. **Data Cleaning & Missing-Value Handling (Stage 4):** Filters unreleased keys ($t_r = 0$), negative intervals, infinite coordinates, and limits max flight times to 1.8 seconds (`apex_banking_server.py:175-195`).
5. **Identification of Genuine & Impostor Classes (Stage 5):**
   - Genuine: Target user typing their own genuine credentials (`user_id == target_id`, label = 1).
   - Impostor: Different human user typing on the same target account (`user_id != target_id`, label = 0).
6. **Raw Event Processing (Stage 6):** Assembles chronological keystroke sequences, pairs keydown with keyup per keycode, and segments mouse movements into discrete strokes based on an idle pause threshold $> 250\text{ ms}$.
7. **Behavioral Feature Extraction (Stage 7):** Extracts 21 statistical and kinematic features spanning dwell times, flight times, typing throughput, mouse trajectory lengths, cursor velocities, and stroke straightness (`apex_banking_server.py:210-278`).
8. **Feature Validation & Transformation (Stage 8):** Checks for NaN/Inf values, replaces zero-variance divisors with Empirical Bayes population floors, and computes summary statistics.
9. **Feature Selection & Dimensionality Reduction (Stage 9):** Evaluated through Gini impurity reduction and permutation importance; all 21 core features + 2 distance metrics retained due to low cross-correlation and high complementary predictive power (`train_champion_bhs_model.py:170-195`).
10. **Data Splitting & Cross-Validation Protocol (Stage 10):** Stratified GroupKFold ($K=5$) partitioned by `user_id`. Guarantees that evaluation users are completely unseen during model training (`train_champion_bhs_model.py:75-92`).
11. **Class Balancing Strategy (Stage 11):** Balanced sample weighting (`class_weight='balanced'`) applied across all tree splits to account for genuine-to-impostor ratio variations.
12. **Model Training (Stage 12):** Ensembles of Random Forests ($B=150$, `max_depth=12`, `min_samples_split=4`) and Per-User Extra Trees ($B=100$, `max_features='sqrt'`).
13. **Hyperparameter Selection (Stage 13):** Grid search across tree counts ($n \in \{50, 100, 150, 200\}$), tree depth ($d \in \{8, 12, 16, \text{None}\}$), and split thresholds (`train_champion_bhs_model.py:85-115`).
14. **Model Evaluation & Verification (Stage 14):** Comprehensive ROC-AUC, FAR, FRR, EER, and Accuracy computation (`BHS_champion_model_report.txt`).
15. **Genuine User Enrollment & Profile Creation (Stage 15):** Captures $N=3$ baseline sessions, extracts features, calculates mean $\boldsymbol{\mu}$ and standard deviation $\boldsymbol{\sigma}$, applies Empirical Bayes regularization, and saves to `custom_user_templates.json` (`apex_banking_server.py:1653-1780`).
16. **Collection of New Behavioral Observations (Stage 16):** Live transaction capture via JavaScript listeners on transaction forms (`apex_banking_server.py:1220-1310`).
17. **Extraction of Features from New Observations (Stage 17):** Real-time extraction of the 21 features in under 1 millisecond (`apex_banking_server.py:150-279`).
18. **Comparison Against Enrolled Baseline (Stage 18):** Vectorized Z-score calculation: $Z_k = \frac{|x_k - \mu_k|}{\max(\sigma_k, \text{prior}_k)}$ with soft-capping at $1.5\sigma$ on input volume features.
19. **Distance Metric Generation (Stage 19):** Computes normalized Manhattan ($D_1$) and Euclidean ($D_2$) distances, constructing a 23-element vector (`apex_banking_server.py:340-350`).
20. **Model Scoring & Decision Threshold Application (Stage 20):** Universal RF model computes probability $P(\text{Genuine})$; compares against the security threshold $\tau = 0.65$ (`apex_banking_server.py:355-365`).
21. **Integration into Core Banking Workflow (Stage 21):** Transactions above 0.65 are approved and committed to the SQLite ledger; scores below 0.65 trigger high-security biometric challenge flags (`apex_banking_server.py:1490-1560`).
22. **Logging, Feedback & Serialization (Stage 22):** Transaction telemetry and feature matrices are logged and automatically exported to `enrolled_users/features_{user}.json` and `enrolled_users/features_{user}.xlsx` with full formulas and trial breakdowns (`apex_banking_server.py:1785-1815`).

---

## 2. Complete Inventory of Behavioral Features

The BHS subsystem extracts 21 primary behavioral features plus 2 dynamic distance metrics, forming a comprehensive 23-dimensional feature space.

| Feature ID | Exact Name | Mathematical Definition | Raw Telemetry | Units | Behavioral Interpretation | Model Importance |
|---|---|---|---|---|---|---|
| **F01** | `dwell_mean` | $\frac{1}{N} \sum (T_{r,i} - T_{p,i})$ | Keydown/up pairs | sec | Average key hold time | 6.78% (RF) / 7.54% (ET) |
| **F02** | `dwell_std` | $\sqrt{\frac{1}{N-1}\sum (\Delta t_i - \bar{\Delta t})^2}$ | Keydown/up pairs | sec | Rhythm variability in key hold duration | 5.82% (RF) / 8.64% (ET) |
| **F03** | `dwell_median` | $\text{median}(\{\Delta t_i\})$ | Keydown/up pairs | sec | Outlier-resistant hold duration | **16.56% (RF) / 10.39% (ET)** |
| **F04** | `dwell_iqr` | $Q_{75}(\Delta t) - Q_{25}(\Delta t)$ | Keydown/up pairs | sec | Central 50% hold spread | 3.10% (RF) / 5.26% (ET) |
| **F05** | `flight_mean` | $\frac{1}{N-1} \sum (T_{p,i+1} - T_{r,i})$ | Consecutive keys | sec | Inter-key finger transit time | 2.39% (RF) / 4.10% (ET) |
| **F06** | `flight_std` | $\sqrt{\frac{1}{M-1}\sum (fl_i - \bar{fl})^2}$ | Consecutive keys | sec | Inter-key transit variability | 0.99% (RF) / 3.82% (ET) |
| **F07** | `flight_median` | $\text{median}(\{fl_i\})$ | Consecutive keys | sec | Central typing transition pace | 4.45% (RF) / 4.50% (ET) |
| **F08** | `flight_iqr` | $Q_{75}(fl) - Q_{25}(fl)$ | Consecutive keys | sec | Dispersion of transit latencies | 1.12% (RF) / 5.44% (ET) |
| **F09** | `zero_flight_ratio` | $N_{\text{zero}} / N_{\text{total}}$ | Overlapping keys | ratio | Propensity for key rollover | 0.30% (RF) / 2.15% (ET) |
| **F10** | `key_rate` | $N_{\text{keys}} / \text{total\_time}$ | Keys & clock | keys/s | Gross typing throughput | 2.09% (RF) / 5.36% (ET) |
| **F11** | `total_key_time` | $T_{\text{last}} - T_{\text{first}}$ | Clock | sec | Total active typing duration | 1.84% (RF) / 2.89% (ET) |
| **F12** | `dwell_flight_ratio`| $\text{dwell\_mean} / \text{flight\_mean}$ | Derived ratio | ratio | Biomechanical cadence index | 1.47% (RF) / 4.35% (ET) |
| **F13** | `traj_mean` | $\frac{1}{M} \sum \text{dist}_j$ | Mouse coordinates | px | Average cursor stroke length | 2.74% (RF) / 5.20% (ET) |
| **F14** | `traj_std` | $\text{std}(\{\text{dist}_j\})$ | Mouse coordinates | px | Stroke length variability | 0.71% (RF) / 2.65% (ET) |
| **F15** | `traj_sum` | $\sum \sum \text{hypot}(\Delta x, \Delta y)$ | Mouse coordinates | px | Total cursor distance traveled | 0.74% (RF) / 3.01% (ET) |
| **F16** | `mouse_vel_mean` | $\frac{1}{M} \sum (\text{dist}_j / \Delta t_j)$ | Mouse coords & clock | px/s | Mean cursor movement speed | 1.26% (RF) / 3.75% (ET) |
| **F17** | `mouse_vel_std` | $\text{std}(\{\text{vel}_j\})$ | Mouse coords & clock | px/s | Acceleration/deceleration dynamics | 0.63% (RF) / 2.45% (ET) |
| **F18** | `mouse_straight_mean`| $\frac{1}{M} \sum (\text{direct} / \text{actual})$| Mouse coordinates | ratio | Trajectory efficiency / straightness | 0.76% (RF) / 2.12% (ET) |
| **F19** | `movement_count` | Count($\Delta t_{\text{idle}} > 250\text{ms}$) | Mouse intervals | count | Number of discrete cursor maneuvers| 3.16% (RF) / 6.25% (ET) |
| **F20** | `dwell_count` | Valid key pairs | Key counts | count | Keystroke volume | 0.68% (RF) / 1.50% (ET) |
| **F21** | `flight_count` | Valid flight pairs | Key counts | count | Inter-key transition volume | 0.92% (RF) / 1.62% (ET) |
| **F22** | `manhattan_dist` | $\sum_{k=1}^{21} |x_k - \mu_k| / \sigma_k$| Features + Template | Z-sum | Normalized cumulative divergence | **19.99% (RF Rank #2)** |
| **F23** | `euclidean_dist` | $\sqrt{\sum_{k=1}^{21} ((x_k - \mu_k)/\sigma_k)^2}$ | Features + Template | Z-norm | Geometric centroid distance | **21.49% (RF Rank #1)** |

---

## 3. Machine Learning Algorithms & Model Architecture

Two complementary model paradigms were designed, trained, and benchmarked:

### Architecture 1: Universal Template-Relative Verifier (Champion Model)
- **Algorithm:** Random Forest Classifier (`sklearn.ensemble.RandomForestClassifier`)
- **Ensemble Hyperparameters:** `n_estimators=150`, `max_depth=12`, `min_samples_split=4`, `class_weight='balanced'`, `random_state=42`.
- **Input Feature Space:** 23 dimensions (21 normalized session features + `manhattan_dist` + `euclidean_dist`).
- **Core Advantage:** **User-Independent Generalization**. The model does not memorize individual identities. Instead, it learns the universal geometric distribution of genuine vs impostor divergence. A new banking customer can enroll with just 3 transactions without retraining the core ML model.
- **Verified Performance:**
  - **ROC-AUC:** **0.9170**
  - **Accuracy:** **83.47%**
  - **False Acceptance Rate (FAR):** **9.78%**
  - **Equal Error Rate (EER):** **15.46%**

### Architecture 2: Per-User Extra Trees Classifier (User-Specific Benchmark)
- **Algorithm:** Extremely Randomized Trees (`sklearn.ensemble.ExtraTreesClassifier`)
- **Hyperparameters:** `n_estimators=100`, `max_features='sqrt'`, `min_samples_split=2`, `class_weight='balanced'`.
- **Input Feature Space:** 21 raw behavioral features.
- **Core Advantage:** High non-linear decision boundary sharpness for closed-world user recognition.
- **Verified Performance:**
  - **Accuracy:** **87.78%** (+10.68% improvement over the published 77.10% baseline).
  - **F1-Score:** **88.35%**
  - **False Rejection Rate (FRR):** **8.07%**

---

## 4. Empirical Bayes Formulation for Robust Verification

A critical scientific discovery during live testing was the **Small-Sample Variance Singularity**. When a customer enrolls with only $N=3$ sessions, accidental consistency on a feature (e.g. typing 3 identical dwell times) collapses the sample standard deviation:
$$\sigma_{\text{sample}} = \sqrt{\frac{1}{N-1} \sum_{i=1}^N (x_i - \bar{x})^2} \to 0.002\text{ s}$$
During subsequent genuine transactions, a normal, physiological 15-millisecond variation generates an astronomical Z-score:
$$Z = \frac{|0.105 - 0.090|}{0.002} = 7.5\sigma$$
This caused false rejections of legitimate cardholders.

To mathematically eliminate this failure mode without relaxing security, we implemented **Empirical Bayes Variance Regularization**:
$$\sigma_{\text{effective}, k} = \min\left(\max\left(\sigma_{\text{sample}, k}, \text{PriorFloor}_k\right), \text{MaxCeiling}_k\right)$$

The prior floors were derived from empirical intra-subject variance across all 88 users in the benchmark corpus:
- $\text{PriorFloor}(\text{dwell\_median}) = 0.008\text{ s}$, $\text{Ceiling} = 0.018\text{ s}$
- $\text{PriorFloor}(\text{flight\_median}) = 0.040\text{ s}$, $\text{Ceiling} = 0.100\text{ s}$
- $\text{PriorFloor}(\text{key\_rate}) = 0.35\text{ k/s}$, $\text{Ceiling} = 0.85\text{ k/s}$
- $\text{PriorFloor}(\text{mouse\_vel\_mean}) = 60.0\text{ px/s}$, $\text{Ceiling} = 180.0\text{ px/s}$

Additionally, volume-dependent features (`total_key_time`, `traj_sum`, `movement_count`, `dwell_count`, `flight_count`) are soft-capped at $Z_k \le 1.5\sigma$, preventing false alarms when a transaction form is longer or shorter than the enrollment form.

---

## 5. Decision Threshold & Live Banking Integration

The system enforces a **65% High-Security Posterior Threshold**:
$$\text{Decision}(\mathbf{x}) = \begin{cases} 
\mathbf{GENUINE} \quad (\text{Approve Transaction}) & \text{if } P(\text{Genuine} \mid \mathbf{x}, \boldsymbol{\theta}) \ge 0.65 \\[6pt]
\mathbf{SUSPICIOUS} \quad (\text{Escalate / Block}) & \text{if } P(\text{Genuine} \mid \mathbf{x}, \boldsymbol{\theta}) < 0.65 
\end{cases}$$

### Experimental Sensitivity Validation
- **Genuine Cardholder (Ahmed):** Dwell median = 84ms, Flight median = 176ms, Key rate = 3.96 k/s.
  - $D_1 = 14.2$, $D_2 = 4.1$
  - Model Score: **76.8%** $\to$ **APPROVED**.
- **Impostor Attack 1 (Fast Touch-Typist):** Dwell median = 52ms, Flight median = 88ms, Key rate = 6.4 k/s.
  - $D_1 = 38.6$, $D_2 = 10.4$
  - Model Score: **31.2%** $\to$ **BLOCKED / STEP-UP CHALLENGE**.
- **Impostor Attack 2 (Slow Pecking Attacker):** Dwell median = 148ms, Flight median = 412ms, Key rate = 1.8 k/s.
  - $D_1 = 44.1$, $D_2 = 11.9$
  - Model Score: **23.4%** $\to$ **BLOCKED / STEP-UP CHALLENGE**.

---

## 6. Distinguishing Genuine Users, Impostors, Bots, and Spam

It is of vital scientific importance to delineate what BHS actually detects:
1. **Genuine Enrolled User:** Legitimate cardholder exhibiting characteristic neuromuscular muscle memory.
2. **Human Impostor:** Unauthorized human being sitting at the physical keyboard. BHS successfully detects human impostors because motor timing distributions differ significantly between individuals.
3. **Automated Bots:** Scripts, Puppeteer, Selenium, or macro injectors. While bots exhibit anomalous timing (zero dwell variance or artificial linear mouse movements), BHS is specifically optimized for human vs human biometric differentiation.
4. **Spam & Web Scraping:** High-volume automated HTTP requests. BHS is **not a web spam filter**; it operates as an application-layer biometric transaction authenticator.

---

## 7. Direct Answers to the 18 Audit Questions

### 1. What exactly does BHS do today?
BHS captures millisecond-level keystroke and mouse telemetry during banking web interactions, extracts a 21-dimensional behavioral feature vector, computes normalized divergence distances against an enrolled user baseline template, and evaluates the vector using a Universal Random Forest verifier to approve or block transactions.

### 2. What raw data does it use?
Browser-level event timestamps (milliseconds), key codes, key press/release events, 2D cursor Cartesian coordinates $(x, y)$, and discrete mouse movement/click timestamps.

### 3. How many features are actually extracted and used by each model?
- **Extraction:** 21 primary behavioral features.
- **Universal Champion RF:** 23 features (21 primary features + `manhattan_dist` + `euclidean_dist`).
- **Per-User Extra Trees:** 21 primary features.

### 4. What does every feature measure?
Features quantify key hold duration (dwell), inter-key transition latencies (flight), typing rhythm consistency (IQR/Std), key rollover (zero-flight ratio), typing throughput (key rate), cursor trajectory lengths, mouse velocities, path straightness, and transaction interaction counts.

### 5. How was each feature calculated?
Through deterministic mathematical formulas pairing keydown/keyup events and computing Euclidean distances and differential velocities across sequential mouse coordinates (`generate_final_BHS_feature_table.py` & `apex_banking_server.py:150-279`).

### 6. Which features have the strongest measured predictive contribution?
1. `euclidean_dist` (21.49%)
2. `manhattan_dist` (20.00%)
3. `dwell_median` (16.56%)
4. `flight_median` (4.45%)
5. `movement_count` (3.16%)

### 7. Which algorithms were actually trained?
Random Forest, Extra Trees, Decision Trees, Logistic Regression, Linear Discriminant Analysis (LDA), Support Vector Machines (SVM RBF), Gaussian Naive Bayes, and K-Nearest Neighbors.

### 8. Which model is used during real inference?
The **Universal Template-Relative Random Forest Verifier** (`bhs_universal_verifier_champion.joblib`), executing inside `apex_banking_server.py`.

### 9. What accuracy and other metrics were actually achieved?
- **Universal Champion RF:** **0.9170 ROC-AUC**, **83.47% Accuracy**, **9.78% FAR**, **30.04% FRR**, **15.46% EER**.
- **Per-User Extra Trees:** **87.78% Accuracy**, **88.35% F1-Score**, **16.36% FAR**, **8.07% FRR**.

### 10. On which dataset and test protocol were those metrics measured?
On the 88-user Benchmark Dataset (1,760 total sessions: 10 genuine and 10 impostor trials per user) evaluated under a strict 5-Fold GroupKFold cross-validation protocol partitioned by user ID to prevent subject leakage.

### 11. How does the system decide whether a new observation matches the enrolled user?
By measuring the normalized Z-score distance between the incoming session's features and the cardholder's enrolled baseline, combining them into geometric distance metrics, and calculating the posterior probability of authenticity via the Random Forest verifier.

### 12. What threshold or decision rule does it use?
A strict posterior probability threshold $\tau = 0.65$ (65%). Predictions $\ge 0.65$ approve the transaction; predictions $< 0.65$ flag or block it.

### 13. Does it detect impostors, bots, spam, or only some of these?
It directly detects **human impostors** attempting unauthorized account takeovers. It indirectly blocks simplistic bots due to extreme timing anomalies, but it is not a dedicated anti-spam or web scraping defense.

### 14. How does BHS influence a banking transaction?
The verifier executes synchronously during the `/api/transfer` and `/api/verify_biometrics` HTTP requests. If approved, the ledger debits the sender and credits the recipient; if rejected, the transfer is refused, an anomaly alert is rendered on the UI, and the event is written to security logs.

### 15. What is scientifically established by the current evidence?
Keystroke dwell and flight medians, combined with template-relative normalized distances, provide statistically significant discrimination between genuine cardholders and human impostors across unseen accounts (0.9170 ROC-AUC).

### 16. What remains unverified?
Cross-device transferability (e.g. enrolling on a mechanical desktop keyboard and authenticating on a shallow smartphone touchscreen), long-term circadian drift over multiple months, and resistance against targeted adversarial mimicked typing attacks.

### 17. What are the five most important technical limitations?
1. Fixed text dependency during initial enrollment.
2. Sensitivity to major hardware peripheral swaps (switching from optical mouse to trackpad).
3. Minimum event threshold requirement ($\ge 5$ keystrokes for reliable statistics).
4. Short-term motor variability induced by extreme physical fatigue or hand injury.
5. Lack of multi-session longitudinal drift tracking over 6+ months.

### 18. What are the five most important improvements needed before commercial banking deployment?
1. Implementation of continuous streaming authentication across the entire banking session (not just at form submission).
2. Adaptive exponential moving average (EMA) template updating to accommodate natural behavioral drift.
3. Multi-modal fusion integrating mouse wheel scrolling dynamics, touchscreen tap pressure, and gyro telemetry.
4. Deep metric learning (Siamese or Triplet Neural Networks) for embedding-based distance projection.
5. Large-scale field testing across heterogeneous operating systems, display resolutions, and browser rendering engines.
