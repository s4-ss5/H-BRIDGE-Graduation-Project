# H-BRIDGE — Verification Evidence Manifest
## Cryptographic Hashes, Empirical Artifacts, Audit Provenance & Verification Evidence
### Document Reference: HBRIDGE-EVID-MASTER-v1.0.0

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Audit Phase** | Phase 0A: Independent Architecture & Plan Validation / Remediation |
| **Document Version** | 1.0.0 (Authoritative Canonical Master) |
| **Date** | 2026-11-17 |
| **Auditing Body** | Independent Senior Engineering Team |
| **Repository Baseline** | Git Commit `948b317f06a13d34c25e1bd72e1444e9d2d6d300` |
| **Verification Level** | High-Assurance Cryptographic & Empirical Verification (Full 64-Char Hashes) |

---

## 1. Master Evidence Manifest

```
+----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------+
|                                                                                MASTER EVIDENCE MANIFEST                                                                                            |
+----+-----------------------------------------------------+-----------------------+------------------------------------------------------------------+----------+--------+-------------+------------+
| #  | Artifact Path                                       | Category              | SHA-256 Checksum (Full 64-Hex Characters)                        | Status   | Tests  | Duration    | Reviewer   |
+----+-----------------------------------------------------+-----------------------+------------------------------------------------------------------+----------+--------+-------------+------------+
| 01 | backend/data/hbridge_bank.db                        | SQLite Database       | e296c29c44a77f4d5d6b3a971285ac6fed713b018b54b5c0212bcacdc7c10f34 | VERIFIED | 20 Tbls| N/A         | 20 tables  |
| 02 | research/fusion/hbridge_fusion_champion.joblib      | Model Binary          | bcbe475b78985bc8df43baf64d0bd118c6ab2bcbddee7bf3be9581008a2ad3d8 | VERIFIED | 31-dim | N/A         | RF (150 tr)|
| 03 | research/fusion/hbridge_fusion_v2.joblib            | Model Binary          | 2dd4c6c246eefb7854b5023b734f6f0f9e361d2f600efc669d5d86d218353bb1 | VERIFIED | 31-dim | N/A         | RF (150 tr)|
| 04 | research/BHS/bhs_universal_verifier_champion.joblib | Model Binary          | 2a95bfffc5eb2154e058314acb7f0316c80cb6f464b100c433e7c9947c65336b | VERIFIED | 23-dim | N/A         | BHS Model  |
| 05 | backend/app/api/verification.py                     | Python Source (API)   | e2cfcb7fac1cddb9b568efde0266325173c7df1007d6d54aac0bdaf667765cd3 | AUDITED  | L603   | N/A         | EWMA Call  |
| 06 | backend/app/verification/fusion_service_v2.py       | Python Source (ML)    | 6191d4ee5e4be3ae68e9add19962bb8c15fbece403c9dc486ffe64db74ca8e37 | AUDITED  | 31-dim | N/A         | RF Runtime |
| 07 | backend/app/services/banking_service.py              | Python Source (Bank)  | cc29d75cb6615c4f07ce857684a5cec072c244fb2fe1457b39e4e49961d8a7dc | AUDITED  | Ledger | N/A         | Ledger Safe|
| 08 | backend/app/services/profile_governance_service.py   | Python Source (Gov)   | d1b0d422f40e0d5c1c0ad9213fb9d377851ee1aa96780385875e358bf9da286b | AUDITED  | EWMA   | N/A         | Legacy Mut |
| 09 | d:\ali\HBRIDGE_CORRECTED_EXECUTION_PLAN_v1.4.5_DRAFT | Specification Plan    | 25b514f0f16f55898ec93cb8a1923dd071bc8a78b63666a6b0330576e4e3c075 | VALIDATED| Master | N/A         | Plan v1.4.5|
| 10 | backend/tests/ (Pytest Baseline Log)                | Test Execution Log    | Console Stream (See PHASE_EXECUTION_LOG.md)                      | PASSED   | 61/61  | 22.94s      | Zero fails |
+----+-----------------------------------------------------+-----------------------+------------------------------------------------------------------+----------+--------+-------------+------------+
```

---

## 2. Limitations and Caveats

1. **Academic Dataset Scope**: The $N=88$ participant BHS dataset and the single-workstation BDS telemetry dataset were captured in an academic laboratory environment. While valid for initial algorithmic proof-of-concept, they do not prove multi-month longitudinal behavioral stability or commercial $0.10\%$ FAR compliance.
2. **Uncalibrated Model Output**: The active `hbridge_fusion_v2.joblib` artifact is an uncalibrated Random Forest (`platt = None`). Its raw output probabilities represent tree voting proportions. Calibrated Platt probabilities will be introduced during Phase 8 MLOps retraining.
3. **Single-Host Database Boundary**: The SQLite database with WAL mode has been empirically verified on a single Windows 11 host. It must not be deployed across networked storage (NFS/CIFS) or uncoordinated multi-writer processes.

---
*End of Verification Evidence Manifest (HBRIDGE-EVID-MASTER-v1.0.0)*
