"""rev_003_receipt_lifecycle

Revision ID: rev_003_receipt_lifecycle
Revises: rev_002_adaptive_tables
Create Date: 2026-11-18 00:00:00.000000

Phase 2 Migration: Settlement Receipt Lifecycle and Provenance Foundation.

Governing specification: HBRIDGE-CONSOLIDATED-FINAL-G0-AUTHORIZATION-REVIEW
v1.0.1 with Amendments A1-A2 (G0-authorized, work package T1). The ten
registered database triggers (registry T1-T9 + trg_transactions_origin_immutable)
are all created and verified here. NOTE: registry T1-T9 are trigger identifiers;
work-package T1-T7 numbering is a different identifier space.

Schema objects created (upgrade):
  2 new tables:
    - settlement_receipts       (receipt attestation ledger; composite FK
                                (consumed_by_evidence_id, transaction_id) ->
                                evidence_transactions(id, transaction_id))
    - adaptive_clock_state      (DB-enforced at-most-one-row singleton; zero or
                                one row; G0 creates it EMPTY - no initialization)
  6 added columns:
    - adaptive_cycles.extension_count        (INTEGER NOT NULL DEFAULT 0, CHECK 0-2)
    - evidence_transactions.payload_digest   (VARCHAR(64) NULL)
    - evidence_transactions.client_observed_at (DATETIME NULL)
    - transactions.data_origin               (VARCHAR(20) NOT NULL DEFAULT 'UNVERIFIED',
                                              CHECK IN (PRODUCTION, SEED, TEST, IMPORT, UNVERIFIED))
    - step_up_challenges.consumed            (BOOLEAN NOT NULL DEFAULT 0, CHECK IN (0,1))
    - step_up_challenges.consumed_at         (DATETIME NULL)
  4 indexes:
    - uq_evidence_id_tx            ON evidence_transactions (id, transaction_id) UNIQUE
                                   (created BEFORE settlement_receipts; composite-FK parent)
    - uq_stepup_single_consumable  ON step_up_challenges (transaction_id) WHERE consumed = 0
    - idx_adaptive_cycles_open     ON adaptive_cycles (user_id, device_identifier) UNIQUE
                                   WHERE status IN ('COLLECTING', 'MATURING')
    - idx_evidence_cycle_status    ON evidence_transactions (cycle_id, status)
  10 triggers: registry T1-T9 + trg_transactions_origin_immutable.

Migration safety (F02/F04/F05, Amendments A1/A2):
  - Introspection-based idempotency: every object is classified
    {ABSENT, PRESENT_EXACT, INCOMPATIBLE}; only missing objects are created;
    incompatible definitions refuse. No reliance on IF NOT EXISTS SQL patterns.
  - Failure states: S1 transactionally rolled back (version stays rev_002, re-run
    re-derives), S2 partially applied (re-run: done steps are no-ops), S3 schema
    complete but stamp missing (re-run verifies postconditions and advances).
  - Downgrade = 6 phases; unit of atomicity is ONE table rebuild with the
    normative NINE-STEP foreign-key pragma discipline (A1/A2):
      1. confirm no transaction active
      2. disable foreign-key enforcement
      3. begin the table-rebuild transaction
      4. remove/rebuild/restore the relevant objects
      5. verify the rebuilt table's expected schema
      6. commit
      7. re-enable foreign-key enforcement outside the transaction
      8. verify PRAGMA foreign_keys returns 1 (abort otherwise)
      9. run PRAGMA foreign_key_check and record the result before proceeding
  - A failed foreign_key_check stops the downgrade; the Alembic version remains
    rev_003; recovery is restoration from backup (resumption past a failed check
    is prohibited). A process interruption between clean units is idempotently
    resumable by classification.
  - Pre-existing triggers/views (F04): captured at Phase 0 and distinguished from
    rev_003 objects; applicable ones restored verbatim; any object referencing a
    removed column or a removed table causes a safe refusal BEFORE any destructive
    step; restored definitions are verified by normalized definition equality plus
    a validity probe (views). CREATE-execution success alone is never proof.
"""
from typing import Dict, List, Optional, Sequence, Tuple, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import exc as sa_exc


# revision identifiers, used by Alembic.
revision: str = 'rev_003_receipt_lifecycle'
down_revision: Union[str, None] = 'rev_002_adaptive_tables'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# ---------------------------------------------------------------------------
# Schema constants (authoritative register: consolidated review v1.0.1 + A1/A2)
# ---------------------------------------------------------------------------

# adaptive_clock_state - verbatim DDL from the frozen register (A1-corrected:
# zero-or-one-row singleton; G0 creates the table EMPTY, no initialization).
DDL_ADAPTIVE_CLOCK_STATE = """\
CREATE TABLE adaptive_clock_state (
    clock_singleton_key  TEXT     NOT NULL
        PRIMARY KEY
        CHECK (clock_singleton_key = 'ADAPTIVE_CLOCK'),
    state                TEXT     NOT NULL
        DEFAULT 'UNINITIALIZED'
        CHECK (state IN ('UNINITIALIZED', 'ACTIVE')),
    anchored_at          DATETIME     NULL,
    anchored_updated_at  DATETIME     NULL,
    CHECK (
        (state = 'UNINITIALIZED' AND anchored_at IS NULL AND anchored_updated_at IS NULL)
        OR
        (state = 'ACTIVE' AND anchored_at IS NOT NULL)
    )
)"""

# settlement_receipts - frozen register: transaction_id PK FK->transactions.id
# RESTRICT; user_id; device_identifier; settled_at; status CHECK UNCONSUMED/
# CONSUMED; consumed_at; consumed_by_evidence_id; integrity_tag CHAR(64) NOT NULL;
# lifecycle-presence CHECK; composite FK RESTRICT/RESTRICT; no token column;
# no devices composite FK. NULLability beyond the register is NOT added.
DDL_SETTLEMENT_RECEIPTS = """\
CREATE TABLE settlement_receipts (
	transaction_id INTEGER NOT NULL,
	user_id INTEGER,
	device_identifier VARCHAR(64),
	settled_at DATETIME,
	status VARCHAR(20),
	consumed_at DATETIME,
	consumed_by_evidence_id VARCHAR(36),
	integrity_tag CHAR(64) NOT NULL,
	PRIMARY KEY (transaction_id),
	FOREIGN KEY(transaction_id) REFERENCES transactions (id) ON DELETE RESTRICT,
	CHECK (status IN ('UNCONSUMED', 'CONSUMED')),
	CHECK (
		(status = 'UNCONSUMED' AND consumed_at IS NULL AND consumed_by_evidence_id IS NULL)
		OR
		(status = 'CONSUMED' AND consumed_at IS NOT NULL AND consumed_by_evidence_id IS NOT NULL)
	),
	CONSTRAINT fk_receipts_evidence_attestation FOREIGN KEY(consumed_by_evidence_id, transaction_id) REFERENCES evidence_transactions (id, transaction_id) ON DELETE RESTRICT ON UPDATE RESTRICT
)"""

