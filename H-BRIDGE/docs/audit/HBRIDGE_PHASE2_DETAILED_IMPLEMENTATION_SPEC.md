# H-BRIDGE — Phase 2 Detailed Implementation Specification
## Evidence Ingestion Pipeline, Discrete 21-Day Cycle Engine & Provenance Architecture
### Document Reference: HBRIDGE-PHASE2-IMPL-SPEC-v1.0.0

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Component** | Phase 2: Evidence Ingestion & Cycle Processing Subsystem |
| **Date** | 2026-11-17 |
| **Authoring Body** | H-BRIDGE Core Systems Architecture Group |
| **Controlling Plan** | H-BRIDGE Implementation Plan v1.4.5 / ADR-001 through ADR-016 |
| **Database Revision** | `rev_002_adaptive_tables` |
| **Implementation Status** | **SPECIFIED (Awaiting Authorization)** |

---

## 1. Evidence Eligibility Criteria (Tier 2A vs. Tier 2B)

In accordance with ADR-002, ADR-016, and Master Plan §5.1, H-BRIDGE establishes a strict two-tier evidence taxonomy to prevent untrusted behavioral telemetry from corrupting adaptive biometric profiles:

### 1.1 Tier 2A Evidence (Ground-Truth Verified Adaptation)
- **Definition:** Telemetry gathered during sessions where the user has successfully completed a cryptographically verifiable or out-of-band step-up authentication challenge.
- **Accepted Step-Up Challenge Modalities:**
  - `SMS_OTP`: Out-of-band one-time passcode delivered via SMS.
  - `TOTP`: RFC 6238 time-based one-time password generated via authenticator app.
  - `HARDWARE_FIDO2`: WebAuthn / FIDO2 cryptographic assertion signed by client hardware.
  - `BIOMETRIC_DEVICE_CONFIRM`: Device-native secure biometric prompt (e.g. Android BiometricPrompt / iOS LocalAuthentication).
- **Statistical Eligibility:**
  - Marked `is_stepup_verified = True` and `adaptation_eligible = True`.
  - Assigned sample accumulation weight $w_i = 1.0$ (or modality-scaled confidence $w_i \in [0.8, 1.0]$).
  - Admitted into the 27 raw feature accumulation pool for candidate profile mean updates in Phase 3.

### 1.2 Tier 2B Evidence (Passive Telemetry & Shadow Monitoring)
- **Definition:** Telemetry captured during standard low-risk transactions or background risk-scoring evaluations without explicit step-up challenge verification.
- **Operational Routing:**
  - Marked `is_stepup_verified = False` and `adaptation_eligible = False`.
  - Assigned statistical accumulation weight $w_i = 0.0$ in candidate profile mean calculations.
  - Routed exclusively to shadow monitoring, covariate drift tracking, and anomaly baseline statistics.
  - Never mutates active or candidate adaptive profile statistics ($\mu, \sigma$).

### 1.3 Eligibility Decision Matrix
```
+-----------------------------+---------------------+-------------------+----------------------+
| Ingestion Event Scenario    | is_stepup_verified  | adaptation_eligible| Statistical Weight   |
+-----------------------------+---------------------+-------------------+----------------------+
| Successful Step-Up (OTP/FIDO)| True                | True              | w = 1.0 (Tier 2A)    |
| Failed Step-Up Challenge    | False               | False             | EXCLUDED (w = 0.0)   |
| Expired Step-Up Challenge   | False               | False             | EXCLUDED (w = 0.0)   |
| Abandoned Step-Up Challenge | False               | False             | EXCLUDED (w = 0.0)   |
| Passive Routine Transaction | False               | False             | w = 0.0 (Tier 2B)    |
| Spoofed / Unregistered Dev  | False               | False             | REJECTED (403/422)   |
+-----------------------------+---------------------+-------------------+----------------------+
```

---

## 2. Provenance Tracking & Canonical JSON Serialization (RFC 8785)

