import os
import sys
from pathlib import Path
from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool
from alembic import context

# Ensure backend directory is in sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
# Make the migration-environment guard importable (work package T3)
sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.database.session import Base
from app.models import (
    User, UserSession,
    Account, Beneficiary, AccountLedger,
    Transaction, TransactionChallenge, EnrollmentChallenge, Device,
    DeviceCredential, DeviceProfile, IndicatorRecord,
    DeviceTelemetryBaseline, DeviceStaticProfile, ProfileUpdateLedger,
    VerificationAttempt, BHSProfile,
    BehaviorProfile, SecurityEvent, StepUpChallenge,
    AdaptiveCycle, AdaptiveProfile, EvidenceTransaction, AdaptiveProposal,
    ProposalApproval, ProfileActivationIntent, ReconciliationLease,
    QuarantineRecord, OutboxEvent,
    SettlementReceipt, AdaptiveClockState
)

import guard

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

def get_url():
    db_env = os.getenv("DATABASE_URL")
    if db_env:
        return db_env
    cfg_url = config.get_main_option("sqlalchemy.url")
    if cfg_url and not cfg_url.startswith("driver:"):
        return cfg_url
    db_file = BASE_DIR / "data" / "hbridge_bank.db"
    return f"sqlite:///{db_file}"


def run_migrations_offline() -> None:
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    # Environment-level guard (offline downgrade refusal etc.), before any
    # migration function runs.
    guard.enforce(context)

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    configuration = config.get_section(config.config_ini_section, {})
    configuration["sqlalchemy.url"] = get_url()

    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata
        )

        # Environment-level guard (offline downgrade refusal, registered
        # destructive-downgrade conditions), before any migration function runs.
        guard.enforce(context)

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
