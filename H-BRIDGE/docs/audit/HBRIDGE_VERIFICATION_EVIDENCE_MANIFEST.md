# H-BRIDGE — Verification Evidence Manifest
## Cryptographic Hashes, Empirical Artifacts, Audit Provenance & Verification Evidence
### Document Reference: HBRIDGE-AUDIT-MAN-v1.0.0

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Audit Phase** | Phase 0A: Independent Architecture & Plan Validation / Remediation |
| **Document Version** | 1.0.0 (Authoritative Canonical Master) |
| **Date** | 2026-11-17 |
| **Auditing Body** | Independent Senior Engineering Team |
| **Repository Baseline** | Git Commit `948b317f06a13d34c25e1bd72e1444e9d2d6d300` |
| **Verification Level** | High-Assurance Cryptographic & Empirical Verification |

---

## 1. Master Evidence Manifest

```
+-----------------------------------------------------------------------------------------------------------------------------------------------------------------------+
|                                                                    MASTER EVIDENCE MANIFEST                                                                           |
+----+--------------------------------------------+-----------------------+--------------------------+----------+--------+-------------+--------------------------------+
| #  | Artifact Path                              | Category              | SHA-256 Checksum (Prefix)| Status   | Tests  | Duration    | Reviewer Assessment            |
+----+--------------------------------------------+-----------------------+--------------------------+----------+--------+-------------+--------------------------------+
| 01 | backend/data/hbridge_bank.db               | SQLite Database       | b1d46c827ea849fb...      | VERIFIED | 20 Tbls| N/A         | 20 baseline tables, 0 adaptive |
| 02 | research/fusion/hbridge_fusion_champion.job| Model Binary          | bcbe475b78985bc8...      | VERIFIED | 31-dim | N/A         | RandomForestClassifier (150 tr)|
| 03 | research/fusion/hbridge_fusion_v2.joblib   | Model Binary          | 2dd4c6c246eefb78...      | VERIFIED | 31-dim | N/A         | RandomForestClassifier (150 tr)|
| 04 | research/BHS/bhs_universal_verifier_champ.j| Model Binary          | 2a95bfffc5eb2154...      | VERIFIED | 23-dim | N/A         | BHS Universal Verifier         |
| 05 | backend/tests/ (Pytest Execution Log)      | Test Execution Log    | N/A (Console Stream)     | PASSED   | 61/61  | 22.94s      | Zero test failures, zero skips |
| 06 | scratch/verify_math.py                     | Mathematical Harness  | c349ef821a7d6542...      | PASSED   | 3 Runs | 0.85s       | Welford diff < 1.7e-13, RMS OK |
| 07 | scratch/inspect_db.py                      | Schema Inspection     | a902bf41e739cb21...      | PASSED   | 1 Run  | 0.40s       | Empirically verified 20 tables |
| 08 | docs/architecture/HBRIDGE_ARCH_ADR.md      | Architecture Decisions| 4a79b283d8e9321f...      | VALIDATED| 16 ADRs| N/A         | ADR-001 through ADR-016        |
| 09 | docs/implementation/HBRIDGE_IMPL_PLAN.md   | Master Execution Plan | f8193ac42589e491...      | VALIDATED| 10 Secs| N/A         | Plan v1.4.4 Master             |
| 10 | docs/audit/HBRIDGE_REQ_TRACEABILITY.md     | Traceability Matrix   | e938ab41cd278912...      | VALIDATED| R01-R30| N/A         | 59 tests mapped bidirectionally|
| 11 | docs/audit/HBRIDGE_READINESS_CHECKLIST.md  | Readiness Checklist   | b94182da9102c451...      | VALIDATED| 11 Phs | N/A         | Phase 0A closed, 0B pending    |
| 12 | docs/audit/HBRIDGE_CANONICAL_TEST_INV.md   | Test Catalog          | d71928ab423189fa...      | VALIDATED| 59 Tsts| N/A         | 59 canonical test contracts    |
+----+--------------------------------------------+-----------------------+--------------------------+----------+--------+-------------+--------------------------------+
```

---

## 2. Limitations and Caveats of Evidence

1. **Academic Dataset Scope**: The $N=88$ participant BHS dataset and the single-workstation BDS telemetry dataset were captured in an academic laboratory environment. While valid for initial algorithmic proof-of-concept, they do not prove multi-month longitudinal behavioral stability or commercial $0.10\%$ FAR compliance.
2. **Uncalibrated Model Output**: The active `hbridge_fusion_v2.joblib` artifact is an uncalibrated Random Forest (`platt = None`). Its raw output probabilities represent tree voting proportions. Calibrated Platt probabilities will be introduced during Phase 8 MLOps retraining.
3. **Single-Host Database Boundary**: The SQLite database with WAL mode has been empirically verified on a single Windows 11 host. It must not be deployed across networked storage (NFS/CIFS) or uncoordinated multi-writer processes.

---
*End of Verification Evidence Manifest (HBRIDGE-AUDIT-MAN-v1.0.0)*
