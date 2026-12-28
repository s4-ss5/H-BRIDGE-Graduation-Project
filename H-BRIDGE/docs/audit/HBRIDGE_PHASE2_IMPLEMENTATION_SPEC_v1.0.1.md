> **FREEZE NOTICE — G0 work package T6, effective 2026-11-18.**
> This document is frozen as the Phase 2 implementation reference baseline
> for the recorded G0 authorization
> (`HBRIDGE-CONSOLIDATED-FINAL-G0-AUTHORIZATION-REVIEW` v1.0.1, Amendments
> A1–A2; work packages T1–T7 plus the AC-1 verification subset). The body
> below this header is unchanged verbatim from the pre-freeze text EXCEPT
> for the register/schema corrections marked in the sync note immediately
> following. Later changes must be published as a NEW version and must
> never be made by editing this file.
>
> **G0 REFERENCE SYNC (work package T6, 2026-11-18) — value register & schema:**
>
> 1. The Phase 2 value register is centralized in
>    `backend/app/models/vocabulary.py` (work package T4). Every entry
>    carries a grounding label (FROZEN DDL / MODEL / RECORDED /
>    REPO-EVIDENCE); RECORDED entries await the verbatim §3.6 register sync
>    from the consolidated review and are flagged there.
> 2. §1.3 below: `exclusion_reason_code` values are updated to the ACTIVE
>    register — `ORIGIN_NOT_LIVE_SETTLEMENT` | `ORIGIN_NO_SETTLEMENT_RECEIPT`
>    | `ROLLED_OVER`. The codes `STEP_UP_FAILED`, `STEP_UP_EXPIRED`,
>    `STEP_UP_ABANDONED`, and `FRAUD_DISPUTED` are SUPERSEDED: readable for
>    historical decoding only, never written by active paths.
> 3. The illustrative pseudocode in §2 that returns `"STEP_UP_EXPIRED"` /
>    `"STEP_UP_FAILED"` is retained verbatim as historical narrative; the
>    centralized register governs the codes actually written.
> 4. §5's cycle state machine used `ROLLED_OVER` as a cycle status; the
>    register repurposes rollover as an EXCLUSION code for evidence whose
>    source cycle is superseded before eligibility. Active cycle statuses:
>    `COLLECTING`, `MATURING`, `EVALUATED`, `ABORTED`.
> 5. Schema reference advanced: the live DDL is no longer
>    `rev_002_adaptive_tables` alone; migration `rev_003_receipt_lifecycle`
>    (work package T1) adds the tables `settlement_receipts` and
>    `adaptive_clock_state`, six columns (`adaptive_cycles.extension_count`,
>    `evidence_transactions.payload_digest`,
>    `evidence_transactions.client_observed_at`,
>    `transactions.data_origin`, `step_up_challenges.consumed`,
>    `step_up_challenges.consumed_at`), four indexes, and the ten-trigger
>    registry (T1–T9 + `trg_transactions_origin_immutable`). Receipt
>    statuses: `UNCONSUMED`/`CONSUMED`. Clock states:
>    `UNINITIALIZED`/`ACTIVE` (table created EMPTY). Ground truth:
>    `backend/alembic/versions/rev_003_receipt_lifecycle.py`.

# H-BRIDGE — Phase 2 Detailed Implementation Specification (v1.0.1)
## Evidence Ingestion Pipeline, Server-Side Step-Up Verification & Discrete 21-Day Cycle Engine
### Document Reference: HBRIDGE-PHASE2-IMPL-SPEC-v1.0.1

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Component** | Phase 2: Evidence Ingestion & Cycle Processing Subsystem |
| **Document Version** | 1.0.1 (Reconciled with Live Schema & Master Plan v1.4.5) |
| **Date** | 2026-11-17 |
| **Authoring Body** | H-BRIDGE Architecture & Verification Group |
| **Live Database DDL** | `rev_002_adaptive_tables` (as authored) → advanced by `rev_003_receipt_lifecycle` (G0 work package T1, 2026-11-18; see sync note above) |
| **Controlling Plan** | Master Plan v1.4.5 / ADR-001 through ADR-016 |
| **Implementation Status** | **SPECIFIED (Execution Blocked Pending User Authorization)** |

