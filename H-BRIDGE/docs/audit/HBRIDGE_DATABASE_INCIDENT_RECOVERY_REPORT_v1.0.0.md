# HBRIDGE DATABASE INCIDENT RECOVERY REPORT v1.0.0

| Field | Value |
|---|---|
| Report ID | HBRIDGE-DB-INCIDENT-RECOVERY |
| Version | 1.0.0 |
| Date | 2026-11-18 |
| Scope | The 2026-11-18 live-database incident, its root causes, the restoration from the 2026-11-17 backup, integrity and backup verification, missing enrollments, and unrecoverable state. |
| Authority | G0 finalization instruction (2026-11-18). |
| Evidence basis | Incident narrative and restoration history: recorded with executed evidence in §10.7 of `HBRIDGE_PHASE2_FINAL_PRE_AUTHORIZATION_VERIFICATION_REPORT.md` (recorded during the incident session). Current-state, backup and forensic-artifact verification: **re-executed fresh on 2026-11-18 during this finalization** (all probes read-only). |

---

## 1. Incident (recorded from the incident session; §10.7 of the parent report)

During post-execution due diligence (a regression sweep of pre-existing
tests, outside the G0 work packages), collecting
`tests/test_step5_database.py` executed its module-level bootstrap against
the **live development database**:

1. The module-level `Base.metadata.create_all` was still **full-metadata**
   at that moment → it created the two empty rev_003 tables
   (`settlement_receipts`, `adaptive_clock_state`) on the live **rev_002**
   database.
2. `seed_database()` then inserted `Transaction` rows whose ORM mapping then
   carried a **Python-side `data_origin` default** — an INSERT referencing a
   column that does not exist at rev_002.
3. The seed aborted mid-run **after clearing prior demo data**
   ("Clearing prior demo data…"), leaving a partially re-seeded state and
   destroying the demo/agent rows that had been cleared.

The AC-1 suite's own live-DB discipline was NOT violated at any point (its
tests are tempfile-based; its live-DB read-only/hash assertions held during
all AC-1 runs). The incident occurred through the pre-existing test module's
import-time bootstrap.

## 2. Root causes fixed (recorded; fix presence re-verified today)

1. **All seven pre-existing test modules' module-level `create_all`
   restricted to the 20 baseline tables** (single-sourced from
   `app.models.BASELINE_TABLE_NAMES`, the same recorded T2 pattern as
   `app/main.py` and `app/database/seed.py`). Re-verified today by direct
   inspection: each module imports `BASELINE_TABLE_NAMES` and passes
   `tables=[Base.metadata.tables[n] for n in BASELINE_TABLE_NAMES]`
   (test_backend_core.py:30-37, test_phase4_backend_security.py:35-42,
   test_phase6_enrollment.py:32-39, and the remaining four modules pinned at
   the hashes in parent §10.2). These modules are deliberately **not re-run**
   in this finalization: on the live rev_002 database the banking/demo tests
   either fail on the models-ahead-of-schema skew or would seed demo data —
   both excluded by the finalization restrictions.
2. **The three defaulted Phase-2 columns mapped server-default-only with
   `eager_defaults=False`** (`transactions.data_origin`,
   `step_up_challenges.consumed`, `adaptive_cycles.extension_count`) — ORM
   INSERTs no longer reference the new columns. Re-verified today:
   `parity_t2.py` → `PARITY RESULT: ALL PASS` (all 6 column triples ==
   migration expectation).

## 3. Restoration (recorded from the incident session; result re-verified fresh)

- Recorded procedure: the live database was restored from the closest
  surviving ancestor `data/backups/hbridge_bank_phase1_pre_migration.db`
  (snapshot of **2026-11-17 22:32**, stamped rev_001), advanced to
  `rev_002_adaptive_tables` through the **real alembic chain** (pure SQL, no
  ORM involvement), and verified (rev_002, 30 tables, 0 triggers, FK clean).
- No byte-exact copy of the pre-incident database exists (the G0 smoke
  scripts used fresh temp chains; the `data/backups/` snapshots are older
  states). Disclosed in §10.7 and restated here.

## 4. Fresh verification evidence (executed 2026-11-18, finalization; all read-only)

### 4.1 Restored live database — `H-BRIDGE/backend/data/hbridge_bank.db`

| Check | Result |
|---|---|
| SHA-256 | `55e482f98a9e07cac44b84f519a198c483ce6ae2466434025e62fe4c8c0c7c11` — **unchanged** at every checkpoint of 2026-11-18 (post-remediation verification, T4 closure, ROLLED_OVER reconciliation, this finalization) |
| `PRAGMA integrity_check` | `ok` |
| `PRAGMA foreign_key_check` | **0 violations** |
| `alembic_version` | `rev_002_adaptive_tables` (G0 rule: live DB stays at rev_002) |
| Tables / triggers | **30 / 0** |
| Row inventory | users 62, accounts 25, devices 40, device_credentials 32, behavior_profiles 54, device_profiles 33, device_static_profiles 34, device_telemetry_baselines 17, transactions 38, security_events 155, verification_attempts 29, transaction_challenges 37, enrollment_challenges 9, indicator_records 152, step_up_challenges 5, profile_update_ledger 3, account_ledgers 16, beneficiaries 36; **all 9 adaptive tables 0 rows** (G0: created empty) |

The row inventory is **table-for-table identical** to the
phase1_pre_migration backup (§4.3) — fresh evidence that (a) the restore was
faithful and (b) **no banking data has been modified since the restore**.

### 4.2 Forensic snapshot (pre-remediation corrupted state) — preserved, untouched

`C:\Users\User\AppData\Local\Temp\opencode\hbridge_bank_corrupted_20261118_0526.db`

