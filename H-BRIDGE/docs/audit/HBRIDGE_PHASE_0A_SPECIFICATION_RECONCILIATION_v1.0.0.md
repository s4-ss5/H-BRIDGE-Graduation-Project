# H-BRIDGE — Phase 0A Specification Reconciliation Matrix
## Harmonization of Graduation Baseline, Target Plan, Codebase, and Audit Evidence
### Document Reference: HBRIDGE-AUDIT-0A-REC-v1.0.0

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Audit Phase** | Phase 0A: Controlled Read-Only Repository Audit |
| **Document Version** | 1.0.0 |
| **Date** | 2026-11-17 |
| **Auditing Body** | Independent Senior Engineering Review Committee |
| **Baseline References** | `HBRIDGE_Graduation_Project_Report.pdf`, `HBRIDGE_THESIS_CHAPTERS_1_2_3.md` |
| **Target Specification** | `HBRIDGE_ADAPTIVE_PROFILE_IMPLEMENTATION_EXECUTION_PLAN_v1.4.0.md` |
| **Codebase Baseline** | Git Commit `948b317` (`master`, dirty working tree) |

---

## 1. Executive Summary & Purpose

The H-BRIDGE project has evolved across multiple revisions of graduation thesis drafts, technical reviews, execution plans (v1.3.0 to v1.4.0), and code sprints (Steps 1 through 6). This evolutionary process resulted in terminology divergences, mathematical contradictions, feature-contract ambiguities, and unaligned governance requirements.

This document serves as the **definitive reconciliation matrix**, systematically resolving all 15 core discrepancies between:
1. **Source A**: The Graduation Project Report & Thesis Chapters 1–3 (Primary academic research baseline).
2. **Source B**: The Adaptive Profile Execution Plan v1.4.0 (Target implementation plan).
3. **Source C**: The Actual Repository Implementation (Live code, models, schemas, datasets).

---

## 2. Master Specification Reconciliation Matrix (15 Discrepancy Areas)

```
+---------------------------------------------------------------------------------------------------------+
|                                  SPECIFICATION RECONCILIATION SUMMARY                                   |
+----+------------------------------------+--------------------------+-----------------+------------------+
| #  | Discrepancy Area                   | Reconciliation Status    | Technical Risk  | Approval State   |
+----+------------------------------------+--------------------------+-----------------+------------------+
| 1  | 31D vs 27D Feature Space           | RECONCILED               | HIGH            | TECHNICALLY REC  |
| 2  | BHS & BDS Feature Breakdown        | RECONCILED               | MEDIUM          | TECHNICALLY REC  |
| 3  | Feature Ordering and Naming        | RECONCILED               | HIGH            | TECHNICALLY REC  |
| 4  | Derived Distance Metrics           | RECONCILED               | MEDIUM          | TECHNICALLY REC  |
| 5  | Missing-Value Sentinel Handling    | RECONCILED               | HIGH            | TECHNICALLY REC  |
| 6  | Random Forest vs Logistic Stacking | RECONCILED (RF Retained) | CRITICAL        | TECHNICALLY REC  |
| 7  | Decision State Terminology         | RECONCILED               | MEDIUM          | TECHNICALLY REC  |
| 8  | Collection vs Maturation Windows   | RECONCILED               | HIGH            | TECHNICALLY REC  |
| 9  | Global MLOps vs Local Adaptation   | RECONCILED               | CRITICAL        | TECHNICALLY REC  |
| 10 | Dataset Scope & Impostor Target    | RECONCILED               | HIGH            | TECHNICALLY REC  |
| 11 | API Endpoint Inventory & Routing   | RECONCILED               | MEDIUM          | TECHNICALLY REC  |
| 12 | Test Counts & Execution Status     | RECONCILED               | HIGH            | TECHNICALLY REC  |
| 13 | Implementation Phase Sequencing    | RECONCILED               | HIGH            | TECHNICALLY REC  |
| 14 | Database Composite Ownership       | RECONCILED               | HIGH            | TECHNICALLY REC  |
| 15 | Label Provenance & Governance      | RECONCILED               | CRITICAL        | TECHNICALLY REC  |
+----+------------------------------------+--------------------------+-----------------+------------------+
```

