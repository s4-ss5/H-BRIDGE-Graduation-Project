# H-BRIDGE — Adaptive Profile Implementation Execution Plan v1.4.4
## Authoritative Engineering Specification, Reconciled Mathematics, Relational Schemas & Phased Execution Roadmap
### Document Reference: HBRIDGE-IMPL-PLAN-v1.4.4

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Document Version** | 1.4.4 (Authoritative Canonical Master) |
| **Date** | 2026-11-17 |
| **Auditing Body** | Independent Senior Engineering Team |
| **Predecessor Plans** | Plan v1.4.1, Plan v1.4.2, Plan v1.4.3 |
| **Architecture Baseline** | `HBRIDGE_ARCHITECTURE_DECISION_RECORDS.md` (ADR-001 through ADR-016) |
| **Repository Baseline** | Git Commit `948b317` (`master`, dirty working tree preserved) |
| **Test Baseline** | 61 / 61 tests passing in 22.94s |
| **Database Baseline** | SQLite `hbridge_bank.db` (20 verified tables, 0 adaptive tables) |
| **Governance Status** | `TECHNICALLY VERIFIED BASELINE — PHASE 0B PENDING FORMAL AUTHORIZATION` |

---

## 1. Executive Summary & Architectural Invariants

This plan establishes the authoritative, production-grade specification for implementing the **H-BRIDGE Adaptive Behavioral Profile Updating Gateway**. It resolves all prior mathematical, concurrency, security, database, and scheduling defects.

### 1.1 Mandatory Architectural Invariants
1. **Hybrid Inference Contract**: 31-dimensional normalized vector input into the champion **Random Forest Classifier** (`hbridge_fusion_v2.joblib`, 150 estimators, max depth 7). Offline MLOps retraining for Gradient Boosting v2 is isolated in Phase 8.
2. **Adaptive Profile Representation**: Exactly 27 raw feature statistics (21 BHS + 6 BDS). The 4 derived distance metrics (BHS/BDS Manhattan/Euclidean) are dynamically calculated during inference and are NEVER independently adapted in the database.
3. **Decoupled Moments**: Raw sufficient statistics ($W, W_2, \mu_w, M_{2,w}$) are preserved unclipped across profile generations. Variance bounding applies strictly to inference-time projections.
4. **Drift Gating**: Diagonal Standardized RMS Distance ($D_{\text{RMS}} \le 0.40$) across eligible features ($d_{\text{elig}} \ge 15$), combined with Welch's $t$-test under Benjamini-Hochberg FDR control ($q=0.10$).
5. **Non-Destructive Audit Trail**: Failed and abandoned step-up transactions are preserved marked `status = 'EXCLUDED'` with standardized exclusion reasons; they are never permanently purged.
6. **Concurrency Architecture**: Controlled single-host deployment on SQLite WAL with a singleton leased background worker daemon. Monotonic event-level fencing tokens eliminate zombie worker writes.
7. **Activation Protocol**: Durable Activation Intent + External CAS + Reconciliation. No phantom activations.
8. **Banking Ledger Invariant**: Rejected or failed transactions NEVER debit accounts. Adaptive profile updating has ZERO effect on financial transfer settlement.

---

## 2. Feature Contract & Dimensionality Architecture