# The 4 rev_003 indexes.
DDL_IDX_UQ_EVIDENCE_ID_TX = (
    "CREATE UNIQUE INDEX uq_evidence_id_tx ON evidence_transactions (id, transaction_id)"
)
DDL_IDX_UQ_STEPUP_SINGLE_CONSUMABLE = (
    "CREATE UNIQUE INDEX uq_stepup_single_consumable "
    "ON step_up_challenges (transaction_id) WHERE consumed = 0"
)
DDL_IDX_ADAPTIVE_CYCLES_OPEN = (
    "CREATE UNIQUE INDEX idx_adaptive_cycles_open "
    "ON adaptive_cycles (user_id, device_identifier) "
    "WHERE status IN ('COLLECTING', 'MATURING')"
)
DDL_IDX_EVIDENCE_CYCLE_STATUS = (
    "CREATE INDEX idx_evidence_cycle_status "
    "ON evidence_transactions (cycle_id, status)"
)
REV003_INDEXES: Dict[str, str] = {
    'uq_evidence_id_tx': DDL_IDX_UQ_EVIDENCE_ID_TX,
    'uq_stepup_single_consumable': DDL_IDX_UQ_STEPUP_SINGLE_CONSUMABLE,
    'idx_adaptive_cycles_open': DDL_IDX_ADAPTIVE_CYCLES_OPEN,
    'idx_evidence_cycle_status': DDL_IDX_EVIDENCE_CYCLE_STATUS,
}

# The 6 added columns: table -> [(column, ADD COLUMN fragment, expected
# PRAGMA table_info triple (type, notnull, dflt_value))].
ADDED_COLUMNS: Dict[str, List[Tuple[str, str, Tuple[str, int, Optional[str]]]]] = {
    'adaptive_cycles': [
        (
            'extension_count',
            "extension_count INTEGER NOT NULL DEFAULT 0 "
            "CHECK (extension_count BETWEEN 0 AND 2)",
            ('INTEGER', 1, '0'),
        ),
    ],
    'evidence_transactions': [
        ('payload_digest', "payload_digest VARCHAR(64)", ('VARCHAR(64)', 0, None)),
        ('client_observed_at', "client_observed_at DATETIME", ('DATETIME', 0, None)),
    ],
    'transactions': [
        (
            'data_origin',
            "data_origin VARCHAR(20) NOT NULL DEFAULT 'UNVERIFIED' "
            "CHECK (data_origin IN ('PRODUCTION', 'SEED', 'TEST', 'IMPORT', 'UNVERIFIED'))",
            ('VARCHAR(20)', 1, "'UNVERIFIED'"),
        ),
    ],
    'step_up_challenges': [
        (
            'consumed',
            "consumed BOOLEAN NOT NULL DEFAULT 0 CHECK (consumed IN (0, 1))",
            ('BOOLEAN', 1, '0'),
        ),
        ('consumed_at', "consumed_at DATETIME", ('DATETIME', 0, None)),
    ],
}

# Columns REMOVED by the downgrade (added by the upgrade), for the F04 static
# reference scan of pre-existing triggers/views.
REMOVED_COLUMNS = {
    'extension_count', 'payload_digest', 'client_observed_at',
    'data_origin', 'consumed', 'consumed_at',
}
# Tables REMOVED entirely by the downgrade.
REMOVED_TABLES = {'settlement_receipts', 'adaptive_clock_state'}

# ---------------------------------------------------------------------------
# rev_002-shape table DDL (rebuild targets). Transcribed from the actual
# rev_002-migrated schema (authoritative rendering); TC-MIG-04 objectively
# cross-checks every rebuild against a freshly migrated rev_002 reference DB.
# ---------------------------------------------------------------------------

DDL_REV002_TRANSACTIONS = """\
CREATE TABLE transactions (
	id INTEGER NOT NULL,
	transaction_ref VARCHAR(36) NOT NULL,
	account_id INTEGER NOT NULL,
	recipient_name VARCHAR(100) NOT NULL,
	recipient_account_number VARCHAR(32) NOT NULL,
	recipient_bank VARCHAR(100) NOT NULL,
	amount FLOAT NOT NULL,
	currency VARCHAR(3) NOT NULL,
	description VARCHAR(255),
	status VARCHAR(30) NOT NULL,
	decision_reason VARCHAR(255),
	idempotency_key VARCHAR(64) NOT NULL,
	device_fingerprint VARCHAR(64),
	material_hash VARCHAR(64) NOT NULL,
	created_at DATETIME NOT NULL,
	updated_at DATETIME NOT NULL,
	executed_at DATETIME,
	PRIMARY KEY (id),
	FOREIGN KEY(account_id) REFERENCES accounts (id) ON DELETE RESTRICT
)"""

DDL_REV002_STEP_UP_CHALLENGES = """\
CREATE TABLE step_up_challenges (
	id INTEGER NOT NULL,
	transaction_id INTEGER NOT NULL,
	user_id INTEGER NOT NULL,
	otp_code VARCHAR(6) NOT NULL,
	challenge_type VARCHAR(30) NOT NULL,
	is_verified BOOLEAN NOT NULL,
	attempts INTEGER NOT NULL,
	expires_at DATETIME NOT NULL,
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id)
)"""

DDL_REV002_ADAPTIVE_CYCLES = """\
CREATE TABLE adaptive_cycles (
	id VARCHAR(36) NOT NULL,
	user_id INTEGER NOT NULL,
	device_identifier VARCHAR(64) NOT NULL,
	cycle_number INTEGER NOT NULL,
	status VARCHAR(20) DEFAULT 'COLLECTING' NOT NULL,
	started_at DATETIME NOT NULL,
	closes_at DATETIME NOT NULL,
	maturation_due_at DATETIME NOT NULL,
	sample_count INTEGER DEFAULT '0' NOT NULL,
	tier_2a_count INTEGER DEFAULT '0' NOT NULL,
	tier_2b_count INTEGER DEFAULT '0' NOT NULL,
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id),
	CONSTRAINT uq_user_dev_cycle UNIQUE (user_id, device_identifier, cycle_number),
	CONSTRAINT fk_cycles_user_device FOREIGN KEY(user_id, device_identifier) REFERENCES devices (user_id, device_identifier) ON DELETE RESTRICT,
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE RESTRICT
)"""

