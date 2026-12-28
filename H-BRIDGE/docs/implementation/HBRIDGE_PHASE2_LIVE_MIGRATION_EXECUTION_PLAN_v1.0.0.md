# HBRIDGE PHASE 2 LIVE-MIGRATION EXECUTION PLAN v1.0.0

| Field | Value |
|---|---|
| Plan ID | HBRIDGE-PHASE2-LIVE-MIGRATION-PLAN |
| Version | 1.0.0 |
| Date | 2026-11-18 |
| Status | **PLANNING ONLY — authorization NOT requested in this document.** All blocking conditions are enumerated in §9; the authorization request will be made only after they are cleared. |
| Scope | Controlled execution of `rev_002_adaptive_tables → rev_003_receipt_lifecycle` against the live development database, plus isolated testing, verification, rollback, and application-compatibility planning. |
| Inputs reviewed | `HBRIDGE_G0_FINAL_CLOSURE_REPORT_v1.0.0.md`, `HBRIDGE_DATABASE_INCIDENT_RECOVERY_REPORT_v1.0.0.md`, `HBRIDGE_T4_VOCABULARY_CLOSURE_REPORT_v1.0.0.md`, `HBRIDGE_T4_ROLLED_OVER_RECONCILIATION_REPORT_v1.0.0.md`, parent report §10.2–§10.8, `alembic/guard.py`, `alembic/env.py`, `alembic.ini`, `rev_003_receipt_lifecycle.py`, `app/main.py`, `app/database/seed.py`, live-DB read-only probes (§1). |

**Restrictions honored in preparing this plan:** planning and read-only
inspection only; no Alembic executed against the live database; no banking
data modified; no Phase 3 services implemented; G0 completion is NOT treated
as migration authorization.

---

## 1. Current-state baseline (fresh read-only evidence, 2026-11-18)

| Property | Measured value | Consequence for this plan |
|---|---|---|
| `alembic_version` | `rev_002_adaptive_tables` | upgrade target = head (rev_003) |
| Tables / triggers / views | 30 / **0** / **0** | rev_003's F04 pre-flight (static reference scan of pre-existing triggers/views) has nothing to scan → structurally clean |
| Explicit indexes | 36 | +4 expected → 40 post-upgrade |
| `PRAGMA integrity_check` / `foreign_key_check` | ok / 0 violations | clean start |
| Journal mode | **WAL** (sidecar `-wal` = **0 bytes**) | backup and restore procedures must be WAL-aware (§3, §6); .db at rest currently self-contained |
| `transactions.data_origin` column | **absent** (0 pragma rows) | live upgrade takes the ADD-COLUMN path (not the fresh-chain PRESENT_EXACT skip) — the AC-1-verified "existing rev_002 with data" path |
| `step_up_challenges` / `transactions` rows | 5 / 38 | backfill targets: consumed=0 & consumed_at NULL (5); data_origin='UNVERIFIED' (38) |
| All 9 adaptive tables / `outbox_events` | 0 rows each | rev_002-level guard registry satisfied |
| File SHA-256 | `55e482f9…c7c11` (unchanged all day) | pre-migration reference hash |
| Environment | Python 3.12.1 / SQLite 3.43.1 / SQLAlchemy 2.0.25 / alembic 1.20.1 | byte-for-byte the AC-1-verified environment |

---

## 2. Deliverable 1 — Controlled live-migration execution plan (gated)

The migration runs as a **gated window**; every gate has an objective exit
test and the window has hard abort criteria. No gate may be skipped; gates
G0–G2 run before the live file is ever written by alembic.