| Check | Result |
|---|---|
| SHA-256 | `e37891eb083688c41e59f6a09e47a8297a2677bd6e27dc18f6528715853aec05` — **identical to the value recorded at preservation time** (artifact untouched) |
| Size | 831,488 bytes |
| `PRAGMA quick_check` | `ok` (state corruption = lost data, not file corruption) |
| `alembic_version` | `rev_002_adaptive_tables` |
| Tables / triggers | **30 / 0** |
| Rows | users **5**, accounts **5**, alembic_version 1; **every other data table 0 rows** (0 devices, 0 transactions, 0 security_events, 0 profiles/baselines — the cleared-and-failed re-seed) |

**Disclosed discrepancy:** the parent report §10.7 recorded the corrupted
state as "32 tables"; the preserved artifact measures **30 tables** (exact
rev_002 shape — the two rev_003 tables are absent from the snapshot). The
intermediate DDL sequence between the failed seed and the 05:26 snapshot is
not fully reconstructable from the artifact. The **material facts are
confirmed by the artifact**: rev_002 stamp, demo/agent data cleared (0 rows
in all banking/profile tables), users/accounts reduced to 5. The 32-vs-30
table-count delta is recorded here as an **unrecoverable detail**; the
artifact is authoritative for the preserved state.

### 4.3 Backup verification — `H-BRIDGE/backend/data/backups/` (first-time hash pins)

| Artifact | Size | SHA-256 (pinned 2026-11-18, this report) | State (read-only probe) |
|---|---|---|---|
| `hbridge_bank_phase1_pre_migration.db` | 569,344 | `f8f78370beddd1a7f17a1be0fc7771928d46c0a7aa28a3a03573f8d01a8ff55f` | 21 tables (20 baseline + `alembic_version`), stamp **`rev_001_baseline`**, `quick_check` ok; inventory identical to the restored live DB (§4.1) |
| `hbridge_bank_phase1_pre_migration.db-shm` / `-wal` | 32,768 / 0 | `fd4c9fda…89eb` / `e3b0c442…b855` (empty-file SHA) | WAL sidecar 0 bytes → no unflushed pages; backup self-contained |
| `hbridge_bank_phase0b_pre_lock.db` | 552,960 | `0429bff72ad7f6e59eb0849b2ae26cfd61ea7855656d671a93080c6301ec94c0` | 20 tables, **no `alembic_version`** (pre-migration-framework snapshot), `quick_check` ok; earlier state: users 56, devices 29, transactions 5, security_events 23, behavior_profiles 46 |

Both backups are byte-frozen going forward; any future difference from the
pins above is a preservation finding.

## 5. Missing enrollments and unrecoverable state (honest accounting)

| State | users | devices | transactions | security_events | Where recorded |
|---|---|---|---|---|---|
| Backup `phase1_pre_migration` (2026-11-17 22:32) | 62 | 40 (32 credentials) | 38 | 155 | artifact (re-verified today) |
| **Pre-incident** (later post-test-suite state) | 5 | ~50 | 1 | — | **recorded observation only** (§10.7); no artifact |
| Corrupted snapshot (post-incident, 05:26) | 5 | 0 | 0 | 0 | artifact (re-verified today) |
| **Restored live DB** (= backup + rev_002 DDL) | 62 | 40 | 38 | 155 | artifact (re-verified today) |

- The pre-incident state exists in **no artifact**: the seed cleared the
  demo/agent rows *before* failing, and no byte-exact pre-incident copy was
  ever taken. The corrupted snapshot therefore proves the *loss*, not the
  lost contents.
- **Agent enrollments accumulated after 2026-11-17 22:32 (~10 devices) are
  NOT recoverable** from any preserved artifact; the ~50 figure is the
  recorded estimate and cannot be re-verified. They are re-generable only by
  **re-running the agent enrollment flows** — a Phase 2 execution step
  requiring its own authorization (excluded from G0 and from this
  finalization).
- The restored state has **more** users (62) and transactions (38) than the
  pre-incident state (5 / 1) because the only surviving ancestor is the
  earlier, richer backup; the restore deliberately recovered the maximal
  surviving state. This asymmetry is disclosed, not hidden.

## 6. Root-cause and integrity summary

- Live DB: `integrity_check` ok, 0 FK violations, 0 triggers, rev_002, data
  byte-identical (row-for-row) to the restore source.
- The two root causes (full-metadata `create_all` in test bootstrap;
  Python-side defaults on not-yet-migrated columns) are fixed and verified
  (§2); the 59-test inventory's banking/demo tests remain intentionally
  unexercised against the live DB (skew + data-modification risk).
- Forensic and backup artifacts: **all preserved and hash-pinned today**
  (§4.2, §4.3) — untouched, verified read-only.

## 7. Outstanding follow-ups (require authorization; unchanged from parent §10.8 item 5)

1. Apply `alembic upgrade head` to the live database to resolve the inherent
   models-ahead-of-schema skew (G0 keeps the live DB at rev_002 by design).
2. Re-run the agent enrollment flows to regenerate the ~10 post-snapshot
   enrollments (demo-data regeneration, not recovery).
3. Optionally derive further recovery context from `phase0b` (it is an
   earlier state; no union with the restored state is implied).

## 8. Restrictions compliance

- No Alembic migration was run against the live database in this
  finalization (read-only SQL probes only; the recorded restore used the
  real chain during the incident session).
- No banking data was modified: live-DB hash unchanged and row inventory
  identical to the restore source.
- All forensic artifacts preserved: corrupted snapshot hash re-verified
  identical; backups now hash-pinned for the first time.

---

*End of Database Incident Recovery Report v1.0.0 (2026-11-18).*
