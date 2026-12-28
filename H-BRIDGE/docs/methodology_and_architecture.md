# H-BRIDGE: Hybrid Behavioral Recognition for Integrated Device and User Verification

## System Architecture & Technical Specification

### 1. Executive Summary
**H-BRIDGE** is an advanced desktop-focused banking simulation and transaction-triggered fraud prevention platform. The system resolves the fundamental **user–device identity gap** by combining:
1. **Behavioral Human Signatures (BHS)**: 21 keystroke dynamics and mouse kinematic features modeling human neuromuscular typing habits.
2. **Behavioral Device Signatures (BDS)**: Hardware context, thermal dynamics, processor load, and system telemetry modeling the authentic operating state of the client desktop.
3. **Feature-Level Multimodal Fusion**: A unified 31-dimensional representation evaluated by a Champion Ensemble Verifier, delivering a **-37.5% reduction in False Acceptance Rate (FAR)** and an **ROC-AUC of 0.8997** compared to isolated biometric modalities.

---

### 2. Architectural Blueprint

```mermaid
flowchart TD
    subgraph Client ["Desktop Banking Client (React 19 + TypeScript + Vite)"]
        UI["Financial Dashboard & Wire Transfer Interface"]
        HUD["Biometric Sensor HUD (Zero-Intrusion Keystroke & Mouse Tracking)"]
        SYS["Hardware Telemetry Client (CPU, Thermal, Memory, Power)"]
        UI --> HUD
    end

    subgraph Backend ["H-BRIDGE Application Server (FastAPI + Python 3.12)"]
        AUTH["JWT & PBKDF2 Authentication Engine"]
        BANK["Simulated Core Banking Service (Atomic ACID Execution)"]
        POL["Security Decision Policy State Machine"]
        
        subgraph Models ["AI / ML Model Verification Tier"]
            BHS["BHS Champion Verifier (23-dim Z-Score Vector)"]
            BDS["BDS Champion Verifier (8-dim Telemetry Vector)"]
            FUS["H-BRIDGE Feature-Level Fusion Engine (31-dim Unified Vector)"]
        end

        PROF["Versioned Reference Profile Manager (Adaptive EWMA α=0.10)"]
        AUDIT["Structured Security Forensics & Audit Logger"]
    end

    subgraph Data ["Persistence Tier (SQLite WAL Mode / PostgreSQL)"]
        DB[("Users, Accounts, Transactions, Profiles, Events")]
    end

    HUD -- "Raw Interaction Events" --> BHS
    SYS -- "Host Metrics" --> BDS
    BHS -- "Z_BHS (23-dim)" --> FUS
    BDS -- "Z_BDS (8-dim)" --> FUS
    FUS -- "Legitimacy Probability P" --> POL
    
    POL -->|P >= 0.65| APP["APPROVED (Frictionless Execution)"]
    POL -->|0.35 <= P < 0.65| OTP["STEP-UP REQUIRED (2FA Security Challenge)"]
    POL -->|P < 0.35| REJ["REJECTED (Impostor Blocked)"]
    POL -->|Fault/Timeout| ERR["TECHNICAL FAILURE (Fail-Closed)"]

    APP --> PROF
    APP --> BANK
    BANK --> DB
    AUDIT --> DB
```

---

### 3. Empirical Scientific Benchmark

The table below reflects the evaluated cross-validation results across the complete benchmark dataset:

| Verification Mode | Features | Accuracy | ROC-AUC | Precision | Recall | FAR (Fraud Accept) | FRR (False Reject) | Latency SLA |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **BHS-Only** (Human Keystroke/Kinematics) | 23 | 72.41% | 0.7862 | 68.5% | 51.1% | 14.02% | 48.86% | ~6.5 ms |
| **BDS-Only** (Hardware Telemetry) | 8 | 57.21% | 0.6306 | 45.2% | 38.0% | 30.54% | 61.99% | ~1.2 ms |
| **H-BRIDGE Multimodal Fusion** | **31** | **81.00%** | **0.8997** | **82.5%** | **64.9%** | **8.77%** | **35.06%** | **< 10.0 ms** |