| Gate | Action | Exit test | On failure |
|---|---|---|---|
| **G0 Quiesce & snapshot-safe** | Stop backend/server processes and any pytest runs; verify no process holds the DB; `PRAGMA wal_checkpoint(TRUNCATE)`; re-baseline hash; verify `-wal` is 0 bytes; integrity + FK checks | hash re-baselined, `-wal` empty, checks ok | do not proceed |
| **G1 Fresh backup** | SQLite **backup-API** snapshot of the live DB → `data/backups/hbridge_bank_phase2_pre_migration_<timestamp>.db`; pin SHA-256; open the copy read-only: `quick_check` ok, version rev_002, row inventory == live | pinned + restoreable | do not proceed |
| **G2 Isolated dress rehearsal** | Full upgrade→verify→downgrade→equivalence→re-upgrade cycle on a **separate copy** (never the live file, never the G1 backup itself) — §4 | all rehearsal success criteria | live upgrade BLOCKED |
| **G3 Live upgrade** | The exact procedure of §3 | postconditions (asserted inside the migration) + §5 post-checklist | rollback per §6 |
| **G4 Post-migration verification** | §5 post-checklist + application compatibility on the post-upgrade copy (§7) | all green | rollback per §6 |
| **G5 Closure record** | Record final hash, `alembic current`, checklist evidence; schedule the two authorized follow-ups (AC-1 live-DB test amendment; app-restart/seed decision — §7.4, §9) | record written | — |

**Window rules:** no parallel work against the DB; no Phase 2/3 service code
runs in the window (the two new tables must remain EMPTY — G0 rule — until
Phase 3 is separately authorized); no seed execution against the live DB in
the window (seed writes banking data).

**Hard abort criteria (any → immediate rollback per §6):** upgrade raises
and a re-run does not complete; post-migration checks fail; integrity/FK
check non-clean; stamp does not read `rev_003_receipt_lifecycle`.

---

## 3. Deliverable 2 — Exact rev_002 → rev_003 migration procedure

**Target-resolution hazard (must read before executing):** `alembic.ini`
resolves the database as the RELATIVE URL `sqlite:///data/hbridge_bank.db`
(line 89), and `alembic/env.py:get_url()` prefers the `DATABASE_URL`
environment variable when set. Therefore:

- Run every alembic command with **CWD = `H-BRIDGE/backend`**.
- **Do NOT set `DATABASE_URL`** for the live run.
- The command `alembic current` MUST print `rev_002_adaptive_tables` BEFORE
  the upgrade — this is the binding proof that the URL resolved to the live
  database and not to some other file.

**Step-by-step (online; the T3 guard is enforced by `env.py` before any
migration function runs):**

```powershell
# CWD: H-BRIDGE\backend  (mandatory)
alembic current     # EXPECT: rev_002_adaptive_tables   (target-correctness proof)
alembic history     # EXPECT: rev_001 -> rev_002 -> rev_003 linear chain
alembic upgrade head
alembic current     # EXPECT: rev_003_receipt_lifecycle
```

**What `rev_003_receipt_lifecycle.upgrade()` executes (idempotent, fail-closed):**

- **Step A** — composite-FK parent index `uq_evidence_id_tx` (before the receipts table).
- **Step B** — table `adaptive_clock_state` created **EMPTY** (G0 rule: no initialization).
- **Step C** — table `settlement_receipts` created **EMPTY**.
- **Step D** — six added columns via `ALTER TABLE ... ADD COLUMN` (SQLite 3.43.1 accepts the CHECK-bearing forms): `transactions.data_origin` (NOT NULL DEFAULT `'UNVERIFIED'` + CHECK domain), `step_up_challenges.consumed` (NOT NULL DEFAULT 0 + CHECK), `step_up_challenges.consumed_at`, `adaptive_cycles.extension_count` (NOT NULL DEFAULT 0 + CHECK), `evidence_transactions.payload_digest`, `evidence_transactions.client_observed_at`. Existing rows are backfilled by the server defaults. If a build rejects a CHECK-bearing ADD COLUMN, the host table is rebuilt as one atomic nine-step unit (AC-1-verified fallback).
- **Step E** — the three remaining indexes (`uq_stepup_single_consumable`, `idx_adaptive_cycles_open`, `idx_evidence_cycle_status`).
- **Step F** — the ten registered triggers (`TRIGGER_REGISTRY`).
- **Postconditions (before the stamp advances):** every new object re-classified `PRESENT_EXACT`; `PRAGMA foreign_key_check` clean; any failure raises and **the revision does not advance** (S2/S3 recovery applies, §6.3).