DDL_REV002_EVIDENCE_TRANSACTIONS = """\
CREATE TABLE evidence_transactions (
	id VARCHAR(36) NOT NULL,
	cycle_id VARCHAR(36) NOT NULL,
	transaction_id INTEGER NOT NULL,
	user_id INTEGER NOT NULL,
	device_identifier VARCHAR(64) NOT NULL,
	raw_features_json TEXT NOT NULL,
	evidence_tier VARCHAR(20) NOT NULL,
	status VARCHAR(20) DEFAULT 'COLLECTING' NOT NULL,
	exclusion_reason_code VARCHAR(40),
	observed_at DATETIME NOT NULL,
	is_step_up_verified BOOLEAN DEFAULT 0 NOT NULL,
	PRIMARY KEY (id),
	CONSTRAINT uq_evidence_tx UNIQUE (transaction_id),
	CONSTRAINT fk_evidence_user_device FOREIGN KEY(user_id, device_identifier) REFERENCES devices (user_id, device_identifier) ON DELETE RESTRICT,
	FOREIGN KEY(cycle_id) REFERENCES adaptive_cycles (id) ON DELETE CASCADE,
	FOREIGN KEY(transaction_id) REFERENCES transactions (id) ON DELETE RESTRICT,
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE RESTRICT
)"""

# rev_002-shape column definitions: table -> {column: (type, notnull, dflt)}.
REV002_COLUMNS: Dict[str, Dict[str, Tuple[str, int, Optional[str]]]] = {
    'transactions': {
        'id': ('INTEGER', 1, None),
        'transaction_ref': ('VARCHAR(36)', 1, None),
        'account_id': ('INTEGER', 1, None),
        'recipient_name': ('VARCHAR(100)', 1, None),
        'recipient_account_number': ('VARCHAR(32)', 1, None),
        'recipient_bank': ('VARCHAR(100)', 1, None),
        'amount': ('FLOAT', 1, None),
        'currency': ('VARCHAR(3)', 1, None),
        'description': ('VARCHAR(255)', 0, None),
        'status': ('VARCHAR(30)', 1, None),
        'decision_reason': ('VARCHAR(255)', 0, None),
        'idempotency_key': ('VARCHAR(64)', 1, None),
        'device_fingerprint': ('VARCHAR(64)', 0, None),
        'material_hash': ('VARCHAR(64)', 1, None),
        'created_at': ('DATETIME', 1, None),
        'updated_at': ('DATETIME', 1, None),
        'executed_at': ('DATETIME', 0, None),
    },
    'step_up_challenges': {
        'id': ('INTEGER', 1, None),
        'transaction_id': ('INTEGER', 1, None),
        'user_id': ('INTEGER', 1, None),
        'otp_code': ('VARCHAR(6)', 1, None),
        'challenge_type': ('VARCHAR(30)', 1, None),
        'is_verified': ('BOOLEAN', 1, None),
        'attempts': ('INTEGER', 1, None),
        'expires_at': ('DATETIME', 1, None),
        'created_at': ('DATETIME', 1, None),
    },
    'adaptive_cycles': {
        'id': ('VARCHAR(36)', 1, None),
        'user_id': ('INTEGER', 1, None),
        'device_identifier': ('VARCHAR(64)', 1, None),
        'cycle_number': ('INTEGER', 1, None),
        'status': ('VARCHAR(20)', 1, "'COLLECTING'"),
        'started_at': ('DATETIME', 1, None),
        'closes_at': ('DATETIME', 1, None),
        'maturation_due_at': ('DATETIME', 1, None),
        'sample_count': ('INTEGER', 1, "'0'"),
        'tier_2a_count': ('INTEGER', 1, "'0'"),
        'tier_2b_count': ('INTEGER', 1, "'0'"),
        'created_at': ('DATETIME', 1, None),
    },
    'evidence_transactions': {
        'id': ('VARCHAR(36)', 1, None),
        'cycle_id': ('VARCHAR(36)', 1, None),
        'transaction_id': ('INTEGER', 1, None),
        'user_id': ('INTEGER', 1, None),
        'device_identifier': ('VARCHAR(64)', 1, None),
        'raw_features_json': ('TEXT', 1, None),
        'evidence_tier': ('VARCHAR(20)', 1, None),
        'status': ('VARCHAR(20)', 1, "'COLLECTING'"),
        'exclusion_reason_code': ('VARCHAR(40)', 0, None),
        'observed_at': ('DATETIME', 1, None),
        'is_step_up_verified': ('BOOLEAN', 1, '0'),
    },
}

# rev_002-shape copy column lists (order matters for INSERT ... SELECT).
REV002_COPY_COLUMNS: Dict[str, List[str]] = {
    'transactions': [
        'id', 'transaction_ref', 'account_id', 'recipient_name',
        'recipient_account_number', 'recipient_bank', 'amount', 'currency',
        'description', 'status', 'decision_reason', 'idempotency_key',
        'device_fingerprint', 'material_hash', 'created_at', 'updated_at',
        'executed_at',
    ],
    'step_up_challenges': [
        'id', 'transaction_id', 'user_id', 'otp_code', 'challenge_type',
        'is_verified', 'attempts', 'expires_at', 'created_at',
    ],
    'adaptive_cycles': [
        'id', 'user_id', 'device_identifier', 'cycle_number', 'status',
        'started_at', 'closes_at', 'maturation_due_at', 'sample_count',
        'tier_2a_count', 'tier_2b_count', 'created_at',
    ],
    'evidence_transactions': [
        'id', 'cycle_id', 'transaction_id', 'user_id', 'device_identifier',
        'raw_features_json', 'evidence_tier', 'status',
        'exclusion_reason_code', 'observed_at', 'is_step_up_verified',
    ],
}

# rev_003-shape DDL for the ADD-COLUMN-fallback rebuild path (columns appended
# in ADD COLUMN position: after the original columns, before table constraints).
REV003_SHAPE_DDL: Dict[str, str] = {
    'transactions': (
        DDL_REV002_TRANSACTIONS.replace(
            "\tPRIMARY KEY (id),",
            "\tdata_origin VARCHAR(20) NOT NULL DEFAULT 'UNVERIFIED' CHECK (data_origin IN ('PRODUCTION', 'SEED', 'TEST', 'IMPORT', 'UNVERIFIED')),\n\tPRIMARY KEY (id),"
        )
    ),
    'step_up_challenges': (
        DDL_REV002_STEP_UP_CHALLENGES.replace(
            "\tPRIMARY KEY (id)",
            "\tconsumed BOOLEAN NOT NULL DEFAULT 0 CHECK (consumed IN (0, 1)),\n\tconsumed_at DATETIME,\n\tPRIMARY KEY (id)"
        )
    ),
    'adaptive_cycles': (
        DDL_REV002_ADAPTIVE_CYCLES.replace(
            "\tPRIMARY KEY (id),",
            "\textension_count INTEGER NOT NULL DEFAULT 0 CHECK (extension_count BETWEEN 0 AND 2),\n\tPRIMARY KEY (id),"
        )
    ),
    'evidence_transactions': (
        DDL_REV002_EVIDENCE_TRANSACTIONS.replace(
            "\tPRIMARY KEY (id),",
            "\tpayload_digest VARCHAR(64),\n\tclient_observed_at DATETIME,\n\tPRIMARY KEY (id),"
        )
    ),
}

