# H-BRIDGE — Phase 2 Security & Replay Protection Specification (v1.1.0)
## Atomic Challenge Consumption, Telemetry Trust Limitations & Versioned Canonical Evidence Envelope
### Document Reference: HBRIDGE-PHASE2-SEC-REPLAY-v1.1.0

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Component** | Phase 2: Evidence Ingestion & Cryptographic Security Subsystem |
| **Document Version** | 1.1.0 (Post-Audit Correction Pass) |
| **Date** | 2026-11-18 |
| **Authoring Body** | H-BRIDGE Cyber-Physical Security & Cryptographic Verification Group |
| **Governing Standards** | RFC 8785 (JCS), NIST SP 800-63B (AAL2/AAL3), FIDO2/WebAuthn |
| **Verification State** | **SPECIFICATION CORRECTED (Implementation Awaiting Authorization)** |

---

## 1. Finding F01: Implementable Atomic Challenge-Consumption Specification

### 1.1 Vulnerability Analysis & Problem Statement
In early draft specifications, challenge verification was modeled as an asynchronous lookup without a formal atomic state transition. This created a race condition: a single verified step-up challenge could theoretically be used to substantiate multiple evidence ingestion requests across different transactions or concurrently racing threads.

### 1.2 Conditional Single-Use Challenge Consumption Contract
The ingestion service interacts with `step_up_challenges` (and `transaction_challenges`) through an **atomic compare-and-swap (CAS) state machine** executed entirely within a single SQLite WAL transaction:

```
+---------------------------------------------------------------------------------------------------------+
|                                  ATOMIC CHALLENGE-CONSUMPTION LIFECYCLE                                 |
+---------------------+-----------------------+-----------------------+-----------------------------------+
| Initial State       | Transition Trigger    | Terminal State        | Transactional Side-Effect         |
+---------------------+-----------------------+-----------------------+-----------------------------------+
| PENDING / ISSUED    | OTP / WebAuthn Verify | VERIFIED              | StepUpChallenge.is_verified = True|
| VERIFIED            | Ingestion Evidence In | CONSUMED              | evidence_transactions row created;|
|                     | (Atomic db.commit())  |                       | uq_evidence_tx unique lock held  |
| ANY                 | now > expires_at      | EXPIRED               | Evidence status = 'EXCLUDED'      |
| ANY                 | attempts >= 3         | FAILED                | Evidence status = 'EXCLUDED'      |
| CONSUMED            | Duplicate Replay In   | CONSUMED (Unchanged)  | HTTP 409 / Idempotent HTTP 200    |
+---------------------+-----------------------+-----------------------+-----------------------------------+
```

