# H-BRIDGE: Hybrid Behavioral Recognition for Integrated Device and User Verification

> **Desktop Banking Simulation & Fraud Prevention Engine**  
> Integrating Behavioral Human Signatures (BHS), Behavioral Device Signatures (BDS), and Feature-Level Multimodal Fusion.

---

## 🌟 Overview

H-BRIDGE is an enterprise-grade desktop banking simulation designed to eliminate the user–device identity gap in remote financial transactions. Unlike traditional one-time passwords or physiological biometrics that can be coerced or intercepted, H-BRIDGE continuously verifies the legitimate account holder during sensitive wire transfers by fusing neuromuscular typing patterns (keystroke dynamics and mouse kinematics) with host desktop hardware telemetry into a unified 31-dimensional representation.

---

## 🚀 Key Features

- **Desktop-Optimized Fintech Interface**: Modern dark-mode banking portal built with React 19, TypeScript, and Vite.
- **Zero-Intrusion Biometric Sensor**: Passive keystroke and mouse event capture active *strictly* during wire transfer inputs.
- **Multi-Modal Feature Fusion**:
  - **BHS (23 dims)**: Dwell times, flight intervals, cursor trajectory, speed, and template deviations.
  - **BDS (8 dims)**: CPU usage, core load, thermal metrics, RAM consumption, and power signatures.
  - **Hybrid Fusion (31 dims)**: Evaluated with a Champion Multimodal Ensemble Verifier.
- **Proven Scientific Synergy**: -37.5% reduction in False Acceptance Rate (FAR) and an ROC-AUC of 0.8997.
- **Multi-Tier Security State Machine**:
  - $\ge 0.65$: **APPROVED** (Frictionless atomic execution)
  - $0.35 - 0.65$: **STEP-UP REQUIRED** (Two-Factor OTP Security Challenge)
  - $< 0.35$: **REJECTED** (High fraud risk blocked)
  - Fault/Timeout: **TECHNICAL FAILURE** (Fail-closed invariant)
- **Adaptive Profile Updating**: Exponential Weighted Moving Average ($\alpha = 0.10$) updating baseline profiles strictly upon confirmed authentic transactions.
- **SOC Security Console**: Real-time event auditing, model health monitoring, latency percentiles, and profile version rollback.

---

## 👥 Seeded Demo Accounts

| Username | Password | Role | Balance | Linked BHS Profile |
| :--- | :--- | :---: | :---: | :---: |
| `alex.vance` | `BankPass123!` | Customer | $24,500.00 | BHS User #1 (Champion Baseline) |
| `sarah.connor` | `BankPass123!` | Customer | $58,200.00 | BHS User #2 |
| `elena.rostova` | `BankPass123!` | Customer | $12,750.00 | BHS User #3 |
| `security.admin` | `AdminVault2026!` | SOC Admin | N/A | Chief Information Security Officer |

> **Note**: In the desktop portal, you can switch between any of these personas in 1 click using the **DEMO PERSONA** selector in the sidebar!

---

## 🛠️ Technology Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Frontend** | React 19, TypeScript, Vite, Lucide Icons | Responsive desktop banking interface |
| **Styling** | Modern CSS Design System, Glassmorphism, Tailwind Tokens | Dark fintech theme with animated HUD |
| **Backend API** | Python 3.12, FastAPI, Uvicorn | RESTful API, session security, policy engine |
| **Database** | SQLite with WAL Mode / SQLAlchemy 2.0 | ACID atomic transactions, tamper-resistant audit logs |
| **AI / ML** | Scikit-Learn 1.3, Joblib, NumPy, Pandas | BHS, BDS, and 31-dim Multimodal Fusion models |
| **Testing** | Pytest, TestClient | Automated end-to-end integration test suite |

---

## ⚡ Quickstart Guide (All-in-One)

### The 1-Click Launch (Recommended)
Simply run the master runner in the `H-BRIDGE/` root folder:
- **Double-click** `run.bat` in Windows File Explorer  
  *(or in your terminal run `python run.py`)*

This single command:
1. Initializes the SQLite database & seeds demo users.
2. Loads all AI/ML models (BHS, BDS, and 31-dim Multimodal Fusion).
3. Launches the FastAPI backend API.
4. Serves the full React 19 fintech banking portal on **http://127.0.0.1:8000** (and starts Vite dev server on **http://localhost:5173**).
5. Automatically opens your default web browser to the banking portal!

---

### Manual Launch (Separate Terminals)
If you prefer running backend and frontend in separate terminals:
- **Backend API**: `cd backend && python run.py` -> http://127.0.0.1:8000
- **Frontend Vite**: `cd frontend && npm run dev` -> http://localhost:5173

### 3. Run Automated System Tests
In `H-BRIDGE/backend/`:
```powershell
python -m pytest tests/test_backend_core.py -v
```
All 5 comprehensive test batteries (system health, model readiness, authentication, atomic transfers, fraud rejection) will execute with 100% pass rate.

---

## 🧪 Demonstration & Presentation Walkthrough

1. **Sign In**: Access http://localhost:5173. Click the **Alex Vance** quick-fill button and sign in.
2. **Review Dashboard**: Observe the virtual titanium debit card, checking/savings accounts ($103,400.00 total liquidity), and active H-BRIDGE shield status.
3. **Initiate Wire Transfer**: Navigate to **Wire Transfer & Shield**.
   - Notice the **Biometric Sensor HUD** on the right side: type inside the amount or memo field to watch live keystrokes, dwell times, and mouse speeds stream in real-time.
4. **Test Demonstration Scenarios**:
   - **Scenario A (Genuine Cardholder)**: Select "Genuine Cardholder". Click *Verify Biometrics & Submit Wire*. Verification completes in ~5 ms with score $\approx 92\%$, returning `APPROVED`. Click *Confirm & Execute Transfer* to atomically deduct the funds.
   - **Scenario B (Keystroke Impostor Attack)**: Select "Keystroke Impostor Attack". Submit the transfer. The engine detects irregular typing rhythms and triggers a **Step-Up 2FA Security Challenge**. Enter the 6-digit authorization code to proceed.
   - **Scenario C (Anomalous Device / Botnet Attack)**: Select "Anomalous Device Botnet Attack". Thermal and CPU stress telemetry are detected. The engine returns `REJECTED` and blocks the transfer.
   - **Scenario D (Full Fraud Simulation)**: Select "Full Fraud Simulation". Both typing and hardware signatures fail. The transaction is immediately halted and recorded in the SOC security log.
5. **Inspect SOC Security Console**: Navigate to **SOC Security Console** to review live security event streams, examine the **Scientific Evaluation Matrix** showing the +8.58% accuracy gain and -37.5% FAR reduction, and inspect enrolled user reference profiles.