To guarantee end-to-end non-repudiation, deterministic audit trails, and cryptographically verifiable state transitions, all evidence payloads undergo deterministic canonical serialization adhering strictly to **RFC 8785 (JSON Canonicalization Scheme — JCS)**.

### 2.1 Canonical Serialization Rules
1. **Key Sorting:** JSON object keys must be sorted strictly by UTF-16 code unit order (lexicographical sorting).
2. **Whitespace Stripping:** No whitespace characters (spaces, tabs, newlines) outside quoted strings.
3. **Number Formatting:** Strict IEEE 754 floating-point representation without trailing zeroes or exponent notation where integers suffice.
4. **Character Encoding:** UTF-8 serialization with mandatory escaping of control characters.

### 2.2 Payload Digest Computation
The canonical digest `raw_payload_hash` is computed as:
$$\text{payload\_digest} = \text{SHA-256}(\text{JCS}(\text{evidence\_payload}))$$

This hash serves as:
- The tamper-evident provenance anchor stored in `evidence_transactions.raw_payload_hash`.
- The primary cryptographic deduplication key.
- The hash signed during Maker-Checker governance approvals in Phase 4.

---

## 3. Evidence Transaction Model & Migration Strategy

### 3.1 Relational Storage Schema (`evidence_transactions`)
Evidence transactions are stored in the table created during Phase 1 (`rev_002_adaptive_tables`):

```sql
CREATE TABLE evidence_transactions (
    id VARCHAR(36) NOT NULL PRIMARY KEY,
    cycle_id VARCHAR(36) NOT NULL,
    user_id VARCHAR(36) NOT NULL,
    device_identifier VARCHAR(128) NOT NULL,
    session_id VARCHAR(64) NOT NULL,
    transaction_id VARCHAR(64),
    features JSON NOT NULL,
    is_stepup_verified BOOLEAN NOT NULL DEFAULT 0,
    stepup_type VARCHAR(32),
    weight FLOAT NOT NULL DEFAULT 1.0,
    status VARCHAR(32) NOT NULL DEFAULT 'PENDING',
    raw_payload_hash VARCHAR(64) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    processed_at DATETIME,
    FOREIGN KEY(cycle_id) REFERENCES adaptive_cycles(id) ON DELETE RESTRICT,
    FOREIGN KEY(user_id, device_identifier) REFERENCES devices(user_id, device_identifier) ON DELETE RESTRICT
);

CREATE INDEX idx_evidence_tx_cycle ON evidence_transactions (cycle_id);
CREATE INDEX idx_evidence_tx_status ON evidence_transactions (status);
CREATE INDEX idx_evidence_tx_lookup ON evidence_transactions (user_id, device_identifier, created_at);
CREATE UNIQUE INDEX idx_evidence_tx_dedup ON evidence_transactions (user_id, device_identifier, session_id, raw_payload_hash);
```

### 3.2 Migration Strategy
The schema is already migrated in the live database via `rev_002_adaptive_tables`. No further DDL migrations are required for Phase 2. Phase 2 strictly builds the application service layer on top of this established schema.

---

## 4. Ingestion Pipeline Architecture & Service Contracts

### 4.1 Ingestion Flow Architecture
```mermaid
flowchart TD
    A["Client Biometric Telemetry"] --> B["Evidence Ingestion Endpoint"]
    B --> C{"Composite Device FK Check"}
    C -->|Unregistered| D["Raise 403 Forbidden / Modality Error"]
    C -->|Valid Device| E["Canonicalize JSON (RFC 8785)"]
    E --> F["Compute SHA-256 Digest"]
    F --> G{"Deduplication Check"}
    G -->|Duplicate| H["Return 200 OK (Idempotent Cached Ack)"]
    G -->|Unique| I{"Evaluate Step-Up Eligibility"}
    I -->|Step-Up Succeeded| J["Tier 2A: status='PENDING', w=1.0, is_stepup=True"]
    I -->|Step-Up Failed/Expired| K["status='EXCLUDED', w=0.0, exclusion_reason='OTP_FAILED'"]
    I -->|Passive Telemetry| L["Tier 2B: status='SHADOW', w=0.0, is_stepup=False"]
    J --> M["Attach Active 21-Day Cycle"]
    K --> M
    L --> M
    M --> N["Atomic DB Insert (evidence_transactions)"]
    N --> O["Emit Outbox Telemetry Event"]
```

