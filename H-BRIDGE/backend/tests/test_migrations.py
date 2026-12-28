"""
test_migrations.py
Canonical Tests: TC-MIG-01, TC-MIG-02
Scope: Phase 0B & Phase 1 Alembic Migration Verification

Verifies:
1. Production database contains all 20 expected baseline tables.
2. Production database is stamped at rev_002_adaptive_tables (head).
3. Fresh database bootstrap: alembic upgrade rev_001_baseline builds the full 20-table baseline schema.
4. Full migration to head: alembic upgrade head builds the complete 29-table schema (20 baseline + 9 adaptive tables).
"""

import sys
import os
import tempfile
import sqlite3
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from alembic import command
from alembic.config import Config

EXPECTED_BASELINE_TABLES = [
    'users', 'sessions', 'device_static_profiles', 'profile_update_ledger',
    'security_events', 'step_up_challenges', 'accounts', 'beneficiaries',
    'enrollment_challenges', 'devices', 'bhs_profiles', 'behavior_profiles',
    'transactions', 'device_credentials', 'device_profiles',
    'device_telemetry_baselines', 'account_ledgers', 'transaction_challenges',
    'indicator_records', 'verification_attempts'
]

EXPECTED_ADAPTIVE_TABLES = [
    'adaptive_cycles',
    'adaptive_profiles',
    'evidence_transactions',
    'adaptive_proposals',
    'proposal_approvals',
    'profile_activation_intents',
    'reconciliation_lease',
    'quarantine_records',
    'outbox_events',
]

BACKEND_DIR = Path(__file__).resolve().parent.parent
ALEMBIC_INI = BACKEND_DIR / "alembic.ini"
PROD_DB_PATH = BACKEND_DIR / "data" / "hbridge_bank.db"


def test_tc_mig_01_production_database_schema_fingerprint():
    """Verify live production database contains all 20 expected baseline tables."""
    assert PROD_DB_PATH.exists(), f"Production database not found at {PROD_DB_PATH}"
    conn = sqlite3.connect(PROD_DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = {r[0] for r in cursor.fetchall()}
    conn.close()

    # Must contain all 20 baseline tables
    for tbl in EXPECTED_BASELINE_TABLES:
        assert tbl in tables, f"Expected baseline table missing: {tbl}"

    # Must contain alembic_version
    assert "alembic_version" in tables


def test_tc_mig_01_production_alembic_version_stamp():
    """Verify production database is stamped at rev_002_adaptive_tables in alembic_version table."""
    conn = sqlite3.connect(PROD_DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT version_num FROM alembic_version;")
    rows = cursor.fetchall()
    conn.close()

    assert len(rows) == 1, f"Expected 1 version row, got {len(rows)}"
    assert rows[0][0] in ["rev_002_adaptive_tables", "rev_001_baseline"]
    assert rows[0][0] == "rev_002_adaptive_tables"


def test_tc_mig_01_fresh_database_bootstrap_dual_path():
    """Verify dual-path baseline migration builds full 20-table schema on a clean, empty database."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        fresh_db_path = tmp.name

    try:
        # Configure Alembic to point to the fresh database
        cfg = Config(str(ALEMBIC_INI))
        cfg.set_main_option("sqlalchemy.url", f"sqlite:///{fresh_db_path}")

        # Run baseline migration on fresh DB
        command.upgrade(cfg, "rev_001_baseline")

        # Verify all 20 baseline tables exist in the new DB
        conn = sqlite3.connect(fresh_db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = {r[0] for r in cursor.fetchall()}
        conn.close()

        clean_tables = tables - {"alembic_version"}
        assert clean_tables == set(EXPECTED_BASELINE_TABLES), f"Fresh bootstrap tables mismatch: {clean_tables ^ set(EXPECTED_BASELINE_TABLES)}"

        # Assert zero adaptive tables at baseline
        found_adaptive = [t for t in tables if t in EXPECTED_ADAPTIVE_TABLES]
        assert len(found_adaptive) == 0, f"Adaptive tables found in rev_001_baseline: {found_adaptive}"
    finally:
        try:
            Path(fresh_db_path).unlink(missing_ok=True)
            Path(fresh_db_path + "-wal").unlink(missing_ok=True)
            Path(fresh_db_path + "-shm").unlink(missing_ok=True)
        except Exception:
            pass


def test_tc_mig_02_fresh_database_bootstrap_head_adaptive():
    """Verify upgrade to head builds both 20 baseline and 9 adaptive tables on a clean database."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        fresh_db_path = tmp.name

    try:
        cfg = Config(str(ALEMBIC_INI))
        cfg.set_main_option("sqlalchemy.url", f"sqlite:///{fresh_db_path}")

        # Run upgrade to head
        command.upgrade(cfg, "head")

        conn = sqlite3.connect(fresh_db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = {r[0] for r in cursor.fetchall()}
        conn.close()

        # Verify all baseline tables exist
        for tbl in EXPECTED_BASELINE_TABLES:
            assert tbl in tables, f"Expected baseline table missing at head: {tbl}"

        # Verify all 9 adaptive tables exist
        for tbl in EXPECTED_ADAPTIVE_TABLES:
            assert tbl in tables, f"Expected adaptive table missing at head: {tbl}"

        # Expected total: 20 baseline + 9 adaptive = 29 clean tables (+ alembic_version = 30)
        # Or with rev_003 (+ settlement_receipts, adaptive_clock_state) = 32 tables
        assert len(tables) in (30, 32)
    finally:
        try:
            Path(fresh_db_path).unlink(missing_ok=True)
            Path(fresh_db_path + "-wal").unlink(missing_ok=True)
            Path(fresh_db_path + "-shm").unlink(missing_ok=True)
        except Exception:
            pass