# ---------------------------------------------------------------------------
# The ten registered database triggers (registry T1-T9 + origin-immutable).
# Each rule is independently sufficient; no order reliance.
# ---------------------------------------------------------------------------

DDL_TRG_EVIDENCE_NO_RECEIPT = """\
CREATE TRIGGER trg_evidence_no_receipt
BEFORE INSERT ON evidence_transactions
FOR EACH ROW
WHEN NEW.exclusion_reason_code IS NULL
BEGIN
    SELECT RAISE(ABORT, '[trg_evidence_no_receipt] A production-eligible evidence row (no exclusion marker) requires a consumed settlement receipt attestation: no settlement_receipts row with status CONSUMED and (consumed_by_evidence_id, transaction_id) = (NEW.id, NEW.transaction_id).')
    WHERE NOT EXISTS (
        SELECT 1 FROM settlement_receipts r
        WHERE r.status = 'CONSUMED'
          AND r.consumed_by_evidence_id = NEW.id
          AND r.transaction_id = NEW.transaction_id
    );
END"""

DDL_TRG_RECEIPTS_NO_FAILURE_MARKER = """\
CREATE TRIGGER trg_receipts_no_failure_marker
BEFORE INSERT ON settlement_receipts
FOR EACH ROW
WHEN NEW.status IS NOT 'UNCONSUMED'
  OR NEW.consumed_at IS NOT NULL
  OR NEW.consumed_by_evidence_id IS NOT NULL
BEGIN
    SELECT RAISE(ABORT, '[trg_receipts_no_failure_marker] A settlement receipt must be born UNCONSUMED with no consumption marker (lifecycle: UNCONSUMED -> CONSUMED only).');
END"""

DDL_TRG_EVIDENCE_NO_RECEIPT_UPD = """\
CREATE TRIGGER trg_evidence_no_receipt_upd
BEFORE UPDATE ON evidence_transactions
FOR EACH ROW
WHEN NEW.exclusion_reason_code IS NULL
  OR EXISTS (
        SELECT 1 FROM settlement_receipts r
        WHERE r.status = 'CONSUMED'
          AND r.consumed_by_evidence_id = OLD.id
          AND r.transaction_id = OLD.transaction_id
     )
BEGIN
    SELECT RAISE(ABORT, '[trg_evidence_no_receipt_upd] Receipt attestation cannot be added or severed by update: an evidence row claiming production eligibility, or one already attested by a consumed receipt, must remain attested by a consumed receipt matching (NEW.id, NEW.transaction_id).')
    WHERE NOT EXISTS (
        SELECT 1 FROM settlement_receipts r
        WHERE r.status = 'CONSUMED'
          AND r.consumed_by_evidence_id = NEW.id
          AND r.transaction_id = NEW.transaction_id
    );
END"""

DDL_TRG_EVIDENCE_MARKER_ROW_TERMINAL = """\
CREATE TRIGGER trg_evidence_marker_row_terminal
BEFORE UPDATE ON evidence_transactions
FOR EACH ROW
WHEN OLD.exclusion_reason_code IS NOT NULL
  AND NEW.exclusion_reason_code IS NOT OLD.exclusion_reason_code
BEGIN
    SELECT RAISE(ABORT, '[trg_evidence_marker_row_terminal] An evidence row carrying an exclusion marker is terminal: the marker cannot be changed, replaced, or cleared.');
END"""

DDL_TRG_RECEIPTS_NO_FAILURE_MARKER_UPD = """\
CREATE TRIGGER trg_receipts_no_failure_marker_upd
BEFORE UPDATE ON settlement_receipts
FOR EACH ROW
WHEN NOT (
        (NEW.status = 'UNCONSUMED' AND NEW.consumed_at IS NULL AND NEW.consumed_by_evidence_id IS NULL)
     OR (NEW.status = 'CONSUMED' AND NEW.consumed_at IS NOT NULL AND NEW.consumed_by_evidence_id IS NOT NULL)
   )
BEGIN
    SELECT RAISE(ABORT, '[trg_receipts_no_failure_marker_upd] Consumption marker state is inconsistent with receipt status (UNCONSUMED requires no consumption marker; CONSUMED requires a complete one).');
END"""

DDL_TRG_RECEIPTS_IDENTITY_IMMUTABLE = """\
CREATE TRIGGER trg_receipts_identity_immutable
BEFORE UPDATE ON settlement_receipts
FOR EACH ROW
WHEN NEW.transaction_id IS NOT OLD.transaction_id
  OR NEW.user_id IS NOT OLD.user_id
  OR NEW.device_identifier IS NOT OLD.device_identifier
  OR NEW.settled_at IS NOT OLD.settled_at
  OR NEW.integrity_tag IS NOT OLD.integrity_tag
BEGIN
    SELECT RAISE(ABORT, '[trg_receipts_identity_immutable] Receipt identity columns (transaction_id, user_id, device_identifier, settled_at, integrity_tag) are immutable.');
END"""

DDL_TRG_RECEIPTS_LIFECYCLE = """\
CREATE TRIGGER trg_receipts_lifecycle
BEFORE UPDATE ON settlement_receipts
FOR EACH ROW
BEGIN
    SELECT RAISE(ABORT, '[trg_receipts_lifecycle R1] Receipt lifecycle permits only UNCONSUMED -> CONSUMED; no other status transition is allowed.')
    WHERE NOT (OLD.status = 'UNCONSUMED' AND NEW.status IN ('UNCONSUMED', 'CONSUMED'))
      AND NOT (OLD.status = 'CONSUMED' AND NEW.status = 'CONSUMED');

    SELECT RAISE(ABORT, '[trg_receipts_lifecycle R2] The transition to CONSUMED must set consumed_at and consumed_by_evidence_id (atomic consumption).')
    WHERE OLD.status = 'UNCONSUMED' AND NEW.status = 'CONSUMED'
      AND (NEW.consumed_at IS NULL OR NEW.consumed_by_evidence_id IS NULL);

    SELECT RAISE(ABORT, '[trg_receipts_lifecycle R3] Consumption fields (consumed_at, consumed_by_evidence_id) are immutable once the receipt is CONSUMED.')
    WHERE OLD.status = 'CONSUMED'
      AND (NEW.consumed_at IS NOT OLD.consumed_at
           OR NEW.consumed_by_evidence_id IS NOT OLD.consumed_by_evidence_id);

    SELECT RAISE(ABORT, '[trg_receipts_lifecycle R4] consumed_at must be at or after settled_at (chronology of consumption).')
    WHERE OLD.status = 'UNCONSUMED' AND NEW.status = 'CONSUMED'
      AND NEW.consumed_at < OLD.settled_at;
END"""

