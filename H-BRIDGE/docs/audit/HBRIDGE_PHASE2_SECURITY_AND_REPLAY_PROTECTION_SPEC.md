# H-BRIDGE — Phase 2 Security & Replay Protection Specification
## Server-Side Challenge Verification, Cryptographic Deduplication, MFA Modality Assurance & Replay Defense Architecture
### Document Reference: HBRIDGE-PHASE2-SEC-REPLAY-v1.0.0

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Component** | Phase 2: Evidence Ingestion & Security Subsystem |
| **Document Version** | 1.0.0 |
| **Date** | 2026-11-17 |
| **Authoring Body** | H-BRIDGE Cyber-Physical Security & Cryptographic Verification Group |
| **Security Standards** | RFC 8785 (JCS), NIST SP 800-63B (AAL2/AAL3), FIDO2/WebAuthn |
| **Status** | **RATIFIED SPECIFICATION** |

---

## 1. Threat Model & Security Boundaries

The Phase 2 Evidence Ingestion Pipeline sits at the boundary between untrusted client telemetry (Android/iOS mobile banking agents) and the adaptive biometric profile accumulator.

### 1.1 Adversary Capabilities & Threat Vectors
1. **Adversary Telemetry Poisoning:** An attacker attempts to submit fabricated biometric observations claiming to be ground-truth verified (`is_step_up_verified = True`) to shift the victim's biometric profile toward the attacker's behavioral pattern (impostor profile poisoning).
2. **Replay Attacks:** An attacker intercepts previously recorded biometric telemetry from a legitimate session and replays it across multiple subsequent transactions.
3. **Session Substitution / Race Conditions:** An attacker captures a valid `transaction_id` or `challenge_id` and attempts to bind forged biometric features to that transaction.
4. **Cross-Tenant Account Tampering:** A compromised client account attempts to submit telemetry for another registered user's device.

---

## 2. Server-Side Step-Up Authentication Architecture

### 2.1 The Invariant of Server-Controlled Verification
> **Core Security Invariant (INV-SEC-01):**
> The trusted value of `is_step_up_verified` and the classification `evidence_tier = 'TIER_2A_STEP_UP'` MUST NEVER be accepted from the client request. The server alone determines Tier 2A admission by evaluating immutable internal database state in `step_up_challenges` bound 1:1 to financial transactions.

### 2.2 Nine-Point Server Verification Verification Pipeline
Before an evidence payload is admitted as Tier 2A, the server executes nine sequential checks inside an ACID transaction:

1. **Challenge Ownership:** Verify that `step_up_challenges.user_id` matches the authenticated caller's `user_id` extracted from the cryptographically verified JWT claims.
2. **Device Binding:** Verify that `(user_id, device_identifier)` exists in the baseline `devices` table and matches the transaction's recorded `device_fingerprint`.
3. **Transaction Binding:** Verify that `step_up_challenges.transaction_id == transactions.id` and that the transaction is in status `'PENDING_VERIFICATION'` or `'EXECUTED'`.
4. **Challenge Expiration:** Verify that `observed_at <= step_up_challenges.expires_at`. Expired challenges are immediately disqualified.
5. **Single-Use Consumption:** Verify that the challenge has not been previously consumed or associated with an existing evidence record.
6. **Attempt Limit Enforcement:** Verify that `step_up_challenges.attempts <= 3`. Challenges with exceeding attempts are treated as failed.
7. **Verified Outcome:** Verify that `step_up_challenges.is_verified == True`.
8. **Modality Verification:** Verify that `challenge_type` is an approved authentication modality (`SMS_OTP`, `TOTP`, `HARDWARE_FIDO2`, `BIOMETRIC_DEVICE_CONFIRM`).
9. **Provenance Audit Trail:** Record the `step_up_challenge_id` within the `raw_features_json` metadata block to maintain end-to-end audit traceability.

---

## 3. Modality Assurance Levels & Threat Mitigations

