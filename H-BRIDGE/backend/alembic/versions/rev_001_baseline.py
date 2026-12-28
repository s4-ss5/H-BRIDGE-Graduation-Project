"""rev_001_baseline

Revision ID: rev_001_baseline
Revises: 
Create Date: 2026-11-17 22:30:00.000000

Baseline migration establishing the initial 20-table H-BRIDGE schema.
Implements the dual-path rule:
1. On existing database: validates 20-table schema fingerprint and stamps revision without alteration.
2. On fresh database: bootstraps the 20 baseline tables from model metadata.
Zero adaptive tables are created in Phase 0B.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'rev_001_baseline'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

EXPECTED_BASELINE_TABLES = [
    'users',
    'sessions',
    'device_static_profiles',
    'profile_update_ledger',
    'security_events',
    'step_up_challenges',
    'accounts',
    'beneficiaries',
    'enrollment_challenges',
    'devices',
    'bhs_profiles',
    'behavior_profiles',
    'transactions',
    'device_credentials',
    'device_profiles',
    'device_telemetry_baselines',
    'account_ledgers',
    'transaction_challenges',
    'indicator_records',
    'verification_attempts'
]


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = set(inspector.get_table_names())

    # Exclude alembic_version if it already exists
    existing_clean = existing_tables - {'alembic_version'}

    if len(existing_clean) > 0:
        # Path 1: Existing database verification
        missing = set(EXPECTED_BASELINE_TABLES) - existing_clean
        if missing:
            raise RuntimeError(
                f"[Alembic rev_001_baseline Error] Existing database missing expected baseline tables: {missing}"
            )

        # Invariant check: zero adaptive tables must exist
        adaptive_keywords = ['adaptive', 'quarantine', 'shadow', 'evidence', 'decay', 'drift']
        found_adaptive = [
            t for t in existing_clean if any(k in t.lower() for k in adaptive_keywords)
        ]
        if found_adaptive:
            raise RuntimeError(
                f"[Alembic rev_001_baseline Error] Unauthorized adaptive tables found in baseline: {found_adaptive}"
            )

        # Baseline verified: stamp without altering tables
        print("[Alembic rev_001_baseline] Validated 20 baseline tables in existing database. Baseline stamped.")
    else:
        # Path 2: Fresh database bootstrap
        print("[Alembic rev_001_baseline] Empty database detected. Bootstrapping 20 baseline tables...")
        import app.models  # Registers all 20 models with Base.metadata
        from app.database.session import Base
        baseline_tables = [Base.metadata.tables[t] for t in EXPECTED_BASELINE_TABLES if t in Base.metadata.tables]
        Base.metadata.create_all(bind=bind, tables=baseline_tables)

        # Re-inspect to confirm bootstrap accuracy
        inspector = sa.inspect(bind)
        created_tables = set(inspector.get_table_names()) - {'alembic_version'}
        missing = set(EXPECTED_BASELINE_TABLES) - created_tables
        if missing:
            raise RuntimeError(
                f"[Alembic rev_001_baseline Error] Fresh bootstrap failed to create tables: {missing}"
            )
        print(f"[Alembic rev_001_baseline] Successfully bootstrapped {len(created_tables)} baseline tables.")


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = set(inspector.get_table_names())
    # Safe downgrade: do not drop existing data in baseline
    print("[Alembic rev_001_baseline] Downgrade invoked. Baseline schema preserved.")
