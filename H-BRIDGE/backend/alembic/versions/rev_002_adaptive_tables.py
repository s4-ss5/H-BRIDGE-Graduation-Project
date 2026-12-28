"""rev_002_adaptive_tables

Revision ID: rev_002_adaptive_tables
Revises: rev_001_baseline
Create Date: 2026-11-17 23:05:00.000000

Phase 1 Migration: Adaptive Relational Schema and Authorization Foundation.
Creates the 9 adaptive subsystem tables:
1. adaptive_cycles
2. adaptive_profiles (with partial unique index on status='ACTIVE')
3. evidence_transactions
4. adaptive_proposals
5. proposal_approvals
6. profile_activation_intents
7. reconciliation_lease
8. quarantine_records
9. outbox_events

Enforces:
- Composite foreign keys (user_id, device_identifier) referencing devices(user_id, device_identifier).
- Partial unique index allowing only 1 active profile per user-device pair.
- Monotonic fencing tokens on adaptive_proposals, profile_activation_intents, reconciliation_lease, outbox_events.
- Strict non-destructive downgrade guard (protects production evidence).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'rev_002_adaptive_tables'
down_revision: Union[str, None] = 'rev_001_baseline'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ADAPTIVE_TABLES = [
    'outbox_events',
    'quarantine_records',
    'reconciliation_lease',
    'profile_activation_intents',
    'proposal_approvals',
    'adaptive_proposals',
    'evidence_transactions',
    'adaptive_profiles',
    'adaptive_cycles',
]


def upgrade() -> None:
    bind = op.get_bind()
    
    # 0. Ensure unique composite index on devices(user_id, device_identifier) to back composite foreign keys
    op.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_devices_user_id_identifier ON devices (user_id, device_identifier);")

    # 1. adaptive_cycles
    op.create_table(
        'adaptive_cycles',
        sa.Column('id', sa.String(length=36), primary_key=True, nullable=False),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('device_identifier', sa.String(length=64), nullable=False),
        sa.Column('cycle_number', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(length=20), server_default='COLLECTING', nullable=False),
        sa.Column('started_at', sa.DateTime(), nullable=False),
        sa.Column('closes_at', sa.DateTime(), nullable=False),
        sa.Column('maturation_due_at', sa.DateTime(), nullable=False),
        sa.Column('sample_count', sa.Integer(), server_default='0', nullable=False),
        sa.Column('tier_2a_count', sa.Integer(), server_default='0', nullable=False),
        sa.Column('tier_2b_count', sa.Integer(), server_default='0', nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.UniqueConstraint('user_id', 'device_identifier', 'cycle_number', name='uq_user_dev_cycle'),
        sa.ForeignKeyConstraint(
            ['user_id', 'device_identifier'],
            ['devices.user_id', 'devices.device_identifier'],
            name='fk_cycles_user_device',
            ondelete='RESTRICT'
        )
    )

    # 2. adaptive_profiles
    op.create_table(
        'adaptive_profiles',
        sa.Column('id', sa.String(length=36), primary_key=True, nullable=False),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('device_identifier', sa.String(length=64), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(length=20), server_default='INACTIVE', nullable=False),
        sa.Column('raw_feature_means_json', sa.Text(), nullable=False),
        sa.Column('raw_feature_m2_json', sa.Text(), nullable=False),
        sa.Column('raw_feature_w_json', sa.Text(), nullable=False),
        sa.Column('raw_feature_w2_json', sa.Text(), nullable=False),
        sa.Column('inference_variance_json', sa.Text(), nullable=False),
        sa.Column('effective_sample_count', sa.Integer(), server_default='30', nullable=False),
        sa.Column('parent_version_id', sa.String(length=36), sa.ForeignKey('adaptive_profiles.id', ondelete='SET NULL'), nullable=True),
        sa.Column('profile_signature', sa.String(length=128), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('activated_at', sa.DateTime(), nullable=True),
        sa.UniqueConstraint('user_id', 'device_identifier', 'version', name='uq_user_dev_ver'),
        sa.ForeignKeyConstraint(
            ['user_id', 'device_identifier'],
            ['devices.user_id', 'devices.device_identifier'],
            name='fk_profiles_user_device',
            ondelete='RESTRICT'
        )
    )

    # Partial unique index for active profile constraint (ADR-004)
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_adaptive_profiles_active "
        "ON adaptive_profiles (user_id, device_identifier) WHERE status = 'ACTIVE';"
    )

    # 3. evidence_transactions
    op.create_table(
        'evidence_transactions',
        sa.Column('id', sa.String(length=36), primary_key=True, nullable=False),
        sa.Column('cycle_id', sa.String(length=36), sa.ForeignKey('adaptive_cycles.id', ondelete='CASCADE'), nullable=False),
        sa.Column('transaction_id', sa.Integer(), sa.ForeignKey('transactions.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('device_identifier', sa.String(length=64), nullable=False),
        sa.Column('raw_features_json', sa.Text(), nullable=False),
        sa.Column('evidence_tier', sa.String(length=20), nullable=False),
        sa.Column('status', sa.String(length=20), server_default='COLLECTING', nullable=False),
        sa.Column('exclusion_reason_code', sa.String(length=40), nullable=True),
        sa.Column('observed_at', sa.DateTime(), nullable=False),
        sa.Column('is_step_up_verified', sa.Boolean(), server_default=sa.text('0'), nullable=False),
        sa.UniqueConstraint('transaction_id', name='uq_evidence_tx'),
        sa.ForeignKeyConstraint(
            ['user_id', 'device_identifier'],
            ['devices.user_id', 'devices.device_identifier'],
            name='fk_evidence_user_device',
            ondelete='RESTRICT'
        )
    )

    # 4. adaptive_proposals
    op.create_table(
        'adaptive_proposals',
        sa.Column('id', sa.String(length=36), primary_key=True, nullable=False),
        sa.Column('cycle_id', sa.String(length=36), sa.ForeignKey('adaptive_cycles.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('device_identifier', sa.String(length=64), nullable=False),
        sa.Column('base_profile_id', sa.String(length=36), sa.ForeignKey('adaptive_profiles.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('candidate_profile_id', sa.String(length=36), sa.ForeignKey('adaptive_profiles.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('status', sa.String(length=20), server_default='PENDING_APPROVAL', nullable=False),
        sa.Column('d_rms_displacement', sa.Float(), nullable=False),
        sa.Column('d_lifetime_displacement', sa.Float(), nullable=False),
        sa.Column('holdout_frr', sa.Float(), nullable=False),
        sa.Column('fencing_token', sa.BigInteger(), server_default='0', nullable=False),
        sa.Column('maker_user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('maker_signature', sa.String(length=128), nullable=False),
        sa.Column('checker_user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='RESTRICT'), nullable=True),
        sa.Column('checker_signature', sa.String(length=128), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('reviewed_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(
            ['user_id', 'device_identifier'],
            ['devices.user_id', 'devices.device_identifier'],
            name='fk_proposals_user_device',
            ondelete='RESTRICT'
        )
    )

    # 5. proposal_approvals
    op.create_table(
        'proposal_approvals',
        sa.Column('id', sa.String(length=36), primary_key=True, nullable=False),
        sa.Column('proposal_id', sa.String(length=36), sa.ForeignKey('adaptive_proposals.id', ondelete='CASCADE'), nullable=False),
        sa.Column('checker_user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('decision', sa.String(length=20), nullable=False),
        sa.Column('reviewer_role', sa.String(length=40), nullable=False),
        sa.Column('canonical_payload_hash', sa.String(length=64), nullable=False),
        sa.Column('signature', sa.String(length=128), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.UniqueConstraint('proposal_id', 'checker_user_id', name='uq_proposal_approval')
    )

    # 6. profile_activation_intents
    op.create_table(
        'profile_activation_intents',
        sa.Column('activation_id', sa.String(length=36), primary_key=True, nullable=False),
        sa.Column('proposal_id', sa.String(length=36), sa.ForeignKey('adaptive_proposals.id', ondelete='RESTRICT'), nullable=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('device_identifier', sa.String(length=64), nullable=False),
        sa.Column('candidate_version', sa.Integer(), nullable=False),
        sa.Column('candidate_version_hash', sa.String(length=64), nullable=False),
        sa.Column('status', sa.String(length=30), server_default='PREPARED', nullable=False),
        sa.Column('fencing_token', sa.BigInteger(), server_default='0', nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('committed_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(
            ['user_id', 'device_identifier'],
            ['devices.user_id', 'devices.device_identifier'],
            name='fk_intents_user_device',
            ondelete='RESTRICT'
        )
    )

    # 7. reconciliation_lease
    op.create_table(
        'reconciliation_lease',
        sa.Column('lease_name', sa.String(length=64), primary_key=True, nullable=False),
        sa.Column('holder_instance_id', sa.String(length=64), nullable=False),
        sa.Column('fencing_token', sa.BigInteger(), server_default='1', nullable=False),
        sa.Column('lease_acquired_at', sa.DateTime(), nullable=False),
        sa.Column('lease_expires_at', sa.DateTime(), nullable=False)
    )

    # 8. quarantine_records
    op.create_table(
        'quarantine_records',
        sa.Column('id', sa.String(length=36), primary_key=True, nullable=False),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('device_identifier', sa.String(length=64), nullable=False),
        sa.Column('scope', sa.String(length=20), nullable=False),
        sa.Column('reason', sa.String(length=255), nullable=False),
        sa.Column('is_active', sa.Boolean(), server_default=sa.text('1'), nullable=False),
        sa.Column('enacted_at', sa.DateTime(), nullable=False),
        sa.Column('cleared_at', sa.DateTime(), nullable=True),
        sa.Column('cleared_by', sa.Integer(), sa.ForeignKey('users.id', ondelete='RESTRICT'), nullable=True),
        sa.ForeignKeyConstraint(
            ['user_id', 'device_identifier'],
            ['devices.user_id', 'devices.device_identifier'],
            name='fk_quarantine_user_device',
            ondelete='RESTRICT'
        )
    )

    # 9. outbox_events
    op.create_table(
        'outbox_events',
        sa.Column('id', sa.String(length=36), primary_key=True, nullable=False),
        sa.Column('event_type', sa.String(length=64), nullable=False),
        sa.Column('payload_json', sa.Text(), nullable=False),
        sa.Column('status', sa.String(length=20), server_default='PENDING', nullable=False),
        sa.Column('fencing_token', sa.BigInteger(), server_default='0', nullable=False),
        sa.Column('claimed_by_instance_id', sa.String(length=64), nullable=True),
        sa.Column('claimed_at', sa.DateTime(), nullable=True),
        sa.Column('retry_count', sa.Integer(), server_default='0', nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('processed_at', sa.DateTime(), nullable=True)
    )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    # Non-destructive downgrade guard: if evidence_transactions has rows, refuse destructive drop
    if 'evidence_transactions' in tables:
        result = bind.execute(sa.text("SELECT count(*) FROM evidence_transactions")).scalar()
        if result and result > 0:
            raise RuntimeError(
                f"[Alembic rev_002 Downgrade Guard] Cannot downgrade: evidence_transactions contains {result} records. "
                "Destructive downgrade of production evidence is strictly prohibited by ADR-016."
            )

    # Safe drop in reverse order
    op.execute("DROP INDEX IF EXISTS idx_adaptive_profiles_active;")

    for table in ADAPTIVE_TABLES:
        if table in tables:
            op.drop_table(table)

    op.execute("DROP INDEX IF EXISTS uq_devices_user_id_identifier;")
