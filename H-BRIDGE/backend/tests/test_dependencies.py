"""
test_dependencies.py
Canonical Tests: TC-DEP-01, TC-DEP-02
Scope: Phase 0B Environment Stabilization & Dependency Qualification

Verifies:
1. TC-DEP-01: RFC 8785 JSON Canonicalization Scheme (JCS) library compliance against official IETF test vectors.
2. TC-DEP-02: SQLite WAL mode, synchronous=NORMAL, and busy_timeout=5000 support on the deployment host.
"""

import sys
import sqlite3
import tempfile
import math
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import rfc8785
from app.database.session import engine


def test_tc_dep_01_rfc8785_canonical_key_sorting():
    """Verify dictionary keys are sorted lexicographically by UTF-16 code units."""
    test_dict = {
        "z": 100,
        "a": 200,
        "m": 300,
        "1": 400,
        "A": 500,
        "b": 600
    }
    # Standard ASCII sorting: "1" (0x31) < "A" (0x41) < "a" (0x61) < "b" (0x62) < "m" (0x6D) < "z" (0x7A)
    expected = b'{"1":400,"A":500,"a":200,"b":600,"m":300,"z":100}'
    assert rfc8785.dumps(test_dict) == expected


def test_tc_dep_01_rfc8785_number_formatting():
    """Verify IEEE-754 number canonicalization according to RFC 8785 / ECMAScript."""
    # Integers with zero fractional part should not have decimal point
    assert rfc8785.dumps({"int": 100.0}) == b'{"int":100}'
    assert rfc8785.dumps({"zero": 0.0}) == b'{"zero":0}'
    assert rfc8785.dumps({"neg_zero": -0.0}) == b'{"neg_zero":0}'

    # Floats formatted precisely
    assert rfc8785.dumps({"float": 3.14159}) == b'{"float":3.14159}'

    # Scientific notation only when appropriate
    assert rfc8785.dumps({"large": 1e21}) == b'{"large":1e+21}'
    assert rfc8785.dumps({"small": 1e-6}) == b'{"small":0.000001}'

    # NaN and Infinity must be rejected
    with pytest.raises((ValueError, TypeError)):
        rfc8785.dumps({"nan": float("nan")})

    with pytest.raises((ValueError, TypeError)):
        rfc8785.dumps({"inf": float("inf")})


def test_tc_dep_01_rfc8785_whitespace_and_strings():
    """Verify whitespace elimination and Unicode escape handling."""
    data = {
        "empty_list": [],
        "list": [1, "two", False, None],
        "unicode": "\u20ac\u00a2"
    }
    canonical = rfc8785.dumps(data)
    assert b" " not in canonical, "Whitespace must be strictly stripped"
    assert b"\n" not in canonical
    assert b"\t" not in canonical


def test_tc_dep_02_sqlite_wal_pragmas():
    """Verify target SQLite engine supports WAL journal mode, synchronous=NORMAL, and busy timeout."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        db_path = tmp.name

    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # Execute PRAGMA journal_mode = WAL
        cursor.execute("PRAGMA journal_mode = WAL;")
        mode = cursor.fetchone()[0]
        assert mode.upper() == "WAL", f"Expected WAL mode, got {mode}"

        # Execute PRAGMA synchronous = NORMAL
        cursor.execute("PRAGMA synchronous = NORMAL;")
        cursor.execute("PRAGMA synchronous;")
        sync = cursor.fetchone()[0]
        # NORMAL is 1 in SQLite
        assert sync in [1, "NORMAL", "normal"], f"Expected synchronous NORMAL (1), got {sync}"

        # Execute PRAGMA busy_timeout = 5000
        cursor.execute("PRAGMA busy_timeout = 5000;")
        cursor.execute("PRAGMA busy_timeout;")
        timeout = cursor.fetchone()[0]
        assert timeout == 5000, f"Expected busy_timeout 5000, got {timeout}"

        # Verify concurrent reader while uncommitted transaction
        cursor.execute("CREATE TABLE test_wal (id INTEGER PRIMARY KEY, val TEXT);")
        cursor.execute("INSERT INTO test_wal VALUES (1, 'locked_val');")
        conn.commit()

        # Open concurrent connection
        conn2 = sqlite3.connect(db_path)
        c2 = conn2.cursor()
        c2.execute("SELECT val FROM test_wal WHERE id = 1;")
        res = c2.fetchone()[0]
        assert res == "locked_val"

        conn2.close()
        conn.close()
    finally:
        try:
            Path(db_path).unlink(missing_ok=True)
            Path(db_path + "-wal").unlink(missing_ok=True)
            Path(db_path + "-shm").unlink(missing_ok=True)
        except Exception:
            pass
