# H-BRIDGE — Architecture Decision Records (ADRs) v1.0.3
## Authoritative Engineering Decisions for the H-BRIDGE Adaptive Profile Updating Gateway
### Document Reference: HBRIDGE-ARCH-ADR-v1.0.3

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Document Version** | 1.0.3 (Authoritative Canonical Master) |
| **Date** | 2026-11-17 |
| **Auditing Body** | Independent Senior Engineering Team |
| **Target Specifications** | `HBRIDGE_ADAPTIVE_PROFILE_IMPLEMENTATION_EXECUTION_PLAN.md` |
| **Repository Baseline** | Git Commit `948b317` (`master`, dirty working tree preserved) |
| **Status Summary** | 16 Authoritative ADRs (ADR-001 through ADR-016) |

---

## Master Architecture Decision Register

```
+-----------------------------------------------------------------------------------------------------------------------------+
|                                                  MASTER ADR REGISTER (v1.0.3)                                               |
+---------+------------------------------------------------------+----------------------------+-------------------------------+
| ADR ID  | Title                                                | Status                     | Core Architectural Principle  |
+---------+------------------------------------------------------+----------------------------+-------------------------------+
| ADR-001 | Hybrid Fusion Classifier Architecture                | ACCEPTED (GROUND TRUTH)    | 31D Random Forest (150 trees) |
| ADR-002 | 31D Inference vs. 27D Adaptive Parameters            | ACCEPTED                   | Recalculate 4 derived metrics |
| ADR-003 | Single-Host SQLite WAL & Leased Worker Boundary      | ACCEPTED                   | Single-host daemon constraint |
| ADR-004 | Durable Intent + External CAS + Reconciliation       | ACCEPTED                   | 6-phase crash-resilient flow  |
| ADR-005 | Trust Anchor CAS & Idempotency Key Interface         | ACCEPTED                   | Monotonic version CAS checks  |
| ADR-006 | Two-Tier Evidence Hierarchy & Factor Possession Auth | ACCEPTED                   | Tier 2A active, 2B monitoring |
| ADR-007 | Empirical Dataset Scope & Statistical Confidence     | ACCEPTED                   | N=88 academic, N=3000 target  |
| ADR-008 | Scoped Modality Isolation Quarantine                 | ACCEPTED                   | BHS / BDS independent toggle  |
| ADR-009 | Decoupled MLOps Retraining Architecture              | ACCEPTED                   | Separate profile from model   |
| ADR-010 | Dual-Control Maker-Checker & Cryptographic Signing   | ACCEPTED                   | Server JWT & RFC 8785 Ed25519 |
| ADR-011 | Modality-Aware Forward Rollback via Version DAG      | ACCEPTED                   | Immutable DAG forward clone   |
| ADR-012 | Reconciled Implementation Schedule & University Team | ACCEPTED                   | 20.4 calendar wks / 1,480 hrs |
| ADR-013 | Epochal Collection Cycle State Machine               | ACCEPTED                   | Discrete 21-day epochs + 72h  |
| ADR-014 | Monotonic Event-Level Fencing Tokens                 | ACCEPTED                   | Zombie worker mutation block  |
| ADR-015 | Weighted Welford Accumulation & RMS Drift Gating     | ACCEPTED                   | Exact weighted variance & RMS |
| ADR-016 | Non-Destructive Evidence Exclusion Policy            | ACCEPTED                   | Exclude without destroying    |
+---------+------------------------------------------------------+----------------------------+-------------------------------+
```

---

### ADR-001: Hybrid Fusion Classifier Architecture & Model Lineage
- **Status**: `ACCEPTED (GROUND TRUTH CONFIRMED)`
- **Context**: The graduation project report established Random Forest as the champion hybrid classifier. Python binary inspection of `research/fusion/hbridge_fusion_v2.joblib` confirms the underlying estimator is `sklearn.ensemble.RandomForestClassifier` (150 trees, max depth 7) with `platt = None`.
- **Decision**: Formally confirm that the active champion model is **Random Forest** (150 estimators, max depth 7) operating on a strict 31-dimensional feature vector. Gradient Boosting with Platt calibration represents an authorized offline research candidate for Phase 8 MLOps evaluation, not the current runtime inference engine.
- **Consequences**: Runtime inference retains the verified Random Forest model; 31D contract is preserved; docstring typo in `fusion_service_v2.py` is acknowledged and superseded.

### ADR-002: 31D Inference Contract vs. 27D Raw Adaptive Parameters
- **Status**: `ACCEPTED`
- **Context**: 31-dimensional hybrid vectors include 23 BHS features and 8 BDS features. Four of these are derived distance metrics (BHS Manhattan, BHS Euclidean, BDS Manhattan, BDS Euclidean).
- **Decision**: Adaptive profile updating shall store, accumulate, and adapt strictly the **27 raw biometric and telemetry features** (21 BHS + 6 BDS). The 4 derived distance metrics shall NEVER be adapted in the profile database; they are calculated dynamically during inference. Missing values receive neutral sentinel normalization ($z = 1.0$).
- **Consequences**: Eliminates double-adaptation distortions and maintains absolute mathematical consistency with the feature normalizer.