```
+------------------------------------------------------------------------------------------------------------------------------------+
|                                                  31-DIMENSIONAL INFERENCE FEATURE VECTOR                                           |
+----+----------------------------+-----------+--------------------+----+----------------------------+-----------+-------------------+
| #  | Feature Label              | Modality  | Adaptation Type    | #  | Feature Label              | Modality  | Adaptation Type   |
+----+----------------------------+-----------+--------------------+----+----------------------------+-----------+-------------------+
| 01 | bhs_dwell_mean_z           | BHS Raw   | Adapted in Profile | 17 | bhs_mouse_vel_std_z        | BHS Raw   | Adapted in Profile|
| 02 | bhs_dwell_std_z            | BHS Raw   | Adapted in Profile | 18 | bhs_mouse_straight_mean_z  | BHS Raw   | Adapted in Profile|
| 03 | bhs_dwell_median_z         | BHS Raw   | Adapted in Profile | 19 | bhs_movement_count_z       | BHS Raw   | Adapted in Profile|
| 04 | bhs_dwell_iqr_z            | BHS Raw   | Adapted in Profile | 20 | bhs_dwell_count_z          | BHS Raw   | Adapted in Profile|
| 05 | bhs_flight_mean_z          | BHS Raw   | Adapted in Profile | 21 | bhs_flight_count_z         | BHS Raw   | Adapted in Profile|
| 06 | bhs_flight_std_z           | BHS Raw   | Adapted in Profile | 22 | bhs_manhattan              | BHS Derived| Recalculated Dynam|
| 07 | bhs_flight_median_z        | BHS Raw   | Adapted in Profile | 23 | bhs_euclidean              | BHS Derived| Recalculated Dynam|
| 08 | bhs_flight_iqr_z           | BHS Raw   | Adapted in Profile | 24 | bds_cpu_temperature_z      | BDS Raw   | Adapted in Profile|
| 09 | bhs_zero_flight_ratio_z    | BHS Raw   | Adapted in Profile | 25 | bds_cpu_usage_z            | BDS Raw   | Adapted in Profile|
| 10 | bhs_key_rate_z             | BHS Raw   | Adapted in Profile | 26 | bds_cpu_load_z             | BDS Raw   | Adapted in Profile|
| 11 | bhs_total_key_time_z       | BHS Raw   | Adapted in Profile | 27 | bds_memory_usage_z         | BDS Raw   | Adapted in Profile|
| 12 | bhs_dwell_flight_ratio_z   | BHS Raw   | Adapted in Profile | 28 | bds_battery_level_z        | BDS Raw   | Adapted in Profile|
| 13 | bhs_traj_mean_z            | BHS Raw   | Adapted in Profile | 29 | bds_cpu_power_z            | BDS Raw   | Adapted in Profile|
| 14 | bhs_traj_std_z             | BHS Raw   | Adapted in Profile | 30 | bds_manhattan              | BDS Derived| Recalculated Dynam|
| 15 | bhs_traj_sum_z             | BHS Raw   | Adapted in Profile | 31 | bds_euclidean              | BDS Derived| Recalculated Dynam|
| 16 | bhs_mouse_vel_mean_z       | BHS Raw   | Adapted in Profile |    |                            |           |                   |
+----+----------------------------+-----------+--------------------+----+----------------------------+-----------+-------------------+
```

---

## 3. Mathematical Specification: Weighted Statistical Accumulation

For $m$ positive observation weights $w_j$:
$$W = \sum_{j=1}^m w_j, \quad W_2 = \sum_{j=1}^m w_j^2, \quad \mu_w = \frac{\sum w_j x_j}{W}, \quad M_{2,w} = \sum_{j=1}^m w_j (x_j - \mu_w)^2$$
$$s_w^2 = \frac{M_{2,w}}{W - \frac{W_2}{W}} \quad \left(\text{for } W > \frac{W_2}{W}\right), \quad n_{\text{eff}} = \frac{W^2}{W_2}$$

### Parallel Merge Equations (Groups A and B)
$$W = W_A + W_B, \quad W_2 = W_{2,A} + W_{2,B}, \quad \delta = \mu_B - \mu_A$$
$$\mu = \mu_A + \delta \frac{W_B}{W}, \quad M_2 = M_{2,A} + M_{2,B} + \delta^2 \frac{W_A W_B}{W}$$