---

## 3. Detailed Technical Reconciliation by Discrepancy Area

### 3.1 Item 1: 31-Dimensional Inference vs 27-Dimensional Adaptive Space
- **Graduation Report (Source A)**: Mentions 27 core behavioral and telemetry indicators.
- **v1.4.0 Specification (Source B)**: Contradictorily describes adaptive profiles as managing 31 features in Section 2.1, while describing 27 raw features in Section 2.3.
- **Actual Codebase (Source C)**: `hbridge_fusion_champion.joblib` and `hbridge_fusion_v2.joblib` explicitly expect a **31-dimensional input vector** (`fused_dim = 31`). However, the feature space is strictly composed of:
  - 27 raw feature deviation Z-scores.
  - 4 composite distance metrics (2 Manhattan $L_1$ norms and 2 Euclidean $L_2$ norms).
- **Technical Consequence**: Storing 31 features in the adaptive profile database would require calculating means and variances of derived distance metrics, which is mathematically invalid and creates redundant parameter drift.
- **Reconciliation Resolution**:
  - **Inference Contract**: Strictly **31 dimensions** (23 BHS + 8 BDS). Preserves existing serialized model compatibility.
  - **Adaptive Profile Database**: Strictly stores statistics for **27 raw features** (21 BHS + 6 BDS).
  - **Derived Metrics**: The 4 distance metrics are calculated dynamically during inference from the 27 raw Z-scores and appended to form the 31D vector.
- **Approval Status**: TECHNICALLY_RECOMMENDED (Codified in ADR-002).

---

### 3.2 Item 2: BHS & BDS Feature Breakdown
- **Source A**: BHS keystroke/mouse dynamics; BDS system telemetry.
- **Source B**: 21 BHS + 6 BDS raw features; 2 BHS + 2 BDS derived metrics.
- **Source C**: Verified in `bhs_service.py:285-314` and `bds_service.py:90-128`:
  - BHS: 21 raw features + `bhs_manhattan` + `bhs_euclidean` = **23 features**.
  - BDS: 6 raw features + `bds_manhattan` + `bds_euclidean` = **8 features**.
  - Fusion Vector: $23 + 8 = \mathbf{31\text{ dimensions}}$.
- **Reconciliation Resolution**: Adopt the $21 + 2 + 6 + 2 = 31$ dimensional architecture across all documents.
- **Approval Status**: TECHNICALLY_RECOMMENDED.

---

### 3.3 Item 3: Exact Feature Ordering and Naming Contract
- **Source A**: Grouped by conceptual modality (Keystroke timing, Mouse kinematics, CPU/RAM/Thermal load).
- **Source B**: Tabulated without strict vector index binding.
- **Source C**: `hbridge_fusion_champion.joblib` requires strict concatenation order:
  1. `dwell_mean`
  2. `dwell_std`
  3. `dwell_median`
  4. `dwell_iqr`
  5. `flight_mean`
  6. `flight_std`
  7. `flight_median`
  8. `flight_iqr`
  9. `zero_flight_ratio`
  10. `key_rate`
  11. `total_key_time`
  12. `dwell_flight_ratio`
  13. `traj_mean`
  14. `traj_std`
  15. `traj_sum`
  16. `mouse_vel_mean`
  17. `mouse_vel_std`
  18. `mouse_straight_mean`
  19. `movement_count`
  20. `dwell_count`
  21. `flight_count`
  22. `bhs_manhattan`
  23. `bhs_euclidean`
  24. `cpu_temperature`
  25. `cpu_usage`
  26. `cpu_load`
  27. `memory_usage`
  28. `battery_level`
  29. `cpu_power`
  30. `bds_manhattan`
  31. `bds_euclidean`
- **Reconciliation Resolution**: This exact 0-to-30 zero-indexed vector order is frozen as the immutable inference contract. Any alteration breaks model inference.
- **Approval Status**: TECHNICALLY_RECOMMENDED.