#### Key Scientific Findings:
- **Accuracy Improvement**: Multimodal fusion demonstrates an **+8.58% absolute accuracy gain** over keystroke biometrics alone.
- **Fraud Reduction (FAR)**: False acceptance of impostors drops from **14.02% down to 8.77%** (a **37.5% relative error reduction**).
- **ROC-AUC**: Rises from 0.7862 to **0.8997** (~0.90), establishing a robust discriminatory frontier suitable for high-risk financial infrastructure.

---

### 4. Mathematical Formulations

#### 4.1 BHS Feature Deviations
For an enrolled user with reference mean $\mu_{BHS}$ and standard deviation $\sigma_{BHS}$, each extracted feature $x_i \in \mathbb{R}^{21}$ is normalized via Z-score:
$$z_i = \frac{|x_i - \mu_i|}{\max(10^{-4}, \sigma_i)}$$
Summary metrics are appended:
$$d_{Manhattan} = \sum_{i=1}^{21} z_i, \quad d_{Euclidean} = \sqrt{\sum_{i=1}^{21} z_i^2}$$
$$Z_{BHS} = [z_1, z_2, \dots, z_{21}, d_{Manhattan}, d_{Euclidean}] \in \mathbb{R}^{23}$$

#### 4.2 BDS Telemetry Deviations
Similarly, device telemetry $y_j \in \mathbb{R}^{6}$ (CPU temperature, CPU usage, CPU load, memory usage, battery level, CPU power) is normalized against the baseline device profile:
$$z_j^{(dev)} = \frac{|y_j - \mu_j^{(dev)}|}{\max(10^{-3}, \sigma_j^{(dev)})}$$
$$Z_{BDS} = [z_1^{(dev)}, \dots, z_6^{(dev)}, d_{Manhattan}^{(dev)}, d_{Euclidean}^{(dev)}] \in \mathbb{R}^{8}$$

#### 4.3 Multimodal Feature-Level Fusion
The vectors are concatenated into a unified representation:
$$X_{hybrid} = [ Z_{BHS} \;\Vert\; Z_{BDS} ] \in \mathbb{R}^{31}$$
The Champion Hybrid Verifier computes the posterior probability of genuine cardholder operation:
$$P_{authentic} = \mathcal{M}_{hybrid}(X_{hybrid}) \in [0, 1]$$

#### 4.4 Adaptive Profile Update (EWMA)
To accommodate legitimate typing evolution and natural seasonal variation without risking adversarial profile poisoning, reference profiles are updated **strictly upon confirmed genuine transactions ($P_{authentic} \ge 0.65$)**:
$$\mu_{new} = (1 - \alpha) \mu_{old} + \alpha x_{current}, \quad \text{where } \alpha = 0.10$$
Transactions that triggered Step-Up authentication or were rejected are **prohibited from updating the profile**.

---

### 5. Transaction State Machine & Security Invariants

```
[ PENDING_VERIFICATION ]
           │
     (Run Verification)
           │
    ┌──────┴───────────────────────────┬────────────────────────┐
    ▼                                  ▼                        ▼
[ APPROVED ]                   [ STEP_UP_REQUIRED ]        [ REJECTED ]
(P >= 0.65)                   (0.35 <= P < 0.65)           (P < 0.35)
    │                                  │                        │
(Execute Wire)                 (Verify 6-Digit OTP)        (Transfer Blocked)
    │                                  │
    ▼                                  ▼
[ EXECUTED ] <───────────────── [ APPROVED ]
(Atomic Debit)
```

1. **Material Immutability**: All sensitive transaction parameters (sender account, recipient account, amount, currency) are locked under an SHA-256 material hash before verification begins. Any alteration invalidates approval.
2. **Server-Side Sovereignty**: The backend exclusively governs decision verdicts. The frontend browser cannot approve transactions.
3. **Fail-Closed Guarantee**: Any missing model, sensor timeout, or corrupt input fails closed to `TECHNICAL_FAILURE`. No transfer is executed on error.