---

## 1. Evidence Eligibility Criteria & Two-Tier Architecture

H-BRIDGE implements a strict two-tier evidence taxonomy to isolate ground-truth behavioral adaptation from unverified routine telemetry:

### 1.1 Tier 2A Evidence (Ground-Truth Verified Adaptation)
- **Eligibility Requirement:** Telemetry must be bound to a financial transaction where the server has verified an out-of-band step-up authentication challenge (`StepUpChallenge.is_verified == True`).
- **Storage Classification:**
  - `evidence_tier = 'TIER_2A_STEP_UP'`
  - `is_step_up_verified = True`
  - `status = 'COLLECTING'`
- **Statistical Weight:** Assigned nominal accumulation weight $w_i = 1.0$.
- **Cycle Impact:** Admitted into `adaptive_cycles.tier_2a_count`. Gated for candidate profile mean accumulation in Phase 3.

### 1.2 Tier 2B Evidence (Passive Telemetry & Shadow Monitoring)
- **Eligibility Requirement:** Routine transaction telemetry where no step-up challenge was triggered.
- **Storage Classification:**
  - `evidence_tier = 'TIER_2B_PASSIVE'`
  - `is_step_up_verified = False`
  - `status = 'COLLECTING'`
- **Statistical Weight:** Assigned accumulation weight $w_i = 0.0$.
- **Cycle Impact:** Increments `adaptive_cycles.tier_2b_count` and `sample_count`, but **NEVER counts toward the 15-sample maturation threshold**. Excluded from candidate profile updates.

### 1.3 Non-Destructive Excluded Evidence
- **Eligibility Requirement:** Step-up challenge was initiated but failed (e.g. incorrect OTP, attempts $\ge 3$), expired, or was abandoned.
- **Storage Classification:**
  - `evidence_tier = 'TIER_2A_STEP_UP'` (or `TIER_2B_PASSIVE`)
  - `is_step_up_verified = False`
  - `status = 'EXCLUDED'`
  - `exclusion_reason_code` ∈ active exclusion register: `'ORIGIN_NOT_LIVE_SETTLEMENT'` | `'ORIGIN_NO_SETTLEMENT_RECEIPT'` | `'ROLLED_OVER'` (authoritative register: `backend/app/models/vocabulary.py`; `'STEP_UP_FAILED'`/`'STEP_UP_EXPIRED'`/`'STEP_UP_ABANDONED'`/`'FRAUD_DISPUTED'` are SUPERSEDED — historical decoding only, never written by active paths)
- **Statistical Weight:** $w_i = 0.0$. Retained permanently in the database for auditability and fraud investigation.

---

## 2. Server-Side Step-Up Security Verification Pipeline

To eliminate client-side spoofing, the client **never** passes `is_step_up_verified`. The server verifies step-up validity by executing the following pipeline:

```python
def verify_evidence_tier_server_side(
    db: Session,
    transaction_id: int,
    user_id: int,
    device_identifier: str,
    observed_at: datetime
) -> Tuple[str, bool, Optional[str]]:
    """
    Server-side verification of transaction step-up challenge status.
    Returns: (evidence_tier, is_step_up_verified, exclusion_reason_code)
    """
    # 1. Verify transaction exists and matches user/device binding
    tx = db.query(Transaction).filter(Transaction.id == transaction_id).first()
    if not tx:
        raise InvalidTransactionBindingException(f"Transaction {transaction_id} not found.")
    
    if tx.account.user_id != user_id:
        raise CrossUserViolationException("Transaction does not belong to authenticated user.")

    # 2. Query step_up_challenges for this transaction
    challenge = (
        db.query(StepUpChallenge)
        .filter(StepUpChallenge.transaction_id == transaction_id)
        .order_by(StepUpChallenge.id.desc())
        .first()
    )

    if not challenge:
        # No step-up challenge was triggered; routine transaction -> Tier 2B Passive
        return ("TIER_2B_PASSIVE", False, None)

    # 3. Step-up challenge was triggered: check expiration
    challenge_exp = challenge.expires_at
    if challenge_exp.tzinfo is None:
        challenge_exp = challenge_exp.replace(tzinfo=timezone.utc)
    
    obs_time = observed_at if observed_at.tzinfo else observed_at.replace(tzinfo=timezone.utc)
    if obs_time > challenge_exp:
        return ("TIER_2A_STEP_UP", False, "STEP_UP_EXPIRED")

    # 4. Check verification status and attempt limits
    if challenge.is_verified and challenge.attempts <= 3:
        return ("TIER_2A_STEP_UP", True, None)
    else:
        return ("TIER_2A_STEP_UP", False, "STEP_UP_FAILED")
```

