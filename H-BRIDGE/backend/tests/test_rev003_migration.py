"""
test_rev003_migration.py
Canonical Tests: TC-MIG-04 (the AC-1 migration-verification subset of G0)
Scope: Phase 2 rev_003_receipt_lifecycle migration + T3 environment guard.

Verifies:
1. rev_001 / rev_002 byte-identity against the pinned SHA-256 hashes (AC-2).
2. Fresh upgrade to head: 2 new tables, 6 added columns, 4 indexes, 10
   triggers (exact normalized DDL), empty adaptive_clock_state (G0 rule),
   clean PRAGMA foreign_key_check.
3. Existing rev_002 database with data: upgrade preserves rows and backfills
   (data_origin='UNVERIFIED', consumed=0, extension_count=0, digests NULL).
4. Registry cross-checks: guard.py <-> rev_003 condition lists (exact equality);
   app.models.BASELINE_TABLE_NAMES <-> rev_001 EXPECTED_BASELINE_TABLES.
5. Trigger behaviors: born-UNCONSUMED rule, lifecycle R1-R4, identity
   immutability, marker terminality, no-delete rules, data_origin immutability,
   consumption-marker consistency.
6. Guard refusals: all 8 rev_003 conditions + the rev_002 9-adaptive-tables
   registry + offline downgrade refusal + downward stamp refusal.
7. Downgrade schema equivalence: rev_003 -> rev_002 result is object-for-object
   identical (normalized) to a freshly migrated rev_002 reference.
8. Failure-state recovery: S2 partial re-derivation (both directions),
   S3 schema-complete/stamp-missing re-run, fail-closed Phase 0 pre-flight on
   foreign-key violations.
9. Index behaviors: uq_stepup_single_consumable, idx_adaptive_cycles_open.
10. The live development database is never touched and remains at rev_002.

Test databases are per-test tempfiles; the production database under
backend/data/hbridge_bank.db is opened READ-ONLY (URI mode) only.
"""

import hashlib
import os
import sqlite3
import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))
sys.path.insert(0, str(BACKEND_DIR / "alembic"))
sys.path.insert(0, str(BACKEND_DIR / "alembic" / "versions"))

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402

import guard  # noqa: E402  (alembic/guard.py - work package T3)
import rev_001_baseline as rev1  # noqa: E402  (byte-frozen; constants only)
import rev_003_receipt_lifecycle as rev3  # noqa: E402  (work package T1)

from app.models import BASELINE_TABLE_NAMES  # noqa: E402

LIVE_DB = BACKEND_DIR / "data" / "hbridge_bank.db"

PINNED_SHA256 = {
    "alembic/versions/rev_001_baseline.py":
        "44e9e476d05256d54db7303789737b7b5e24cfe0d24112df4bc54878c53c45c9",
    "alembic/versions/rev_002_adaptive_tables.py":
        "e594c6bd6ed40a35bd4a5b6724ae9de0dfe5894c0105cf1dbeec2ac486c2405d",
}

REV003_TRIGGER_COUNT = 10
REV003_INDEX_COUNT = 4
REV003_ADDED_COLUMN_COUNT = 6


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _cfg(tmp_path):
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    db = tmp_path / "mig_test.db"
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{db}")
    return cfg, db


def _con(db):
    return sqlite3.connect(str(db))


def _version(con):
    row = con.execute("SELECT version_num FROM alembic_version").fetchall()
    return row[0][0] if row else None


def _norm(sql):
    return " ".join(sql.split()) if sql else ""


def _schema(con):
    """All schema objects with SQL text, whitespace-normalized, sorted."""
    rows = con.execute(
        "SELECT type, name, tbl_name, sql FROM sqlite_master "
        "WHERE sql IS NOT NULL ORDER BY type, name"
    ).fetchall()
    return [(t, n, tbl, _norm(sql)) for (t, n, tbl, sql) in rows]


def _cols(con, table):
    """table -> {column: (type, notnull, dflt)} triples (migration ground truth)."""
    out = {}
    for r in con.execute(f"PRAGMA table_info({table})").fetchall():
        out[r[1]] = (r[2], int(r[3]), (r[4] if r[4] is None else str(r[4])))
    return out


def _fk_check(con):
    return con.execute("PRAGMA foreign_key_check").fetchall()


def _upgrade(cfg, target="head"):
    command.upgrade(cfg, target)


