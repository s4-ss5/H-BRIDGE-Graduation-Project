"""
adaptive.py
SQLAlchemy models for the 9 Phase 1 Adaptive Subsystem tables.
Governing Specifications: Master Plan v1.4.5 §5, ADR-002, ADR-003, ADR-004, ADR-010, ADR-014, ADR-016.

Tables:
1. adaptive_cycles: 21-day evidence collection & 72-hour maturation windows.
2. adaptive_profiles: 27 raw feature moments & regularized inference projections.
3. evidence_transactions: Non-destructive ledger of high-trust evidence.
4. adaptive_proposals: Candidate accumulators with maker-checker governance.
5. proposal_approvals: Dual-control cryptographic review audit ledger.
6. profile_activation_intents: Durable activation intents with external CAS coordination.
7. reconciliation_lease: Singleton distributed lease on SQLite WAL.
8. quarantine_records: Modality-scoped behavioral quarantine.
9. outbox_events: Worker event outbox with monotonic fencing tokens.
"""

from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Boolean, Float, Text, DateTime,
    ForeignKey, ForeignKeyConstraint, UniqueConstraint, BigInteger, Index,
    CheckConstraint, text
)
from sqlalchemy.orm import relationship

from app.database.session import Base


class AdaptiveCycle(Base):
    __tablename__ = "adaptive_cycles"

    id = Column(String(36), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    device_identifier = Column(String(64), nullable=False)
    cycle_number = Column(Integer, nullable=False)
    status = Column(String(20), nullable=False, default="COLLECTING")  # COLLECTING, MATURING, EVALUATED, ABORTED
    started_at = Column(DateTime, nullable=False)
    closes_at = Column(DateTime, nullable=False)
    maturation_due_at = Column(DateTime, nullable=False)
    sample_count = Column(Integer, nullable=False, default=0)
    tier_2a_count = Column(Integer, nullable=False, default=0)
    tier_2b_count = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint("user_id", "device_identifier", "cycle_number", name="uq_user_dev_cycle"),
        ForeignKeyConstraint(
            ["user_id", "device_identifier"],
            ["devices.user_id", "devices.device_identifier"],
            name="fk_cycles_user_device",
            ondelete="RESTRICT"
        ),
    )