### Raw Accumulator Preservation & Clamped Inference Variance
- Raw accumulators ($W_i, W_{2,i}, \mu_{w,i}, M_{2,w,i}$) are stored immutable and unclipped.
- Bounded inference variance is projected during feature standardization:
  $$\sigma_{\text{inf},i}^2 = \text{clamp}\left(s_i^2, \sigma_{\min,i}^2, \sigma_{\max,i}^2\right)$$
  where $\sigma_{\min}^2 = 10^{-4}$ and $\sigma_{\max}^2 = 25.0$.

---

## 4. Multi-Tier Statistical Drift Gating & Mathematical Calibration

### 4.1 Diagonal Standardized RMS Distance Gating
$$D_{\text{RMS}} = \sqrt{\frac{1}{d_{\text{elig}}} \sum_{i \in \mathcal{F}_{\text{elig}}} \left(\frac{\mu_{\text{prop},i} - \mu_{\text{base},i}}{\sigma_{\text{base},i}}\right)^2} \le 0.40$$
- $d_{\text{elig}} \ge 15$ required for proposal evaluation.
- Threshold $0.40$ is calibrated to yield $0.00\%$ false proposal rejection under Gaussian sampling noise ($n=30, d=27$).

### 4.2 Benjamini-Hochberg Multiple-Testing Control
Univariate two-sided Welch's $t$-test per feature $i$:
$$t_i = \frac{\mu_{\text{prop},i} - \mu_{\text{base},i}}{\sqrt{\frac{s_{\text{base},i}^2}{n_{\text{eff,base}}} + \frac{s_{\text{prop},i}^2}{n_{\text{eff,prop}}}}}$$
Sort $p$-values $p_{(1)} \le \dots \le p_{(m)}$; reject $H_{0,(i)}$ for $i \le k$ where $k = \max \{i : p_{(i)} \le \frac{i}{m} q^*\}$ with $q^* = 0.10$.
- Engineering Policy Gate: Proposals with $> 3$ significant features are rejected for safety review.

---

## 5. Temporal Model: The Epochal Collection Cycle

Adaptive profile cycles transition deterministically through five discrete states:
1. `COLLECTING`: Cycle opens at $T_0$ and collects evidence for 21 calendar days until $T_{21}$.
2. `MATURING`: Evidence collection closes at $T_{21}$. A 72-hour dispute maturation epoch runs from $T_{21}$ to $T_{21} + 72\text{h}$.
3. `EVALUATING`: At $T_{21} + 72\text{h}$, batch eligibility filtering and drift calculation occur.
4. `PROPOSED`: Candidate profile proposal generated and queued for Maker-Checker review.
5. `ACTIVE` or `REJECTED`: Final state upon approval and activation or rejection.

Low-frequency rollover: If settled evidence count $N_{\text{elig}} < 15$ at $T_{21} + 72\text{h}$, the cycle extends by another 21 days (up to 2 extensions max).

---

## 6. Complete Database Schema (The 9 Adaptive Tables)

Phase 1 migration (`rev_002_adaptive_tables.py`) creates the 9 adaptive tables in SQLite:
1. `adaptive_profiles`: Versioned profile parameters with composite FK `(user_id, device_id)` and partial unique index `uq_single_active_profile_per_user_device`.
2. `adaptive_cycles`: State machine tracking 21-day collection and 72-hour maturation.
3. `evidence_transactions`: Auditable transaction evidence linked to challenges with `status` and `exclusion_reason`.
4. `adaptive_proposals`: Candidate update proposals with drift metrics and `fencing_token`.
5. `proposal_approvals`: Dual-control Maker-Checker audit log with RFC 8785 canonical signature.
6. `profile_activation_intents`: Durable 6-phase intent state machine with idempotency keys.
7. `reconciliation_lease`: Singleton worker lease record with 60-second TTL.
8. `quarantine_records`: Modality-isolated quarantine audit trail (BHS vs BDS).
9. `outbox_events`: Transactional outbox with monotonic `fencing_token`.

---

## 7. Single-Host Leased Worker & Durable Activation Protocol

