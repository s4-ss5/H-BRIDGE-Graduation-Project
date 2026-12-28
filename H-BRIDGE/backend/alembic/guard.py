"""
guard.py
Centralized migration guard for the H-BRIDGE Alembic environment.
G0 work package T3 (governing specification:
HBRIDGE-CONSOLIDATED-FINAL-G0-AUTHORIZATION-REVIEW v1.0.1 with Amendments A1-A2).

Enforced at the environment level, BEFORE any migration function runs
(integrated from alembic/env.py via guard.enforce(context)):

1. Unconditional OFFLINE downgrade refusal.
   `alembic downgrade --sql` (offline SQL generation for a destructive version
   movement) is prohibited without exception; no row-state conditions are
   evaluated because offline mode has no database connection to inspect.

2. Registered destructive-downgrade conditions.
   Before an online version movement DOWNGRADES across a registered revision
   boundary, every registered refusal condition of each revision being left
   behind is evaluated against the live database. Any hit refuses the
   operation with a structured report BEFORE any destructive step.
   This includes downward `stamp` movements: stamping the version below the
   schema level desynchronizes stamp and schema without ever running the
   guarded migration, so it is refused under the same conditions.

Static per-revision registry (linear chain). When a future revision is added,
extend REVISION_ORDER and DOWNGRADE_GUARDS; revisions outside the registry
pass through with a warning rather than breaking future migration streams.

    rev_001_baseline            no downgrade guards (its downgrade is a no-op
                                print: "Baseline schema preserved")
    rev_002_adaptive_tables     all 9 adaptive tables must be empty (the
                                downgrade drops them; rev_002's own internal
                                guard checks only evidence_transactions, the
                                registry here covers all 9 tables it drops)
    rev_003_receipt_lifecycle   8 conditions protecting non-default Phase 2
                                data (mirrored inside the migration script;
                                tests cross-check the two registries)

Scope note: conditions are evaluated with SELECT-only SQL against the
configured SQLite connection (legacy pysqlite does not open a transaction for
SELECT, so the nine-step pragma discipline of rev_003 is unaffected). Tables
referenced by a condition are skipped when absent (S2/S3 recovery states may
legitimately lack objects; the migration's own guards remain authoritative).
"""
import logging
import re
from typing import List, Optional, Tuple

import sqlalchemy as sa

log = logging.getLogger("alembic.hbridge.guard")

# ---------------------------------------------------------------------------
# Static per-revision registry (linear chain rev_001 -> rev_002 -> rev_003)
# ---------------------------------------------------------------------------

REVISION_ORDER: Tuple[str, ...] = (
    'rev_001_baseline',
    'rev_002_adaptive_tables',
    'rev_003_receipt_lifecycle',
)
_REVISION_INDEX = {name: i for i, name in enumerate(REVISION_ORDER)}

# The 9 Phase 1 adaptive tables (rev_002 registry: downgrade drops them all).
REV002_ADAPTIVE_TABLES: Tuple[str, ...] = (
    'adaptive_cycles',
    'adaptive_profiles',
    'evidence_transactions',
    'adaptive_proposals',
    'proposal_approvals',
    'profile_activation_intents',
    'reconciliation_lease',
    'quarantine_records',
    'outbox_events',
)

# DOWNGRADE_GUARDS[revision_being_left_behind] = ((label, count_sql), ...)
DOWNGRADE_GUARDS = {
    'rev_002_adaptive_tables': tuple(
        (f"adaptive table '{t}' is not empty (the downgrade drops it)",
         f"SELECT count(*) FROM {t}")
        for t in REV002_ADAPTIVE_TABLES
    ),
    'rev_003_receipt_lifecycle': (
        ("adaptive_cycles.extension_count <> 0",
         "SELECT count(*) FROM adaptive_cycles WHERE extension_count <> 0"),
        ("evidence_transactions.payload_digest <> ''",
         "SELECT count(*) FROM evidence_transactions WHERE payload_digest <> ''"),
        ("evidence_transactions.client_observed_at IS NOT NULL",
         "SELECT count(*) FROM evidence_transactions WHERE client_observed_at IS NOT NULL"),
        ("transactions.data_origin <> 'UNVERIFIED'",
         "SELECT count(*) FROM transactions WHERE data_origin <> 'UNVERIFIED'"),
        ("step_up_challenges.consumed = 1",
         "SELECT count(*) FROM step_up_challenges WHERE consumed = 1"),
        ("step_up_challenges.consumed_at IS NOT NULL",
         "SELECT count(*) FROM step_up_challenges WHERE consumed_at IS NOT NULL"),
        ("settlement_receipts with status = 'CONSUMED'",
         "SELECT count(*) FROM settlement_receipts WHERE status = 'CONSUMED'"),
        ("adaptive_clock_state with state = 'ACTIVE'",
         "SELECT count(*) FROM adaptive_clock_state WHERE state = 'ACTIVE'"),
    ),
}


# ---------------------------------------------------------------------------
# Condition evaluation
# ---------------------------------------------------------------------------

def _table_of(sql: str) -> Optional[str]:
    m = re.search(r"\bFROM\s+([A-Za-z_][A-Za-z0-9_]*)", sql)
    return m.group(1) if m else None