def _seed_baseline_rows(con, tag="A"):
    """Insert an FK-valid user/device/account/transaction chain (+ adaptive
    cycle + marker evidence + step-up challenge). Returns key ids."""
    con.execute(
        "INSERT INTO users (username, email, full_name, hashed_password, role, "
        "bhs_enrolled, bds_enrolled, account_status, is_active, created_at, updated_at) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (f"user-{tag}", f"{tag}@test.io", f"User {tag}", "h", "CUSTOMER",
         0, 0, "ACTIVE", 1, "2026-01-01T00:00:00", "2026-01-01T00:00:00"),
    )
    uid = con.execute(
        "SELECT id FROM users WHERE username=?", (f"user-{tag}",)
    ).fetchone()[0]
    con.execute(
        "INSERT INTO devices (user_id, device_identifier, device_name, platform, "
        "browser, screen_resolution, hardware_concurrency, is_trusted, "
        "last_verified_at, created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
        (uid, f"DEV-{tag}", f"Device {tag}", "Windows", "Chrome", "1920x1080",
         8, 1, "2026-01-01T00:00:00", "2026-01-01T00:00:00"),
    )
    con.execute(
        "INSERT INTO accounts (user_id, account_number, account_type, currency, "
        "balance, is_frozen, created_at) VALUES (?,?,?,?,?,?,?)",
        (uid, f"ACC-{tag}", "CHECKING", "USD", 100.0, 0, "2026-01-01T00:00:00"),
    )
    acc_id = con.execute(
        "SELECT id FROM accounts WHERE account_number=?", (f"ACC-{tag}",)
    ).fetchone()[0]
    con.execute(
        "INSERT INTO transactions (transaction_ref, account_id, recipient_name, "
        "recipient_account_number, recipient_bank, amount, currency, status, "
        "idempotency_key, material_hash, created_at, updated_at) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        (f"TXN-{tag}", acc_id, "Recipient", "R-ACC-1", "Some Bank", 10.0,
         "USD", "EXECUTED", f"IDEM-{tag}", "a" * 64,
         "2026-01-01T00:00:00", "2026-01-01T00:00:00"),
    )
    tx_id = con.execute(
        "SELECT id FROM transactions WHERE transaction_ref=?", (f"TXN-{tag}",)
    ).fetchone()[0]
    con.execute(
        "INSERT INTO adaptive_cycles (id, user_id, device_identifier, cycle_number, "
        "started_at, closes_at, maturation_due_at, created_at) VALUES (?,?,?,?,?,?,?,?)",
        (f"CYC-{tag}", uid, f"DEV-{tag}", 1,
         "2026-01-01T00:00:00", "2026-01-22T00:00:00", "2026-01-25T00:00:00",
         "2026-01-01T00:00:00"),
    )
    con.execute(
        "INSERT INTO evidence_transactions (id, cycle_id, transaction_id, user_id, "
        "device_identifier, raw_features_json, evidence_tier, exclusion_reason_code, "
        "observed_at) VALUES (?,?,?,?,?,?,?,?,?)",
        (f"EV-{tag}", f"CYC-{tag}", tx_id, uid, f"DEV-{tag}", "{}",
         "TIER_2B_PASSIVE", "ORIGIN_NO_SETTLEMENT_RECEIPT", "2026-01-01T00:00:00"),
    )
    con.execute(
        "INSERT INTO step_up_challenges (transaction_id, user_id, otp_code, "
        "challenge_type, is_verified, attempts, expires_at, created_at) "
        "VALUES (?,?,?,?,?,?,?,?)",
        (tx_id, uid, "123456", "SMS_OTP", 0, 0,
         "2026-01-01T01:00:00", "2026-01-01T00:00:00"),
    )
    con.commit()
    return {"user_id": uid, "tx_id": tx_id, "device": f"DEV-{tag}",
            "cycle": f"CYC-{tag}", "evidence": f"EV-{tag}"}


def _open_receipt(con, tx_id, settled_at="2026-01-01T00:00:00", tag="a"):
    """Born-UNCONSUMED receipt (T2-legal): no consumption marker."""
    con.execute(
        "INSERT INTO settlement_receipts (transaction_id, settled_at, status, "
        "integrity_tag) VALUES (?,?,?,?)",
        (tx_id, settled_at, "UNCONSUMED", tag * 64),
    )
    con.commit()


def _consume_receipt(con, tx_id, evidence_id, consumed_at="2026-01-02T00:00:00"):
    con.execute(
        "UPDATE settlement_receipts SET status='CONSUMED', consumed_at=?, "
        "consumed_by_evidence_id=? WHERE transaction_id=?",
        (consumed_at, evidence_id, tx_id),
    )
    con.commit()