class AdaptiveProfile(Base):
    __tablename__ = "adaptive_profiles"

    id = Column(String(36), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    device_identifier = Column(String(64), nullable=False)
    version = Column(Integer, nullable=False)
    status = Column(String(20), nullable=False, default="INACTIVE")  # ACTIVE, INACTIVE, SUPERSEDED, QUARANTINED
    raw_feature_means_json = Column(Text, nullable=False)      # 27 raw feature means (21 BHS + 6 BDS)
    raw_feature_m2_json = Column(Text, nullable=False)         # 27 raw second central moments (M2_w)
    raw_feature_w_json = Column(Text, nullable=False)          # 27 sum of weights (W_i)
    raw_feature_w2_json = Column(Text, nullable=False)         # 27 sum of squared weights (W2_i)
    inference_variance_json = Column(Text, nullable=False)     # 27 regularized inference variances
    effective_sample_count = Column(Integer, nullable=False, default=30)
    parent_version_id = Column(String(36), ForeignKey("adaptive_profiles.id", ondelete="SET NULL"), nullable=True)
    profile_signature = Column(String(128), nullable=False)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    activated_at = Column(DateTime, nullable=True)

    __table_args__ = (
        UniqueConstraint("user_id", "device_identifier", "version", name="uq_user_dev_ver"),
        ForeignKeyConstraint(
            ["user_id", "device_identifier"],
            ["devices.user_id", "devices.device_identifier"],
            name="fk_profiles_user_device",
            ondelete="RESTRICT"
        ),
        # Partial unique index: only 1 active profile allowed per (user_id, device_identifier)
        Index(
            "idx_adaptive_profiles_active",
            "user_id", "device_identifier",
            unique=True,
            sqlite_where=text("status = 'ACTIVE'")
        ),
    )


class EvidenceTransaction(Base):
    __tablename__ = "evidence_transactions"

    id = Column(String(36), primary_key=True)
    cycle_id = Column(String(36), ForeignKey("adaptive_cycles.id", ondelete="CASCADE"), nullable=False)
    transaction_id = Column(Integer, ForeignKey("transactions.id", ondelete="RESTRICT"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    device_identifier = Column(String(64), nullable=False)
    raw_features_json = Column(Text, nullable=False)           # 27 observed raw features
    evidence_tier = Column(String(20), nullable=False)         # TIER_2A_STEP_UP, TIER_2B_PASSIVE
    status = Column(String(20), nullable=False, default="COLLECTING")  # COLLECTING, MATURING, ELIGIBLE, EXCLUDED, DISPUTED
    # Superseded historical codes (never written by active paths, readable for
    # historical decoding only): STEP_UP_FAILED, STEP_UP_EXPIRED,
    # STEP_UP_ABANDONED, FRAUD_DISPUTED. Active register (recorded from the
    # consolidated review; centralized in app/models/vocabulary.py): the
    # ORIGIN_* codes + ROLLED_OVER.
    exclusion_reason_code = Column(String(40), nullable=True)
    observed_at = Column(DateTime, nullable=False)
    is_step_up_verified = Column(Boolean, nullable=False, default=False)

    __table_args__ = (
        UniqueConstraint("transaction_id", name="uq_evidence_tx"),
        ForeignKeyConstraint(
            ["user_id", "device_identifier"],
            ["devices.user_id", "devices.device_identifier"],
            name="fk_evidence_user_device",
            ondelete="RESTRICT"
        ),
    )


class AdaptiveProposal(Base):
    __tablename__ = "adaptive_proposals"

    id = Column(String(36), primary_key=True)
    cycle_id = Column(String(36), ForeignKey("adaptive_cycles.id", ondelete="RESTRICT"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    device_identifier = Column(String(64), nullable=False)
    base_profile_id = Column(String(36), ForeignKey("adaptive_profiles.id", ondelete="RESTRICT"), nullable=False)
    candidate_profile_id = Column(String(36), ForeignKey("adaptive_profiles.id", ondelete="RESTRICT"), nullable=False)
    status = Column(String(20), nullable=False, default="PENDING_APPROVAL")  # PENDING_APPROVAL, APPROVED, REJECTED, EXPIRED
    d_rms_displacement = Column(Float, nullable=False)
    d_lifetime_displacement = Column(Float, nullable=False)
    holdout_frr = Column(Float, nullable=False)
    fencing_token = Column(BigInteger, nullable=False, default=0)
    maker_user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    maker_signature = Column(String(128), nullable=False)
    checker_user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=True)
    checker_signature = Column(String(128), nullable=True)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    reviewed_at = Column(DateTime, nullable=True)

    __table_args__ = (
        ForeignKeyConstraint(
            ["user_id", "device_identifier"],
            ["devices.user_id", "devices.device_identifier"],
            name="fk_proposals_user_device",
            ondelete="RESTRICT"
        ),
    )


class ProposalApproval(Base):
    __tablename__ = "proposal_approvals"

    id = Column(String(36), primary_key=True)
    proposal_id = Column(String(36), ForeignKey("adaptive_proposals.id", ondelete="CASCADE"), nullable=False)
    checker_user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    decision = Column(String(20), nullable=False)  # APPROVED, REJECTED
    reviewer_role = Column(String(40), nullable=False)
    canonical_payload_hash = Column(String(64), nullable=False)
    signature = Column(String(128), nullable=False)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint("proposal_id", "checker_user_id", name="uq_proposal_approval"),
    )


class ProfileActivationIntent(Base):
    __tablename__ = "profile_activation_intents"

    activation_id = Column(String(36), primary_key=True)
    proposal_id = Column(String(36), ForeignKey("adaptive_proposals.id", ondelete="RESTRICT"), nullable=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    device_identifier = Column(String(64), nullable=False)
    candidate_version = Column(Integer, nullable=False)
    candidate_version_hash = Column(String(64), nullable=False)
    status = Column(String(30), nullable=False, default="PREPARED")  # PREPARED, COMMITTED_EXTERNAL_CAS, SUPERSEDED, ACTIVE, ABORTED, FINALIZED
    fencing_token = Column(BigInteger, nullable=False, default=0)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    committed_at = Column(DateTime, nullable=True)

    __table_args__ = (
        ForeignKeyConstraint(
            ["user_id", "device_identifier"],
            ["devices.user_id", "devices.device_identifier"],
            name="fk_intents_user_device",
            ondelete="RESTRICT"
        ),
    )


class ReconciliationLease(Base):
    __tablename__ = "reconciliation_lease"

    lease_name = Column(String(64), primary_key=True)
    holder_instance_id = Column(String(64), nullable=False)
    fencing_token = Column(BigInteger, nullable=False, default=1)
    lease_acquired_at = Column(DateTime, nullable=False)
    lease_expires_at = Column(DateTime, nullable=False)


class QuarantineRecord(Base):
    __tablename__ = "quarantine_records"

    id = Column(String(36), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    device_identifier = Column(String(64), nullable=False)
    scope = Column(String(20), nullable=False)  # BHS_ONLY, BDS_ONLY, FULL
    reason = Column(String(255), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    enacted_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    cleared_at = Column(DateTime, nullable=True)
    cleared_by = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=True)

    __table_args__ = (
        ForeignKeyConstraint(
            ["user_id", "device_identifier"],
            ["devices.user_id", "devices.device_identifier"],
            name="fk_quarantine_user_device",
            ondelete="RESTRICT"
        ),
    )


class OutboxEvent(Base):
    __tablename__ = "outbox_events"

    id = Column(String(36), primary_key=True)
    event_type = Column(String(64), nullable=False)
    payload_json = Column(Text, nullable=False)
    status = Column(String(20), nullable=False, default="PENDING")  # PENDING, CLAIMED, PROCESSED, FAILED
    fencing_token = Column(BigInteger, nullable=False, default=0)
    claimed_by_instance_id = Column(String(64), nullable=True)
    claimed_at = Column(DateTime, nullable=True)
    retry_count = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    processed_at = Column(DateTime, nullable=True)