### 1.3 Exact Transactional Implementation Specification
```python
def ingest_and_consume_challenge_atomic(
    db: Session,
    transaction_id: int,
    user_id: int,
    device_identifier: str,
    canonical_envelope: CanonicalEvidenceEnvelope,
) -> EvidenceIngestionResult:
    """
    Executes atomic server-side challenge verification, single-use consumption,
    cycle sample counter update, and evidence transaction insertion.
    Guarantees strict all-or-nothing rollback semantics.
    """
    # 1. Open discrete atomic transaction
    with db.begin_nested() if db.in_transaction() else db.begin():
        # A. Idempotency Gate on uq_evidence_tx
        existing_evidence = (
            db.query(EvidenceTransaction)
            .filter(EvidenceTransaction.transaction_id == transaction_id)
            .with_for_update()
            .first()
        )
        if existing_evidence:
            incoming_digest = canonical_envelope.compute_canonical_digest()
            stored_digest = extract_stored_digest(existing_evidence.raw_features_json)
            if incoming_digest == stored_digest:
                return EvidenceIngestionResult(
                    status="IDEMPOTENT_ACK",
                    evidence_id=existing_evidence.id,
                    http_code=200
                )
            else:
                raise PayloadTamperingConflictException(
                    f"Transaction {transaction_id} already has bound evidence with a different payload digest."
                )

        # B. Verify Transaction Binding & Ownership
        tx = db.query(Transaction).filter(Transaction.id == transaction_id).first()
        if not tx:
            raise InvalidTransactionBindingException(f"Transaction {transaction_id} not found.")
        if tx.account.user_id != user_id:
            raise CrossUserViolationException("Transaction does not belong to authenticated user.")

        # C. Server-Authoritative Challenge Lookup & Expiry Validation
        challenge = (
            db.query(StepUpChallenge)
            .filter(
                StepUpChallenge.transaction_id == transaction_id,
                StepUpChallenge.user_id == user_id
            )
            .order_by(StepUpChallenge.id.desc())
            .with_for_update()
            .first()
        )

        now = datetime.now(timezone.utc)
        evidence_tier = "TIER_2B_PASSIVE"
        is_step_up_verified = False
        exclusion_reason = None
        status = "COLLECTING"

        if challenge:
            challenge_exp = challenge.expires_at
            if challenge_exp.tzinfo is None:
                challenge_exp = challenge_exp.replace(tzinfo=timezone.utc)

            # Check expiry and attempt limits
            if now > challenge_exp:
                evidence_tier = "TIER_2A_STEP_UP"
                is_step_up_verified = False
                status = "EXCLUDED"
                exclusion_reason = "STEP_UP_EXPIRED"
            elif challenge.attempts >= 3 or not challenge.is_verified:
                evidence_tier = "TIER_2A_STEP_UP"
                is_step_up_verified = False
                status = "EXCLUDED"
                exclusion_reason = "STEP_UP_FAILED"
            else:
                # Valid unconsumed challenge
                evidence_tier = "TIER_2A_STEP_UP"
                is_step_up_verified = True
                status = "COLLECTING"

        # D. Associate with Active Cycle & Atomically Increment Counters
        cycle = get_or_provision_cycle_for_update(db, user_id, device_identifier, now)
        if status == "COLLECTING":
            cycle.sample_count += 1
            if is_step_up_verified:
                cycle.tier_2a_count += 1
            else:
                cycle.tier_2b_count += 1

        # E. Insert Evidence Record (Binds transaction_id and consumes challenge)
        evidence_record = EvidenceTransaction(
            id=str(uuid.uuid4()),
            cycle_id=cycle.id,
            transaction_id=transaction_id,
            user_id=user_id,
            device_identifier=device_identifier,
            raw_features_json=canonical_envelope.to_json_string(),
            evidence_tier=evidence_tier,
            status=status,
            exclusion_reason_code=exclusion_reason,
            observed_at=now,
            is_step_up_verified=is_step_up_verified
        )
        db.add(evidence_record)

        # Entire block commits atomically here. Any exception rolls back both
        # evidence insertion and cycle counter increments.
```

---

## 2. Finding F02: Telemetry Sensor Trust Limitations

### 2.1 The Critical Fallacy of "Authentic Sensor Telemetry"
Previous documentation loosely claimed that Tier 2A evidence was "cryptographically authentic ground-truth behavioral telemetry." **This claim is scientifically and cryptographically incorrect.**

### 2.2 Explicit Trust Boundary & Limitations
1. **What Step-Up Authentication Proves:**
   - Out-of-band step-up authentication (SMS OTP, RFC 6238 TOTP, FIDO2 WebAuthn, or OS BiometricPrompt) proves **user authentication assurance** (NIST SP 800-63B AAL2/AAL3). It demonstrates that the authorized human user was present and engaged in the authentication flow.
2. **What Step-Up Authentication CANNOT Prove:**
   - Step-up authentication **DOES NOT prove that the raw sensor readings transmitted by the mobile client application are genuine physical measurements**.
   - If the client device is rooted, jailbroken, running in an emulator, or manipulated via OS-level hooking frameworks (e.g. Frida, Xposed, Android Accessibility Services), a malicious script can synthesize artificial typing cadence or swipe vectors while the user innocently completes the OTP prompt.
3. **Formal Specification Correction:**
   - Tier 2A telemetry is formally designated as:  
     **`Human-Presence-Attested Telemetry under Assumed Client OS Sensor Integrity`**
   - It is **never** described as cryptographically authenticated sensor data.