### 4.2 Pipeline Processing Steps
1. **Device Validation:** Verify that `(user_id, device_identifier)` exists in the baseline `devices` table.
2. **Canonicalization:** Serialize raw features and session metadata via RFC 8785.
3. **Digest Verification:** Compute `raw_payload_hash`.
4. **Idempotency Gate:** Check for existing records matching `(user_id, device_identifier, session_id, raw_payload_hash)`.
5. **Eligibility Routing:** Classify into Tier 2A, Tier 2B, or Excluded.
6. **Cycle Association:** Attach to the current `ACTIVE` cycle for `(user_id, device_identifier)`. If no active cycle exists, provision a new one.
7. **Atomic Persistence:** Write to `evidence_transactions` inside a transactional commit boundary.

---

## 5. Validation Rules, Signature Verification & Deduplication

### 5.1 Telemetry Validation Rules
1. **Feature Vector Format:** `features` must be a valid JSON dictionary containing the standard 27 raw behavioral feature moments (21 BHS + 6 BDS).
2. **Value Bounds:** All numerical features must be finite IEEE 754 floats ($\text{not NaN}$, $\text{not }\pm\infty$). Out-of-range physical extremes are clamped or rejected.
3. **Missing Features:** Features missing due to absent hardware sensors must be omitted from raw feature statistics or marked with null sentinels; derived distance metrics must dynamically apply $z = 1.0$ during inference.
4. **Timestamp Verification:** Client submission timestamp must fall within $\pm 300\text{ seconds}$ of server UTC clock to prevent replay of expired sessions.

### 5.2 Deduplication Invariant
Deduplication is enforced at both the database level and application layer:
- **Application Level:** Fast lookup against `(user_id, device_identifier, session_id, raw_payload_hash)` returns HTTP 200 with the existing transaction ID and state.
- **Database Level:** Unique constraint `idx_evidence_tx_dedup` guarantees that concurrent race conditions trigger an `IntegrityError` which the service catches and handles idempotently without data corruption.

---

## 6. Non-Destructive Exclusion Handler (`status = 'EXCLUDED'`)

### 6.1 Regulatory Compliance & Financial Invariant (ADR-016)
Physical `DELETE` statements on evidence transactions are strictly forbidden. To satisfy financial auditability, bank supervisory oversight, and anti-fraud forensics, all unverified or rejected evidence must be retained permanently.

### 6.2 Exclusion Status Lifecycle
When a step-up challenge fails (e.g. invalid OTP entry), expires (timeout reached), or is abandoned:
- Record is persisted in `evidence_transactions`.
- `status` is set to `'EXCLUDED'`.
- `weight` is set to `0.0`.
- `is_stepup_verified` is set to `False`.
- Exclusion details are recorded with reason codes:
  - `EXCL_001_OTP_INCORRECT`: User provided invalid OTP/challenge response.
  - `EXCL_002_CHALLENGE_TIMEOUT`: Verification expired prior to completion.
  - `EXCL_003_USER_CANCELLED`: Step-up challenge explicitly aborted.
  - `EXCL_004_DEVICE_TAMPER_SUSPECT`: Telemetry indicates device binding anomaly.
- Excluded evidence is indexed for fraud forensic analysis but is ignored by the Phase 3 candidate accumulator query:
  ```sql
  SELECT * FROM evidence_transactions 
  WHERE cycle_id = :cycle_id 
    AND status = 'PENDING' 
    AND is_stepup_verified = 1 
    AND weight > 0.0;
  ```

---