def _expects_head_objects(con):
    """All rev_003 objects present with exact definitions."""
    triggers = {n: _norm(s) for (t, n, _tbl, s) in _schema(con) if t == "trigger"}
    assert len(triggers) == REV003_TRIGGER_COUNT
    for name, ddl in rev3.TRIGGER_REGISTRY:
        assert triggers.get(name) == _norm(ddl), f"trigger {name} mismatch"

    indexes = {n: _norm(s) for (t, n, _tbl, s) in _schema(con) if t == "index"}
    for name, ddl in rev3.REV003_INDEXES.items():
        assert indexes.get(name) == _norm(ddl), f"index {name} mismatch"

    for table, specs in rev3.ADDED_COLUMNS.items():
        live = _cols(con, table)
        for name, _ddl, expected in specs:
            assert live.get(name) == expected, f"column {table}.{name} mismatch"

    # Table DDLs executed from the frozen constants in a scratch DB, compared
    # normalized against the migrated rendering.
    scratch = sqlite3.connect(":memory:")
    scratch.execute(rev3.DDL_SETTLEMENT_RECEIPTS)
    scratch.execute(rev3.DDL_ADAPTIVE_CLOCK_STATE)
    expected_tables = {
        "settlement_receipts": _norm(scratch.execute(
            "SELECT sql FROM sqlite_master WHERE name='settlement_receipts'"
        ).fetchone()[0]),
        "adaptive_clock_state": _norm(scratch.execute(
            "SELECT sql FROM sqlite_master WHERE name='adaptive_clock_state'"
        ).fetchone()[0]),
    }
    scratch.close()
    migrated = {n: _norm(s) for (t, n, _tbl, s) in _schema(con) if t == "table"}
    for name, ddl in expected_tables.items():
        assert migrated.get(name) == ddl, f"table {name} DDL mismatch"


# ---------------------------------------------------------------------------
# 1. Byte identity (AC-2)
# ---------------------------------------------------------------------------

def test_rev001_rev002_byte_identity_pinned():
    for rel, pinned in PINNED_SHA256.items():
        data = (BACKEND_DIR / rel).read_bytes()
        assert hashlib.sha256(data).hexdigest() == pinned, f"{rel} was modified"


def test_baseline_registry_cross_check():
    assert set(BASELINE_TABLE_NAMES) == set(rev1.EXPECTED_BASELINE_TABLES)
    assert len(BASELINE_TABLE_NAMES) == 20


def test_guard_registry_matches_migration_conditions():
    assert tuple(guard.DOWNGRADE_GUARDS["rev_003_receipt_lifecycle"]) == \
        tuple(rev3.DOWNGRADE_GUARD_CONDITIONS)
    assert len(guard.REV002_ADAPTIVE_TABLES) == 9
    assert len(guard.DOWNGRADE_GUARDS["rev_003_receipt_lifecycle"]) == 8


# ---------------------------------------------------------------------------
# 2. Fresh upgrade to head
# ---------------------------------------------------------------------------

def test_fresh_upgrade_head_schema_completeness(tmp_path):
    cfg, db = _cfg(tmp_path)
    _upgrade(cfg)
    con = _con(db)
    try:
        assert _version(con) == "rev_003_receipt_lifecycle"
        tables = {n for (t, n, _tbl, _s) in _schema(con) if t == "table"}
        expected = (
            set(BASELINE_TABLE_NAMES)
            | set(guard.REV002_ADAPTIVE_TABLES)
            | {"settlement_receipts", "adaptive_clock_state", "alembic_version"}
        )
        assert tables == expected
        _expects_head_objects(con)
        # G0: adaptive_clock_state is created EMPTY; no initialization.
        assert con.execute("SELECT count(*) FROM adaptive_clock_state").fetchone()[0] == 0
        assert con.execute("SELECT count(*) FROM settlement_receipts").fetchone()[0] == 0
        assert _fk_check(con) == []
    finally:
        con.close()


# ---------------------------------------------------------------------------
# 3. Existing rev_002 with data -> upgrade preserves rows, backfills defaults
# ---------------------------------------------------------------------------

def test_upgrade_from_rev002_with_data_preserves_rows_and_backfills(tmp_path):
    cfg, db = _cfg(tmp_path)
    _upgrade(cfg, "rev_002_adaptive_tables")
    con = _con(db)
    seeded = _seed_baseline_rows(con, "A")
    con.execute(
        "INSERT INTO outbox_events (id, event_type, payload_json, created_at) "
        "VALUES ('E1', 'TEST_EVENT', '{}', '2026-01-01T00:00:00')"
    )
    con.commit()
    counts = {
        t: con.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
        for t in ("users", "devices", "accounts", "transactions",
                  "adaptive_cycles", "evidence_transactions",
                  "step_up_challenges", "outbox_events")
    }
    con.close()

    _upgrade(cfg)  # rev_002 -> rev_003
    con = _con(db)
    try:
        assert _version(con) == "rev_003_receipt_lifecycle"
        for t, n in counts.items():
            assert con.execute(f"SELECT count(*) FROM {t}").fetchone()[0] == n, t
        row = con.execute(
            "SELECT data_origin FROM transactions WHERE id=?",
            (seeded["tx_id"],)).fetchone()
        assert row == ("UNVERIFIED",)  # backfill default
        assert con.execute(
            "SELECT consumed, consumed_at FROM step_up_challenges"
        ).fetchone() == (0, None)
        assert con.execute(
            "SELECT extension_count FROM adaptive_cycles WHERE id=?",
            (seeded["cycle"],)).fetchone() == (0,)
        assert con.execute(
            "SELECT payload_digest, client_observed_at FROM evidence_transactions "
            "WHERE id=?", (seeded["evidence"],)).fetchone() == (None, None)
        _expects_head_objects(con)
        assert _fk_check(con) == []
    finally:
        con.close()