---

### 3.4 Item 4: Derived Metrics Calculation Formula
- **Source A / B**: Distance metrics referenced generally.
- **Source C**: Inspected directly in `bhs_service.py:310-311` and `bds_service.py:124-125`:
  $$\text{bhs\_manhattan} = \sum_{i=1}^{21} |z_i^{\text{BHS}}|$$
  $$\text{bhs\_euclidean} = \sqrt{\sum_{i=1}^{21} (z_i^{\text{BHS}})^2}$$
  $$\text{bds\_manhattan} = \sum_{j=1}^{6} |z_j^{\text{BDS}}|$$
  $$\text{bds\_euclidean} = \sqrt{\sum_{j=1}^{6} (z_j^{\text{BDS}})^2}$$
- **Reconciliation Resolution**: Formalize these 4 explicit equations in the implementation specification. Derived metrics MUST NOT be normalized or adapted; they are calculated ephemerally from the clamped Z-score vectors.
- **Approval Status**: TECHNICALLY_RECOMMENDED.

---

### 3.5 Item 5: Missing-Value Sentinel Handling (Neutral Z-Score)
- **Source A**: Silent omission or placeholder.
- **Source B**: Stated $z = 0.0$ in Section 2.4 and $z = 1.0$ in Section 7.1.
- **Source C**: In `bds_service.py:93, 103, 107`:
  ```python
  if f not in telemetry or telemetry.get(f) is None:
      z = 1.0
  elif status_flag in ("NOT_APPLICABLE", "ESTIMATED", "UNRELIABLE"):
      z = 1.0
  ```
  In `hardware.py:32`: Sentinel string is `"AGENT_UNMEASURED"`.
- **Reconciliation Resolution**: Codify that under the ADR-08 Honesty Policy, unavailable or unmeasured hardware sensors produce **$z = 1.0$** (one standard deviation, representing neutral baseline risk). It NEVER sets $z = 0.0$ (which would falsely indicate perfect typical behavior).
- **Approval Status**: TECHNICALLY_RECOMMENDED (ADR-08 Alignment).

---

### 3.6 Item 6: Classifier Architecture: Random Forest vs Logistic Regression Stacking
- **Source A**: Thesis evaluates Random Forest and ExtraTrees as the champion multi-modal classifiers.
- **Source B**: Proposed replacing the Random Forest with Logistic Regression stacking.
- **Source C**: The actual repository champion model `hbridge_fusion_champion.joblib` is a **RandomForestClassifier** (150 trees, depth 7). `hbridge_fusion_v2.joblib` is a **GradientBoostingClassifier** (200 trees, depth 3) with Platt calibration.
- **Technical Consequence**: Replacing Random Forest with Logistic Regression stacking discards the thesis research foundation, invalidates existing serialized artifacts, and degrades non-linear feature interaction capture without empirical proof of superiority.
- **Reconciliation Resolution**: **Retain the Feature-Level Random Forest / Gradient Boosting architecture as the authoritative champion model.** Logistic Regression stacking is designated as an experimental alternative requiring an independent ADR and side-by-side benchmark before any consideration of deployment.
- **Approval Status**: TECHNICALLY_RECOMMENDED (Codified in ADR-001).

---

### 3.7 Item 7: Decision State Machine Terminology
- **Source A (Research Thesis)**: Evaluates outcomes under 3 conceptual bins: `ALLOW`, `CONFIRM` (Step-Up), `REJECT`.
- **Source B / C (Banking Engine)**: State machine in `backend/app/models/transaction.py` and `policy_engine.py` implements:
  - `APPROVED`: Low risk ($\le 0.15$), Gate 1 match, high behavioral confidence. Ledger settled.
  - `STEP_UP_REQUIRED`: Moderate risk ($0.15 < \text{risk} < 0.85$), unproven device, or ambiguous biometrics. Secondary OTP challenge dispatched.
  - `REJECTED`: High risk ($\ge 0.85$) or Gate 1 hardware mismatch (`FOREIGN_STATIC_HARDWARE`). Zero settlement.
  - `TECHNICAL_FAILURE`: Unreachable services, invalid cryptographic signatures, database errors. Fail-closed.