DDL_TRG_EVIDENCE_MARKER_NO_DELETE = """\
CREATE TRIGGER trg_evidence_marker_no_delete
BEFORE DELETE ON evidence_transactions
FOR EACH ROW
WHEN OLD.exclusion_reason_code IS NOT NULL
BEGIN
    SELECT RAISE(ABORT, '[trg_evidence_marker_no_delete] Evidence rows carrying an exclusion marker are non-destructive ledger records and cannot be deleted.');
END"""

DDL_TRG_RECEIPTS_NO_DELETE = """\
CREATE TRIGGER trg_receipts_no_delete
BEFORE DELETE ON settlement_receipts
FOR EACH ROW
BEGIN
    SELECT RAISE(ABORT, '[trg_receipts_no_delete] Settlement receipts are non-destructive attestation records and cannot be deleted.');
END"""

DDL_TRG_TRANSACTIONS_ORIGIN_IMMUTABLE = """\
CREATE TRIGGER trg_transactions_origin_immutable
BEFORE UPDATE ON transactions
FOR EACH ROW
WHEN NEW.data_origin IS NOT OLD.data_origin
BEGIN
    SELECT RAISE(ABORT, '[trg_transactions_origin_immutable] transactions.data_origin is immutable once assigned.');
END"""

TRIGGER_REGISTRY: List[Tuple[str, str]] = [
    ('trg_evidence_no_receipt', DDL_TRG_EVIDENCE_NO_RECEIPT),
    ('trg_receipts_no_failure_marker', DDL_TRG_RECEIPTS_NO_FAILURE_MARKER),
    ('trg_evidence_no_receipt_upd', DDL_TRG_EVIDENCE_NO_RECEIPT_UPD),
    ('trg_evidence_marker_row_terminal', DDL_TRG_EVIDENCE_MARKER_ROW_TERMINAL),
    ('trg_receipts_no_failure_marker_upd', DDL_TRG_RECEIPTS_NO_FAILURE_MARKER_UPD),
    ('trg_receipts_identity_immutable', DDL_TRG_RECEIPTS_IDENTITY_IMMUTABLE),
    ('trg_receipts_lifecycle', DDL_TRG_RECEIPTS_LIFECYCLE),
    ('trg_evidence_marker_no_delete', DDL_TRG_EVIDENCE_MARKER_NO_DELETE),
    ('trg_receipts_no_delete', DDL_TRG_RECEIPTS_NO_DELETE),
    ('trg_transactions_origin_immutable', DDL_TRG_TRANSACTIONS_ORIGIN_IMMUTABLE),
]
TRIGGER_NAMES = {name for name, _ in TRIGGER_REGISTRY}

REBUILD_INVENTORY = ['transactions', 'step_up_challenges', 'adaptive_cycles', 'evidence_transactions']

# Registered destructive-downgrade conditions (rev_003 registry). The centralized
# environment-level registry lives in alembic/guard.py; this list is mirrored
# here so the migration is independently sufficient. The AC-1 tests cross-check
# the two registries for exact (label, SQL) equality.
DOWNGRADE_GUARD_CONDITIONS: List[Tuple[str, str]] = [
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
]

# Classification labels
CLASS_ABSENT = 'ABSENT'
CLASS_OK = 'PRESENT_EXACT'
CLASS_INCOMPATIBLE = 'INCOMPATIBLE'
SHAPE_REV002 = 'REV002_SHAPE'
SHAPE_REV003 = 'REV003_SHAPE'


# ---------------------------------------------------------------------------
# Introspection helpers (F02: classification-based idempotency)
# ---------------------------------------------------------------------------

def _norm(sql: str) -> str:
    """Whitespace-normalized definition (F04: normalized definition equality)."""
    return " ".join(sql.split()) if sql else ""


def _object_sql(bind, otype: str, name: str) -> Optional[str]:
    row = bind.execute(
        sa.text("SELECT sql FROM sqlite_master WHERE type = :t AND name = :n"),
        {"t": otype, "n": name},
    ).fetchone()
    return row[0] if row and row[0] is not None else None


def _classify_object(bind, otype: str, name: str, expected_sql: str) -> str:
    stored = _object_sql(bind, otype, name)
    if stored is None:
        return CLASS_ABSENT
    if _norm(stored) == _norm(expected_sql):
        return CLASS_OK
    return CLASS_INCOMPATIBLE


def _table_exists(bind, table: str) -> bool:
    return _object_sql(bind, 'table', table) is not None


def _column_defs(bind, table: str) -> Dict[str, Tuple[str, int, Optional[str]]]:
    rows = bind.execute(sa.text(f"PRAGMA table_info({table})")).fetchall()
    return {
        r[1]: (r[2], int(r[3]), (r[4] if r[4] is None else str(r[4])))
        for r in rows
    }


def _classify_table_shape(bind, table: str) -> str:
    if not _table_exists(bind, table):
        return CLASS_ABSENT
    live = _column_defs(bind, table)
    base = REV002_COLUMNS[table]
    added = {name: triple for name, _, triple in ADDED_COLUMNS.get(table, [])}
    if set(live) == set(base) and all(live[k] == v for k, v in base.items()):
        return SHAPE_REV002
    if (
        set(live) == set(base) | set(added)
        and all(live[k] == v for k, v in base.items())
        and all(live[k] == v for k, v in added.items())
    ):
        return SHAPE_REV003
    return CLASS_INCOMPATIBLE


# ---------------------------------------------------------------------------
# Nine-step foreign-key pragma discipline (A1/A2) around one atomic unit
# ---------------------------------------------------------------------------

def _get_dbapi():
    return op.get_bind().connection.dbapi_connection