**Guard behavior during this procedure:** offline downgrade (`--sql`) is
refused unconditionally; upgrade itself is not blocked by the guard (upward
movement); the rev_002-level registry (9 adaptive tables) protects
*downgrades from rev_002*, and the rev_003 registry (8 conditions) protects
*downgrades from rev_003* — both relevant to §6.

---

## 4. Deliverable 3 — Isolated backup restoration and migration test (dress rehearsal, G2)

**Safety property:** every step touches file COPIES only; the live file and
the G1 backup are never opened for writing. (Executing this rehearsal is
itself a gate inside the authorized window by default; because it is
copy-only it *could* be pre-run, but that exceeds this plan's
"planning only" mandate and is therefore listed as blocking condition BC-4.)

```powershell
# 1. Fresh copy of the live state (SQLite backup API — WAL-consistent single file)
python - <<'PY'
import sqlite3
src = sqlite3.connect("file:H-BRIDGE/backend/data/hbridge_bank.db?mode=ro", uri=True)
dst = sqlite3.connect(r"C:\Users\User\AppData\Local\Temp\opencode\rehearsal_g2.db")
src.backup(dst); dst.close(); src.close()
PY

# 2. Point alembic at the COPY via DATABASE_URL (env.py honors it)
$env:DATABASE_URL = "sqlite:///C:/Users/User/AppData/Local/Temp/opencode/rehearsal_g2.db"
alembic current        # EXPECT rev_002_adaptive_tables (copy resolved correctly)

# 3. Upgrade, verify (full §5 post-checklist against the copy), then:
alembic downgrade rev_002_adaptive_tables   # online + guarded (8 conditions must be zero)
alembic current        # EXPECT rev_002_adaptive_tables

# 4. Equivalence check: the downgraded copy must be object-for-object
#    identical to a freshly-migrated rev_002 reference (the AC-1 method:
#    normalized sqlite_master comparison); row counts preserved.

# 5. Re-upgrade to head on the copy; re-verify; then discard the copy.
alembic upgrade head ; alembic current   # EXPECT rev_003_receipt_lifecycle
```

**Rehearsal success criteria (all required):** upgrade completes with
postconditions asserted; post-checklist green on the copy; guarded downgrade
succeeds while all 8 rev_003 conditions are zero; downgraded shape is
equivalent to a fresh rev_002 reference with rows preserved; re-upgrade
green. Any failure here BLOCKS the live upgrade (G2 → hard abort of the plan
until diagnosed).

---

## 5. Deliverable 4 — Pre-migration and post-migration verification checklist

### 5.1 Pre-migration (G0–G2)

| # | Check | Command / method | Expected |
|---|---|---|---|
| P1 | App quiescence | process/port check (uvicorn, pytest) | none running |
| P2 | WAL folded | `PRAGMA wal_checkpoint(TRUNCATE)`; `PRAGMA journal_mode` | `-wal` 0 bytes; mode `wal` |
| P3 | Integrity | `PRAGMA integrity_check` / `foreign_key_check` (read-only) | ok / 0 violations |
| P4 | Version & target proof | `alembic current` (CWD = backend) | `rev_002_adaptive_tables` |
| P5 | Reference hash | `Get-FileHash` of `data/hbridge_bank.db` | recorded at G0 gate (expect `55e482f9…` lineage value re-baselined after checkpoint) |
| P6 | Guard preconditions (static) | SQL: 9 adaptive tables + `outbox_events` counts; views/triggers | all 0; 0 views / 0 triggers |
| P7 | Backup taken & pinned | G1 backup-API snapshot + hash + restoreability probe | pinned, restoreable |
| P8 | Dress rehearsal | G2 §4 | all criteria green |
| P9 | Environment pins | `python -c "import sys,sqlite3,sqlalchemy,alembic; …"` | 3.12.1 / 3.43.1 / 2.0.25 / 1.20.1 |
| P10 | Phase-3 exclusion commitment | window rule acknowledged | two new tables will stay EMPTY |