## 7. 21-Day Collection Cycle & 72-Hour Maturation Epoch State Machine

In accordance with ADR-013, the adaptive profile update pipeline operates on discrete, deterministic cycle windows rather than continuous, unstable sliding windows.

### 7.1 State Machine Specification
```mermaid
stateDiagram-v2
    [*] --> OPEN: Initial Cycle Provisioning
    OPEN --> OPEN: Ingest Evidence (Days 1–21)
    OPEN --> MATURING: Elapsed Time >= 21 Days AND Sample Count >= 20
    OPEN --> EXTENDED: Elapsed Time >= 21 Days AND Sample Count < 20 (Rollover)
    EXTENDED --> MATURING: Accumulated Count >= 20 OR Max Rollover (42 Days)
    MATURING --> EVALUATED: 72-Hour Maturation Epoch Complete
    EVALUATED --> CLOSED: Candidate Profile Proposal Generated
    EVALUATED --> ABORTED: Drift Exceeded / Insufficient Confidence
    CLOSED --> [*]
    ABORTED --> [*]
```

### 7.2 State Definitions
1. **`OPEN`**: Cycle is actively accepting new evidence transactions. Standard duration is 21 calendar days (1,814,400 seconds).
2. **`EXTENDED`**: Cycle reached 21 days but failed to satisfy the minimum statistical sample threshold ($N_{\text{min}} = 20$). Extended in 7-day increments up to a hard ceiling of 42 days.
3. **`MATURING`**: Evidence collection is locked. The cycle enters a 72-hour (259,200 seconds) maturation cooling epoch. During this window:
   - Zero new evidence may be added to this cycle.
   - Any late-arriving evidence opens a new subsequent cycle.
   - Fraud investigation teams may retroactively flag compromised sessions.
4. **`EVALUATED`**: Maturation epoch elapsed with zero fraud flags. Statistical moments are computed in Phase 3.
5. **`CLOSED`**: Cycle successfully converted into a profile proposal.
6. **`ABORTED`**: Cycle terminated due to irrecoverable statistical drift, sensor corruption, or manual administrative quarantine.

---

## 8. Low-Frequency Rollover Logic & Boundary Conditions

### 8.1 Low-Frequency User Adaptation Problem
Users with low transaction velocity cannot accumulate sufficient samples ($N \ge 20$) within a standard 21-day collection window. Forcing cycle closure on $N < 20$ introduces high statistical sampling error in Welford variance estimation.

### 8.2 Rollover Extension Rules
1. **Check Condition at Day 21:**
   $$\text{If } (t_{\text{now}} - t_{\text{start}} \ge 21\text{ days}) \text{ and } (N_{\text{valid}} < 20):$$
   Transition state to `EXTENDED`.
2. **Rollover Window:** Extend collection window by 7 additional calendar days.
3. **Maximum Extension Ceiling:** Maximum total collection window is 42 calendar days.
4. **Ceiling Handling ($t \ge 42\text{ days}$):**
   - If $N_{\text{valid}} \ge 10$: Transition to `MATURING` with reduced statistical confidence weighting ($w_{\text{cycle}} = N_{\text{valid}} / 20.0$).
   - If $N_{\text{valid}} < 10$: Abort cycle with status `'ABORTED'` and reason `'INSUFFICIENT_EVIDENCE'`. Active baseline profile is retained without alteration.

---

## 9. Database Schemas, Constraints & Indexes

Phase 2 relies on the following schema structures established in `rev_002_adaptive_tables`:

### 9.1 `adaptive_cycles` Schema
```sql
CREATE TABLE adaptive_cycles (
    id VARCHAR(36) NOT NULL PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL,
    device_identifier VARCHAR(128) NOT NULL,
    cycle_number INTEGER NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'OPEN',
    sample_count INTEGER NOT NULL DEFAULT 0,
    started_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    maturation_starts_at DATETIME,
    closed_at DATETIME,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id, device_identifier) REFERENCES devices(user_id, device_identifier) ON DELETE RESTRICT
);

CREATE INDEX idx_adaptive_cycles_user_device ON adaptive_cycles (user_id, device_identifier);
CREATE INDEX idx_adaptive_cycles_status ON adaptive_cycles (status);
```