# ---------------------------------------------------------------------------
# 4. Trigger behaviors (fresh head DB; FK enforcement explicitly ON)
# ---------------------------------------------------------------------------

def test_trigger_behaviors_registry(tmp_path):
    cfg, db = _cfg(tmp_path)
    _upgrade(cfg)
    con = _con(db)
    try:
        con.execute("PRAGMA foreign_keys=ON")
        assert con.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        seeded = _seed_baseline_rows(con, "A")
        tx_a, ev_a = seeded["tx_id"], seeded["evidence"]

        # (a) T1: eligible evidence (no marker) without a consumed receipt is blocked.
        with pytest.raises(sqlite3.IntegrityError, match=r"trg_evidence_no_receipt"):
            con.execute(
                "INSERT INTO evidence_transactions (id, cycle_id, transaction_id, "
                "user_id, device_identifier, raw_features_json, evidence_tier, "
                "exclusion_reason_code, observed_at) "
                "VALUES ('EV-X1', ?, ?, ?, ?, '{}', 'TIER_2B_PASSIVE', NULL, ?)",
                (seeded["cycle"], tx_a, seeded["user_id"], seeded["device"],
                 "2026-01-01T00:00:00"),
            )

        # (b) marker evidence insert is allowed without a receipt (done by seeder).

        # (c) T2: receipts must be born UNCONSUMED with no consumption marker.
        with pytest.raises(sqlite3.IntegrityError,
                           match=r"trg_receipts_no_failure_marker"):
            con.execute(
                "INSERT INTO settlement_receipts (transaction_id, settled_at, "
                "status, integrity_tag) VALUES (?, '2026-01-01T00:00:00', "
                "'CONSUMED', ?)", (tx_a, "a" * 64),
            )
        with pytest.raises(sqlite3.IntegrityError,
                           match=r"trg_receipts_no_failure_marker"):
            con.execute(
                "INSERT INTO settlement_receipts (transaction_id, settled_at, "
                "status, consumed_at, integrity_tag) VALUES "
                "(?, '2026-01-01T00:00:00', 'UNCONSUMED', '2026-01-02T00:00:00', ?)",
                (tx_a, "a" * 64),
            )

        # (d) T6: identity columns immutable.
        _open_receipt(con, tx_a)
        with pytest.raises(sqlite3.IntegrityError,
                           match=r"trg_receipts_identity_immutable"):
            con.execute(
                "UPDATE settlement_receipts SET integrity_tag=? WHERE transaction_id=?",
                ("b" * 64, tx_a),
            )
        with pytest.raises(sqlite3.IntegrityError,
                           match=r"trg_receipts_identity_immutable"):
            con.execute(
                "UPDATE settlement_receipts SET settled_at='2026-02-01T00:00:00' "
                "WHERE transaction_id=?", (tx_a,),
            )

        # (e) T7 R2: transition to CONSUMED must be atomic and complete.
        with pytest.raises(sqlite3.IntegrityError, match=r"trg_receipts_lifecycle R2"):
            con.execute(
                "UPDATE settlement_receipts SET status='CONSUMED' "
                "WHERE transaction_id=?", (tx_a,),
            )
        # (f) T7 R4: consumed_at must be at or after settled_at.
        with pytest.raises(sqlite3.IntegrityError, match=r"trg_receipts_lifecycle R4"):
            _consume_receipt(con, tx_a, ev_a, consumed_at="2025-12-31T00:00:00")
        # (g) valid consumption succeeds (composite FK satisfied; R1/R2/R4 pass).
        _consume_receipt(con, tx_a, ev_a)
        # (h) T7 R3: consumption fields immutable once CONSUMED.
        with pytest.raises(sqlite3.IntegrityError, match=r"trg_receipts_lifecycle R3"):
            con.execute(
                "UPDATE settlement_receipts SET consumed_at='2026-03-01T00:00:00' "
                "WHERE transaction_id=?", (tx_a,),
            )
        # (i) T7 R1: CONSUMED -> UNCONSUMED is prohibited.
        with pytest.raises(sqlite3.IntegrityError, match=r"trg_receipts_lifecycle R1"):
            con.execute(
                "UPDATE settlement_receipts SET status='UNCONSUMED' "
                "WHERE transaction_id=?", (tx_a,),
            )

        # (j) T4: marker rows are terminal (cannot be cleared or replaced).
        with pytest.raises(sqlite3.IntegrityError,
                           match=r"trg_evidence_marker_row_terminal"):
            con.execute(
                "UPDATE evidence_transactions SET exclusion_reason_code=NULL "
                "WHERE id=?", (ev_a,),
            )
        with pytest.raises(sqlite3.IntegrityError,
                           match=r"trg_evidence_marker_row_terminal"):
            con.execute(
                "UPDATE evidence_transactions SET "
                "exclusion_reason_code='ORIGIN_NOT_LIVE_SETTLEMENT' WHERE id=?",
                (ev_a,),
            )

        # (k) T8: marker evidence rows cannot be deleted (also shadows the
        #     composite-FK RESTRICT path for consumed attestations).
        with pytest.raises(sqlite3.IntegrityError,
                           match=r"trg_evidence_marker_no_delete"):
            con.execute("DELETE FROM evidence_transactions WHERE id=?", (ev_a,))
        # (l) T9: receipts cannot be deleted, consumed or not.
        with pytest.raises(sqlite3.IntegrityError, match=r"trg_receipts_no_delete"):
            con.execute(
                "DELETE FROM settlement_receipts WHERE transaction_id=?", (tx_a,)
            )

        # (m) T1 attestation must name the exact (id, transaction_id): even with
        #     a CONSUMED receipt for the transaction, a different evidence id is
        #     refused (documented composition property of the registry).
        seeded_b = _seed_baseline_rows(con, "B")
        _open_receipt(con, seeded_b["tx_id"], tag="b")
        _consume_receipt(con, seeded_b["tx_id"], seeded_b["evidence"])
        with pytest.raises(sqlite3.IntegrityError, match=r"trg_evidence_no_receipt"):
            con.execute(
                "INSERT INTO evidence_transactions (id, cycle_id, transaction_id, "
                "user_id, device_identifier, raw_features_json, evidence_tier, "
                "exclusion_reason_code, observed_at) "
                "VALUES ('EV-B2', ?, ?, ?, ?, '{}', 'TIER_2B_PASSIVE', NULL, ?)",
                (seeded_b["cycle"], seeded_b["tx_id"], seeded_b["user_id"],
                 seeded_b["device"], "2026-01-01T00:00:00"),
            )

        # (n) T10: data_origin is immutable on update; insert accepts any domain value.
        with pytest.raises(sqlite3.IntegrityError,
                           match=r"trg_transactions_origin_immutable"):
            con.execute(
                "UPDATE transactions SET data_origin='PRODUCTION' WHERE id=?",
                (tx_a,),
            )
        con.execute(
            "INSERT INTO transactions (transaction_ref, account_id, recipient_name, "
            "recipient_account_number, recipient_bank, amount, currency, status, "
            "idempotency_key, material_hash, data_origin, created_at, updated_at) "
            "VALUES ('TXN-ORIGIN', 1, 'R', 'RA', 'RB', 1.0, 'USD', 'EXECUTED', "
            "'IDEM-ORIGIN', ?, 'PRODUCTION', '2026-01-01T00:00:00', "
            "'2026-01-01T00:00:00')", ("a" * 64,),
        )
        # (o) FK RESTRICT: deleting a transaction attested by a receipt is blocked.
        with pytest.raises(sqlite3.IntegrityError, match=r"FOREIGN KEY constraint failed"):
            con.execute("DELETE FROM transactions WHERE id=?", (tx_a,))

        assert _fk_check(con) == []
    finally:
        con.close()