- **Reconciliation Resolution**: Adopt the 4 production banking statuses (`APPROVED`, `STEP_UP_REQUIRED`, `REJECTED`, `TECHNICAL_FAILURE`) across all execution documents, noting their direct correspondence to the research concepts (`ALLOW`, `CONFIRM`, `REJECT`).
- **Approval Status**: TECHNICALLY_RECOMMENDED.

---

### 3.8 Item 8: Evidence Collection Cycle vs Maturation Period
- **Source A**: Mentions periodic profile updates.
- **Source B**: 21-day collection cycle with an immediate update proposal.
- **Source C**: Currently implements immediate EWMA update on single transactions (VULNERABILITY FIND-SEC-02).
- **Reconciliation Resolution**: Establish the two-stage maturation lifecycle:
  1. **Collection Window**: 21 calendar days where unweighted raw feature vectors accumulate in `evidence_transactions` in status `COLLECTING`.
  2. **Maturation Window**: A strict **72-hour delay** after the 21-day collection closes. Evidence remains in `MATURING` status to allow fraud disputes, chargebacks, and out-of-band banking claims to surface. Only transactions that remain undisputed after $21\text{ days} + 72\text{ hours}$ enter the Welford accumulator.
- **Approval Status**: TECHNICALLY_RECOMMENDED (Codified in ADR-006).

---

### 3.9 Item 9: Global MLOps Retraining vs Per-User Profile Adaptation
- **Source A / Previous Audits**: Confused global model retraining with per-user baseline adaptation.
- **Source B / C**: They are fundamentally distinct engineering lifecycles:
  - **Per-User Profile Adaptation**: Occurs every 21 days + 72 hours per user. Updates the 27 raw feature means $\mu_i$ and variances $\sigma_i^2$ in the database. Does NOT alter model weights or inference pipelines.
  - **Global MLOps Model Retraining**: Occurs quarterly across the entire population. Retrains the underlying Random Forest / Gradient Boosting decision trees, optimizes feature splits, and recalibrates Platt scaling parameters using subject-independent `GroupKFold`.
- **Reconciliation Resolution**: Formally decouple the two lifecycles in the architecture and MLOps documentation.
- **Approval Status**: TECHNICALLY_RECOMMENDED (Codified in ADR-009).

---

### 3.10 Item 10: Statistical Dataset Scope & Impostor Benchmark Target
- **Source A**: Reports experiments on the Mendeley BHS cohort and workstation BDS telemetry.
- **Source B**: Mandates a 300-subject distinct-subject impostor test with sub-1% Clopper-Pearson bounds.
- **Source C**: The repository contains `BHS_enhanced_feature_dataset.csv` with exactly **88 distinct subjects** and `bds_device_telemetry_sample.csv` with **1 workstation** (`"pc1"`).
- **Reconciliation Resolution**:
  - The repository dataset **cannot support a 300-subject benchmark**.
  - **Phase 0B / Phase 1 Interim Benchmark**: Calibrated strictly to the available $N=88$ distinct subjects. With 0 false accepts, the exact Clopper-Pearson 95% one-sided upper bound is $[0.0\%, 3.35\%]$.
  - **Production Certification Target**: Retain the 300-subject distinct impostor cohort as a mandatory requirement for commercial deployment, requiring an external data collection phase prior to production compliance sign-off.
- **Approval Status**: TECHNICALLY_RECOMMENDED (Codified in ADR-007).

---