---

## 10. Service Interfaces, Method Signatures & Exception Hierarchies

### 10.1 Service Class: `EvidenceIngestionService`
Location: `backend/app/services/adaptive/evidence_service.py`

```python
class EvidenceIngestionService:
    def __init__(self, db_session: Session):
        self.db = db_session

    def ingest_evidence(
        self,
        user_id: str,
        device_identifier: str,
        session_id: str,
        features: Dict[str, float],
        is_stepup_verified: bool,
        stepup_type: Optional[str] = None,
        transaction_id: Optional[str] = None,
        client_timestamp: Optional[datetime] = None,
    ) -> EvidenceIngestionResult:
        """
        Validates, canonicalizes, deduplicates, and ingests biometric evidence.
        Associates transaction with active collection cycle.
        """
        ...

    def exclude_evidence(
        self,
        user_id: str,
        device_identifier: str,
        session_id: str,
        reason_code: str,
        features: Optional[Dict[str, float]] = None,
        stepup_type: Optional[str] = None,
    ) -> EvidenceTransaction:
        """
        Persists non-destructive excluded evidence record (w=0, status='EXCLUDED').
        """
        ...
```

### 10.2 Service Class: `CycleLifecycleService`
Location: `backend/app/services/adaptive/cycle_service.py`

```python
class CycleLifecycleService:
    def __init__(self, db_session: Session):
        self.db = db_session

    def get_or_create_active_cycle(
        self, 
        user_id: str, 
        device_identifier: str
    ) -> AdaptiveCycle:
        """
        Retrieves active OPEN/EXTENDED cycle, or provisions initial cycle.
        """
        ...

    def evaluate_cycle_transition(
        self, 
        cycle_id: str, 
        current_time: Optional[datetime] = None
    ) -> CycleTransitionResult:
        """
        Evaluates 21-day threshold, rollover extension, or maturation entry.
        """
        ...

    def complete_maturation(
        self, 
        cycle_id: str, 
        current_time: Optional[datetime] = None
    ) -> AdaptiveCycle:
        """
        Validates 72-hour cooling epoch completion and marks EVALUATED.
        """
        ...
```

### 10.3 Exception Hierarchy
```python
class AdaptiveSubsystemException(Exception):
    """Base exception for all adaptive subsystem operations."""

class InvalidDeviceBindingException(AdaptiveSubsystemException):
    """Raised when (user_id, device_identifier) is not registered in baseline."""

class TelemetryValidationException(AdaptiveSubsystemException):
    """Raised when feature dictionary contains non-finite values or invalid dimensions."""

class DuplicateEvidenceException(AdaptiveSubsystemException):
    """Raised on exact duplicate ingestion payload; handled idempotently."""

class CycleTransitionException(AdaptiveSubsystemException):
    """Raised when attempting invalid state transition on a collection cycle."""

class MaturationWindowViolationException(AdaptiveSubsystemException):
    """Raised when attempting premature maturation closure (< 72 hours)."""
```

---

## 11. Transaction Boundaries, Commit Points & Rollback Semantics

1. **Atomic Transaction Scope:** Ingestion of an evidence record and the corresponding update to `adaptive_cycles.sample_count` are executed within a single ACID transaction.
2. **Explicit Rollback:** Any schema validation, foreign key violation, or unexpected database exception triggers an immediate `db.rollback()`.
3. **Zero Partial Writes:** Under no circumstances may an evidence transaction be committed without cycle association or vice-versa.
4. **Read Isolation:** Dirty reads are prevented by SQLite WAL mode. Read queries for cycle state observe snapshot isolation.

---

## 12. Logging, Metrics, Audit Trail & Operational Runbook

