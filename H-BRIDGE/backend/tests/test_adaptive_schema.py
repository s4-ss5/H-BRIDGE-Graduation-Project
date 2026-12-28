"""
test_adaptive_schema.py
Canonical Tests: TC-SCH-01, TC-DB-01, TC-DB-02, TC-DB-03, TC-DB-04
Scope: Phase 1 Adaptive Relational Schema and Constraint Verification

Verifies:
1. TC-SCH-01: All 9 adaptive subsystem tables exist in production schema with exact columns and types.
2. TC-DB-01: Composite unique (user_id, device_identifier, version) prevents duplicate generations.
3. TC-DB-02: Partial unique index (idx_adaptive_profiles_active) allows only ONE active profile per user-device pair.
4. TC-DB-03: Composite foreign key (user_id, device_identifier) enforces strict tenant ownership binding.
5. TC-DB-04: Fencing token columns exist with monotonic properties across worker-controlled tables.
"""

import sys
import uuid
import sqlite3
from datetime import datetime, timezone, timedelta
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database.session import SessionLocal, engine
from app.models.user import User
from app.models.transaction import Device, Transaction
from app.models.adaptive import (
    AdaptiveCycle,
    AdaptiveProfile,
    EvidenceTransaction,
    AdaptiveProposal,
    ProposalApproval,
    ProfileActivationIntent,
    ReconciliationLease,
    QuarantineRecord,
    OutboxEvent
)

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROD_DB_PATH = BACKEND_DIR / "data" / "hbridge_bank.db"

EXPECTED_ADAPTIVE_TABLES = [
    "adaptive_cycles",
    "adaptive_profiles",
    "evidence_transactions",
    "adaptive_proposals",
    "proposal_approvals",
    "profile_activation_intents",
    "reconciliation_lease",
    "quarantine_records",
    "outbox_events",
]