### 3.11 Item 11: API Endpoint Inventory & Routing
- **Source B**: Mentions 7 adaptive administrative endpoints.
- **Source C**: Zero adaptive routes exist; existing routes cover auth, enrollment, transfers, accounts, agent, admin.
- **Reconciliation Resolution**: Formalize the 6 core adaptive lifecycle endpoints under `/api/v1/adaptive/*`:
  1. `GET /api/v1/adaptive/proposals` (List pending proposals with pagination)
  2. `GET /api/v1/adaptive/proposals/{id}` (Proposal details, feature diffs, holdout results)
  3. `POST /api/v1/adaptive/proposals/{id}/approve` (Maker-Checker approval with signature)
  4. `POST /api/v1/adaptive/proposals/{id}/reject` (Rejection with reason code)
  5. `GET /api/v1/adaptive/profiles/{user_id}/{device_id}/active` (Active profile inspection)
  6. `GET /api/v1/adaptive/profiles/{user_id}/{device_id}/history` (Version lineage inspection)
- **Approval Status**: TECHNICALLY_RECOMMENDED.

---

### 3.12 Item 12: Automated Test Counts and Discovery
- **Source B**: References 59 proposed adaptive tests.
- **Source C**: Pytest collection discovers **61 existing tests** in `backend/tests/`. Zero of the 59 adaptive tests exist.
- **Reconciliation Resolution**: Distinguish:
  - **Existing Baseline Test Suite**: 61 tests (All passing, verifying baseline banking, Gate 1, and agent crypto).
  - **Target Adaptive Test Suite**: 59 new test cases specified across Phases 0B through 7.
- **Approval Status**: TECHNICALLY_RECOMMENDED.

---

### 3.13 Item 13: Implementation Phase Sequencing
- **Source B**: Outlined 11 phases (0A through 10) but ambiguously placed schema implementation in Phase 0B.
- **Source C / Engineering Prudence**:
  - **Phase 0A**: Controlled Read-Only Audit (Current phase).
  - **Phase 0B**: Environment, Dependencies, Pinned Hashes & Alembic Baseline (NO new tables).
  - **Phase 1**: Database Migration (Authoring & applying the 8 adaptive tables).
  - **Phase 2**: Evidence Ingestion & Maturation Pipeline.
  - **Phase 3**: Statistical Welford Accumulator & Drift Gates.
  - **Phase 4**: Maker-Checker Dual Authorization & Governance APIs.
  - **Phase 5**: Two-Phase Commit Intent Engine & Fenced Background Worker.
  - **Phase 6**: Scoped Quarantine & Rollback Lineage.
  - **Phase 7**: Administrative Endpoints & SLA Benchmarks.
  - **Phase 8**: MLOps Lifecycle & Retraining Pipeline.
  - **Phase 9**: Shadow Validation & 45-Day Soak.
  - **Phase 10**: Production Cutover & Phased Canary.
- **Reconciliation Resolution**: Adopt this clear 11-phase sequence.
- **Approval Status**: TECHNICALLY_RECOMMENDED.

---

### 3.14 Item 14: Database Composite Ownership Constraints
- **Source A / C**: `bhs_profiles` and `device_profiles` bind to `users.id`.
- **Target Architecture**: Biometrics and hardware telemetry are bound to a specific physical device owned by a specific user.
- **Reconciliation Resolution**: Enforce composite foreign keys and unique constraints across `(user_id, device_identifier)` in all new adaptive tables to prevent cross-device template pollution.
- **Approval Status**: TECHNICALLY_RECOMMENDED (Codified in ADR-004).

---

### 3.15 Item 15: Label Provenance & Non-Circular Training Evidence
- **Source C (Vulnerability FIND-NEW-01)**: `backend/app/api/verification.py:602` automatically updates profiles on `decision == "APPROVED"`. The model's own positive score acts as the proof of its training labels!
- **Reconciliation Resolution**: Enforce the core security rule: **A behavioral model must NEVER prove its own training labels.**
  - Positive training evidence in `evidence_transactions` is accepted ONLY when accompanied by independent high-assurance proof:
    1. Cryptographic Gate 1 hardware match (`VERIFIED_MATCH` with Ed25519 signature), AND
    2. Successful step-up OTP challenge, or out-of-band banking authorization, or absence of fraud disputes within 21 days + 72 hours.
- **Approval Status**: TECHNICALLY_RECOMMENDED (Codified in ADR-006).

---

*End of Specification Reconciliation Matrix. This document binds all subsequent architectural and implementation deliverables.*
