"""
test_vocabulary.py
Canonical Tests: T4 closure verification (G0 finalization).

Verifies the T4 vocabulary register (app/models/vocabulary.py) against the
authoritative artifacts available in G0:

1. FROZEN DDL cross-checks: receipt statuses, adaptive clock states and
   transaction data origins are exactly the CHECK domains of the rev_003
   migration constants; each domain is behaviorally enforced (valid values
   accepted, invalid values rejected) in an in-memory SQLite database.
2. Exclusion register partition: active vs. superseded codes are disjoint,
   complete and well-formed (VARCHAR(40) domain); ROLLED_OVER is active as an
   exclusion code and absent from the adaptive-cycle status domain;
   RECEIPT_PENDING is finalized unbound (no active consumer, no DDL binding).
3. SecurityEvent code <-> severity consistency: the severity table keys equal
   the code register keys, every value is a non-empty tuple of model-domain
   severities, and no registered code emits HIGH.
4. Register-accuracy AST scan: the (event_type, severity, emitting-module)
   triples collected from shipped app/ code (IfExp-aware) are EXACTLY the
   register expanded — no phantom codes, no missing codes, no drift.
5. Superseded-code emission scan (static): no active app module contains a
   string constant equal to a superseded exclusion code; comments are not
   constants, so they are naturally ignored.

The live database is never opened by this suite.
"""

import ast
import sqlite3
import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))
sys.path.insert(0, str(BACKEND_DIR / "alembic"))
sys.path.insert(0, str(BACKEND_DIR / "alembic" / "versions"))

import rev_003_receipt_lifecycle as rev3  # noqa: E402

from app.models import vocabulary as vocab  # noqa: E402

APP_DIR = BACKEND_DIR / "app"
VOCABULARY_REL = Path("app/models/vocabulary.py")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _check_domain(check_sql: str) -> set:
    """Extract the literal set from a `CHECK (col IN (...))` fragment."""
    inner = check_sql[check_sql.index("IN (") + 4:]
    inner = inner[:inner.index(")")]
    return {tok.strip().strip("'\"") for tok in inner.split(",")}


def _ddl_receipt_status_domain() -> set:
    for line in rev3.DDL_SETTLEMENT_RECEIPTS.splitlines():
        if "status IN (" in line:
            return _check_domain(line.strip())
    raise AssertionError("receipt status CHECK domain not found in DDL")


def _ddl_clock_state_domain() -> set:
    for line in rev3.DDL_ADAPTIVE_CLOCK_STATE.splitlines():
        if "state IN (" in line:
            return _check_domain(line.strip())
    raise AssertionError("clock state CHECK domain not found in DDL")


def _added_column_fragments(table: str) -> dict:
    """ADDED_COLUMNS is a list of (column, fragment, pragma-triple) tuples."""
    return {col: frag for col, frag, _ in rev3.ADDED_COLUMNS[table]}


def _ddl_data_origin_domain() -> set:
    frag = _added_column_fragments("transactions")["data_origin"]
    for line in frag.splitlines():
        if "data_origin IN (" in line:
            return _check_domain(line.strip())
    raise AssertionError("data_origin CHECK domain not found in DDL")


def _app_python_files():
    return sorted(APP_DIR.rglob("*.py"))