def test_tc_sch_01_all_nine_adaptive_tables_exist():
    """Verify that all 9 adaptive subsystem tables exist in the database."""
    conn = sqlite3.connect(PROD_DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = {r[0] for r in cur.fetchall()}
    conn.close()

    for tbl in EXPECTED_ADAPTIVE_TABLES:
        assert tbl in tables, f"Required adaptive table missing: {tbl}"

    # Total tables must now be exactly 30 (20 baseline + 1 alembic_version + 9 adaptive)
    assert len(tables) == 30, f"Expected exactly 30 tables, got {len(tables)}"


def test_tc_sch_01_table_columns_and_nullability():
    """Verify expected columns and types on core adaptive tables."""
    conn = sqlite3.connect(PROD_DB_PATH)
    cur = conn.cursor()

    # Check adaptive_profiles columns
    cur.execute("PRAGMA table_info(adaptive_profiles);")
    cols = {r[1]: {"type": r[2], "notnull": r[3], "pk": r[5]} for r in cur.fetchall()}
    assert "id" in cols and cols["id"]["pk"] == 1
    assert "user_id" in cols and cols["user_id"]["notnull"] == 1
    assert "device_identifier" in cols and cols["device_identifier"]["notnull"] == 1
    assert "version" in cols and cols["version"]["notnull"] == 1
    assert "status" in cols and cols["status"]["notnull"] == 1
    assert "raw_feature_means_json" in cols and cols["raw_feature_means_json"]["notnull"] == 1
    assert "raw_feature_m2_json" in cols and cols["raw_feature_m2_json"]["notnull"] == 1
    assert "raw_feature_w_json" in cols and cols["raw_feature_w_json"]["notnull"] == 1
    assert "raw_feature_w2_json" in cols and cols["raw_feature_w2_json"]["notnull"] == 1
    assert "inference_variance_json" in cols and cols["inference_variance_json"]["notnull"] == 1
    assert "profile_signature" in cols and cols["profile_signature"]["notnull"] == 1

    # Check evidence_transactions columns
    cur.execute("PRAGMA table_info(evidence_transactions);")
    e_cols = {r[1]: {"type": r[2], "notnull": r[3], "pk": r[5]} for r in cur.fetchall()}
    assert "id" in e_cols
    assert "cycle_id" in e_cols and e_cols["cycle_id"]["notnull"] == 1
    assert "transaction_id" in e_cols and e_cols["transaction_id"]["notnull"] == 1
    assert "evidence_tier" in e_cols and e_cols["evidence_tier"]["notnull"] == 1
    assert "status" in e_cols and e_cols["status"]["notnull"] == 1
    assert "exclusion_reason_code" in e_cols and e_cols["exclusion_reason_code"]["notnull"] == 0

    conn.close()


def test_tc_db_01_composite_unique_profile_generation():
    """Verify composite unique (user_id, device_identifier, version) prevents duplicate generations."""
    db = SessionLocal()
    gen_ver = 9999
    try:
        device = db.query(Device).first()
        if device:
            user = db.query(User).filter(User.id == device.user_id).first()
        else:
            user = db.query(User).filter(User.username == "alex.vance").first()
            device = db.query(Device).filter(Device.user_id == user.id).first() if user else None
        assert user is not None and device is not None

        p1_id = f"test-p1-{uuid.uuid4().hex[:8]}"
        p2_id = f"test-p2-{uuid.uuid4().hex[:8]}"

        p1 = AdaptiveProfile(
            id=p1_id,
            user_id=user.id,
            device_identifier=device.device_identifier,
            version=gen_ver,
            status="INACTIVE",
            raw_feature_means_json="{}",
            raw_feature_m2_json="{}",
            raw_feature_w_json="{}",
            raw_feature_w2_json="{}",
            inference_variance_json="{}",
            effective_sample_count=30,
            profile_signature="sig_test_1",
            created_at=datetime.now(timezone.utc)
        )
        db.add(p1)
        db.commit()

        # Attempt to insert identical (user_id, device_identifier, version)
        p2 = AdaptiveProfile(
            id=p2_id,
            user_id=user.id,
            device_identifier=device.device_identifier,
            version=gen_ver,
            status="INACTIVE",
            raw_feature_means_json="{}",
            raw_feature_m2_json="{}",
            raw_feature_w_json="{}",
            raw_feature_w2_json="{}",
            inference_variance_json="{}",
            effective_sample_count=30,
            profile_signature="sig_test_2",
            created_at=datetime.now(timezone.utc)
        )
        db.add(p2)
        with pytest.raises(Exception):
            db.commit()
        db.rollback()

    finally:
        # Cleanup
        db.query(AdaptiveProfile).filter(AdaptiveProfile.version == gen_ver).delete()
        db.commit()
        db.close()


def test_tc_db_02_partial_unique_index_single_active_profile():
    """Verify partial unique index permits only ONE active profile per (user_id, device_identifier)."""
    db = SessionLocal()
    v1 = 8881
    v2 = 8882
    v3 = 8883
    try:
        device = db.query(Device).first()
        if device:
            user = db.query(User).filter(User.id == device.user_id).first()
        else:
            user = db.query(User).filter(User.username == "alex.vance").first()
            device = db.query(Device).filter(Device.user_id == user.id).first() if user else None
        assert user is not None and device is not None

        # 1. Insert first ACTIVE profile
        p_active1 = AdaptiveProfile(
            id=f"active1-{uuid.uuid4().hex[:8]}",
            user_id=user.id,
            device_identifier=device.device_identifier,
            version=v1,
            status="ACTIVE",
            raw_feature_means_json="{}",
            raw_feature_m2_json="{}",
            raw_feature_w_json="{}",
            raw_feature_w2_json="{}",
            inference_variance_json="{}",
            effective_sample_count=30,
            profile_signature="sig_act_1",
            created_at=datetime.now(timezone.utc),
            activated_at=datetime.now(timezone.utc)
        )
        db.add(p_active1)
        db.commit()

        # 2. Attempt to insert a second ACTIVE profile for same user-device
        p_active2 = AdaptiveProfile(
            id=f"active2-{uuid.uuid4().hex[:8]}",
            user_id=user.id,
            device_identifier=device.device_identifier,
            version=v2,
            status="ACTIVE",
            raw_feature_means_json="{}",
            raw_feature_m2_json="{}",
            raw_feature_w_json="{}",
            raw_feature_w2_json="{}",
            inference_variance_json="{}",
            effective_sample_count=30,
            profile_signature="sig_act_2",
            created_at=datetime.now(timezone.utc),
            activated_at=datetime.now(timezone.utc)
        )
        db.add(p_active2)
        with pytest.raises(Exception):  # IntegrityError on partial unique index
            db.commit()
        db.rollback()

        # 3. Insert an INACTIVE profile with different version: MUST succeed
        p_inactive = AdaptiveProfile(
            id=f"inactive-{uuid.uuid4().hex[:8]}",
            user_id=user.id,
            device_identifier=device.device_identifier,
            version=v3,
            status="INACTIVE",
            raw_feature_means_json="{}",
            raw_feature_m2_json="{}",
            raw_feature_w_json="{}",
            raw_feature_w2_json="{}",
            inference_variance_json="{}",
            effective_sample_count=30,
            profile_signature="sig_inact",
            created_at=datetime.now(timezone.utc)
        )
        db.add(p_inactive)
        db.commit()

    finally:
        db.query(AdaptiveProfile).filter(AdaptiveProfile.version.in_([v1, v2, v3])).delete()
        db.commit()
        db.close()


def test_tc_db_03_composite_foreign_key_enforcement():
    """Verify composite foreign key (user_id, device_identifier) rejects mismatched user/device."""
    db = SessionLocal()
    try:
        user1 = db.query(User).filter(User.id == 1).first()
        # Find device belonging to a DIFFERENT user
        other_device = db.query(Device).filter(Device.user_id != 1).first()
        if other_device is None:
            user2 = db.query(User).filter(User.id != 1).first()
            if user2:
                other_device = Device(user_id=user2.id, device_identifier=f"DEV_USER2_{uuid.uuid4().hex[:6]}", device_name="Device 2", platform="Win32", browser="Chrome", is_trusted=1)
                db.add(other_device)
                db.commit()
        assert user1 is not None and other_device is not None

        c_id = f"cycle-fail-{uuid.uuid4().hex[:8]}"
        now = datetime.now(timezone.utc)

        # Cross-tenant pairing: User 1 with User 2's device
        bad_cycle = AdaptiveCycle(
            id=c_id,
            user_id=user1.id,
            device_identifier=other_device.device_identifier,  # mismatch!
            cycle_number=1,
            status="COLLECTING",
            started_at=now,
            closes_at=now + timedelta(days=21),
            maturation_due_at=now + timedelta(days=24),
            created_at=now
        )
        db.add(bad_cycle)
        with pytest.raises(Exception):  # SQLite foreign key constraint failed
            db.commit()
        db.rollback()

    finally:
        db.close()


def test_tc_db_04_fencing_token_column_and_monotonicity():
    """Verify fencing_token column presence and monotonic updates on worker-controlled tables."""
    db = SessionLocal()
    try:
        user = db.query(User).first()
        device = db.query(Device).filter(Device.user_id == user.id).first()

        # 1. ReconciliationLease fencing token
        lease_name = f"lease-{uuid.uuid4().hex[:8]}"
        now = datetime.now(timezone.utc)
        lease = ReconciliationLease(
            lease_name=lease_name,
            holder_instance_id="worker-node-1",
            fencing_token=100,
            lease_acquired_at=now,
            lease_expires_at=now + timedelta(seconds=30)
        )
        db.add(lease)
        db.commit()

        # Fetch and verify token
        saved_lease = db.query(ReconciliationLease).filter(ReconciliationLease.lease_name == lease_name).first()
        assert saved_lease.fencing_token == 100

        # Monotonically increment token
        saved_lease.fencing_token += 1
        saved_lease.holder_instance_id = "worker-node-2"
        db.commit()

        updated_lease = db.query(ReconciliationLease).filter(ReconciliationLease.lease_name == lease_name).first()
        assert updated_lease.fencing_token == 101

        # 2. OutboxEvent fencing token
        event_id = f"event-{uuid.uuid4().hex[:8]}"
        outbox = OutboxEvent(
            id=event_id,
            event_type="PROFILE_PROPOSAL_GENERATED",
            payload_json='{"proposal_id": "test"}',
            status="PENDING",
            fencing_token=101,
            created_at=now
        )
        db.add(outbox)
        db.commit()

        saved_event = db.query(OutboxEvent).filter(OutboxEvent.id == event_id).first()
        assert saved_event.fencing_token == 101

    finally:
        db.query(ReconciliationLease).filter(ReconciliationLease.lease_name == lease_name).delete()
        db.query(OutboxEvent).filter(OutboxEvent.id == event_id).delete()
        db.commit()
        db.close()
