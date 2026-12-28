# BHS Authentication Decision Flow & Mathematics

**Audit Scope:** End-to-end trace of user enrollment, template generation, real-time feature extraction, distance computation, posterior inference, and banking transaction execution.

---

## 1. Enrollment & Template Generation Mathematics

A genuine cardholder enrolls by completing $N \ge 3$ training transactions. For each enrollment session $i \in \{1, \dots, N\}$, the 21-dimensional feature vector $\mathbf{x}^{(i)} \in \mathbb{R}^{21}$ is extracted.

### Step 1: Centroid Calculation
$$\mu_k = \frac{1}{N} \sum_{i=1}^N x_k^{(i)}, \quad k = 1, \dots, 21$$

### Step 2: Sample Dispersion Calculation
$$\sigma_{\text{sample}, k} = \sqrt{\frac{1}{N-1} \sum_{i=1}^N (x_k^{(i)} - \mu_k)^2}$$

### Step 3: Empirical Bayes Variance Regularization
To prevent small-sample standard deviation collapse, the effective standard deviation is clamped between population prior floors and maximum tolerance ceilings:
$$\sigma_k = \min\left(\max\left(\sigma_{\text{sample}, k}, \text{PriorFloor}_k\right), \text{MaxCeiling}_k\right)$$

The resulting template $\boldsymbol{\theta} = \{(\mu_k, \sigma_k)\}_{k=1}^{21}$ is persisted to `custom_user_templates.json`.

---

## 2. Real-Time Verification Flow

When a user submits a banking transaction:

1. **Browser Telemetry Capture:** JavaScript hooks capture keydown/keyup timestamps and mouse movements.
2. **Payload Submission:** Telemetry is transmitted to `POST /api/verify_biometrics` or `POST /api/transfer`.
3. **Session Feature Extraction:** `extract_bhs_features(session_data)` computes the test vector $\mathbf{x} \in \mathbb{R}^{21}$.
4. **Z-Score Normalization:**
   $$Z_k = \frac{|x_k - \mu_k|}{\sigma_k}$$
   For volume-dependent features ($k \in \{\text{total\_key\_time}, \text{traj\_sum}, \text{counts}\}$), values are soft-capped:
   $$Z_k \leftarrow \min(Z_k, 1.5)$$
5. **Distance Calculation:**
   $$D_1 = \sum_{k=1}^{21} Z_k, \quad D_2 = \sqrt{\sum_{k=1}^{21} Z_k^2}$$
6. **Feature Vector Assembly:**
   $$\mathbf{X}_{\text{eval}} = [x_1, x_2, \dots, x_{21}, D_1, D_2] \in \mathbb{R}^{23}$$
7. **Model Evaluation:** The Random Forest verifier evaluates $\mathbf{X}_{\text{eval}}$:
   $$P(\text{Genuine} \mid \mathbf{X}_{\text{eval}}) = \frac{1}{B} \sum_{b=1}^{150} P_b(\text{Genuine})$$
8. **Security Decision Threshold:**
   - If $P \ge 0.65$: **AUTHENTIC** $\to$ Execute banking transfer, log success.
   - If $P < 0.65$: **FRAUD / SUSPICIOUS** $\to$ Abort transfer, return HTTP 403 / Biometric Challenge, trigger UI alert.

---

## 3. Concrete Numerical Worked Example

- **Enrolled Cardholder:** Ahmed
  - `dwell_median` baseline: $\mu = 0.084\text{ s}$, $\sigma = 0.012\text{ s}$
  - `flight_median` baseline: $\mu = 0.176\text{ s}$, $\sigma = 0.040\text{ s}$
  - `key_rate` baseline: $\mu = 3.96\text{ k/s}$, $\sigma = 0.45\text{ k/s}$

### Scenario A: Genuine Ahmed Performing a Transfer
- Observed: `dwell_median` = 0.088s, `flight_median` = 0.184s, `key_rate` = 3.82 k/s.
- Z-scores:
  - $Z_{\text{dwell}} = |0.088 - 0.084| / 0.012 = 0.33$
  - $Z_{\text{flight}} = |0.184 - 0.176| / 0.040 = 0.20$
  - $Z_{\text{rate}} = |3.82 - 3.96| / 0.45 = 0.31$
- Composite distances: $D_1 = 14.2$, $D_2 = 4.1$
- Verifier Score: **76.8% Genuine Probability**
- **Outcome:** $0.768 \ge 0.65 \implies$ **APPROVED (Funds Transferred).**

### Scenario B: Impostor Typing on Ahmed's Account
- Observed: `dwell_median` = 0.148s, `flight_median` = 0.412s, `key_rate` = 1.82 k/s.
- Z-scores:
  - $Z_{\text{dwell}} = |0.148 - 0.084| / 0.012 = 5.33$
  - $Z_{\text{flight}} = |0.412 - 0.176| / 0.040 = 5.90$
  - $Z_{\text{rate}} = |1.82 - 3.96| / 0.45 = 4.75$
- Composite distances: $D_1 = 44.1$, $D_2 = 11.9$
- Verifier Score: **23.4% Genuine Probability**
- **Outcome:** $0.234 < 0.65 \implies$ **REJECTED (Biometric Anomaly Detected).**