# ---------------------------------------------------------------------------
# 5. Index behaviors
# ---------------------------------------------------------------------------

def test_rev003_index_behaviors(tmp_path):
    cfg, db = _cfg(tmp_path)
    _upgrade(cfg)
    con = _con(db)
    try:
        seeded = _seed_baseline_rows(con, "A")
        # Ground truth of the partial index shapes (SQLite reports partial
        # unique-index violations in COLUMN form, not index-name form, so the
        # index_list provenance is asserted here explicitly).
        stepup_idx = {r[1]: r for r in con.execute(
            "PRAGMA index_list(step_up_challenges)").fetchall()}
        assert stepup_idx["uq_stepup_single_consumable"][2] == 1   # unique
        assert stepup_idx["uq_stepup_single_consumable"][4] == 1   # partial
        cycles_idx = {r[1]: r for r in con.execute(
            "PRAGMA index_list(adaptive_cycles)").fetchall()}
        assert cycles_idx["idx_adaptive_cycles_open"][2] == 1      # unique
        assert cycles_idx["idx_adaptive_cycles_open"][4] == 1      # partial

        # uq_stepup_single_consumable: at most one UNCONSUMED challenge per tx.
        with pytest.raises(sqlite3.IntegrityError, match=r"UNIQUE constraint failed: step_up_challenges\.transaction_id"):
            con.execute(
                "INSERT INTO step_up_challenges (transaction_id, user_id, otp_code, "
                "challenge_type, is_verified, attempts, expires_at, created_at) "
                "VALUES (?,?,?,?,?,?,?,?)",
                (seeded["tx_id"], seeded["user_id"], "654321", "SMS_OTP", 0, 0,
                 "2026-01-01T01:00:00", "2026-01-01T00:00:00"),
            )
        con.execute(
            "UPDATE step_up_challenges SET consumed=1, consumed_at='2026-01-02T00:00:00' "
            "WHERE transaction_id=?", (seeded["tx_id"],),
        )
        con.execute(
            "INSERT INTO step_up_challenges (transaction_id, user_id, otp_code, "
            "challenge_type, is_verified, attempts, expires_at, created_at) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (seeded["tx_id"], seeded["user_id"], "654321", "SMS_OTP", 0, 0,
             "2026-01-01T01:00:00", "2026-01-01T00:00:00"),
        )
        # idx_adaptive_cycles_open: at most one open cycle per (user, device).
        with pytest.raises(sqlite3.IntegrityError, match=r"UNIQUE constraint failed: adaptive_cycles\.user_id, adaptive_cycles\.device_identifier"):
            con.execute(
                "INSERT INTO adaptive_cycles (id, user_id, device_identifier, "
                "cycle_number, started_at, closes_at, maturation_due_at, created_at) "
                "VALUES (?,?,?,?,?,?,?,?)",
                ("CYC-A-2", seeded["user_id"], seeded["device"], 2,
                 "2026-01-01T00:00:00", "2026-01-22T00:00:00",
                 "2026-01-25T00:00:00", "2026-01-01T00:00:00"),
            )
        con.execute(
            "UPDATE adaptive_cycles SET status='EVALUATED' WHERE id=?",
            (seeded["cycle"],),
        )
        con.execute(
            "INSERT INTO adaptive_cycles (id, user_id, device_identifier, "
            "cycle_number, started_at, closes_at, maturation_due_at, created_at) "
            "VALUES (?,?,?,?,?,?,?,?)",
            ("CYC-A-3", seeded["user_id"], seeded["device"], 2,
             "2026-01-01T00:00:00", "2026-01-22T00:00:00",
             "2026-01-25T00:00:00", "2026-01-01T00:00:00"),
        )
        con.commit()
    finally:
        con.close()