```
+------------------------------+--------------------+---------------------------------------+-----------------------------------------------+
| Authentication Modality      | NIST Assurance     | Known Vulnerabilities                 | Engineering Controls & Mitigations            |
+------------------------------+--------------------+---------------------------------------+-----------------------------------------------+
| `SMS_OTP`                    | AAL2 (Restricted)  | SIM swap, SS7 interception, smishing  | Rate limiting (3 attempts), 180s TTL, SMS logs|
| `TOTP` (RFC 6238)            | AAL2               | Device compromise, shared secret leak | 30s rotation window, drift bounds (+-1 step)  |
| `HARDWARE_FIDO2` / WebAuthn  | AAL3               | Physical hardware loss                | Origin binding, hardware-backed ECDSA/Ed25519 |
| `BIOMETRIC_DEVICE_CONFIRM`   | AAL2 / AAL3        | Sensor spoofing, OS-level hooks       | Android KeyStore / iOS Secure Enclave attest. |
+------------------------------+--------------------+---------------------------------------+-----------------------------------------------+
```

---

## 4. Evidence Deduplication & Replay Defense

### 4.1 Replay Defense Architecture
Timestamp validation alone DOES NOT prevent replay attacks. A sophisticated replay defense combines:
1. **Database Relational Uniqueness (`uq_evidence_tx`):** Enforces that every financial transaction ID in `transactions` has at most one corresponding evidence record.
2. **Single-Use Challenge State Machine:** Step-up challenges transition from `PENDING` $\rightarrow$ `VERIFIED` $\rightarrow$ `CONSUMED`. A consumed challenge cannot be re-verified or re-associated with a second evidence transaction.
3. **Deterministic RFC 8785 JCS Canonicalization:** Eliminates JSON formatting variations (key ordering, whitespace, float representations).
4. **SHA-256 Payload Digest (`payload_digest`):** Establishes a tamper-evident digest of observed feature values.

### 4.2 Deduplication Decision Table
```
+-----------------------------------+-----------------------------------+---------------------------------------------------------------+
| Ingestion Scenario                | Detection Mechanism               | Service Behavior & HTTP Response                              |
+-----------------------------------+-----------------------------------+---------------------------------------------------------------+
| Exact Duplicate Submission        | `transaction_id` exists;          | Return HTTP 200 with existing evidence record ID              |
| (Same tx_id, identical payload)   | `payload_digest` matches stored   | (Idempotent acknowledgment; zero DB row modifications).       |
+-----------------------------------+-----------------------------------+---------------------------------------------------------------+
| Payload Tamper Attack             | `transaction_id` exists;          | Raise HTTP 409 Conflict (`PAYLOAD_TAMPER_DETECTED`).           |
| (Same tx_id, altered features)    | `payload_digest` does NOT match   | Reject write; log security alert with IP and device identity. |
+-----------------------------------+-----------------------------------+---------------------------------------------------------------+
| Concurrent Ingestion Race         | SQLite transaction lock;          | First thread commits. Second catches `IntegrityError` on      |
| (Simultaneous identical requests) | `uq_evidence_tx` constraint       | `uq_evidence_tx` and returns idempotent HTTP 200 ack.         |
+-----------------------------------+-----------------------------------+---------------------------------------------------------------+
| Replayed Challenge ID             | `step_up_challenges.id` already   | Raise HTTP 409 Conflict (`CHALLENGE_ALREADY_CONSUMED`).       |
| across different transactions     | linked to prior evidence record   | Mark telemetry as `status = 'EXCLUDED'`.                      |
+-----------------------------------+-----------------------------------+---------------------------------------------------------------+
| Timestamp Skew Violation          | `|T_server - T_client| > 300s`    | Raise HTTP 422 Unprocessable Entity                           |
|                                   |                                   | (`EXCESSIVE_CLOCK_SKEW`). Reject write.                       |
+-----------------------------------+-----------------------------------+---------------------------------------------------------------+
```

### 4.3 Digest Integrity vs. Cryptographic Authenticity Clarification
The specification formally clarifies the distinction between integrity and authenticity:
- **SHA-256 Digest:** Provides **data integrity and tamper detection**. It proves that the stored features have not been altered since the digest was computed.
- **Cryptographic Authenticity:** SHA-256 alone does **not** prove sender authenticity or non-repudiation. Authenticity is guaranteed by:
  - The TLS 1.3 transport encryption channel.
  - The client's signed JWT session token.
  - The server's asymmetric key verification during passkey/FIDO2 challenges.

---
*End of Phase 2 Security & Replay Protection Specification (HBRIDGE-PHASE2-SEC-REPLAY-v1.0.0)*