---

## 3. Provenance Tracking & RFC 8785 Canonical Digest Computation

1. **Feature Canonicalization:** Raw observed feature moments are canonicalized using RFC 8785 (JSON Canonicalization Scheme) via `rfc8785.dumps(raw_features)`.
2. **Digest Computation:**
   $$\text{payload\_digest} = \text{SHA-256}(\text{JCS}(\text{raw\_features}))$$
3. **Storage inside `raw_features_json`:** Since `rev_002_adaptive_tables` provides `raw_features_json TEXT`, the JSON payload is structured as:
   ```json
   {
     "features": {
       "keystroke_dwell_time_mean": 112.4,
       "touch_swipe_velocity_mean": 245.8,
       ...
     },
     "metadata": {
       "payload_digest": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
       "canonicalization": "RFC_8785",
       "session_id": "sess_88921a",
       "client_timestamp": "2026-11-17T20:30:00Z"
     }
   }
   ```
4. **Integrity Guarantee:** The `payload_digest` ensures tamper-evidence. If features are modified post-ingestion, the SHA-256 digest comparison will fail.

---

## 4. Reconciled Database Schema & Entity Relationships

The implementation aligns directly with the actual DDL in `rev_002_adaptive_tables.py`:

### 4.1 `evidence_transactions`
```sql
CREATE TABLE evidence_transactions (
    id VARCHAR(36) NOT NULL PRIMARY KEY,
    cycle_id VARCHAR(36) NOT NULL,
    transaction_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    device_identifier VARCHAR(64) NOT NULL,
    raw_features_json TEXT NOT NULL,
    evidence_tier VARCHAR(20) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'COLLECTING',
    exclusion_reason_code VARCHAR(40),
    observed_at DATETIME NOT NULL,
    is_step_up_verified BOOLEAN NOT NULL DEFAULT 0,
    CONSTRAINT uq_evidence_tx UNIQUE (transaction_id),
    FOREIGN KEY(cycle_id) REFERENCES adaptive_cycles(id) ON DELETE CASCADE,
    FOREIGN KEY(transaction_id) REFERENCES transactions(id) ON DELETE RESTRICT,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE RESTRICT,
    FOREIGN KEY(user_id, device_identifier) REFERENCES devices(user_id, device_identifier) ON DELETE RESTRICT
);
```

### 4.2 `adaptive_cycles`
```sql
CREATE TABLE adaptive_cycles (
    id VARCHAR(36) NOT NULL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    device_identifier VARCHAR(64) NOT NULL,
    cycle_number INTEGER NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'COLLECTING',
    started_at DATETIME NOT NULL,
    closes_at DATETIME NOT NULL,
    maturation_due_at DATETIME NOT NULL,
    sample_count INTEGER NOT NULL DEFAULT 0,
    tier_2a_count INTEGER NOT NULL DEFAULT 0,
    tier_2b_count INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME NOT NULL,
    CONSTRAINT uq_user_dev_cycle UNIQUE (user_id, device_identifier, cycle_number),
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE RESTRICT,
    FOREIGN KEY(user_id, device_identifier) REFERENCES devices(user_id, device_identifier) ON DELETE RESTRICT
);
```

---

## 5. Discrete 21-Day Cycle Engine & Rollover State Machine