def _nine_step_fk_unit(unit_body) -> None:
    """Normative nine-step sequence for one atomic table-rebuild unit
    (either direction).

    The CALLER must invoke this within ``op.get_context().autocommit_block()``
    so that no DBAPI-level transaction is active (step 1): the block
    unconditionally commits the preceding migration transaction, and the
    per-table unit then manages its own explicit BEGIN/COMMIT (steps 3-6).

    A failed PRAGMA foreign_key_check (step 9) or enforcement-verification
    failure (step 8) stops the migration: the Alembic version stays at rev_003
    and recovery is restoration from backup - resumption past a failed check
    is prohibited.
    """
    dbapi = _get_dbapi()

    # 1. Confirm no transaction is active at the DBAPI level (alembic's logical
    #    autocommit-block transaction is not a DBAPI one and is not consulted).
    if dbapi.in_transaction:
        raise RuntimeError(
            "[rev_003 nine-step discipline] A DBAPI transaction is active; "
            "refusing to proceed (invoke within autocommit_block)."
        )

    # 2. Disable foreign-key enforcement.
    dbapi.execute("PRAGMA foreign_keys=OFF")
    if dbapi.execute("PRAGMA foreign_keys").fetchone()[0] != 0:
        raise RuntimeError(
            "[rev_003 nine-step discipline] PRAGMA foreign_keys=OFF did not take "
            "effect (verified state is not 0); refusing to proceed."
        )

    # 3. Begin the table-rebuild transaction; 4. body; 5. verification inside
    # the body; 6. commit.
    dbapi.execute("BEGIN")
    try:
        unit_body(dbapi)
        dbapi.commit()
    except Exception:
        dbapi.rollback()
        raise

    # 7. Re-enable foreign-key enforcement outside the transaction.
    dbapi.execute("PRAGMA foreign_keys=ON")

    # 8. Verify enforcement is actually active (A2: setting is not proof).
    if dbapi.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
        raise RuntimeError(
            "[rev_003 nine-step discipline] PRAGMA foreign_keys did not return 1 "
            "after re-enabling; aborting before foreign_key_check."
        )

    # 9. Run and record the database-wide integrity check before proceeding.
    violations = dbapi.execute("PRAGMA foreign_key_check").fetchall()
    if violations:
        report = "; ".join(
            f"table={v[0]}, rowid={v[1]}, parent={v[2]}, parent_rowid={v[3]}" for v in violations
        )
        raise RuntimeError(
            "[rev_003 nine-step discipline] PRAGMA foreign_key_check FAILED after a "
            "rebuild unit. Downgrade/upgrade STOPS here: the Alembic version remains "
            "unchanged (rev_003 for downgrades); recovery is restoration from backup. "
            "Resumption past a failed check is prohibited. Violations: " + report
        )


def _rebuild_table(
    table: str, target_ddl: str, copy_columns: List[str],
    expected_columns: Dict[str, Tuple[str, int, Optional[str]]],
) -> None:
    """One atomic rebuild unit (nine-step discipline) for one inventory table.

    Caller must be within ``op.get_context().autocommit_block()``.

    Creates the target table under a temporary name, copies data, drops the
    original, renames, restores captured named indexes and applicable
    pre-existing triggers, and verifies the rebuilt shape - all inside the
    unit's transaction (steps 3-6).
    """
    tmp = f"{table}__rev_rebuild_tmp"

    def _verify_rebuilt(dbapi):
        # 5. Verify the rebuilt table's expected schema (before commit).
        rows = dbapi.execute(f"PRAGMA table_info({table})").fetchall()
        cols = {
            r[1]: (r[2], int(r[3]), (r[4] if r[4] is None else str(r[4])))
            for r in rows
        }
        mismatch = sorted(
            c for c in set(cols) | set(expected_columns)
            if cols.get(c) != expected_columns.get(c)
        )
        if mismatch:
            raise RuntimeError(
                f"[rev_003 rebuild] Post-rebuild schema verification failed for "
                f"{table}; mismatched columns: {mismatch}"
            )

    def _unit(dbapi):
        # Capture named indexes (pre-existing only; rev_003 indexes are already
        # dropped in the downgrade's Phase 3 / never created yet in the upgrade
        # fallback) and applicable triggers before the destructive step.
        named_indexes = dbapi.execute(
            "SELECT name, sql FROM sqlite_master WHERE type='index' "
            f"AND tbl_name='{table}' AND sql IS NOT NULL"
        ).fetchall()
        host_triggers = dbapi.execute(
            "SELECT name, sql FROM sqlite_master WHERE type='trigger' "
            f"AND tbl_name='{table}'"
        ).fetchall()

        dbapi.execute(f"DROP TABLE IF EXISTS {tmp}")
        # Create the target table under the temporary name (the rename dance:
        # create tmp -> copy -> drop original -> rename tmp back to the name).
        dbapi.execute(target_ddl.replace(
            f"CREATE TABLE {table} (", f"CREATE TABLE {tmp} (", 1
        ))
        col_list = ", ".join(copy_columns)
        dbapi.execute(
            f"INSERT INTO {tmp} ({col_list}) SELECT {col_list} FROM {table}"
        )
        dbapi.execute(f"DROP TABLE {table}")
        dbapi.execute(f"ALTER TABLE {tmp} RENAME TO {table}")

        # Restore captured named indexes verbatim.
        for _name, sql in named_indexes:
            dbapi.execute(sql)

        # Restore applicable pre-existing triggers verbatim (F04), then verify
        # definition equality.
        for _name, sql in host_triggers:
            dbapi.execute(sql)
            restored = dbapi.execute(
                "SELECT sql FROM sqlite_master WHERE type='trigger' AND name=?",
                (_name,),
            ).fetchone()[0]
            if _norm(restored) != _norm(sql):
                raise RuntimeError(
                    f"[rev_003 F04] Restored trigger {_name} on {table} does not "
                    "match the captured definition."
                )

        _verify_rebuilt(dbapi)

    _nine_step_fk_unit(_unit)


# ---------------------------------------------------------------------------
# Downgrade support: pre-flight, capture, F04 scans, postconditions
# ---------------------------------------------------------------------------

def _assert_fk_clean(bind, stage: str) -> None:
    violations = bind.execute(sa.text("PRAGMA foreign_key_check")).fetchall()
    if violations:
        report = "; ".join(
            f"table={v[0]}, rowid={v[1]}, parent={v[2]}, parent_rowid={v[3]}" for v in violations
        )
        raise RuntimeError(
            f"[rev_003 downgrade {stage}] Pre-flight PRAGMA foreign_key_check found "
            f"violations; the downgrade refuses to start (fail-closed). "
            f"Violations: {report}"
        )


def _capture_preexisting_objects(bind) -> Tuple[List[Tuple[str, str]], List[Tuple[str, str]]]:
    """Capture pre-existing (non-rev_003) triggers and views (F04 Phase 0)."""
    triggers: List[Tuple[str, str]] = []
    views: List[Tuple[str, str]] = []
    rows = bind.execute(
        sa.text(
            "SELECT type, name, sql FROM sqlite_master "
            "WHERE type IN ('trigger', 'view') AND sql IS NOT NULL ORDER BY name"
        )
    ).fetchall()
    for otype, name, sql in rows:
        if otype == 'trigger' and name in TRIGGER_NAMES:
            continue  # rev_003 artifact; dropped in Phase 1, never restored
        if otype == 'trigger':
            triggers.append((name, sql))
        else:
            views.append((name, sql))
    return triggers, views


