# H-BRIDGE — Security Test Report
## Financial Ledger Integrity, Factor Possession Binding, Maker-Checker Cryptography & Fencing Security
### Document Reference: HBRIDGE-SEC-RPT-v1.0.0

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Audit Phase** | Phase 0A: Independent Architecture & Plan Validation / Remediation |
| **Document Version** | 1.0.0 (Authoritative Canonical Master) |
| **Date** | 2026-11-17 |
| **Auditing Body** | Independent Senior Engineering Team |
| **Baseline Tests Executed** | `test_phase4_backend_security.py` (6 passed), `test_step5_database.py` (5 passed) |
| **Target Security Controls** | Ledger Invariant, OTP Challenge Binding, Maker-Checker JWT Isolation, Monotonic Fencing |

---

## 1. Banking Ledger Settlement Invariant

### 1.1 Invariant Definition
**Critical Ledger Invariant**: Only approved transactions may commit financial balance changes.
- Rejected transactions NEVER debit customer accounts.
- Technical failures NEVER debit customer accounts.
- STEP_UP_REQUIRED transactions NEVER debit until successful step-up authentication.
- Adaptive profile updating failures or service deactivation NEVER alter financial settlement results.

### 1.2 Verification Evidence
- **Source Inspection**: Inspection of `backend/app/services/banking_service.py` (`BankingService.execute_transfer`) verifies that balance debits and double-entry ledger records are created strictly inside an active database transaction guarded by transaction approval status.
- **Automated Test Evidence**: `backend/tests/test_phase4_backend_security.py::test_double_entry_ledger_settlement_conservation` executed and PASSED (exit code 0). Balance conservation holds exactly across transfers.
- **Legacy EWMA Isolation**: Verification endpoint `backend/app/api/verification.py:603` invokes `request_bhs_update` after risk scoring. If `ENABLE_ADAPTIVE_PROFILE_UPDATES = False` is set, the profile update is bypassed while the transaction decision and banking settlement proceed unaffected.

---

## 2. Authentication & Evidence Binding Security

### 2.1 OTP Factor Possession Semantics
- Prior claims that successful OTP entry "proves human identity" are formally rejected.
- OTP entry demonstrates possession/control of an authentication factor under specific challenge constraints.
- **Challenge Constraints Required**:
  - Server-side generation using 128-bit CSPRNG entropy.
  - Transaction-digest binding: $\text{Digest} = \text{SHA-256}(\text{tx\_ref} \parallel \text{amount} \parallel \text{recipient} \parallel \text{device\_id})$.
  - Single-use consumption with 300-second TTL.
  - Maximum 3 verification attempts before permanent invalidation.
- **Audit Preservation**: Failed, expired, and abandoned step-up transactions are retained marked `status = 'EXCLUDED'` with machine-readable reasons (`STEP_UP_FAILED`, `STEP_UP_EXPIRED`, `STEP_UP_ABANDONED`).

---

## 3. Maker-Checker Governance & Cryptographic Integrity

### 3.1 Reviewer Identity Extraction
- Reviewer identity is derived strictly server-side from validated JWT claims (`sub` / `email`).
- Request body `actor_id` or `reviewer_id` fields are ignored to prevent privilege escalation.
- Dual-control enforcement: Maker $\neq$ Checker validated at the service boundary.

### 3.2 RFC 8785 Canonical JSON & Ed25519 Signing
- The approval signature binds: `proposal_id`, `proposal_hash`, `base_profile_version`, `candidate_profile_hash`, `challenge_nonce`, `checker_id`, `device_id`, `user_id`, `expires_at`, `activation_id`.
- Serialized using standard-compliant RFC 8785 JSON Canonicalization Scheme (JCS).
- Signed using Ed25519 asymmetric cryptography. Tampered payloads or expired nonces fail closed.

---

## 4. Single-Host Worker Leases & Fencing Security

- SQLite WAL single-host deployment mandates a singleton leased worker (`reconciliation_lease`).
- Every worker mutation enforces monotonic fencing validation:
  ```sql
  UPDATE outbox_events SET status = 'PROCESSED'
  WHERE id = :event_id AND fencing_token = :worker_token AND status = 'CLAIMED';
  ```
- Prevents zombie workers from committing stale mutations after lease expiration.

---
*End of Security Test Report (HBRIDGE-SEC-RPT-v1.0.0)*