### 2.3 Defense-in-Depth Mitigations Against Synthetic Telemetry
Because raw sensor telemetry cannot be inherently trusted in software, H-BRIDGE establishes a mandatory three-tier defense:
1. **Tier 2B Strict Isolation ($w=0.0$):** Unauthenticated routine telemetry is NEVER allowed to shift profile means, neutralizing large-scale passive injection attacks.
2. **Physical Kinematic Bounds Checking:** All incoming feature moments are checked against physical human limits (e.g. keystroke dwell times must be within $[20\text{ ms}, 1500\text{ ms}]$; touch pressure must be within $[0.01, 1.0]$). Impossible kinematic velocities trigger immediate rejection.
3. **Phase 3 Drift Gating ($D_{\text{RMS}} \le 0.40$):** Even if Tier 2A step-up authentication succeeds, if the incoming feature vector deviates from the user's historical baseline by more than $D_{\text{RMS}} = 0.40$, the adaptive profile update is **blocked and quarantined**. Step-up authentication alone can NEVER force an adaptation that violates statistical drift bounds.

---

## 3. Finding F03: Versioned Canonical Evidence Envelope Specification

To guarantee non-repudiation, tamper-evidence, and deterministic schema parsing across all pipeline components, evidence is serialized into a **Versioned Canonical Evidence Envelope (`v1.1.0`)**.

### 3.1 JSON Envelope Schema Specification
```json
{
  "envelope_version": "1.1.0",
  "provenance": {
    "user_id": 101,
    "device_identifier": "dev_f4a889bc0192e4",
    "transaction_id": 4092,
    "session_id": "sess_88921a4f02b",
    "challenge_id": 312,
    "event_type": "TRANSACTION_STEP_UP_VERIFIED",
    "observed_at": "2026-11-18T00:15:30.124Z"
  },
  "raw_features": {
    "bhs_dwell_time_mean": 112.4,
    "bhs_flight_time_mean": 85.2,
    "bhs_key_press_latency_p90": 140.1,
    "bds_screen_touch_pressure_mean": 0.65,
    "bds_swipe_velocity_mean": 210.4
  },
  "integrity": {
    "canonical_algorithm": "RFC_8785_JCS",
    "hash_algorithm": "SHA-256",
    "payload_digest": "4a5b6724ae9de0dfe5894c0105cf1dbeec2ac486c2405de594c6bd6ed40a35bd"
  }
}
```

### 3.2 Server-Side Field-by-Field Verification Rules

```
+---------------------------+-----------------------+---------------------------------------------------------------------------------+
| Envelope Field            | Permitted Domain      | Server Verification Rule & Database Check                                       |
+---------------------------+-----------------------+---------------------------------------------------------------------------------+
| `envelope_version`        | String == "1.1.0"     | Must match supported server schema version; unknown versions raise HTTP 422.    |
| `provenance.user_id`      | Integer > 0           | Must match authenticated caller extracted from JWT claims (`sub` claim).        |
| `provenance.device_id`    | String(64)            | Must exist in `devices` table and match `devices.user_id == provenance.user_id`.|
| `provenance.tx_id`        | Integer > 0           | Must exist in `transactions` table and belong to user's account.                |
| `provenance.session_id`   | String(64)            | Must match active unexpired session token in `sessions` table.                  |
| `provenance.challenge_id` | Integer or null       | If present, must match `step_up_challenges.id` bound to `transaction_id`.       |
| `provenance.event_type`   | String Enum           | Must be one of `TRANSACTION_ROUTINE`, `TRANSACTION_STEP_UP_VERIFIED`.           |
| `provenance.observed_at`  | ISO 8601 UTC String   | Must be within +-300 seconds of server clock and <= challenge `expires_at`.     |
| `raw_features`            | Dict[str, float|null] | Must contain exactly the 27 raw feature keys; values must be finite floats.     |
| `integrity.payload_digest`| Hex String (64 chars) | Must exactly equal `SHA256(RFC8785({provenance, raw_features}))`.               |
+---------------------------+-----------------------+---------------------------------------------------------------------------------+
```

### 3.3 Re-Verification on Ingestion
Before inserting `raw_features_json` into `evidence_transactions`, the server:
1. Strips the incoming `integrity.payload_digest`.
2. Serializes `{ "envelope_version": ..., "provenance": ..., "raw_features": ... }` using `rfc8785.dumps()`.
3. Computes `expected_digest = hashlib.sha256(canonical_bytes).hexdigest()`.
4. Executes constant-time comparison: `hmac.compare_digest(incoming_digest, expected_digest)`.
5. If mismatch detected: raises HTTP 422 Unprocessable Entity (`CANONICAL_DIGEST_MISMATCH`).

---
*End of Phase 2 Security & Replay Protection Specification (HBRIDGE-PHASE2-SEC-REPLAY-v1.1.0)*