def _f04_reference_scan(bind, triggers, views) -> None:
    """Safe refusal BEFORE any destructive step (F04): a pre-existing trigger or
    view referencing a removed column or a removed table aborts the downgrade."""
    import re
    pattern = re.compile(
        r"\b(extension_count|payload_digest|client_observed_at|data_origin|"
        r"consumed_at|consumed|settlement_receipts|adaptive_clock_state)\b"
    )
    for otype, objs in (("trigger", triggers), ("view", views)):
        for name, sql in objs:
            hit = pattern.search(sql)
            if hit:
                raise RuntimeError(
                    f"[rev_003 F04] Pre-existing {otype} '{name}' references "
                    f"'{hit.group(1)}', which the downgrade removes. Safe refusal: "
                    "the downgrade aborts before any destructive step; the object "
                    "must be migrated or dropped by its owner first."
                )


def _probe_views(bind, views) -> None:
    """Validity probe for restored/kept views (F04): LIMIT 0 execution."""
    for name, _sql in views:
        try:
            bind.execute(sa.text(f"SELECT * FROM {name} LIMIT 0")).fetchall()
        except Exception as e:
            raise RuntimeError(
                f"[rev_003 F04] Validity probe failed for view '{name}' after "
                f"reconstruction: {e}"
            )


def _downgrade_guard_conditions(bind) -> None:
    """Registered destructive-downgrade conditions (centralized registry mirrored
    here so the migration is independently sufficient)."""
    for label, sql in DOWNGRADE_GUARD_CONDITIONS:
        table = sql.split("FROM ", 1)[1].split(" ", 1)[0]
        if not _table_exists(bind, table):
            continue
        n = bind.execute(sa.text(sql)).scalar() or 0
        if n > 0:
            raise RuntimeError(
                f"[rev_003 downgrade guard] Refusing destructive downgrade: {label} "
                f"applies to {n} row(s). Non-default data would be lost; restore or "
                "export it first (centralized guard: guard.py enforces the same "
                "conditions at the environment level)."
            )


# ---------------------------------------------------------------------------
# Upgrade
# ---------------------------------------------------------------------------

def upgrade() -> None:
    bind = op.get_bind()

    def _ensure(otype: str, name: str, ddl: str) -> None:
        state = _classify_object(bind, otype, name, ddl)
        if state == CLASS_OK:
            return
        if state == CLASS_INCOMPATIBLE:
            raise RuntimeError(
                f"[rev_003 upgrade] Existing {otype} '{name}' has an incompatible "
                "definition; refusing to continue (introspection-based idempotency)."
            )
        op.execute(sa.text(ddl))

    # Step A: composite-FK parent index BEFORE the receipts table.
    _ensure('index', 'uq_evidence_id_tx', DDL_IDX_UQ_EVIDENCE_ID_TX)

    # Step B: adaptive_clock_state (empty; no initialization under G0).
    _ensure('table', 'adaptive_clock_state', DDL_ADAPTIVE_CLOCK_STATE)

    # Step C: settlement_receipts (child of transactions + evidence_transactions).
    _ensure('table', 'settlement_receipts', DDL_SETTLEMENT_RECEIPTS)

    # Step D: the six added columns (with table-rebuild fallback if this SQLite
    # build rejects CHECK-bearing ADD COLUMN).
    for table, specs in ADDED_COLUMNS.items():
        for name, add_ddl, expected in specs:
            state = _classify_column(bind, table, name, expected)
            if state == CLASS_OK:
                continue
            if state == CLASS_INCOMPATIBLE:
                raise RuntimeError(
                    f"[rev_003 upgrade] Column {table}.{name} exists with an "
                    "incompatible definition; refusing to continue."
                )
            try:
                op.execute(sa.text(f"ALTER TABLE {table} ADD COLUMN {add_ddl}"))
            except sa_exc.OperationalError:
                # Fallback: rebuild the host table to its rev_003 shape as one
                # atomic nine-step unit (ADD COLUMN unsupported on this build).
                # autocommit_block commits the preceding upgrade work (a defined
                # S2-recoverable state) and lets the pragma discipline run.
                with op.get_context().autocommit_block():
                    fallback_expected = dict(REV002_COLUMNS[table])
                    fallback_expected.update(
                        {n: t for n, _, t in ADDED_COLUMNS[table]}
                    )
                    _rebuild_table(
                        table, REV003_SHAPE_DDL[table], REV002_COPY_COLUMNS[table],
                        fallback_expected,
                    )
            # Verify the result regardless of path.
            if _classify_column(bind, table, name, expected) != CLASS_OK:
                raise RuntimeError(
                    f"[rev_003 upgrade] Column {table}.{name} did not reach the "
                    "expected definition."
                )

    # Step E: remaining rev_003 indexes.
    _ensure('index', 'uq_stepup_single_consumable', DDL_IDX_UQ_STEPUP_SINGLE_CONSUMABLE)
    _ensure('index', 'idx_adaptive_cycles_open', DDL_IDX_ADAPTIVE_CYCLES_OPEN)
    _ensure('index', 'idx_evidence_cycle_status', DDL_IDX_EVIDENCE_CYCLE_STATUS)

    # Step F: the ten registered triggers.
    for name, ddl in TRIGGER_REGISTRY:
        _ensure('trigger', name, ddl)

    _upgrade_postconditions(bind)


def _classify_column(bind, table: str, name: str, expected: Tuple[str, int, Optional[str]]) -> str:
    live = _column_defs(bind, table)
    if name not in live:
        return CLASS_ABSENT
    return CLASS_OK if live[name] == expected else CLASS_INCOMPATIBLE


def _upgrade_postconditions(bind) -> None:
    """All postconditions verified before the Alembic revision may advance (F02)."""
    failures: List[str] = []

    if _classify_object(bind, 'table', 'settlement_receipts', DDL_SETTLEMENT_RECEIPTS) != CLASS_OK:
        failures.append("settlement_receipts definition")
    if _classify_object(bind, 'table', 'adaptive_clock_state', DDL_ADAPTIVE_CLOCK_STATE) != CLASS_OK:
        failures.append("adaptive_clock_state definition")
    for table, specs in ADDED_COLUMNS.items():
        for name, _, expected in specs:
            if _classify_column(bind, table, name, expected) != CLASS_OK:
                failures.append(f"{table}.{name} definition")
    for name, ddl in REV003_INDEXES.items():
        if _classify_object(bind, 'index', name, ddl) != CLASS_OK:
            failures.append(f"index {name} definition")
    for name, ddl in TRIGGER_REGISTRY:
        if _classify_object(bind, 'trigger', name, ddl) != CLASS_OK:
            failures.append(f"trigger {name} definition")

    violations = bind.execute(sa.text("PRAGMA foreign_key_check")).fetchall()
    if violations:
        failures.append(
            "foreign_key_check violations: "
            + "; ".join(str(v) for v in violations)
        )

    if failures:
        raise RuntimeError(
            "[rev_003 upgrade] Postcondition verification failed; the Alembic "
            "revision does not advance: " + "; ".join(failures)
        )