def _collect_event_type_pairs():
    """AST scan of app/: every Call keyword `event_type` (and, when present,
    keyword `severity`) yields (code, severity) pairs. IfExp nodes contribute
    both branch constants, so dynamic sites resolve to all emitted pairs.
    Returns {(code, severity)}, {code: {module, ...}}."""
    pairs, modules = set(), {}

    def constants_of(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return {node.value}
        if isinstance(node, ast.IfExp):
            return constants_of(node.body) | constants_of(node.orelse)
        return set()

    for p in _app_python_files():
        rel = str(p.relative_to(BACKEND_DIR)).replace("\\", "/")
        tree = ast.parse(p.read_text(encoding="utf-8", errors="replace"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            kw = {k.arg: k.value for k in node.keywords if k.arg}
            if "event_type" not in kw:
                continue
            for code in constants_of(kw["event_type"]):
                modules.setdefault(code, set()).add(rel)
                if "severity" in kw:
                    for sev in constants_of(kw["severity"]):
                        pairs.add((code, sev))
    return pairs, modules


# ---------------------------------------------------------------------------
# 1. Frozen-DDL domain cross-checks
# ---------------------------------------------------------------------------

def test_receipt_status_domain_matches_frozen_ddl():
    assert set(vocab.RECEIPT_STATUSES) == _ddl_receipt_status_domain()
    assert vocab.RECEIPT_STATUSES == ("UNCONSUMED", "CONSUMED")


def test_clock_state_domain_matches_frozen_ddl():
    assert set(vocab.ADAPTIVE_CLOCK_STATES) == _ddl_clock_state_domain()
    assert vocab.ADAPTIVE_CLOCK_STATES == ("UNINITIALIZED", "ACTIVE")


def test_data_origin_domain_matches_frozen_ddl():
    assert set(vocab.DATA_ORIGINS) == _ddl_data_origin_domain()
    assert vocab.DEFAULT_DATA_ORIGIN == "UNVERIFIED"


def test_frozen_ddl_domains_enforced_in_memory():
    con = sqlite3.connect(":memory:")
    con.execute(rev3.DDL_SETTLEMENT_RECEIPTS)
    con.execute(rev3.DDL_ADAPTIVE_CLOCK_STATE)

    # Receipt lifecycle: valid insert passes; invalid status and the
    # born-UNCONSUMED rule are enforced.
    con.execute(
        "INSERT INTO settlement_receipts (transaction_id, integrity_tag, status) "
        "VALUES (1, 'A' * 64, 'UNCONSUMED')"
    )
    with pytest.raises(sqlite3.IntegrityError):
        con.execute(
            "INSERT INTO settlement_receipts (transaction_id, integrity_tag, status) "
            "VALUES (2, 'B' * 64, 'CONSUMED')"
        )
    with pytest.raises(sqlite3.IntegrityError):
        con.execute(
            "INSERT INTO settlement_receipts (transaction_id, integrity_tag, status) "
            "VALUES (3, 'C' * 64, 'NOT_A_STATUS')"
        )

    # Clock singleton: valid state passes; invalid state rejected.
    con.execute(
        "INSERT INTO adaptive_clock_state (clock_singleton_key, state) "
        "VALUES ('ADAPTIVE_CLOCK', 'UNINITIALIZED')"
    )
    with pytest.raises(sqlite3.IntegrityError):
        con.execute(
            "INSERT INTO adaptive_clock_state (clock_singleton_key, state) "
            "VALUES ('ADAPTIVE_CLOCK', 'BOGUS')"
        )

    # data_origin CHECK + server default (the full ADD COLUMN fragment carries
    # both the CHECK domain and the DEFAULT literal).
    frag = _added_column_fragments("transactions")["data_origin"]
    con.execute(
        f"CREATE TABLE t_origin_probe (id INTEGER PRIMARY KEY, {frag})"
    )
    for origin in vocab.DATA_ORIGINS:
        con.execute("INSERT INTO t_origin_probe (data_origin) VALUES (?)", (origin,))
    with pytest.raises(sqlite3.IntegrityError):
        con.execute("INSERT INTO t_origin_probe (data_origin) VALUES ('MARS')")
    con.execute("INSERT INTO t_origin_probe (id) VALUES (999)")
    assert con.execute(
        "SELECT data_origin FROM t_origin_probe WHERE id = 999"
    ).fetchone() == ("UNVERIFIED",)
    con.close()


# ---------------------------------------------------------------------------
# 2. Exclusion register partition + finalized reconstructions
# ---------------------------------------------------------------------------

def test_exclusion_register_partition():
    active = set(vocab.ACTIVE_EXCLUSION_REASON_CODES)
    superseded = set(vocab.SUPERSEDED_EXCLUSION_REASON_CODES)
    assert active == {
        "ORIGIN_NOT_LIVE_SETTLEMENT", "ORIGIN_NO_SETTLEMENT_RECEIPT", "ROLLED_OVER",
    }
    assert superseded == {
        "STEP_UP_FAILED", "STEP_UP_EXPIRED", "STEP_UP_ABANDONED", "FRAUD_DISPUTED",
    }
    assert not active & superseded
    assert set(vocab.ALL_EXCLUSION_REASON_CODES) == active | superseded
    assert vocab.is_active_exclusion_reason("ROLLED_OVER")
    assert not vocab.is_active_exclusion_reason("STEP_UP_FAILED")
    assert not vocab.is_active_exclusion_reason(None)


def test_rolled_over_partition_is_active_code_not_cycle_status():
    assert "ROLLED_OVER" in vocab.ACTIVE_EXCLUSION_REASON_CODES
    assert "ROLLED_OVER" not in vocab.SUPERSEDED_EXCLUSION_REASON_CODES
    assert "ROLLED_OVER" not in vocab.ADAPTIVE_CYCLE_STATUSES
    assert vocab.ADAPTIVE_CYCLE_STATUSES == (
        "COLLECTING", "MATURING", "EVALUATED", "ABORTED",
    )


def test_exclusion_codes_fit_varchar40_domain():
    for code in vocab.ALL_EXCLUSION_REASON_CODES:
        assert isinstance(code, str) and 0 < len(code) <= 40


def test_receipt_pending_finalized_unbound():
    # Value is registered and RECORDED-only: no active app module consumes it
    # as a constant (outside vocabulary.py), and it appears nowhere in the
    # rev_003 DDL constants.
    for p in _app_python_files():
        if p.relative_to(BACKEND_DIR) == VOCABULARY_REL:
            continue
        tree = ast.parse(p.read_text(encoding="utf-8", errors="replace"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and node.value == "RECEIPT_PENDING":
                raise AssertionError(
                    f"RECEIPT_PENDING consumed by {p.relative_to(BACKEND_DIR)}"
                )
    assert "RECEIPT_PENDING" not in rev3.DDL_SETTLEMENT_RECEIPTS
    assert "RECEIPT_PENDING" not in rev3.DDL_ADAPTIVE_CLOCK_STATE
    for frag in _added_column_fragments("transactions").values():
        assert "RECEIPT_PENDING" not in frag


# ---------------------------------------------------------------------------
# 3. SecurityEvent code <-> severity consistency
# ---------------------------------------------------------------------------

def test_security_event_register_shape():
    codes = vocab.SECURITY_EVENT_CODES
    assert len(codes) == 40
    assert "USER_CREATED" in codes
    assert codes["USER_CREATED"] == ("app/api/admin.py",)
    for code, mods in codes.items():
        assert isinstance(code, str) and code.isupper()
        assert isinstance(mods, tuple) and mods
        for m in mods:
            assert isinstance(m, str) and m.startswith("app/")
            assert (BACKEND_DIR / m).exists(), f"module {m} not on disk"


def test_severity_table_consistency():
    table = vocab.SECURITY_EVENT_CODE_SEVERITY
    assert set(table) == set(vocab.SECURITY_EVENT_CODES)
    for code, sevs in table.items():
        assert isinstance(sevs, tuple) and sevs
        for sev in sevs:
            assert sev in vocab.SECURITY_EVENT_SEVERITIES, (code, sev)
    assert table["ACCOUNT_STATUS_CHANGE"] == ("WARNING", "INFO")
    emitted = {s for sevs in table.values() for s in sevs}
    assert "HIGH" not in emitted  # model domain value, unused by any code


# ---------------------------------------------------------------------------
# 4. Register-accuracy AST scan (register == shipped emissions)
# ---------------------------------------------------------------------------

def test_register_matches_shipped_emissions_exactly():
    pairs, modules = _collect_event_type_pairs()
    expanded = {
        (code, sev)
        for code, sevs in vocab.SECURITY_EVENT_CODE_SEVERITY.items()
        for sev in sevs
    }
    assert pairs == expanded, (
        f"drift — scan-only: {sorted(pairs - expanded)}; "
        f"register-only: {sorted(expanded - pairs)}"
    )
    assert set(modules) == set(vocab.SECURITY_EVENT_CODES)
    for code, mods in modules.items():
        assert mods == set(vocab.SECURITY_EVENT_CODES[code]), code


# ---------------------------------------------------------------------------
# 5. Superseded-code emission scan (static)
# ---------------------------------------------------------------------------

def test_no_superseded_code_in_active_code():
    for p in _app_python_files():
        if p.relative_to(BACKEND_DIR) == VOCABULARY_REL:
            continue
        tree = ast.parse(p.read_text(encoding="utf-8", errors="replace"))
        for node in ast.walk(tree):
            if (isinstance(node, ast.Constant) and isinstance(node.value, str)
                    and node.value in vocab.SUPERSEDED_EXCLUSION_REASON_CODES):
                raise AssertionError(
                    f"superseded code {node.value} in {p.relative_to(BACKEND_DIR)} "
                    f"line {node.lineno}"
                )
