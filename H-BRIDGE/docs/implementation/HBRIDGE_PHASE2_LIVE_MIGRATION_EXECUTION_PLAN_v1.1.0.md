# HBRIDGE PHASE 2 LIVE-MIGRATION EXECUTION PLAN v1.1.0 — Technical Reconciliation

| Field | Value |
|---|---|
| Plan ID | HBRIDGE-PHASE2-LIVE-MIGRATION-PLAN |
| Version | 1.1.0 |
| Date | 2026-11-18 |
| Status | **PLANNING ONLY — authorization NOT requested in this document.** The live database remains at `rev_002_adaptive_tables` and is untouched. |
| Supersedes | `HBRIDGE_PHASE2_LIVE_MIGRATION_EXECUTION_PLAN_v1.0.0.md` (kept unchanged on disk as the historical record; v1.1.0 is standalone and complete). |
| Review input | Formal review verdict on v1.0.0: *"Conditionally acceptable — revisions required before authorization"*; findings F01–F10 plus precision corrections, all addressed in this version. |
| Scope | Controlled execution of `rev_002_adaptive_tables → rev_003_receipt_lifecycle` against the live development database, plus isolated testing, verification, rollback, and application-compatibility planning. |
| Repository state | No repository change was made to produce this document other than creating it. No rehearsal was executed. No Alembic command touched the live database. No banking data was modified. No Phase 3 services were implemented. |

**Restrictions honored:** planning and read-only inspection only; no Alembic
executed against the live database; no banking data modified; no Phase 3
service implemented; G0 completion is NOT treated as migration authorization;
the frozen documents (T6 specification, parent report, pre-G0 lineage) were
not edited.

---

## 0. Reconciliation map — where each review finding is resolved

| Finding | Resolution (one line) | Section |
|---|---|---|
| **F01** (Critical) — `alembic current` does not prove the file identity | A separate mandatory **DB-IDENTITY check** (assert `DATABASE_URL` absent → resolve the alembic URL to a canonical absolute path exactly as `env.py:get_url()` does → hash + read-only version check against the G0-gate reference) now precedes and gates the revision check. | §3.1, §2 (G3), §8 |
| **F02** (Critical) — `create_all()` claim needs verification | Resolved **by repository inspection**: `main.py` passes an explicit `tables=` filter built from `BASELINE_TABLE_NAMES` (exactly the 20 baseline tables, excluding `settlement_receipts` / `adaptive_clock_state`); every `create_all` call site in the application and migration chain is table-filtered. Startup **cannot** create the two new tables at rev_002. Claim retained, now evidence-backed. | §0.2-A, §7.1 |
| **F03** (Critical) — S3 stamping logic wrong | v1.0.0's "stamp `rev_003` then re-run" is **withdrawn as incorrect**. The AC-1-sanctioned S3 (`test_recovery_s3_stamp_missing_rerun`, lines 750–777) is: verify schema complete → administrative `stamp rev_002_adaptive_tables` → re-run `upgrade head`, so rev_003's classification verifies every postcondition and advances the stamp. Stamping rev_003 directly would make the upgrade a no-op and would never exercise the postconditions. | §6.4 |
| **F04** (Critical) — hard-abort rule conflicts with S3 | The v1.0.0 hard-abort line ("stamp ≠ rev_003 → immediate rollback") is **replaced** by an observed-state **failure decision table**; recovery is decided by schema state, not by the revision string alone. | §6.5, §2 |
| **F05** (High) — blind rerun unsafe | Conditional rerun policy: preserve failed state → classify objects → rerun only in explicitly supported states; otherwise restore. AC-1 evidence that reruns are state-dependent: from a **stampless** database a blind re-run is REFUSED fail-closed by rev_001 ("Unauthorized adaptive tables"). | §6.3 |
| **F06** (High) — safer restore sequence | 7-step restore: stop processes → preserve the failed DB + sidecars as forensic artifacts → confirm no open connections → remove stale sidecars → restore to a temp file → verify temp fully → controlled replacement → reopen and re-verify. Restore is **conditional** on the G1 restoreability check having passed. | §6.1 |
| **F07** (High) — compatibility coverage too narrow | Full **route-to-query inventory** produced by AST analysis: **18 of 55 endpoints** touch the skewed surface (direct ORM or via `banking_service`); every one is exercised on the isolated rev_002 copy (expected failures recorded) and on the rev_003 copy (all green). | §7, Appendix A |
| **F08** (High) — contradictory test reporting | Explicit outcome tables: pre-upgrade AC-1 run **25 passed / 0 failed / 25 total**; post-upgrade run **24 passed / 0 failed / 1 excluded-by-design / 25 total** (never reported as "25/25" until the BC-9 amendment lands). | §5.2 M12 |
| **F09** (Medium) — blocker categories | Blockers split into **pre-execution / execution-window / post-migration**; BC-9 moved to post-migration; BC-10 split into a recorded decision (app stays stopped) and a separately authorized restart follow-up. | §9 |
| **F10** (Medium) — row preservation | M8 upgraded to count + **primary-key inventory** + **canonical row-content digest** (excluding the 6 new columns) for every pre-existing table, with special attention to the 4 rebuild-eligible tables; backfill validation remains a separate check (M6). | §5.2 M8 |
| Precision: P2 | `wal_checkpoint(TRUNCATE)` result tuple (busy, log, checkpointed) is recorded; acceptance = all three zero **and** `-wal` 0 bytes. | §5.1 P2 |
| Precision: M2 | Table count defined to **exclude** `sqlite_%` internal tables: 30 pre → **32** post. | §5.2 M2 |
| Precision: M4 | Explicit indexes defined as `sqlite_master.type='index' AND sql IS NOT NULL` (autoindexes excluded): 36 pre → **40** post. | §5.2 M4 |
| Precision: M5 | "Column triples" replaced by the exact `PRAGMA table_info` fields compared — **name, type, notnull, dflt_value** — with the expected values table taken from rev_003's `ADDED_COLUMNS`. | §5.2 M5 |
| Precision: G2 | Every Alembic command runs with **CWD = `H-BRIDGE\backend`**; rehearsal copy is a **verified absolute path**; `DATABASE_URL` is set, verified in use, and **explicitly removed** after the rehearsal. | §4 |
| Precision: G3 | No blind retry: any upgrade failure is routed through the §6.3/§6.5 decision process before any re-run. | §2, §6.3, §6.5 |
| Precision: G5 | The closure record states that the live application **remains stopped** until a separately authorized restart. | §2 (G5), §8 |

**Preserved from v1.0.0 (confirmed sound by the review):** the separate G0–G5
gates with no skipping; copy-only G2 that must pass before G3; the G1 backup
via SQLite's backup API; the empty new tables rule; the six added columns and
their expected backfills; trigger verification by exact name-set equality;
the downgrade guard as a genuine data-preservation boundary; live app startup
and seed execution excluded from migration authorization; the AC-1 live-DB
test mismatch disclosed; G0 completion not treated as permission to migrate;
migration rollback distinguished from later adaptive-runtime recovery.

