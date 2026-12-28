# H-BRIDGE — Database Migration Report
## SQLite Schema Baseline, Table Row Counts, Alembic History & Dual-Path Migration Strategy
### Document Reference: HBRIDGE-DB-MIG-v1.0.0

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Audit Phase** | Phase 0A: Independent Architecture & Plan Validation / Remediation |
| **Document Version** | 1.0.0 (Authoritative Canonical Master) |
| **Date** | 2026-11-17 |
| **Auditing Body** | Independent Senior Engineering Team |
| **Database File** | `backend/data/hbridge_bank.db` (552,960 bytes) |
| **Target Engine** | SQLite 3 with WAL (`PRAGMA journal_mode = WAL`) |

---

## 1. Verified Baseline Table Catalog

Direct SQLite inspection of `backend/data/hbridge_bank.db` via `sqlite_master` confirms exactly **20 tables** and **0 adaptive tables**:

```
+------------------------------------+------------+-------------------------------------------------------+
| Table Name                         | Row Count  | Schema Role                                           |
+------------------------------------+------------+-------------------------------------------------------+
| account_ledgers                    | 12         | Double-entry bookkeeping balance log                  |
| accounts                           | 25         | Customer checking/savings bank accounts               |
| behavior_profiles                  | 45         | BHS baseline biometric envelope storage               |
| beneficiaries                      | 36         | Registered transaction recipients                     |
| bhs_profiles                       | 0          | Unused legacy profile table                           |
| device_credentials                 | 24         | Enrolled hardware public key credentials              |
| device_profiles                    | 25         | Runtime device hardware profile mappings              |
| device_static_profiles             | 26         | Hardware Gate 1 static motherboard/CPU IDs            |
| device_telemetry_baselines         | 13         | BDS dynamic hardware telemetry baselines              |
| devices                            | 31         | Registered user hardware devices                      |
| enrollment_challenges              | 9          | Device registration challenge nonces                  |
| indicator_records                  | 116        | Risk scoring behavioral indicator telemetry           |
| profile_update_ledger              | 3          | Legacy EWMA profile update log                        |
| security_events                    | 137        | Security threat and anomaly audit trail               |
| sessions                           | 0          | Web user active session tokens                        |
| step_up_challenges                 | 4          | Tier 2A OTP challenge instances                       |
| transaction_challenges             | 32         | Transaction authorization nonces                      |
| transactions                       | 33         | Financial transfer records                            |
| users                              | 50         | Customer banking identities                           |
| verification_attempts              | 24         | Multimodal risk verification logs                     |
+------------------------------------+------------+-------------------------------------------------------+
| TOTAL TABLES: 20                   | TOTAL ROWS | ADAPTIVE TABLES: 0 (Confirmed)                        |
+------------------------------------+------------+-------------------------------------------------------+
```

---

## 2. Alembic Status & Dual-Path Baseline Migration Strategy

### 2.1 Current Alembic Status
- File system inspection confirmed that Alembic is **not currently initialized** in the repository (no `alembic.ini` or migration versions directory exists).
- Phase 0B must initialize Alembic cleanly.

### 2.2 Dual-Path Baseline Migration Strategy (Plan v1.4.5 §6.2)
To ensure the migration framework functions identically on existing databases and fresh CI environments, migration `rev_001_baseline.py` must implement a dual-path check:
1. **Existing Database Path**:
   - Query `sqlite_master`. If the 20 baseline tables exist, validate the schema fingerprint.
   - Stamp revision `rev_001_baseline` into `alembic_version` without executing DDL table creation.
2. **Fresh Database Path (CI / New Machine)**:
   - If `sqlite_master` contains zero tables, execute DDL to generate the original 20-table schema.
3. **Phase Boundary Strict Invariant**:
   - `rev_001_baseline.py` creates **ZERO adaptive tables**.
   - The 9 adaptive tables are created strictly by `rev_002_adaptive_tables.py` during Phase 1.

---

## 3. Composite Foreign Keys & Ownership Integrity (Phase 1 Preview)

Phase 1 migration (`rev_002_adaptive_tables.py`) will enforce database-level relational constraints:
1. Composite foreign keys `(profile_id, user_id, device_id)` referencing `profiles(id, user_id, device_id)`.
2. Partial unique index:
   ```sql
   CREATE UNIQUE INDEX uq_single_active_profile_per_user_device 
     ON adaptive_profiles(user_id, device_id) WHERE is_active = 1;
   ```
3. Monotonic `fencing_token` in `adaptive_proposals` and `outbox_events`.
4. Mandatory `PRAGMA foreign_keys = ON;` on every database connection.

---
*End of Database Migration Report (HBRIDGE-DB-MIG-v1.0.0)*