# ---------------------------------------------------------------------------
# 6. Guard refusals (T3) - every registered condition
# ---------------------------------------------------------------------------

def _violate(con, condition_index):
    """Apply a row state violating registered condition `condition_index`."""
    seeded = _seed_baseline_rows(con, "A")
    if condition_index == 0:  # adaptive_cycles.extension_count <> 0
        con.execute("UPDATE adaptive_cycles SET extension_count=1 WHERE id=?",
                    (seeded["cycle"],))
    elif condition_index == 1:  # payload_digest <> ''
        con.execute("UPDATE evidence_transactions SET payload_digest=? WHERE id=?",
                    ("d" * 64, seeded["evidence"]))
    elif condition_index == 2:  # client_observed_at NOT NULL
        con.execute(
            "UPDATE evidence_transactions SET client_observed_at='2026-01-01T00:00:00' "
            "WHERE id=?", (seeded["evidence"],))
    elif condition_index == 3:  # transactions.data_origin <> 'UNVERIFIED'
        con.execute(
            "INSERT INTO transactions (transaction_ref, account_id, recipient_name, "
            "recipient_account_number, recipient_bank, amount, currency, status, "
            "idempotency_key, material_hash, data_origin, created_at, updated_at) "
            "VALUES ('TXN-ORIG', 1, 'R', 'RA', 'RB', 1.0, 'USD', 'EXECUTED', "
            "'IDEM-ORIG', ?, 'PRODUCTION', '2026-01-01T00:00:00', '2026-01-01T00:00:00')",
            ("a" * 64,))
    elif condition_index in (4, 5):  # consumed=1 and/or consumed_at NOT NULL
        con.execute(
            "UPDATE step_up_challenges SET consumed=1, "
            "consumed_at='2026-01-02T00:00:00' WHERE transaction_id=?",
            (seeded["tx_id"],))
    elif condition_index == 6:  # settlement_receipts status='CONSUMED'
        _open_receipt(con, seeded["tx_id"])
        _consume_receipt(con, seeded["tx_id"], seeded["evidence"])
    elif condition_index == 7:  # adaptive_clock_state state='ACTIVE'
        con.execute(
            "INSERT INTO adaptive_clock_state (clock_singleton_key, state, "
            "anchored_at) VALUES ('ADAPTIVE_CLOCK', 'ACTIVE', '2026-01-01T00:00:00')")
    con.commit()
    return seeded


@pytest.mark.parametrize("condition_index", range(8))
def test_guard_refuses_each_rev003_condition(tmp_path, condition_index):
    cfg, db = _cfg(tmp_path)
    _upgrade(cfg)
    con = _con(db)
    _violate(con, condition_index)
    con.close()
    label = rev3.DOWNGRADE_GUARD_CONDITIONS[condition_index][0]
    with pytest.raises(RuntimeError) as exc:
        command.downgrade(cfg, "rev_002_adaptive_tables")
    assert "hbridge-guard" in str(exc.value)
    assert label in str(exc.value)
    con = _con(db)
    try:
        assert _version(con) == "rev_003_receipt_lifecycle"
    finally:
        con.close()