```mermaid
stateDiagram-v2
    [*] --> COLLECTING: Cycle Provisioned (Day 0)
    COLLECTING --> COLLECTING: Ingest Evidence (Days 0–21)
    COLLECTING --> MATURING: T >= closes_at AND tier_2a_count >= 15
    COLLECTING --> ROLLED_OVER: T >= closes_at AND tier_2a_count < 15 AND extensions < 2
    ROLLED_OVER --> COLLECTING: Extension Applied (+21 days, extensions++)
    COLLECTING --> ABORTED: T >= closes_at AND tier_2a_count < 15 AND extensions == 2
    MATURING --> EVALUATED: T >= maturation_due_at (72 hours elapsed)
    EVALUATED --> [*]: Phase 3 Welford Evaluation
    ABORTED --> [*]: Retain Baseline Profile Unmodified
```

### 5.1 Cycle State Transition Invariants
1. **Initial Provisioning:** When evidence is ingested for a user/device with no active cycle, a cycle is created:
   - `cycle_number` = $(\max(\text{existing}) + 1)$ or $1$.
   - `started_at = T_0`
   - `closes_at = T_0 + 21\text{ days}`
   - `maturation_due_at = closes_at + 72\text{ hours}`
   - `status = 'COLLECTING'`
2. **Collection Gating:** During collection, `sample_count`, `tier_2a_count`, and `tier_2b_count` are incremented atomically with evidence insertion.
3. **Evaluation at `closes_at`:**
   - If `tier_2a_count >= 15`: Status transitions to `'MATURING'`. No new evidence may be added to this cycle.
   - If `tier_2a_count < 15`: Cycle is extended by 21 days (`closes_at = closes_at + 21\text{ days}`, `maturation_due_at = closes_at + 72\text{ hours}`). Allowed at most twice (maximum 63 days).
   - If `tier_2a_count < 15` after 2 extensions: Status transitions to `'ABORTED'`, `sample_count` is locked, and no proposal is generated.
4. **Maturation Epoch:** Cycle remains in `'MATURING'` for exactly 72 hours. At `T >= maturation_due_at`, cycle transitions to `'EVALUATED'`.

---

## 6. Service Contracts & Method Signatures

### 6.1 `EvidenceIngestionService`
Location: `backend/app/services/adaptive/evidence_service.py`

```python
class EvidenceIngestionService:
    def __init__(self, db: Session):
        self.db = db

    def ingest_evidence(
        self,
        transaction_id: int,
        user_id: int,
        device_identifier: str,
        raw_features: Dict[str, float],
        session_id: Optional[str] = None,
        client_timestamp: Optional[datetime] = None,
    ) -> EvidenceIngestionResult:
        """
        Validates telemetry, performs server-side step-up lookup, computes RFC 8785 digest,
        associates with active cycle, and commits evidence atomically.
        """
        ...
```

### 6.2 `CycleLifecycleService`
Location: `backend/app/services/adaptive/cycle_service.py`

```python
class CycleLifecycleService:
    def __init__(self, db: Session):
        self.db = db

    def get_or_provision_active_cycle(
        self,
        user_id: int,
        device_identifier: str,
        current_time: Optional[datetime] = None
    ) -> AdaptiveCycle:
        """
        Retrieves current COLLECTING cycle or provisions initial cycle.
        """
        ...

    def evaluate_cycle_boundary(
        self,
        cycle_id: str,
        current_time: Optional[datetime] = None
    ) -> CycleTransitionResult:
        """
        Evaluates 21-day closes_at boundary, handles 15-sample gating or 21-day rollover.
        """
        ...

    def evaluate_maturation_completion(
        self,
        cycle_id: str,
        current_time: Optional[datetime] = None
    ) -> AdaptiveCycle:
        """
        Validates 72-hour cooling epoch and marks cycle EVALUATED.
        """
        ...
```

---

## 7. Zero-Regression & Banking Conservation Guarantees

1. **Banking Balances:** Phase 2 services perform zero writes to accounts or ledger tables. Ingestion failure does not reject valid financial transfers.
2. **31-Dimensional Inference:** All inference pipelines continue to receive 31-dimensional serving vectors.
3. **Adaptive Profiles:** Phase 2 performs zero writes to `adaptive_profiles`. Active profiles remain completely unchanged.

---
*End of Phase 2 Detailed Implementation Specification (HBRIDGE-PHASE2-IMPL-SPEC-v1.0.1)*