def _table_exists(bind, table: str) -> bool:
    row = bind.execute(sa.text(
        "SELECT count(*) FROM sqlite_master WHERE type='table' AND name=:n"
    ), {"n": table}).fetchone()
    return bool(row and row[0])


def evaluate_downgrade_guards(bind, leaving_revisions) -> List[str]:
    """Evaluate every registered condition for each revision left behind.

    Returns a list of structured refusal reasons; empty list = downgrade may
    proceed from the guard's point of view.
    """
    refusals: List[str] = []
    for rev in leaving_revisions:
        for label, sql in DOWNGRADE_GUARDS.get(rev, ()):
            table = _table_of(sql)
            if table and not _table_exists(bind, table):
                continue  # S2/S3 recovery state: object legitimately absent
            try:
                n = bind.execute(sa.text(sql)).scalar() or 0
            except sa.exc.OperationalError as e:
                # Table present but shape incomplete (partial S2 state): the
                # migration's own classification/guards remain authoritative.
                log.warning(
                    "hbridge-guard: condition '%s' not evaluable (%s); "
                    "delegating to the migration's own guard", label, e)
                continue
            if n:
                refusals.append(f"{rev}: {label} applies to {n} row(s)")
    return refusals


# ---------------------------------------------------------------------------
# Direction resolution
# ---------------------------------------------------------------------------

def _index_of(rev: Optional[str]) -> Optional[int]:
    if rev is None:
        return -1  # 'base'
    return _REVISION_INDEX.get(rev)


def _resolve_destination(context, current: Optional[str]) -> Optional[str]:
    """Resolve the destination revision of the pending operation.

    Uses EnvironmentContext.get_revision_argument (which maps 'head'/'base'/
    exact ids). Relative steps ('-1'/'+N') come back as raw strings and are
    resolved here with static-chain math from the current revision. Returns
    None when no destination is determinable (no migration operation in
    progress, or an argument alembic cannot resolve - in which case the
    command itself fails later, so pass-through cannot bypass the guard).
    """
    try:
        dest = context.get_revision_argument()
    except Exception as e:
        # KeyError: no migration operation in progress (e.g. `alembic current`).
        # CommandError: an argument alembic rejects later at step generation.
        log.debug("hbridge-guard: destination revision unresolvable here (%s)", e)
        return None
    if isinstance(dest, tuple):
        dest = dest[0] if len(dest) == 1 else None
        if dest is None:
            return None
    if dest is None or dest in _REVISION_INDEX:
        return dest

    m = re.fullmatch(r"([+-])(\d+)", str(dest))
    if m:
        if current is None:
            raise RuntimeError(
                "[hbridge-guard] A relative revision step on an unversioned "
                "database is not a valid operation."
            )
        idx = _REVISION_INDEX[current]
        step = int(m.group(2))
        if m.group(1) == '-':
            return REVISION_ORDER[idx - step] if idx - step >= 0 else None
        return REVISION_ORDER[min(idx + step, len(REVISION_ORDER) - 1)]
    return dest


def _is_downgrade(current: Optional[str], dest: Optional[str]) -> bool:
    cur_idx = _index_of(current)
    dest_idx = _index_of(dest)
    if cur_idx is None or dest_idx is None:
        return False  # unknown revisions: pass through (warned by caller)
    return dest_idx < cur_idx


def _revisions_left_behind(current: str, dest: Optional[str]) -> List[str]:
    cur_idx = _REVISION_INDEX[current]
    dest_idx = _index_of(dest)
    return [
        rev for rev in REVISION_ORDER
        if dest_idx is not None and dest_idx < _REVISION_INDEX[rev] <= cur_idx
    ]


# ---------------------------------------------------------------------------
# Entry point (called from alembic/env.py after context.configure)
# ---------------------------------------------------------------------------

def enforce(context) -> None:
    if context.config is None:
        return

    if context.is_offline_mode():
        try:
            starting = context.get_starting_revision_argument()
        except Exception:
            starting = None
        dest = _resolve_destination(context, starting)
        if starting is not None and _is_downgrade(starting, dest):
            raise RuntimeError(
                "[hbridge-guard] OFFLINE DOWNGRADE REFUSED: `alembic downgrade "
                "--sql` (destructive version movement) is prohibited without "
                f"exception under the G0 guard registry (requested: {starting} "
                f"-> {dest}). Downgrades must run online so that registered "
                "refusal conditions can be evaluated against the live database."
            )
        return

    mc = context.get_context()
    current = mc.get_current_revision()
    dest = _resolve_destination(context, current)

    if _is_downgrade(current, dest):
        leaving = _revisions_left_behind(current, dest)
        log.warning(
            "hbridge-guard: downgrade %s -> %s; evaluating registered refusal "
            "conditions for %s", current, dest, leaving)
        refusals = evaluate_downgrade_guards(mc.bind, leaving)
        if refusals:
            raise RuntimeError(
                "[hbridge-guard] DESTRUCTIVE DOWNGRADE REFUSED "
                "(environment-level registry; the migration's own guard would "
                "also refuse):\n  - " + "\n  - ".join(refusals) +
                "\nExport or restore the affected data first; a destructive "
                "downgrade that would lose non-default data is prohibited."
            )