---

## 0.2 New repository evidence obtained for this revision (read-only inspections)

The review required that F02, F03, and F05 be established against the actual
repository before acceptance. The following inspections were performed; the
conclusions below cite exact locations.

### A. F02 — startup cannot create the two new tables (evidence)

1. `app/main.py` lines 33–38 — the startup `create_all` is **explicitly filtered**:

```python
from app.models import BASELINE_TABLE_NAMES
Base.metadata.create_all(
    bind=engine,
    tables=[Base.metadata.tables[n] for n in BASELINE_TABLE_NAMES
            if n in Base.metadata.tables],
)
```

2. `app/models/__init__.py` lines 51–72 — `BASELINE_TABLE_NAMES` is exactly
   the 20 baseline tables (`users, sessions, device_static_profiles,
   profile_update_ledger, security_events, step_up_challenges, accounts,
   beneficiaries, enrollment_challenges, devices, bhs_profiles,
   behavior_profiles, transactions, device_credentials, device_profiles,
   device_telemetry_baselines, account_ledgers, transaction_challenges,
   indicator_records, verification_attempts`) — it **excludes**
   `settlement_receipts` and `adaptive_clock_state`. The same module's
   docstring (lines 43–50) states the invariant: "adaptive and
   receipt-lifecycle tables belong to the alembic revision chain (rev_002 /
   rev_003) and are created WITH their indexes and triggers only by the
   migrations, never by ORM create_all."

3. Grep across the repository: **every** `create_all` call site is
   table-filtered — `app/main.py` (above), `alembic/versions/rev_001_baseline.py`
   line 83 (`tables=baseline_tables`), and the seven test harnesses
   (`tests/test_*.py`), which apply the same restriction with the same
   explanatory comment. No unfiltered metadata-wide `create_all` exists in
   the application or migration surface.

**Conclusion (F02):** importing `app.models` registers all models on
`Base.metadata` (required so cross-table relationships and composite foreign
keys resolve), but the explicit `tables=` filter prevents startup from
creating `settlement_receipts` or `adaptive_clock_state` against rev_002.
Startup is schema-neutral for the migration chain. The v1.0.0 §7.1 claim is
retained **with evidence**; it is no longer an unverified assertion.
Relatedly: seed writes are rev_002-compatible (INSERTs omit the new columns —
server-default-only mapping; clearing uses untargeted bulk `DELETE`s with no
column projection — `seed.py` lines 451–455; the only skewed-model
constructor is `Transaction(...)` at line 691, also omitting new columns).

### B. F03/F05 — the sanctioned S3 sequence and the state-dependence of reruns

`tests/test_rev003_migration.py::test_recovery_s3_stamp_missing_rerun`
(lines 750–777) establishes, against the real migration chain:

1. A database whose schema is complete at head shape but whose
   `alembic_version` is emptied (stampless) is left that way deliberately.