### 5.2 Post-migration (G4)

| # | Check | Expected |
|---|---|---|
| M1 | `alembic current` | `rev_003_receipt_lifecycle` |
| M2 | Tables | 32 (30 + `settlement_receipts` + `adaptive_clock_state`) |
| M3 | Triggers | **10**, name-set equal to rev_003's `TRIGGER_REGISTRY` (set-equality query, the AC-1 method) |
| M4 | Explicit indexes | 40 (36 + 4: `uq_evidence_id_tx`, `uq_stepup_single_consumable`, `idx_adaptive_cycles_open`, `idx_evidence_cycle_status`) |
| M5 | Column triples | the 6 added columns match rev_003's `ADDED_COLUMNS` pragma triples |
| M6 | Backfills | all 38 `transactions.data_origin = 'UNVERIFIED'`; 5 `step_up_challenges.consumed = 0` and `consumed_at IS NULL` |
| M7 | New tables EMPTY | `settlement_receipts` = 0 rows; `adaptive_clock_state` = 0 rows (G0 rule) |
| M8 | Row preservation | pre-existing inventories unchanged (62 users, 40 devices, 38 transactions, 155 events, 5 step-ups, …) |
| M9 | Integrity | `integrity_check` ok; `foreign_key_check` 0 violations |
| M10 | Application compatibility | §7 post-upgrade criteria green (on the post-upgrade copy; live app start separately authorized) |
| M11 | File hash | new hash recorded (hash WILL change — expected) |
| M12 | Regression suites | `tests/test_vocabulary.py` 12/12; parity `ALL PASS`; guard smoke `GUARD SMOKE OK`; AC-1 25/25 **except** the live-DB test (see §9 BC-9) |

---

## 6. Deliverable 5 — Rollback and recovery procedure (with limitations)

### 6.1 Primary rollback — file restore from the G1 backup (fastest, unconditional)

```powershell
# app stopped; then:
Copy-Item <G1 backup> "H-BRIDGE\backend\data\hbridge_bank.db" -Force
Remove-Item "H-BRIDGE\backend\data\hbridge_bank.db-wal","H-BRIDGE\backend\data\hbridge_bank.db-shm" -ErrorAction SilentlyContinue
# verify: hash == G1 pin; alembic current == rev_002; row inventory == backup
```