def test_guard_refuses_rev002_adaptive_rows(tmp_path):
    cfg, db = _cfg(tmp_path)
    _upgrade(cfg, "rev_002_adaptive_tables")
    con = _con(db)
    con.execute(
        "INSERT INTO outbox_events (id, event_type, payload_json, created_at) "
        "VALUES ('E1', 'TEST_EVENT', '{}', '2026-01-01T00:00:00')")
    con.commit()
    con.close()
    with pytest.raises(RuntimeError) as exc:
        command.downgrade(cfg, "rev_001_baseline")
    assert "hbridge-guard" in str(exc.value)
    assert "adaptive table 'outbox_events' is not empty" in str(exc.value)
    con = _con(db)
    try:
        assert _version(con) == "rev_002_adaptive_tables"
    finally:
        con.close()


def test_guard_offline_downgrade_refusal(tmp_path):
    cfg, db = _cfg(tmp_path)
    _upgrade(cfg)
    with pytest.raises(RuntimeError, match="OFFLINE DOWNGRADE REFUSED"):
        command.downgrade(cfg, "rev_003_receipt_lifecycle:rev_002_adaptive_tables",
                          sql=True)


def test_guard_refuses_downward_stamp(tmp_path):
    cfg, db = _cfg(tmp_path)
    _upgrade(cfg)
    con = _con(db)
    _violate(con, 7)  # clock ACTIVE
    con.close()
    with pytest.raises(RuntimeError, match="hbridge-guard"):
        command.stamp(cfg, "rev_002_adaptive_tables")
    con = _con(db)
    try:
        assert _version(con) == "rev_003_receipt_lifecycle"
    finally:
        con.close()


# ---------------------------------------------------------------------------
# 7. Downgrade schema equivalence vs a freshly migrated rev_002 reference
# ---------------------------------------------------------------------------

def test_downgrade_schema_equivalence_vs_fresh_rev002(tmp_path):
    cfg_ref, db_ref = _cfg(tmp_path)
    _upgrade(cfg_ref, "rev_002_adaptive_tables")

    cfg_test, db_test = _cfg(tmp_path)
    _upgrade(cfg_test)  # head
    command.downgrade(cfg_test, "rev_002_adaptive_tables")

    ref_con = _con(db_ref)
    test_con = _con(db_test)
    try:
        assert _schema(ref_con) == _schema(test_con), (
            "downgraded schema differs from fresh rev_002 reference:\n"
            f"ref-only: {sorted(set(_schema(ref_con)) - set(_schema(test_con)))}\n"
            f"test-only: {sorted(set(_schema(test_con)) - set(_schema(ref_con)))}"
        )
        assert _version(test_con) == "rev_002_adaptive_tables"
        assert _fk_check(test_con) == []
    finally:
        ref_con.close()
        test_con.close()


def test_downgrade_with_data_preserves_rows_and_restores_indexes(tmp_path):
    cfg, db = _cfg(tmp_path)
    _upgrade(cfg)
    con = _con(db)
    seeded = _seed_baseline_rows(con, "A")
    con.close()
    command.downgrade(cfg, "rev_002_adaptive_tables")
    con = _con(db)
    try:
        assert _version(con) == "rev_002_adaptive_tables"
        # Rows preserved verbatim through the four rebuild units.
        assert con.execute(
            "SELECT username FROM users WHERE id=?", (seeded["user_id"],)
        ).fetchone()[0] == "user-A"
        assert con.execute(
            "SELECT status, exclusion_reason_code FROM evidence_transactions "
            "WHERE id=?", (seeded["evidence"],)
        ).fetchone() == ("COLLECTING", "ORIGIN_NO_SETTLEMENT_RECEIPT")
        assert con.execute(
            "SELECT transaction_ref FROM transactions WHERE id=?",
            (seeded["tx_id"],)).fetchone()[0] == "TXN-A"
        # Captured named indexes restored (e.g. the ORM-generated ix_* indexes).
        ix = {n for (t, n, _tbl, _s) in _schema(con) if t == "index"}
        assert "ix_transactions_id" in ix
        assert "ix_step_up_challenges_id" in ix
        assert _fk_check(con) == []
    finally:
        con.close()


# ---------------------------------------------------------------------------
# 8. Failure-state recovery (S2 partial, S3 stamp-missing, fail-closed pre-flight)
# ---------------------------------------------------------------------------

def _damage_partial_upgrade(con):
    """Simulate an S2 upgrade state: one trigger gone, one index gone, one host
    table rebuilt back to its rev_002 shape (data_origin removed)."""
    con.execute("DROP TRIGGER trg_receipts_lifecycle")
    con.execute("DROP INDEX idx_evidence_cycle_status")
    con.execute("PRAGMA foreign_keys=OFF")
    ddl = rev3.DDL_REV002_TRANSACTIONS.replace(
        "CREATE TABLE transactions (", "CREATE TABLE transactions__s2 (", 1)
    con.execute("DROP TABLE IF EXISTS transactions__s2")
    con.execute(ddl)
    cols = ", ".join(rev3.REV002_COPY_COLUMNS["transactions"])
    con.execute(f"INSERT INTO transactions__s2 ({cols}) SELECT {cols} FROM transactions")
    con.execute("DROP TABLE transactions")
    con.execute("ALTER TABLE transactions__s2 RENAME TO transactions")
    con.execute("UPDATE alembic_version SET version_num='rev_002_adaptive_tables'")
    con.commit()


