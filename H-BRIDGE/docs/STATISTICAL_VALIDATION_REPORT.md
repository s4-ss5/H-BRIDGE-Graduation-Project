# H-BRIDGE — Statistical Validation Report
## Weighted Welford Precision, Diagonal RMS Noise Simulations & Clopper-Pearson Confidence Bounds
### Document Reference: HBRIDGE-STAT-RPT-v1.0.0

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Audit Phase** | Phase 0A: Independent Architecture & Plan Validation / Remediation |
| **Document Version** | 1.0.0 (Authoritative Canonical Master) |
| **Date** | 2026-11-17 |
| **Auditing Body** | Independent Senior Engineering Team |
| **Validation Tools** | Python 3.12 / NumPy / SciPy / `scratch/verify_math.py` |
| **Target Statistical Models**| Weighted Welford, Diagonal Standardized RMS, Binomial Clopper-Pearson |

---

## 1. Weighted Welford Accumulator Numerical Validation

### 1.1 Methodology
Numerical validation was executed comparing online sequential weighted Welford accumulation against a two-pass batch calculation across $N=50$ synthetic feature observations drawn from $\mathcal{N}(10.0, 2.5^2)$ with unequal reliability weights $w_i \in [0.5, 2.0]$.

### 1.2 Mathematical Formulation
$$W = \sum_{j=1}^m w_j, \quad W_2 = \sum_{j=1}^m w_j^2, \quad \mu_w = \frac{\sum w_j x_j}{W}, \quad M_{2,w} = \sum_{j=1}^m w_j (x_j - \mu_w)^2$$
$$s_w^2 = \frac{M_{2,w}}{W - \frac{W_2}{W}}, \quad n_{\text{eff}} = \frac{W^2}{W_2}$$

### 1.3 Results
- Total Weight ($W$): Online = `61.1678089823`, Batch = `61.1678089823`, Delta = **$7.11 \times 10^{-15}$**
- Weighted Mean ($\mu_w$): Online = `9.4068760738`, Batch = `9.4068760738`, Delta = **$0.00$**
- Second Moment ($M_{2,w}$): Online = `336.7136797504`, Batch = `336.7136797504`, Delta = **$1.71 \times 10^{-13}$**
- Unbiased Variance ($s_w^2$): Online = `5.6324617055`, Batch = `5.6324617055`, Delta = **$3.55 \times 10^{-15}$**

### 1.4 Parallel Block Merge Equivalence
Observations were split into two chunks ($A$ of 25, $B$ of 25) and merged via parallel merge equations:
- Delta $W$: **$0.00$**
- Delta $\mu_w$: **$0.00$**
- Delta $M_{2,w}$: **$5.68 \times 10^{-14}$**
- Delta $s_w^2$: **$8.88 \times 10^{-16}$**
- **Conclusion**: The weighted Welford formulation is exact, numerically stable, and suitable for parallel accumulation.

---

## 2. Diagonal Standardized RMS Drift Simulation

### 2.1 Methodology
Monte Carlo simulation ($10,000$ iterations) was executed under pure null-hypothesis Gaussian sampling noise with $d=27$ features and sample size $n=30$:
$$D_{\text{RMS}} = \sqrt{\frac{1}{d} \sum_{i=1}^d \left(\frac{\mu_{\text{prop},i} - \mu_{\text{base},i}}{\sigma_{\text{base},i}}\right)^2}$$

### 2.2 Results
- Expected Distance under Pure Noise: **$E[D_{\text{RMS}}] = 0.1808$**
- 99th Percentile Noise Displacement: **$D_{\text{RMS, p99}} = 0.2407$**
- Maximum Observed Noise Displacement: **$0.2814$**
- **False Rejection Rate at Threshold $0.40$**: **$0.00\%$** (0 out of 10,000 runs)

### 2.3 Mathematical Justification over Unscaled Euclidean Distance
Under unscaled Euclidean distance ($D = \sqrt{\sum (\dots)^2}$), the expected value would be $E[D] = \sqrt{27} \times 0.1808 \approx 0.94$, which would falsely reject 100% of legitimate candidate proposals. Dividing by $\sqrt{d}$ normalizes dimensional scaling, keeping expected noise constant regardless of feature count.

---

## 3. Binomial Clopper-Pearson Exact Confidence Bounds

### 3.1 Exact Formula for $k=0$ False Accepts
For $k=0$ observed false acceptances in $N$ independent Bernoulli trials at significance level $\alpha = 0.05$ (95% confidence one-sided upper bound):
$$p_{\text{upper}} = 1 - \alpha^{1/N} = 1 - 0.05^{1/N}$$

### 3.2 Calculated Bounds
```
+-----------------------------------+-----------------------------------+-----------------------------------+
| Trial Sample Size (N)             | 95% One-Sided Upper Bound (FAR)   | Operational Implication           |
+-----------------------------------+-----------------------------------+-----------------------------------+
| N = 88 (Academic BHS Cohort)      | 3.3469% (0.033469)                | Preliminary academic proof only   |
| N = 300 (Pilot Expansion)         | 0.9936% (0.009936)                | Pilot staging boundary            |
| N = 1,000 (Multi-Site Pilot)      | 0.2991% (0.002991)                | Intermediate enterprise benchmark |
| N = 3,000 (Prospective Target)    | 0.0998% (0.000998)                | Validates commercial <= 0.10% FAR |
+-----------------------------------+-----------------------------------+-----------------------------------+
```
- **Conclusion**: The current graduation dataset ($N=88$) mathematically cannot prove a commercial FAR of $0.10\%$. Commercial certification requires the prospective longitudinal campaign (`EXT-STAT-01`) with $N \ge 3,000$ independent trials.

---
*End of Statistical Validation Report (HBRIDGE-STAT-RPT-v1.0.0)*