### ADR-003: Single-Host SQLite WAL & Leased Worker Boundary
- **Status**: `ACCEPTED`
- **Context**: The target architecture is deployed on a controlled single-host server. SQLite WAL supports concurrent readers but strictly one writer.
- **Decision**: Confine the database architecture to **single-host SQLite with WAL enabled** (`PRAGMA journal_mode = WAL`, `PRAGMA synchronous = NORMAL`, `busy_timeout = 5000`). Deploy exactly **one background worker instance** acquiring a distributed lease (`reconciliation_lease`). Network filesystem deployment (NFS/SMB) is strictly prohibited.
- **Consequences**: Eliminates database lock contention; prevents multi-writer corruption while satisfying academic deployment constraints.

### ADR-004: Durable Activation Intent + External CAS + Reconciliation Protocol
- **Status**: `ACCEPTED`
- **Context**: Prior documents mislabeled SQLite + KMS coordination as "distributed 2PC."
- **Decision**: Formally designate the protocol as **Durable Activation Intent + External CAS + Reconciliation**. The lifecycle enforces: `INTENT_STAGED` $\to$ `EXTERNAL_CAS_PENDING` $\to$ `EXTERNAL_COMMITTED` $\to$ `LOCAL_COMMITTED` $\to$ `FINALIZED` (or `RECONCILIATION_REQUIRED`). Crashes at any transition are resolved by a deterministic startup reconciler.
- **Consequences**: Accurate distributed systems semantics; zero phantom activations; crash-resilient profile updates.

### ADR-005: Trust Anchor CAS & Idempotency Key Interface
- **Status**: `ACCEPTED`
- **Context**: Profile activations must atomically advance version pointers in the external root-of-trust (KMS/HSM).
- **Decision**: The Trust Anchor interface requires a Compare-And-Swap operation binding `user_id`, `device_id`, `expected_generation`, `candidate_generation`, and `idempotency_key`. A mismatch aborts local activation.
- **Consequences**: Prevents split-brain profile activations across concurrent management workers.

### ADR-006: Two-Tier Evidence Hierarchy & Factor Possession Authentication
- **Status**: `ACCEPTED`
- **Context**: Successful OTP proves control of an authentication factor under challenge, not physiological identity.
- **Decision**: Classify evidence into two tiers:
  - **Tier 2A (Step-Up Verified)**: Authoritative positive adaptation evidence. Requires single-use 128-bit CSPRNG challenge bound to transaction digest ($\text{TTL} = 300\text{s}$). Weight $w=1.0$.
  - **Tier 2B (Passive Monitoring)**: Silent low-risk transaction telemetry. In the baseline implementation, Tier 2B weight is $w=0.0$ in the candidate accumulator; evidence is routed strictly to a shadow monitoring accumulator for passive drift observation.
- **Consequences**: Eliminates adversarial profile poisoning; maintains auditable evidence boundaries.

### ADR-007: Empirical Dataset Scope & Statistical Confidence Bounds
- **Status**: `ACCEPTED`
- **Context**: The academic dataset contains 88 BHS subjects and single-session captures.
- **Decision**: Formally record that $N=88$ single-session observations provide preliminary academic baseline validation (Clopper-Pearson exact 95% upper bound $\text{FAR} \le 3.35\%$). A prospective longitudinal benchmark with $N \ge 3,000$ independent trials is formally required for commercial $0.10\%$ FAR certification.
- **Consequences**: Prevents false commercial certification claims while establishing valid academic milestones.

### ADR-008: Scoped Modality Isolation Quarantine
- **Status**: `ACCEPTED`
- **Context**: Hardware faults or sensory noise may corrupt keystroke or hardware telemetry independently.
- **Decision**: Implement modality-isolated quarantine allowing BHS or BDS drift checks to be disabled independently for a specific user-device pair without impacting the other modality or other devices.
- **Consequences**: Prevents cross-device contamination; enables targeted administrative containment.

### ADR-009: Decoupled MLOps Retraining Architecture
- **Status**: `ACCEPTED`
- **Context**: Local adaptive profile updates must never trigger global model retraining.
- **Decision**: Enforce complete decoupling between per-user profile baseline adaptation (adjusting database parameters $\mu_i, \sigma_i^2$) and global model retraining (adjusting tree splits in MLflow pipeline). Global retraining is an offline Phase 8 lifecycle requiring human committee sign-off.
- **Consequences**: Protects global model weights from localized concept drift and adversarial poisoning.

### ADR-010: Dual-Control Maker-Checker Governance & RFC 8785 Signing
- **Status**: `ACCEPTED`
- **Context**: Administrative profile approval requires non-repudiation and four-eyes review.
- **Decision**: Require distinct Maker and Checker roles. Reviewer identity is extracted strictly server-side from validated JWT claims. Approvals are serialized using standard-compliant RFC 8785 canonical JSON and signed with Ed25519. Object-level authorization is enforced from the first administrative endpoint.
- **Consequences**: Prevents privilege escalation, signature replay, and Broken Object-Level Authorization (BOLA).