### 12.1 Structured Logging (RFC 5424 Structured Format)
All events are emitted with structured metadata:
```json
{
  "timestamp": "2026-11-17T21:40:00.123Z",
  "level": "INFO",
  "event": "EVIDENCE_INGESTED",
  "cycle_id": "c7a8b9e0-1234-5678-90ab-cdef12345678",
  "user_id": "usr_991823",
  "device_identifier": "dev_f4a889",
  "tier": "TIER_2A",
  "weight": 1.0,
  "payload_hash": "a591a6d40bf420404a011733cfb7b190d62c65bf0bcda32b57b277d9ad9f146e"
}
```

### 12.2 Operational Metrics Exposed
- `hbridge_evidence_ingested_total{tier="2A|2B", status="PENDING|EXCLUDED"}`
- `hbridge_cycle_state_current{state="OPEN|EXTENDED|MATURING|EVALUATED|CLOSED"}`
- `hbridge_cycle_duration_days_bucket`
- `hbridge_ingestion_latency_ms`

---

## 13. Concurrency Control & Lease Integration

1. **In-Process Lock Manager:** SQLite WAL handles concurrent reads concurrently with a single write lock. Ingestion transactions are short (< 10 ms).
2. **Phase 2 In-Process Testing:** Cycle evaluation in Phase 2 runs in-process via test runners or explicit API triggers.
3. **Lease Coexistence:** Background cycle evaluation queries respect `reconciliation_lease` when integrated into the worker daemon in Phase 5. In Phase 2, write operations use standard SQLite transaction locks.

---

## 14. Error Handling, Retry Policies & Dead-Letter / Quarantine Handling

1. **Database Busy Retries:** On `sqlite3.OperationalError: database is locked`, ingestion services retry up to 5 times with exponential backoff (initial wait 20ms, jittered factor 2.0, max wait 500ms).
2. **Corrupted Feature Payloads:** Ingestion payloads failing JSON validation or containing NaN/infinity are rejected with HTTP 422 Unprocessable Entity and logged to security telemetry.
3. **Quarantine Records:** Suspicious telemetry with severe behavioral anomalies triggering device binding alerts creates an entry in `quarantine_records` with modality isolation.

---

## 15. Fallback Behaviors & Graceful Degradation Paths

1. **Ingestion Degradation:** If the adaptive subsystem encounters an internal exception, the client transaction is **not blocked**. Ingestion failure logs an error, but does not abort the user's primary banking transfer.
2. **Cycle Rollover Fallback:** If cycle evaluation is delayed, evidence continues to be admitted safely into the `OPEN` cycle. The next evaluation pass catches up seamlessly based on elapsed timestamps.

---

## 16. Security Controls, Authorization & Data Privacy

1. **Modality Authorization:** Telemetry ingestion is authenticated against the user's valid session JWT. Telemetry cannot be submitted for `user_id_A` using tokens issued to `user_id_B`.
2. **Biometric Privacy:** Only extracted numerical feature moments (e.g. typing latency, swipe velocity) are transmitted and stored. Raw keystrokes, passwords, and sensitive PII are never collected or stored.
3. **Device Binding:** Composite key `(user_id, device_identifier)` prevents cross-account device spoofing.

---

## 17. Backward Compatibility & Zero-Regression Guarantees

1. **Core Banking System Conservation:**
   - Double-entry ledger settlement remains completely independent of adaptive ingestion.
   - Transaction approval or rejection is governed solely by the current active profile and risk scoring engine.
2. **31-Dimensional Inference Vector:**
   - Feature normalizer continues to output 31 dimensions. Phase 2 services do not alter feature definitions.
3. **Zero Active Profile Mutations in Phase 2:**
   - Phase 2 services perform zero writes to `adaptive_profiles`. Active profiles remain completely immutable throughout Phase 2.

---
*End of Phase 2 Detailed Implementation Specification (HBRIDGE-PHASE2-IMPL-SPEC-v1.0.0)*