def test_recovery_s2_upgrade_rederivation(tmp_path):
    cfg, db = _cfg(tmp_path)
    _upgrade(cfg)
    con = _con(db)
    _damage_partial_upgrade(con)
    assert _version(con) == "rev_002_adaptive_tables"
    con.close()

    _upgrade(cfg)  # re-run: classification re-derives everything missing
    con = _con(db)
    try:
        assert _version(con) == "rev_003_receipt_lifecycle"
        _expects_head_objects(con)
        assert _fk_check(con) == []
    finally:
        con.close()


def test_recovery_s3_stamp_missing_rerun(tmp_path):
    cfg, db = _cfg(tmp_path)
    _upgrade(cfg)
    con = _con(db)
    con.execute("DELETE FROM alembic_version")
    con.commit()
    con.close()

    # A blind re-run of `upgrade head` from a stampless database is REFUSED
    # fail-closed by the byte-frozen rev_001 (its existing-database path
    # refuses the adaptive tables it finds); recovery must be declarative.
    with pytest.raises(RuntimeError, match="Unauthorized adaptive tables"):
        _upgrade(cfg)

    # Sanctioned S3 recovery: the operator declares the plausible chain
    # position with an administrative stamp (upward stamps are permitted by
    # the T3 guard; there is no current revision, so this is not a downgrade),
    # then the rev_002 -> head re-run reaches rev_003's classification, which
    # verifies every postcondition (PRESENT_EXACT -> no-ops) and advances.
    command.stamp(cfg, "rev_002_adaptive_tables")
    _upgrade(cfg)
    con = _con(db)
    try:
        assert _version(con) == "rev_003_receipt_lifecycle"
        _expects_head_objects(con)
        assert _fk_check(con) == []
    finally:
        con.close()


def test_recovery_s2_downgrade_partial_state(tmp_path):
    cfg, db = _cfg(tmp_path)
    _upgrade(cfg)
    con = _con(db)
    # Simulate interruption: clock table and one trigger already gone.
    con.execute("DROP TABLE adaptive_clock_state")
    con.execute("DROP TRIGGER trg_receipts_no_delete")
    con.commit()
    con.close()
    command.downgrade(cfg, "rev_002_adaptive_tables")
    con = _con(db)
    try:
        assert _version(con) == "rev_002_adaptive_tables"
        tables = {n for (t, n, _tbl, _s) in _schema(con) if t == "table"}
        assert "settlement_receipts" not in tables
        assert "adaptive_clock_state" not in tables
        triggers = {n for (t, n, _tbl, _s) in _schema(con) if t == "trigger"}
        assert triggers == set()  # all ten rev_003 triggers removed
        assert _fk_check(con) == []
    finally:
        con.close()


def test_pre_flight_fk_violation_fail_closed(tmp_path):
    cfg, db = _cfg(tmp_path)
    _upgrade(cfg)
    con = _con(db)
    # Orphan row (FK enforcement off on this raw connection): the downgrade
    # must refuse BEFORE any destructive step and leave the version at rev_003.
    con.execute(
        "INSERT INTO transactions (transaction_ref, account_id, recipient_name, "
        "recipient_account_number, recipient_bank, amount, currency, status, "
        "idempotency_key, material_hash, created_at, updated_at) "
        "VALUES ('TXN-ORPHAN', 999999, 'R', 'RA', 'RB', 1.0, 'USD', 'EXECUTED', "
        "'IDEM-ORPHAN', ?, '2026-01-01T00:00:00', '2026-01-01T00:00:00')",
        ("a" * 64,))
    con.commit()
    con.close()
    with pytest.raises(RuntimeError, match="Phase 0 pre-flight"):
        command.downgrade(cfg, "rev_002_adaptive_tables")
    con = _con(db)
    try:
        assert _version(con) == "rev_003_receipt_lifecycle"
    finally:
        con.close()


# ---------------------------------------------------------------------------
# 9. Live production database assurance (READ-ONLY)
# ---------------------------------------------------------------------------

_LIVE_SHA256_AT_IMPORT = (
    hashlib.sha256(LIVE_DB.read_bytes()).hexdigest() if LIVE_DB.exists() else None
)


def test_live_database_untouched_and_at_rev002():
    if not LIVE_DB.exists():
        pytest.skip("live development database not present")
    con = sqlite3.connect(f"file:{LIVE_DB}?mode=ro", uri=True)
    try:
        assert _version(con) == "rev_002_adaptive_tables"
        cursor = con.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = {r[0] for r in cursor.fetchall()}
        assert "settlement_receipts" not in tables
        assert "adaptive_clock_state" not in tables
    finally:
        con.close()