### ADR-011: Modality-Aware Forward Rollback via Immutable Version DAG
- **Status**: `ACCEPTED`
- **Context**: Rollback must restore baseline behavior without destroying audit provenance.
- **Decision**: Rollback is implemented as a **forward clone** in the immutable version DAG. The rollback operation copies historical parameters from version $V_k$, assigns version $V_{k+1}$, logs a `ROLLBACK` audit record, and updates the active profile pointer. Historical records are strictly immutable.
- **Consequences**: 100% audit trail preservation; zero loss of forensic evidence.

### ADR-012: Reconciled Implementation Schedule & University Staffing Model
- **Status**: `ACCEPTED`
- **Context**: Prior plans contained arithmetic mismatches between calendar weeks and shadow soak days.
- **Decision**: Adopt the reconciled schedule:
  - Active Development (Phases 0B–8): 12.0 calendar weeks (Weeks 1.0–12.0)
  - 45-Day Shadow Soak (Phase 9): 6.4 calendar weeks (Weeks 12.0–18.4)
  - Production Cutover (Phase 10): 2.0 calendar weeks (Weeks 18.4–20.4)
  - Total Calendar Duration: **20.4 calendar weeks (143 calendar days)**
  - Total Development Effort: Exactly **1,480 person-hours** across a 4-person team.
- **Consequences**: Realistic, achievable project execution roadmap aligned with academic deadlines.

### ADR-013: Epochal Collection Cycle State Machine
- **Status**: `ACCEPTED`
- **Context**: Per-transaction sliding maturation windows caused non-deterministic cycle closures.
- **Decision**: Manage adaptive cycles through discrete epochal states (`COLLECTING` for 21 days $\to$ `MATURING` for 72 hours $\to$ `EVALUATING` $\to$ `PROPOSED` $\to$ `ACTIVE`). Low-frequency users trigger deterministic rollover extensions.
- **Consequences**: Deterministic, reproducible, auditable cycle evaluation boundaries.

### ADR-014: Monotonic Event-Level Fencing Tokens
- **Status**: `ACCEPTED`
- **Context**: Worker lease expiration could allow delayed workers to perform stale database mutations.
- **Decision**: Introduce monotonically increasing `fencing_token BIGINT NOT NULL` into `adaptive_proposals` and `outbox_events`. Every worker update query validates `WHERE fencing_token = :worker_token`.
- **Consequences**: Eliminates zombie worker split-brain state mutations.

### ADR-015: Weighted Welford Accumulation, Decoupled Moments & RMS Drift Gating
- **Status**: `ACCEPTED`
- **Context**: Parallel accumulation requires exact weighted variance; variance clamping must not corrupt raw statistics; Euclidean drift was mislabeled Mahalanobis.
- **Decision**:
  1. Implement formal weighted Welford accumulation with positive weights $w_j$:
     $$W = \sum w_j, \quad W_2 = \sum w_j^2, \quad \mu_w = \frac{\sum w_j x_j}{W}, \quad M_{2,w} = \sum w_j(x_j - \mu_w)^2$$
     $$s_w^2 = \frac{M_{2,w}}{W - W_2/W}, \quad n_{\text{eff}} = \frac{W^2}{W_2}$$
  2. Store raw accumulators immutable and unclipped. Compute bounded inference variance strictly as an inference projection: $\sigma_{\text{inf}}^2 = \text{clamp}(s_w^2, \sigma_{\min}^2, \sigma_{\max}^2)$.
  3. Redesignate drift distance as Diagonal Standardized RMS: $D_{\text{RMS}} = \sqrt{\frac{1}{d} \sum (\frac{\Delta \mu}{\sigma})^2} \le 0.40$.
  4. Define univariate Welch's $t$-test with Benjamini-Hochberg FDR control ($q=0.10$).
- **Consequences**: Exact mathematical convergence; preserves sufficient statistics; zero false proposal rejection under Gaussian noise.

### ADR-016: Non-Destructive Evidence Exclusion Policy
- **Status**: `ACCEPTED`
- **Context**: Destructive purging of failed OTP transactions violates financial audit immutability standards.
- **Decision**: Retain all failed, expired, and abandoned step-up transactions in `evidence_transactions` marked `status = 'EXCLUDED'` with standardized machine-readable `exclusion_reason` (`STEP_UP_FAILED`, `STEP_UP_EXPIRED`, `STEP_UP_ABANDONED`). Positive profile update queries strictly filter `WHERE status = 'ELIGIBLE'`.
- **Consequences**: Preserves 100% audit provenance while preventing candidate profile contamination.

---
*End of Architecture Decision Records (HBRIDGE-ARCH-ADR-v1.0.3)*