2. **A blind re-run of `upgrade head` from the stampless database is REFUSED
   fail-closed** by the byte-frozen rev_001 ("Unauthorized adaptive tables" —
   rev_001's existing-database path refuses the adaptive tables it finds).
   → reruns are **not** unconditionally safe; the stamp state matters (F05).
3. The **sanctioned recovery** is declarative: an administrative
   `stamp rev_002_adaptive_tables` (upward stamps are permitted by the T3
   guard; with no current revision this is not a downgrade), followed by
   `upgrade head`, which runs only rev_002 → rev_003; rev_003's
   classification verifies every postcondition (`PRESENT_EXACT` → no-op) and
   **advances the stamp** to `rev_003_receipt_lifecycle`.
4. The test then asserts version == head, all head objects present, FK clean.

**Conclusion (F03):** v1.0.0's "stamp `rev_003_receipt_lifecycle` then re-run"
was **incorrect** — stamping rev_003 directly leaves the subsequent upgrade a
no-op and the postconditions would never be exercised. The corrected S3 is
codified in §6.4 with the full preconditions the reviewer demanded (stop
writers → inspect schema → independently verify every object → stamp only if
complete → re-verify; otherwise restore).

### C. F01 — URL resolution mechanics (why CWD and `DATABASE_URL` matter)

`alembic/env.py:get_url()` (lines 39–47), in order of precedence:

```python
def get_url():
    db_env = os.getenv("DATABASE_URL")
    if db_env:
        return db_env
    cfg_url = config.get_main_option("sqlalchemy.url")
    if cfg_url and not cfg_url.startswith("driver:"):
        return cfg_url
    db_file = BASE_DIR / "data" / "hbridge_bank.db"
    return f"sqlite:///{db_file}"
```

`alembic.ini` line 89 sets the RELATIVE URL `sqlite:///data/hbridge_bank.db`,
which the engine resolves **relative to the process CWD**. Therefore the live
procedure must run with CWD = `H-BRIDGE\backend`, must have `DATABASE_URL`
unset, and — because `alembic current` proves only the revision of whichever
file Alembic connected to — the file identity must be proven separately (§3.1)
before the revision check is accepted.

### D. F07 — route-to-query inventory method and headline result

An AST pass over `app/api/*.py` (all 8 routers) and `app/services/*.py`
resolved each FastAPI route handler to the skewed models it references
directly and through service calls (transitively, with import-alias
resolution). Headline: **55 endpoints total; 18 touch the rev_003-skewed
surface; 0 endpoints or services touch the four Phase-3-only models**
(`SettlementReceipt`, `AdaptiveClockState`, `AdaptiveCycle`,
`EvidenceTransaction`). One non-service writer was additionally identified:
`admin POST /reset-demo-data` calls `seed_database()`. Full table: Appendix A.

---

## 1. Current-state baseline (re-affirmed read-only evidence, 2026-11-18)

Unchanged from v1.0.0 §1; all values re-measured during this revision's
planning probes:

| Property | Measured value | Consequence for this plan |
|---|---|---|
| `alembic_version` | `rev_002_adaptive_tables` | upgrade target = head (rev_003) |
| Tables / triggers / views (excluding `sqlite_%` internals) | 30 / **0** / **0** | F04 pre-flight (static reference scan) has nothing to scan → structurally clean |
| Explicit indexes (`sql IS NOT NULL`) | 36 | +4 expected → **40** post-upgrade (§5.2 M4 definition) |
| `PRAGMA integrity_check` / `foreign_key_check` | ok / 0 violations | clean start |
| Journal mode | **WAL** (sidecar `-wal` = **0 bytes**) | backup and restore procedures are WAL-aware (§4, §6.1); .db at rest currently self-contained (main.py shutdown checkpoint, lines 48–53) |
| `transactions.data_origin` column | **absent** | live upgrade takes the ADD-COLUMN path (AC-1-verified "existing rev_002 with data" path); rebuild fallback exists but is not expected to fire |
| `step_up_challenges` / `transactions` rows | 5 / 38 | backfill targets: consumed=0 & consumed_at NULL (5); data_origin='UNVERIFIED' (38) |
| All 9 adaptive tables / `outbox_events` | 0 rows each | rev_002-level guard registry satisfied |
| File SHA-256 | `55e482f9…c7c11` (verified unchanged all day) | pre-migration reference hash (re-baselined at gate G0 after the checkpoint) |
| Environment | Python 3.12.1 / SQLite 3.43.1 / SQLAlchemy 2.0.25 / alembic 1.20.1 | byte-for-byte the AC-1-verified environment |

---

## 2. Deliverable 1 — Controlled live-migration execution plan (gated, revised)

The migration runs as a **gated window**; every gate has an objective exit
test; no gate may be skipped. Gates G0–G2 run before the live file is ever
written by Alembic. (Gate names G0–G5 are the window's own gates and are
unrelated to the completed G0 work package.)

| Gate | Action | Exit test | On failure |
|---|---|---|---|
| **G0 Quiesce & snapshot-safe** | Stop backend/server processes and any pytest runs; verify no process holds the DB; `PRAGMA wal_checkpoint(TRUNCATE)` recording the **(busy, log, checkpointed)** result tuple (P2); re-baseline the reference hash; verify `-wal` is 0 bytes; integrity + FK checks | tuple all-zero, hash re-baselined, `-wal` empty, checks ok | do not proceed |
| **G1 Fresh backup** | SQLite **backup-API** snapshot of the live DB → `data/backups/hbridge_bank_phase2_pre_migration_<timestamp>.db`; pin SHA-256; open the copy read-only: `quick_check` ok, version rev_002, row inventory == live | pinned **and restoreability verified** (this is the precondition that makes §6.1 available) | do not proceed |
| **G2 Isolated dress rehearsal** | Full upgrade→verify→downgrade→equivalence→re-upgrade cycle on a **separate copy** (never the live file, never the G1 backup itself) with CWD pinned and `DATABASE_URL` lifecycle managed — §4; includes the full compatibility exercise of §7 (both baseline captures) | all rehearsal success criteria | live upgrade BLOCKED |
| **G3 Live upgrade** | Step 1: **DB-IDENTITY proof (§3.1)** — mandatory, before anything else. Step 2: revision check (`alembic current` accepted **only after** identity passes). Step 3: `alembic upgrade head`. **No blind retry** — any failure routes through §6.3/§6.5 | postconditions (asserted inside the migration) + §5.2 post-checklist | decision table §6.5 |
| **G4 Post-migration verification** | §5.2 post-checklist (incl. F10 row-preservation protocol) + application compatibility on the post-upgrade copy (§7) + AC-1 outcome table (M12) | all green | decision table §6.5 |
| **G5 Closure record** | Record final hash, `alembic current`, checklist evidence, **and the statement that the live application remains stopped** (app state recorded); schedule the two post-migration follow-ups (BC-9 amendment; BC-10b separately authorized restart) | record written | — |

**Window rules (carried and extended):** no parallel work against the DB; no
Phase 2/3 service code runs in the window (the two new tables must remain
EMPTY — G0 rule — until Phase 3 is separately authorized); no seed execution
against the live DB in the window (seed writes banking data); **`DATABASE_URL`
must be unset for every live step** (it is set only inside G2 for the copies
and explicitly removed afterward); every Alembic command runs with
**CWD = `H-BRIDGE\backend`**.

**Hard abort criteria (REVISED per F04):** the v1.0.0 blanket rule "stamp ≠
rev_003 → immediate rollback" is withdrawn. Failure handling is decided by
the **observed-state decision table (§6.5)**. Immediate file-restore applies
on integrity/FK failure; every other observed state is first classified per
§6.3/§6.4 before any destructive action. A G2 (rehearsal) failure blocks the
live upgrade outright until diagnosed.

---

## 3. Deliverable 2 — Exact rev_002 → rev_003 migration procedure (revised)

### 3.1 DB-IDENTITY check (NEW, mandatory — resolves F01)

`alembic current` proves only the revision of the database Alembic happened
to connect to — it does not prove the file is the live database (another
database could also sit at `rev_002`). Before the revision check is accepted,
the following **separate, mandatory** identity check runs inside the window,
immediately before G3 (after the G0-gate checkpoint re-baselined the
reference hash):

1. **`DATABASE_URL` absence** (live environment): record
   `[Environment]::GetEnvironmentVariable('DATABASE_URL','Process')`,
   `…'User')`, and `…'Machine')`. Process scope must be null; if User or
   Machine scope is set, the window is stopped and the variable is cleared
   first (it would leak into fresh processes). The executable check inside
   the verification script asserts `os.environ.get("DATABASE_URL") is None`.
2. **Canonical path resolution** — replicate `env.py:get_url()` precedence
   exactly: `DATABASE_URL` (absent) → `alembic.ini` `sqlalchemy.url`
   (`sqlite:///data/hbridge_bank.db`, RELATIVE → resolved against CWD) →
   absolute fallback. The resolution is executed, not assumed:

```powershell
# CWD: H-BRIDGE\backend  (mandatory — the relative URL resolves against CWD)
@'
import os, hashlib, sqlite3
from pathlib import Path
from sqlalchemy.engine import make_url
from alembic.config import Config

assert os.environ.get("DATABASE_URL") is None, "DATABASE_URL must be unset for the live run"
url = make_url(Config("alembic.ini").get_main_option("sqlalchemy.url"))
p = Path(url.database)
if not p.is_absolute():
    p = Path.cwd() / p            # same resolution the engine performs
canon = p.resolve()
LIVE = Path(r"D:\College\Semester 7\Graduation project\H-BRIDGE\backend\data\hbridge_bank.db").resolve()
assert canon == LIVE, f"identity mismatch: {canon} != {LIVE}"
sha = hashlib.sha256(canon.read_bytes()).hexdigest()
assert sha == REFERENCE_SHA, f"hash mismatch: {sha} != G0-gate reference {REFERENCE_SHA}"
con = sqlite3.connect(f"file:{canon}?mode=ro", uri=True)
print("identity:", canon)
print("sha256:", sha)
print("version:", con.execute("SELECT version_num FROM alembic_version").fetchone()[0])
con.close()
'@ | python -
```

3. **Acceptance criteria (all required):** resolved canonical path == the
   live database path; SHA-256 == the G0-gate re-baselined reference (the
   window is write-free, so the hash must be identical); `alembic_version`
   read directly == `rev_002_adaptive_tables`; all three `DATABASE_URL`
   scopes null (or cleared and re-recorded).
4. **On any identity-check failure: abort — the upgrade does not run.**
5. **Only after identity passes** is `alembic current` accepted — as the
   *revision* check (expect `rev_002_adaptive_tables`), never as an identity
   proof.

### 3.2 Revision check (after identity)

```powershell
# CWD: H-BRIDGE\backend
alembic current     # EXPECT: rev_002_adaptive_tables   (revision check, post-identity)
alembic history     # EXPECT: rev_001 -> rev_002 -> rev_003 linear chain
```

### 3.3 The upgrade (mechanics unchanged from v1.0.0, re-verified)

```powershell
alembic upgrade head
alembic current     # EXPECT: rev_003_receipt_lifecycle
```

What `rev_003_receipt_lifecycle.upgrade()` executes (idempotent,
fail-closed; classification per object: `ABSENT` → create, `PRESENT_EXACT` →
skip, `INCOMPATIBLE` → raise):

- **Step A** — composite-FK parent index `uq_evidence_id_tx` (before the receipts table).
- **Step B** — table `adaptive_clock_state` created **EMPTY** (G0 rule: no initialization).
- **Step C** — table `settlement_receipts` created **EMPTY**.
- **Step D** — the six added columns via `ALTER TABLE ... ADD COLUMN`
  (SQLite 3.43.1 accepts the CHECK-bearing forms; if a build rejected them,
  the host table is rebuilt as one atomic nine-step unit — AC-1-verified
  fallback). Existing rows are backfilled by the server defaults
  (38 × `data_origin='UNVERIFIED'`; 5 × `consumed=0`).
- **Step E** — the three remaining indexes (`uq_stepup_single_consumable`,
  `idx_adaptive_cycles_open`, `idx_evidence_cycle_status`).
- **Step F** — the ten registered triggers (`TRIGGER_REGISTRY`).
- **Postconditions (before the stamp advances):** every new object
  re-classified `PRESENT_EXACT`; `PRAGMA foreign_key_check` clean; any
  failure raises and the revision does not advance → §6.3/§6.4/§6.5.

### 3.4 Guard behavior (carried)

Offline downgrade (`--sql`) is refused unconditionally; upward movement is
not blocked; the rev_002-level registry (9 adaptive tables empty) protects
downgrades *from rev_002* and the rev_003 registry (8 conditions) protects
downgrades *from rev_003* (§6.2). **Downward `stamp` movements are refused**
by the guard; the S3 stamp of §6.4 is an *upward* stamp applied to a database
with no current revision and is therefore permitted (AC-1-sanctioned).

---

## 4. Deliverable 3 — Isolated backup restoration and migration test (G2, revised per precision findings)

**Safety property (carried):** every step touches file COPIES only; the live
file and the G1 backup are never opened for writing. Two copies are used:
**Copy A** (migration rehearsal) and **Copy B** (compatibility, §7).

**Command discipline (precision):** every Alembic command below runs with
**CWD = `H-BRIDGE\backend`**; the rehearsal copy is a **verified absolute
path**; `DATABASE_URL` is set only for these steps and **explicitly removed**
at the end.

```powershell
# --- preparation -----------------------------------------------------------
# 0. Verify the target directory exists and the path is absolute:
#    C:\Users\User\AppData\Local\Temp\opencode\rehearsal_g2.db
python - <<'PY'
import sqlite3
src = sqlite3.connect("file:H-BRIDGE/backend/data/hbridge_bank.db?mode=ro", uri=True)
dst = sqlite3.connect(r"C:\Users\User\AppData\Local\Temp\opencode\rehearsal_g2.db")
src.backup(dst); dst.close(); src.close()
print("rehearsal copy created (backup-API, WAL-consistent single file)")
PY

# --- DATABASE_URL lifecycle (set → verify → use → REMOVE) -------------------
$env:DATABASE_URL = "sqlite:///C:/Users/User/AppData/Local/Temp/opencode/rehearsal_g2.db"
# CWD: H-BRIDGE\backend for every alembic command:
alembic current        # EXPECT rev_002_adaptive_tables (copy resolved correctly)

# --- Copy A: migration rehearsal -------------------------------------------
alembic upgrade head   # full §5.2 M-checks green against the copy
alembic downgrade rev_002_adaptive_tables   # guarded; all 8 rev_003 conditions zero
alembic current        # EXPECT rev_002_adaptive_tables
# equivalence: downgraded shape object-for-object identical to a freshly
# migrated rev_002 reference (AC-1 method: normalized sqlite_master comparison)
# + F10 row-preservation protocol (count + PK inventory + digest) green
alembic upgrade head ; alembic current   # EXPECT rev_003_receipt_lifecycle

# --- end of rehearsal: MANDATORY environment cleanup -----------------------
$env:DATABASE_URL = $null          # remove — it must not leak into live steps
[Environment]::GetEnvironmentVariable('DATABASE_URL','Process')   # EXPECT $null
# discard the copies afterwards
```

**Rehearsal success criteria (all required):** upgrade completes with
postconditions asserted; the full §5.2 M-checklist green on Copy A; guarded
downgrade succeeds while all 8 rev_003 conditions are zero; downgraded shape
equivalent to a fresh rev_002 reference with the F10 row-preservation
protocol green; re-upgrade green; §7 compatibility captures green on Copy B
(broken-baseline at rev_002 → upgrade → all green); `DATABASE_URL` verified
removed. **Any failure BLOCKS the live upgrade** until diagnosed.

---

## 5. Deliverable 4 — Pre-migration and post-migration verification checklist (revised)

### 5.1 Pre-migration (G0–G2)

| # | Check | Command / method | Expected |
|---|---|---|---|
| P1 | App quiescence | process/port check (uvicorn, pytest) | none running |
| P2 | WAL folded — **record the checkpoint result** | `row = con.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()` → record `(busy, log, checkpointed)` | **all three zero** (busy=0: no readers blocked; log=0: no pages remain in the WAL; checkpointed recorded) **and** `-wal` file 0 bytes afterwards — a zero-byte WAL alone is *not* the acceptance condition |
| P3 | Integrity | `PRAGMA integrity_check` / `foreign_key_check` (read-only) | ok / 0 violations |
| P4 | Identity THEN version | §3.1 DB-IDENTITY first; only then `alembic current` (CWD = backend) | identity green; `rev_002_adaptive_tables` |
| P5 | Reference hash | `Get-FileHash data\hbridge_bank.db` at the G0 gate (after the P2 checkpoint) | recorded; re-verified by §3.1 |
| P6 | Guard preconditions (static) | SQL: 9 adaptive tables + `outbox_events` counts; views/triggers scan | all 0; 0 views / 0 triggers |
| P7 | Backup taken & pinned **and restoreability verified** | G1 snapshot + hash + restore probe (open read-only: quick_check, version, row inventory) | pinned, restoreable — **this is what makes §6.1 available** |
| P8 | Dress rehearsal | G2 §4 | all criteria green |
| P9 | Environment pins | version probe | 3.12.1 / 3.43.1 / 2.0.25 / 1.20.1 |
| P10 | Phase-3 exclusion commitment | window rule acknowledged | two new tables will stay EMPTY |

### 5.2 Post-migration (G4)

| # | Check | Expected |
|---|---|---|
| M1 | `alembic current` | `rev_003_receipt_lifecycle` |
| M2 | Tables — count **excludes `sqlite_%` internal tables** | **32** (30 pre-existing + `settlement_receipts` + `adaptive_clock_state`) |
| M3 | Triggers — **10**, name-set equal to rev_003's `TRIGGER_REGISTRY` (set-equality, the AC-1 method) | `trg_evidence_no_receipt`, `trg_receipts_no_failure_marker`, `trg_evidence_no_receipt_upd`, `trg_evidence_marker_row_terminal`, `trg_receipts_no_failure_marker_upd`, `trg_receipts_identity_immutable`, `trg_receipts_lifecycle`, `trg_evidence_marker_no_delete`, `trg_receipts_no_delete`, `trg_transactions_origin_immutable` |
| M4 | Explicit indexes — defined as `sqlite_master.type='index' AND sql IS NOT NULL` (SQLite autoindexes excluded) | **40** (36 pre-existing + `uq_evidence_id_tx`, `uq_stepup_single_consumable`, `idx_adaptive_cycles_open`, `idx_evidence_cycle_status`) |
| M5 | Added columns — exact `PRAGMA table_info` fields compared: **name, type, notnull, dflt_value** (pk expected 0 for all six) | see the expected-values table below (authority: `ADDED_COLUMNS`, rev_003 lines 156–185) |
| M6 | Backfill validation (**separate from M8**) | all 38 `transactions.data_origin = 'UNVERIFIED'`; all 5 `step_up_challenges.consumed = 0` AND `consumed_at IS NULL` |
| M7 | New tables EMPTY | `settlement_receipts` = 0 rows; `adaptive_clock_state` = 0 rows (G0 rule) |
| M8 | Row preservation — **F10 protocol** | for EVERY pre-existing table (30): (a) row count unchanged; (b) **primary-key inventory** unchanged (ordered PK list, hashed); (c) **canonical row-content digest** unchanged — rows serialized with named keys in PK order, digest **excluding the 6 new columns** (which do not exist pre-upgrade). Special attention to the four rebuild-eligible tables (`transactions`, `step_up_challenges`, `adaptive_cycles`, `evidence_transactions`): if the Step-D rebuild fallback fires, column ORDER may change but the name-keyed content digest must not. |
| M9 | Integrity | `integrity_check` ok; `foreign_key_check` 0 violations |
| M10 | Application compatibility | §7 post-upgrade criteria green (on the post-upgrade copy; live app start separately authorized) |
| M11 | File hash | new hash recorded (hash WILL change — expected) |
| M12 | Regression suites — **explicit outcome tables (F08)** | see below |

**M5 expected values** (`PRAGMA table_info`: name / type / notnull / dflt_value):

| Table.Column | Type | notnull | dflt_value |
|---|---|---|---|
| `transactions.data_origin` | `VARCHAR(20)` | 1 | `'UNVERIFIED'` |
| `step_up_challenges.consumed` | `BOOLEAN` | 1 | `'0'` |
| `step_up_challenges.consumed_at` | `DATETIME` | 0 | NULL |
| `adaptive_cycles.extension_count` | `INTEGER` | 1 | `'0'` |
| `evidence_transactions.payload_digest` | `VARCHAR(64)` | 0 | NULL |
| `evidence_transactions.client_observed_at` | `DATETIME` | 0 | NULL |

(Plus the CHECK domains carried in the DDL: `data_origin IN ('PRODUCTION','SEED','TEST','IMPORT','UNVERIFIED')`, `consumed IN (0,1)`, `extension_count BETWEEN 0 AND 2`.)

**M12 outcome tables (F08) — populated from the actual test-run output, never summarized as "25/25" post-upgrade:**

*Run 1 — pre-upgrade (window, after G0; read-only, live DB still rev_002):*

| Result category | Count |
|---|---|
| Passed | 25 |
| Failed | 0 |
| Skipped / intentionally excluded | 0 |
| **Total** | **25** |

*Run 2 — post-upgrade (G4):*

| Result category | Count |
|---|---|
| Passed | 24 |
| Failed | 0 |
| Deselected — intentionally excluded | 1 |
| **Total** | **25** |

The excluded test is
`tests/test_rev003_migration.py::test_live_database_untouched_and_at_rev002`
(lines 836–844): it asserts the live DB is at `rev_002_adaptive_tables` with
an unchanged same-process hash — **correct under G0, intentionally false
after the authorized G3 upgrade**. It is run post-upgrade with
`--deselect` (recorded as "1 deselected — intentionally excluded", with the
reason recorded verbatim in the execution log). It becomes a passing test
again only after the BC-9 amendment. Also recorded: `tests/test_vocabulary.py`
12/12; parity `ALL PASS`; guard smoke `GUARD SMOKE OK`.

---

## 6. Deliverable 5 — Rollback and recovery procedure (revised; with limitations)

This section covers **migration rollback only**; recovery of later
adaptive-runtime state (Phase 2/3 data) is a separate concern and is out of
scope for the migration window.

### 6.1 Primary rollback — file restore from the G1 backup (7-step safe sequence, F06)

**Availability precondition (F06):** the file restore is NOT described as
unconditionally available. It is available **only if the G1 backup passed
the restoreability checks at gate G1 (P7)**. If it did not, G1 already
blocked the window before the live upgrade.

```powershell
# Step 1 — stop every process that could hold the database open
#   (re-verify P1 quiescence; Get-Process check for uvicorn/python/pytest)

# Step 2 — PRESERVE the failed database and sidecars as forensic artifacts
#   (never deleted; untouched copies):
$ts = Get-Date -Format "yyyyMMdd_HHmmss"
$fx = "C:\Users\User\AppData\Local\Temp\opencode\forensics_$ts"
New-Item -ItemType Directory -Force $fx | Out-Null
Copy-Item "H-BRIDGE\backend\data\hbridge_bank.db"     "$fx\"
Copy-Item "H-BRIDGE\backend\data\hbridge_bank.db-wal" "$fx\" -ErrorAction SilentlyContinue
Copy-Item "H-BRIDGE\backend\data\hbridge_bank.db-shm" "$fx\" -ErrorAction SilentlyContinue

# Step 3 — confirm no open connections remain (process re-check; optional
#   open-handle inspection). Only proceed when confirmed.

# Step 4 — remove the stale WAL/SHM sidecars from the live directory.
#   Rationale: a stale WAL must NOT be replayed against the restored file.
Remove-Item "H-BRIDGE\backend\data\hbridge_bank.db-wal",
            "H-BRIDGE\backend\data\hbridge_bank.db-shm" -ErrorAction SilentlyContinue

# Step 5 — restore the G1 backup to a TEMPORARY file first (not over the live path):
Copy-Item <G1 backup path> "$env:TEMP\restore_verify.db" -Force

# Step 6 — verify the TEMP file completely:
#   SHA-256 == G1 pin; PRAGMA quick_check ok; integrity_check ok;
#   foreign_key_check 0 rows; alembic_version == rev_002_adaptive_tables;
#   row inventory == the G1-gate recorded inventory.

# Step 7 — controlled replacement, then reopen and re-verify:
Move-Item "$env:TEMP\restore_verify.db" "H-BRIDGE\backend\data\hbridge_bank.db" -Force
#   re-verify: hash == G1 pin; alembic current == rev_002; row inventory == backup.
```

**Limitation (carried):** loses every write after the G1 snapshot (the window
is write-free by rule, so the loss = the migration's own DDL). The forensic
copy from Step 2 preserves the failed state for diagnosis either way.

### 6.2 Secondary rollback — guarded online downgrade (schema-level; carried unchanged)

`alembic downgrade rev_002_adaptive_tables` (online only; offline `--sql`
downgrade is refused unconditionally; downward `stamp` is also refused).
Permitted **only while all 8 rev_003 registered conditions are zero**
(`adaptive_cycles.extension_count <> 0` → 0; `evidence_transactions.payload_digest <> ''` → 0;
`evidence_transactions.client_observed_at IS NOT NULL` → 0;
`transactions.data_origin <> 'UNVERIFIED'` → 0; `step_up_challenges.consumed = 1` → 0;
`step_up_challenges.consumed_at IS NOT NULL` → 0; `settlement_receipts with status = 'CONSUMED'` → 0;
`adaptive_clock_state with state = 'ACTIVE'` → 0) — i.e., only in the
immediate post-upgrade window before any Phase 2/3 data write. The downgrade
rebuilds the four affected tables to rev_002 shape (rows preserved —
AC-1-verified), drops the two tables, six columns, four indexes and ten
triggers, and lands object-for-object identical to a fresh rev_002
(AC-1-verified).

**Limitation (decisive, carried):** once ANY non-default Phase 2 data exists,
the guard **refuses** the downgrade — the only remaining rollback is the file
restore (§6.1). This is why the window mandates EMPTY new tables and no
Phase 3 activity.

### 6.3 Failure-state recovery — S2 conditional rerun policy (F05)

A failed upgrade is **never** blindly re-run. The state is preserved and
classified first:

1. **Freeze:** stop; record the exact failure output; preserve the failed DB
   (and sidecars) as forensic artifacts (§6.1 Step 2); run no further
   mutations.
2. **Observe:** `alembic current` (read-only); classify every rev_003 object
   (ABSENT / PRESENT_EXACT / INCOMPATIBLE) with the migration's own
   introspection method (normalized-definition equality); check data state;
   integrity + FK checks.
3. **Supported rerun states (ALL must hold):**
   - stamp still reads `rev_002_adaptive_tables` (the revision did NOT advance — the postconditions failed before stamping), **and**
   - every persisted rev_003 object classifies `PRESENT_EXACT` (a clean
     prefix of Steps A–F completed and matches exactly), **and**
   - no object classifies `INCOMPATIBLE` and no unexpected objects exist, **and**
   - data is unchanged beyond the migration's own server-default backfills, **and**
   - integrity ok and FK clean.
   In such a state the documented idempotency applies (classification
   resumes where it stopped) and `alembic upgrade head` may be re-run once,
   with the same postcondition gate.
4. **Otherwise — restore the G1 backup (§6.1).** Specifically NOT
   rerunnable: any `INCOMPATIBLE` object; any unexpected object; stamp
   advanced while schema incomplete; a *stampless* database (AC-1 evidence:
   from a stampless DB the blind re-run restarts the chain at rev_001, which
   **refuses** with "Unauthorized adaptive tables" — reruns are
   state-dependent by design, F05); integrity/FK failure.

### 6.4 Failure-state recovery — S3 corrected procedure (F03)

Applies when the **schema is complete at rev_003 shape but the stamp is
missing or behind** (e.g., the upgrade completed its DDL but the
version-recording step did not persist). Sanctioned exactly by
`test_recovery_s3_stamp_missing_rerun` (AC-1, lines 750–777):

1. **Stop all database writers.**
2. **Inspect the complete schema and data state** (read-only): every rev_003
   object present; the six columns match §5.2 M5; both new tables exist and
   are empty; the ten triggers match the registry; indexes match M4; backfill
   state sane; integrity ok; FK clean.
3. **If and ONLY if the schema is completely correct:** apply the
   administrative stamp `alembic stamp rev_002_adaptive_tables` (CWD =
   backend; `DATABASE_URL` unset). This is an **upward** stamp onto a
   database with no current revision — the guard permits it (it is not a
   downgrade). Declaring rev_002 (NOT rev_003) is what makes the next step
   meaningful.
4. **Re-run `alembic upgrade head`:** the rev_002 → rev_003 movement reaches
   rev_003's classification, which verifies every postcondition
   (`PRESENT_EXACT` → no-op) and **advances the stamp** to
   `rev_003_receipt_lifecycle`.
5. **Re-verify after the stamp:** `alembic current` == `rev_003`; repeat the
   M-checks (§5.2) independently.
6. **If the schema is incomplete or inconsistent at Step 2: DO NOT STAMP —
   restore the G1 backup (§6.1).** A stamp must never be used to conceal an
   incomplete migration.

**Stamp-ahead variant (guard interaction):** if the stamp already reads
`rev_003` while the schema is incomplete, a downward stamp to fix it is
**refused** by the guard — the only recovery is the file restore (§6.1).

### 6.5 Failure-state decision table (F04 — replaces the v1.0.0 hard-abort rule)

| Observed state (verified by inspection, not by the revision string alone) | Required action |
|---|---|
| Integrity check fails or FK violations exist | Abort; file-restore G1 (§6.1) — immediate, no classification detour |
| Schema incomplete or inconsistent (after a failed upgrade), stamp still rev_002 | Preserve failed state; classify (§6.3); rerun ONLY if all supported-rerun conditions hold; otherwise restore G1 |
| Schema complete at rev_003 shape; stamp = `rev_003_receipt_lifecycle` | Continue G4 post-migration verification (normal success path) |
| Schema complete at rev_003 shape; stamp missing or older | Controlled S3 (§6.4): stop writers → verify → stamp rev_002 → re-run → re-verify |
| Stamp and schema disagree in any other way (e.g., stamp = rev_003 but schema incomplete; unexpected objects) | Stop writes; preserve state; investigate; **no blind retry**; restore G1 when the state is confirmed inconsistent |
| Rehearsal (G2) failure | Live upgrade BLOCKED; diagnose on the copies; no live action |
| Any uncertainty after classification | Default to preservation + restore G1 (fail-safe) |

---

## 7. Deliverable 6 — Banking application compatibility verification (revised per F07)

### 7.1 Static skew map (evidence-backed)

ORM metadata describes rev_003; the live DB is rev_002 → any ORM SELECT
projecting a rev_003-only column fails at rev_002. The route-to-query
inventory (Appendix A, AST-derived) quantifies the surface:

| Skewed model (new column/table) | Endpoints touching it | Mechanism |
|---|---|---|
| `Transaction` (`data_origin`) | **14 routes** (7 admin, 1 agent, 6 transfers) + 3 verification routes jointly with `StepUpChallenge` | direct `db.query(Transaction)` projections in handlers; additionally `banking_service.create_pending_transfer` / `execute_settlement` / `execute_approved_transfer` (called by transfers/verification routes that also reference Transaction directly) |
| `StepUpChallenge` (`consumed`, `consumed_at`) | 3 verification routes | direct projections in handlers |
| `SettlementReceipt`, `AdaptiveClockState`, `AdaptiveCycle`, `EvidenceTransaction` | **0 routes, 0 services** | no active query surface — nothing to exercise beyond M7 (tables exist, empty) |
| `AdaptiveProfile`, `AdaptiveProposal` | 0 routes | no new columns → unaffected |

**Startup (F02-evidence-backed):** `app/main.py` runs the baseline-only
filtered `create_all` (no schema drift possible) then `seed_database()` on
EVERY startup. Seed's skewed-model usage is exclusively untargeted bulk
DELETEs (lines 451–455, no column projection) and INSERTs that omit the new
columns (server-default-only mapping; `Transaction(...)` constructor at line
691) — so **startup and seed remain green at rev_002**; only endpoint SELECT
projections fail.

### 7.2 Verification procedure (copy-isolated; live DB touched read-only only)

1. **Route inventory (no DB access):**
   `python -c "from app.main import app; [print(sorted(r.methods), r.path) for r in app.routes]"`
   — recorded once; runtime paths supersede the AST-relative paths of Appendix A.
2. **Broken baseline (rev_002 Copy B):** start uvicorn against Copy B via
   `DATABASE_URL` (CWD = backend; the variable is removed after the capture).
   Exercise **ALL 18 affected routes from Appendix A** (not one per router)
   and record the per-route result — expected: every `Transaction`-projecting
   route fails with `no such column: transactions.data_origin`; every
   `StepUpChallenge`-projecting route fails with
   `no such column: step_up_challenges.consumed`. Also exercise
   representative unaffected routes (accounts, health, auth) — expected
   green — plus **app startup and seed execution on the copy** and
   `admin POST /reset-demo-data` on the copy (both expected green at
   rev_002 per §7.1).
3. **Post-upgrade copy:** upgrade Copy B in place → identical probe set →
   **ALL 18 + unaffected routes green**; no `no such column` /
   `no such table` diagnostics anywhere in the exercised surface.
4. **Live DB:** read-only schema assertions only (§5.2 M1–M9). The live app
   start and seed run are **excluded from this plan** — per the recorded
   BC-10a decision the live application **remains stopped** until a
   separately authorized restart (BC-10b).

### 7.3 Post-upgrade compatibility criteria

All 18 affected routes green on the post-upgrade copy; unaffected routes
green; seed startup and `/reset-demo-data` green on the copy; zero
`no such column` / `no such table` diagnostics in the exercised surface.

### 7.4 Known post-migration follow-up (not a defect; carried)

The AC-1 live-DB test mismatch and its amendment path are documented in
§5.2 M12 and scheduled as BC-9 (post-migration category).

---

## 8. Deliverable 7 — Authorization checklist (exercised only when §9's pre-execution blockers clear)

| # | Gate | Evidence required | Sign-off |
|---|---|---|---|
| A | **Written authorization for the live upgrade** — explicit approval statement; G0 completion does NOT imply it | authorization text recorded in the execution record | ☐ |
| B | Window & quiescence confirmed (P1) | process check output | ☐ |
| C | G1 backup pinned **and restoreability verified** | backup hash + probe output | ☐ |
| D | Dress rehearsal (G2) passed with recorded evidence (incl. both §7 captures and full F07 coverage) | rehearsal log | ☐ |
| E | Environment pins verified at the window (P9) | command output | ☐ |
| F | **DB-IDENTITY record (§3.1)** + guard preconditions (P6) + pre-flight P2–P5 green — identity evidence includes the canonical path, hash match, and `DATABASE_URL` absence in all three scopes | outputs | ☐ |
| G | Rollback owner named; **§6.5 decision table and abort criteria accepted** | names + acceptance | ☐ |
| H | Phase 3 exclusion commitment for the window (new tables remain EMPTY; no seed against the live DB) | acknowledgment | ☐ |
| I | Post-migration acceptance criteria (§5.2, incl. M12 outcome tables) + owner | signed | ☐ |
| J | BC-9 AC-1 amendment acknowledged as a **post-migration** authorized follow-up | acknowledgment | ☐ |
| K | **App-restart decision recorded (F09):** the live application remains STOPPED during and after the window; restart + seed re-run happen only under a separately authorized decision (BC-10b) | decision recorded | ☐ |

---

## 9. Blocking conditions — restructured into three categories (F09)

### Category A — Pre-execution blockers (must be resolved BEFORE gate G3)

| ID | Condition | Status |
|---|---|---|
| **BC-1** | **No written authorization for the live migration exists.** G0 closure explicitly did not authorize it; the request is deliberately NOT made in this document. | **OPEN — primary blocker** |
| BC-8 | Rollback owner and §6.5 decision-table/abort-criteria acceptance not yet assigned. | OPEN |
| BC-10a | App-restart decision: this plan's recorded position is that the live application remains stopped during and after the window (no restart, no seed against the live DB) until a separately authorized restart (BC-10b). Requires owner acceptance. | OPEN (decision recorded here) |
| BC-11 | Window-rules acceptance (no parallel DB work; no Phase 3 activity; new tables remain EMPTY; `DATABASE_URL` unset for live steps; CWD = backend). | OPEN |

### Category B — Execution-window gates (must pass during G0–G2)

| ID | Condition | Status |
|---|---|---|
| BC-2 | G1 pre-migration backup of the CURRENT live state taken, pinned, and restoreability-verified. | OPEN (window gate) |
| BC-3 | Quiescence established (no backend/dev servers or test runs against the live DB). | OPEN (window gate) |
| BC-4 | Dress rehearsal executed on copies (§4) — exceeds "planning only" and is therefore sequenced as window gate G2; safe-by-construction (copies only). | OPEN (window gate) |
| BC-7 | Broken-baseline capture — now defined as the FULL 18-route §7 capture on the rev_002 copy. | OPEN (window/copy work) |
| BC-5 | Environment pins | **CLEARED** (verified today; re-verify at the window) |
| BC-6 | Guard preconditions structurally green (0 views, 0 triggers, all 9 adaptive tables + `outbox_events` empty, integrity ok, FK clean, `data_origin` absent) | **CLEARED** (fresh evidence §1; re-verify at the window) |

### Category C — Post-migration follow-ups (become applicable AFTER a successful G3)

| ID | Condition | Status |
|---|---|---|
| BC-9 | AC-1 live-DB test amendment (§5.2 M12) — its own authorized edit after the migration. | OPEN (post-migration) |
| BC-10b | Separately authorized app restart / seed re-run decision for the live DB. | OPEN (post-migration) |

No authorization request is made in this document; Category A must clear
first, and Category B gates pass inside the authorized window.

---

## 10. Precision corrections — consolidated record

| Item | Correction applied | Where |
|---|---|---|
| P2 | `wal_checkpoint(TRUNCATE)` result tuple (busy, log, checkpointed) recorded; acceptance = all three zero AND `-wal` 0 bytes | §5.1 P2 |
| M2 | Table count excludes `sqlite_%` internals → 32 | §5.2 M2 |
| M4 | Explicit indexes = non-NULL SQL definitions (autoindexes excluded) → 40 | §5.2 M4 |
| M5 | Exact `PRAGMA table_info` fields (name, type, notnull, dflt_value) + expected values table | §5.2 M5 |
| G2 | CWD pinned for every Alembic command; verified absolute rehearsal path; `DATABASE_URL` set → verified → explicitly removed | §4 |
| G3 | No blind retry; route through §6.3/§6.5 | §2, §6.3, §6.5 |
| G5 | App-stopped state recorded in the closure record | §2 (G5), §8 (K) |

---

## 11. Restrictions compliance statement (for this revision)

Produced with **read-only inspection only**: the live database was probed
read-only (`mode=ro`) and remains at `rev_002_adaptive_tables`, hash
`55e482f9…c7c11`, untouched; no Alembic command was executed against the live
database; the rehearsal was NOT executed (it remains window gate G2); no
banking data was modified; no Phase 3 service or adaptive-profile behavior
was implemented; all forensic artifacts and backups remain untouched; v1.0.0
was not edited (it remains on disk as the historical reviewed record); the
frozen documents (T6 specification, parent report, pre-G0 lineage) were not
edited; G0 completion was not treated as authorization; and **no
authorization request is made in this document**.

---

## Appendix A — F07 route-to-query inventory (AST-derived, 2026-11-18)

**Method:** Python `ast` pass over `app/api/*.py` and `app/services/*.py`;
each FastAPI route handler resolved to the skewed models it references
directly (`db.query(Model)`, constructors) and transitively through service
calls (with import-alias resolution). Router-relative paths shown; the
runtime route dump (§7.2 step 1) is authoritative for full paths.

**Router totals:** accounts 4 · admin 21 · agent 4 · auth 5 · enrollment 7 ·
health 2 · transfers 6 · verification 6 → **55 endpoints**.

**Affected endpoints — 18 of 55 (exercised individually on both copies):**

| # | Router | Endpoint | Handler | Direct | Via service |
|---|---|---|---|---|---|
| 1 | admin | GET /metrics | get_system_metrics | Transaction | — |
| 2 | admin | GET /reviews/pending | get_pending_reviews | Transaction | — |
| 3 | admin | POST /devices/{device_id}/approve-hardware | approve_hardware_upgrade | Transaction | — |
| 4 | admin | GET /transactions | list_all_transactions | Transaction | — |
| 5 | admin | GET /transactions/{tx_id}/details | get_transaction_details | Transaction | — |
| 6 | admin | POST /transactions/{tx_id}/accept | accept_pending_transaction | Transaction | — |
| 7 | admin | POST /transactions/{tx_id}/reject | reject_pending_transaction | Transaction | — |
| 8 | agent | GET /challenge/{challenge_id} | get_agent_challenge | Transaction | — |
| 9 | transfers | POST /initiate | initiate_transfer_with_challenge | Transaction | banking_service.create_pending_transfer |
| 10 | transfers | POST (history-initiate variant) | initiate_transfer | Transaction | banking_service.create_pending_transfer |
| 11 | transfers | GET (history) | get_transaction_history | Transaction | — |
| 12 | transfers | GET /{tx_ref}/status | get_transfer_status_by_ref | Transaction | — |
| 13 | transfers | GET /{transaction_id} | get_transfer_status | Transaction | — |
| 14 | transfers | POST /{transaction_id}/execute | execute_transfer | Transaction | banking_service.execute_approved_transfer |
| 15 | verification | POST /telemetry/submit | submit_agent_telemetry | StepUpChallenge, Transaction | banking_service.execute_settlement |
| 16 | verification | POST /verify | verify_transaction | StepUpChallenge, Transaction | — |
| 17 | verification | POST /step-up-verify | verify_step_up_otp | StepUpChallenge, Transaction | banking_service.execute_settlement |
| 18 | verification | POST /email-decision | handle_email_decision | Transaction | banking_service.execute_approved_transfer |

**Unaffected routers (0 affected endpoints each):** accounts (4), auth (5),
enrollment (7), health (2) — 18 of their routes are exercised as the
representative green set; the remaining 19 unaffected routes (admin
non-transaction, agent enroll/device-status, verification-free admin surfaces)
are exercised in aggregate by the router probes.

**Service-level skew:** only `banking_service` references a skewed model
(`Transaction` — `create_pending_transfer`, `execute_settlement`,
`execute_approved_transfer`). No service touches `StepUpChallenge` or the
four Phase-3-only models.

**Non-endpoint writers touching banking data (excluded from the live window;
exercised on copies only):**

| Surface | Skewed usage | rev_002 behavior |
|---|---|---|
| App startup (lifespan) → `seed_database()` | bulk DELETE `StepUpChallenge` (line 452), bulk DELETE `Transaction` (line 455); INSERTs omit new columns | green (no projection; no new-table creation — F02) |
| `admin POST /reset-demo-data` → `seed_database()` | same | green at rev_002; writes banking data → copy-only |
| Seed real-state preservation | `_snapshot_real_enrollments`, `_snapshot_custom_users` before the wipe | unskewed reads → green |

**Expected broken-baseline failures (rev_002 copy):** every route #1–#14:
`no such column: transactions.data_origin`; every route #15–#18:
`no such column: step_up_challenges.consumed` (SQLAlchemy projects the full
mapped column list on entity SELECTs). Startup/seed on the copy: green.

---

## Appendix B — Key evidence excerpts (for the audit trail)

- **F02** — `app/main.py` lines 33–38 (filtered `create_all`);
  `app/models/__init__.py` lines 51–72 (`BASELINE_TABLE_NAMES`, 20 names,
  excluding the two Phase-2 tables); repo-wide grep: all `create_all` call
  sites table-filtered (app, rev_001 line 83, 7 test harnesses).
- **F03/F05** — `tests/test_rev003_migration.py` lines 750–777: blind re-run
  from a stampless DB refused ("Unauthorized adaptive tables"); sanctioned
  S3 = `command.stamp(cfg, "rev_002_adaptive_tables")` then `_upgrade(cfg)`;
  final asserts: version head, head objects present, FK clean.
- **F01** — `alembic/env.py` lines 39–47 (`get_url()` precedence);
  `alembic.ini` line 89 (relative `sqlite:///data/hbridge_bank.db`).
- **F07** — AST inventory (Appendix A); `seed.py` lines 451–455, 691;
  `admin.py` `reset_demo_data` → `seed_database()`.
- **M3/M5 authorities** — `rev_003_receipt_lifecycle.py`: `TRIGGER_REGISTRY`
  lines 531–543 (10 triggers); `ADDED_COLUMNS` lines 156–185 (6 columns with
  expected table_info triples); `REBUILD_INVENTORY` line 545;
  `DOWNGRADE_GUARD_CONDITIONS` lines 551–568 (8 conditions, mirrored in
  `guard.py`).

---

*End of Phase 2 Live-Migration Execution Plan v1.1.0 — Technical Reconciliation (2026-11-18). Supersedes v1.0.0; supersedence is documentation-only (no repository or database change).*