# ---------------------------------------------------------------------------
# Downgrade (6 phases; A1/A2 atomicity + recovery boundaries)
# ---------------------------------------------------------------------------

def downgrade() -> None:
    # The whole downgrade body runs inside one autocommit_block: the block
    # unconditionally commits the enclosing migration transaction (nothing has
    # been done yet in this revision), the pragma discipline then manages its
    # own explicit BEGIN/COMMIT per atomic rebuild unit, and on block exit
    # alembic's tracked transaction is re-opened so the version-stamp update
    # commits with the per-migration transaction (grounded against the alembic
    # 1.20.1 runtime: HeadMaintainer.update_to_step runs after the migration
    # function, inside that transaction).
    with op.get_context().autocommit_block():
        bind = op.get_bind()

        # ---- Phase 0: pre-flight + capture (before anything destructive) ----
        _assert_fk_clean(bind, "Phase 0 pre-flight")
        preexisting_triggers, preexisting_views = _capture_preexisting_objects(bind)
        _f04_reference_scan(bind, preexisting_triggers, preexisting_views)

        # ---- Phase 1: drop the ten rev_003 triggers ----
        for name, _ddl in TRIGGER_REGISTRY:
            if _object_sql(bind, 'trigger', name) is not None:
                op.execute(sa.text(f"DROP TRIGGER {name}"))

        # ---- Phase 2: drop rev_003-only objects (guard conditions first) ----
        _downgrade_guard_conditions(bind)
        if _table_exists(bind, 'settlement_receipts'):
            op.execute(sa.text("DROP TABLE settlement_receipts"))
        if _object_sql(bind, 'index', 'uq_evidence_id_tx') is not None:
            op.execute(sa.text("DROP INDEX uq_evidence_id_tx"))
        if _table_exists(bind, 'adaptive_clock_state'):
            op.execute(sa.text("DROP TABLE adaptive_clock_state"))

        # ---- Phase 3: drop the remaining rev_003 indexes before host rebuilds ----
        for name in ('uq_stepup_single_consumable', 'idx_adaptive_cycles_open',
                     'idx_evidence_cycle_status'):
            if _object_sql(bind, 'index', name) is not None:
                op.execute(sa.text(f"DROP INDEX {name}"))

        # ---- Phase 4: per-table atomic rebuild units (nine-step discipline) ----
        # FK child-before-parent rebuild order; each unit re-derives its own state.
        for table in REBUILD_INVENTORY:
            shape = _classify_table_shape(bind, table)
            if shape == SHAPE_REV002:
                continue  # already rebuilt (idempotent resume)
            if shape == CLASS_INCOMPATIBLE:
                raise RuntimeError(
                    f"[rev_003 downgrade Phase 4] Table '{table}' matches neither the "
                    "rev_002 nor the rev_003 expected shape; refusing with structured "
                    "state report."
                )
            _rebuild_table(
                table, DDL_REV002_SHAPE[table], REV002_COPY_COLUMNS[table],
                REV002_COLUMNS[table],
            )

        # ---- Phase 5: final FK discipline + postconditions ----
        dbapi = _get_dbapi()
        if dbapi.in_transaction:
            raise RuntimeError("[rev_003 downgrade Phase 5] Unexpected active transaction.")
        dbapi.execute("PRAGMA foreign_keys=ON")
        if dbapi.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
            raise RuntimeError(
                "[rev_003 downgrade Phase 5] PRAGMA foreign_keys did not return 1; "
                "aborting before the final integrity check (A2 step-8 rule)."
            )
        violations = dbapi.execute("PRAGMA foreign_key_check").fetchall()
        if violations:
            report = "; ".join(
                f"table={v[0]}, rowid={v[1]}, parent={v[2]}, parent_rowid={v[3]}" for v in violations
            )
            raise RuntimeError(
                "[rev_003 downgrade Phase 5] Database-wide PRAGMA foreign_key_check "
                "FAILED. The downgrade stops; the Alembic version remains rev_003; "
                "recovery is restoration from backup. Violations: " + report
            )

        _downgrade_postconditions(bind, preexisting_triggers, preexisting_views)


DDL_REV002_SHAPE: Dict[str, str] = {
    'transactions': DDL_REV002_TRANSACTIONS,
    'step_up_challenges': DDL_REV002_STEP_UP_CHALLENGES,
    'adaptive_cycles': DDL_REV002_ADAPTIVE_CYCLES,
    'evidence_transactions': DDL_REV002_EVIDENCE_TRANSACTIONS,
}


def _downgrade_postconditions(bind, preexisting_triggers, preexisting_views) -> None:
    failures: List[str] = []

    for table in REBUILD_INVENTORY:
        shape = _classify_table_shape(bind, table)
        if shape != SHAPE_REV002:
            failures.append(f"{table} shape is {shape}, expected {SHAPE_REV002}")

    for obj in ('settlement_receipts', 'adaptive_clock_state'):
        if _table_exists(bind, obj):
            failures.append(f"{obj} still present")
    for name in REV003_INDEXES:
        if _object_sql(bind, 'index', name) is not None:
            failures.append(f"index {name} still present")
    for name, _ in TRIGGER_REGISTRY:
        if _object_sql(bind, 'trigger', name) is not None:
            failures.append(f"trigger {name} still present")
    for table, specs in ADDED_COLUMNS.items():
        for name, _, _expected in specs:
            if name in _column_defs(bind, table):
                failures.append(f"column {table}.{name} still present")

    # Pre-existing (non-rev_003) triggers: kept ones and restored ones must all
    # match their captured definitions (F04 normalized definition equality).
    for name, sql in preexisting_triggers:
        stored = _object_sql(bind, 'trigger', name)
        if stored is None:
            failures.append(f"pre-existing trigger {name} missing after downgrade")
        elif _norm(stored) != _norm(sql):
            failures.append(f"pre-existing trigger {name} definition changed")

    # Restored/kept views: definition + validity probe (F04).
    _probe_views(bind, preexisting_views)

    if failures:
        raise RuntimeError(
            "[rev_003 downgrade] Postcondition verification failed: "
            + "; ".join(failures)
        )