**Limitation:** loses every write after the G1 snapshot (the window is
write-free by rule, so loss = the migration's own DDL). **WAL hazard
(handled):** stale `-wal`/`-shm` sidecars MUST be removed when restoring, or
the restored file can be corrupted by an old WAL — the main.py shutdown
checkpoint normally prevents this, but removal is mandatory in the
procedure.

### 6.2 Secondary rollback — guarded online downgrade (schema-level)

`alembic downgrade rev_002_adaptive_tables` (online only; offline `--sql`
downgrade is refused unconditionally by the guard; downward `stamp` is also
refused). Permitted **only while all 8 rev_003 conditions are zero**
(`extension_count` 0, `payload_digest` empty, `client_observed_at` NULL,
`data_origin` = UNVERIFIED, `consumed` = 0, `consumed_at` NULL, no CONSUMED
receipts, clock not ACTIVE) — i.e., only in the immediate post-upgrade
window before any Phase 2/3 data write. The downgrade rebuilds the four
affected tables to rev_002 shape (rows preserved — AC-1-verified), drops the
two tables, six columns, four indexes and ten triggers, and lands
object-for-object identical to a fresh rev_002 (AC-1-verified).

**Limitation (decisive):** once ANY non-default Phase 2 data exists
(consumed receipt, consumed step-up, non-UNVERIFIED origin, ACTIVE clock,
extension count), the guard **refuses** the downgrade — the only remaining
rollback is the file restore (§6.1). This is why the plan mandates EMPTY new
tables and no Phase 3 activity in the window.

### 6.3 Failure-state recovery (AC-1-verified)

- **S2 partial upgrade:** rev_003 is idempotent — simply re-run
  `alembic upgrade head`; the classification layer resumes
  (`PRESENT_EXACT` skips completed objects).
- **S3 stamp-missing after a completed schema:** administrative
  `alembic stamp rev_003_receipt_lifecycle` (upward stamps are permitted by
  the guard) followed by a re-run; the classification verifies postconditions
  and advances.
- **S2 partial downgrade / catastrophic state:** file restore (§6.1).
- **Unversioned/foreign DB at the URL:** guard refuses relative steps on an
  unversioned database; wrong-CWD targeting is mitigated by the P4/M1
  `alembic current` proofs.

---

## 7. Deliverable 6 — Banking application compatibility verification

### 7.1 Static skew map (read-only analysis, executed for this plan)

ORM metadata now describes rev_003; the live DB is rev_002 → any ORM SELECT
that projects a rev_003-only column fails at rev_002:

| Model (new columns) | Failing SELECT surface at rev_002 | Using modules (imports verified) |
|---|---|---|
| `Transaction` (`data_origin`) | every endpoint listing/reading transactions | `api/transfers.py`, `api/agent.py`, `api/admin.py` (transaction views), `services/banking_service.py`, `services/challenge_service.py`, `database/seed.py` (clearing uses untargeted bulk DELETE — no projection) |
| `StepUpChallenge` (`consumed`, `consumed_at`) | step-up reads | `api/verification.py` (challenge lifecycle), seed inserts (INSERTs omit new columns — work at rev_002) |
| `AdaptiveCycle` (`extension_count`), `EvidenceTransaction` (`payload_digest`, `client_observed_at`) | Phase 3 ingestion/cycle reads | **no active module queries them** (only `app/models/__init__.py` aggregates the imports) |
| `SettlementReceipt`, `AdaptiveClockState` | tables absent at rev_002 | **no active module queries them** |
| `AdaptiveProfile`, `AdaptiveProposal` | **no new columns** → SELECTs work at rev_002 | `app/models/__init__.py` only |

**Startup:** `app/main.py` runs baseline-only `create_all` (no schema drift)
then `seed_database()` on EVERY startup. Seed's clearing uses untargeted
bulk DELETEs (no column projection) and its INSERTs omit the new columns
(server-default-only mapping, T2 fix) — so the seed path itself is
rev_002-compatible, **but it writes banking data** (demo clear/re-seed with
real-enrollment snapshot preservation).

### 7.2 Verification procedure (copy-isolated; live DB touched read-only)

1. **Route inventory (no DB access):** dump exact routes once:
   `python -c "from app.main import app; [print(sorted(r.methods), r.path) for r in app.routes]"`.
2. **Broken baseline (pre-upgrade copy):** start uvicorn against a COPY via
   `DATABASE_URL`, exercise one representative endpoint per router
   (accounts, admin, agent, auth, enrollment, health, transfers,
   verification) and record results — expected: transaction/step-up reads
   fail with `no such column: transactions.data_origin` /
   `…step_up_challenges.consumed`; health and account/profile reads pass.
3. **Post-upgrade copy:** identical probe set → ALL green.
4. **Live DB:** read-only schema assertions only (§5.2 M1–M9). A live app
   start is the app's NORMAL operation but writes demo data — **excluded
   from this plan** and listed as an authorized follow-up (§9 BC-10).

### 7.3 Post-upgrade compatibility criteria

All router probes green on the post-upgrade copy; seed startup completes
without error; no `no such column` / `no such table` diagnostics anywhere in
the exercised surface.

### 7.4 Known post-migration follow-up (not a defect)

`tests/test_rev003_migration.py::test_live_database_untouched_and_at_rev002`
asserts the live DB stays at rev_002 — **correct under G0, false after the
authorized live migration**. After a successful G3, this single test must be
amended (assert rev_003 + post-migration inventory) via its own authorized
edit (§9 BC-9). Until amended, the AC-1 suite reports 24/25 + 1 expected
failure — this is disclosed here rather than discovered as a surprise.

---

## 8. Deliverable 7 — Authorization checklist (to be exercised when §9 clears)

| # | Gate | Evidence required | Sign-off |
|---|---|---|---|
| A | **Written authorization for the live upgrade** — an explicit approval statement; G0 completion does NOT imply it | authorization text recorded in the execution record | ☐ |
| B | Window & quiescence confirmed (P1) | process check output | ☐ |
| C | G1 backup pinned + restoreability verified | backup hash + probe output | ☐ |
| D | Dress rehearsal (G2) passed with recorded evidence | rehearsal log | ☐ |
| E | Environment pins verified at the window (P9) | command output | ☐ |
| F | Guard preconditions confirmed (P6) + pre-flight checks P2–P5 green | outputs | ☐ |
| G | Rollback owner named; abort criteria accepted (§6) | names + acceptance | ☐ |
| H | Phase 3 exclusion commitment for the window (new tables remain EMPTY; no seed) | acknowledgment | ☐ |
| I | Post-migration acceptance criteria (§5.2) + owner | signed | ☐ |
| J | AC-1 live-DB test amendment acknowledged as a required authorized follow-up | acknowledgment | ☐ |
| K | App-restart / seed-rerun decision for the live DB (writes demo data) — defer or authorize separately | decision recorded | ☐ |

---

## 9. Blocking conditions (identified before any authorization request)

| ID | Condition | Status |
|---|---|---|
| **BC-1** | **No written authorization for the live migration exists.** G0 closure explicitly did not authorize it (parent §10.8 item 5a; this plan's own restriction). The authorization request is deliberately NOT made in this document. | **OPEN — primary blocker** |
| BC-2 | G1 pre-migration backup of the CURRENT live state not yet taken (window step; the existing backups are older states). | OPEN (window gate) |
| BC-3 | Quiescence not established (unknown whether backend/dev servers or test runs are active against the live DB). | OPEN (window gate) |
| BC-4 | Dress rehearsal not executed — it runs alembic on copies, which exceeds this plan's "planning only" mandate; sequenced as window gate G2 by default (safe-by-construction: copies only). | OPEN (window gate; may be pre-run only on explicit instruction) |
| BC-5 | Environment pins | **CLEARED** (verified today: 3.12.1 / 3.43.1 / 2.0.25 / 1.20.1 — re-verify at the window) |
| BC-6 | Guard preconditions structurally green: 0 views, 0 triggers, all 9 adaptive tables + `outbox_events` empty, integrity ok, FK clean, `data_origin` absent (ADD-COLUMN path) | **CLEARED** (fresh evidence §1; re-verify at the window) |
| BC-7 | "Broken baseline" compatibility capture (pre-upgrade copy probes) not yet executed. | OPEN (window/copy work) |
| BC-8 | Rollback owner and abort criteria not yet assigned/accepted. | OPEN |
| BC-9 | AC-1 live-DB test amendment (§7.4) required after a successful live upgrade — its own authorized edit. | OPEN |
| BC-10 | App-restart / seed-rerun policy for the live DB undecided (seed writes demo data on every startup; real enrollments are snapshot-preserved). | OPEN |
| BC-11 | Window rules acceptance (no parallel DB work; no Phase 3 activity; new tables remain EMPTY). | OPEN |

**Cleared today (planning-scope evidence):** BC-5, BC-6. Everything else
must clear inside the authorized window before or during execution; no
authorization request is made until BC-1's counterpart (the user's written
approval) exists.

---

## 10. Restrictions compliance statement

This plan was prepared with **read-only inspection only**: live-DB probes
were read-only (`mode=ro` SQL); no alembic command touched the live
database; no banking data was modified; no Phase 3 service or
adaptive-profile behavior was implemented; all forensic artifacts and
backups remain untouched; G0 completion was not treated as authorization.
The four reviewed G0 deliverables were not modified.

---

*End of Phase 2 Live-Migration Execution Plan v1.0.0 (2026-11-18).*