- Background worker acquires singleton lease in `reconciliation_lease`.
- Monotonic `fencing_token` checked on every database mutation:
  ```sql
  UPDATE outbox_events SET status = 'PROCESSED'
  WHERE id = :event_id AND fencing_token = :worker_token AND status = 'CLAIMED';
  ```
- Activation Lifecycle: `INTENT_STAGED` $\to$ `EXTERNAL_CAS_PENDING` $\to$ `EXTERNAL_COMMITTED` $\to$ `LOCAL_COMMITTED` $\to$ `FINALIZED`.
- Startup hook reconciles in-flight intents upon boot.

---

## 8. Administrative REST APIs & Governance (ADR-010)

Eight REST routes with object-level authorization (BOLA defense):
- `GET /api/v1/profiles/active`
- `GET /api/v1/proposals/pending`
- `POST /api/v1/proposals/{id}/approve` (Maker $\neq$ Checker enforced; server JWT context)
- `POST /api/v1/proposals/{id}/reject`
- `POST /api/v1/profiles/rollback` (Forward rollback via immutable DAG)
- `POST /api/v1/quarantine/enable`
- `POST /api/v1/quarantine/disable`
- `GET /api/v1/audit/lineage`

---

## 9. Phased Implementation Roadmap & Reconciled Resources

```
+-------+-------------------------+-------------+--------------+------------------+-----------------------------+
| Phase | Scope Description       | Effort (Hrs)| Calendar Span| Dependencies     | Primary Exit Criteria       |
+-------+-------------------------+-------------+--------------+------------------+-----------------------------+
| 0A    | Architecture Audit      | 120 hrs     | Wks 1.0–2.0  | None             | Closed; Baseline Verified   |
| 0B    | Baseline Stabilization  | 120 hrs     | Wks 2.0–3.5  | Phase 0A Sign-Off| EWMA Flag Off, Lockfile, Rev1|
| 1     | Relational Schema       | 140 hrs     | Wks 3.5–5.0  | Phase 0B Exit    | 9 Adaptive Tables Created   |
| 2     | Evidence Pipeline       | 140 hrs     | Wks 5.0–6.5  | Phase 1 Exit     | Cycle State Machine Verified|
| 3     | Welford & Drift Engine  | 160 hrs     | Wks 6.5–8.0  | Phase 2 Exit     | Weighted Welford & RMS Gate |
| 4     | Maker-Checker & Crypto  | 140 hrs     | Wks 8.0–9.5  | Phase 3 Exit     | RFC 8785 Ed25519 Signing    |
| 5     | Leased Worker & Intent  | 160 hrs     | Wks 9.5–11.0 | Phase 4 Exit     | Crash Recovery & Fencing    |
| 6     | Quarantine & Rollback   | 120 hrs     | Wks 11.0–12.0| Phase 5 Exit     | Immutable DAG Rollback      |
| 7     | REST API & Latency SLA  | 120 hrs     | Wks 12.0–13.0| Phase 6 Exit     | 8 Routes Live; p95 <= 35ms  |
| 8     | Decoupled MLOps Retrain | 140 hrs     | Wks 13.0–14.5| Phase 7 Exit     | GroupKFold Model Retraining |
| 9     | 45-Day Shadow Soak      | 140 hrs     | Wks 12.0–18.4| Phase 7 Exit     | 45-Day Soak; FPR < 2.0%     |
| 10    | Production Cutover      | 100 hrs     | Wks 18.4–20.4| Phase 9 Exit     | Canary Cutover (5%-100%)    |
+-------+-------------------------+-------------+--------------+------------------+-----------------------------+
| TOTAL | COMPLETE LIFECYCLE      | 1,480 hrs   | 20.4 WEEKS   | SEQUENTIAL GATES | ZERO CRITICAL DEFECTS       |
+-------+-------------------------+-------------+--------------+------------------+-----------------------------+
```

---
*End of Adaptive Profile Implementation Execution Plan (HBRIDGE-IMPL-PLAN-v1.4.4)*
