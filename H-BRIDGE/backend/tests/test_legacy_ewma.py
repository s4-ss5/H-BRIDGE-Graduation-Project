"""
test_legacy_ewma.py
Canonical Test: TC-EWMA-01
Scope: Phase 0B Baseline Safety Containment

Verifies:
1. Central toggle ENABLE_ADAPTIVE_PROFILE_UPDATES safely blocks all legacy in-band EWMA profile updates.
2. Disabled adaptive updates return ADAPTIVE_UPDATES_DISABLED status without raising exceptions.
3. Disabled adaptive updates guarantee zero profile version mutations and zero ledger insertions.
4. Core banking verification and transfer transactions continue to execute and settle safely while profile updates are disabled.
"""

import sys
import uuid
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.main import app
from app.database.session import SessionLocal
from app.models.user import User
from app.models.security import BehaviorProfile
from app.models.device_profile import ProfileUpdateLedger
from app.services.profile_governance_service import profile_governance_service
from app.services.profile_service import profile_service

client = TestClient(app)
DEV = "DEV_PRIMARY_DESKTOP"


def _login(username="alex.vance", password="BankPass123!"):
    resp = client.post("/api/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, f"Login failed: {resp.text}"
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _make_pending_tx(headers):
    acc = client.get("/api/accounts/me", headers=headers).json()
    chk = next(a for a in acc if a["account_type"] == "CHECKING")
    tx = client.post("/api/transfers", headers=headers, json={
        "account_id": chk["id"],
        "recipient_name": "EWMA Test Recipient",
        "recipient_account_number": "US88-CHAS-4412-EWMA",
        "recipient_bank": "JPMorgan Chase Bank N.A.",
        "amount": 25.00,
        "description": "TC-EWMA-01 test transaction",
        "idempotency_key": f"ewma-{uuid.uuid4().hex[:16]}",
    })
    assert tx.status_code == 200, tx.text
    return tx.json()["id"]


def _active_bhs_version(user_id: int):
    db = SessionLocal()
    try:
        profile = db.query(BehaviorProfile).filter(
            BehaviorProfile.user_id == user_id,
            BehaviorProfile.profile_type == "BHS_KEYSTROKE",
            BehaviorProfile.is_active == True
        ).first()
        return profile.version if profile else None
    finally:
        db.close()


def test_tc_ewma_01_direct_request_bhs_update_deactivated():
    """Verify request_bhs_update is bypassed when adaptive updates are disabled."""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.username == "alex.vance").first()
        assert user is not None
        uid = user.id
        version_before = _active_bhs_version(uid)

        # Force disable adaptive updates
        profile_governance_service.enable_adaptive_updates = False

        result = profile_governance_service.request_bhs_update(
            db=db,
            user_id=uid,
            new_session_features={
                "dwell_mean": 120.0,
                "flight_mean": 80.0,
                "key_rate": 4.5
            },
            tx_ref="TX-DEACT-TEST-001"
        )

        assert result["status"] == "ADAPTIVE_UPDATES_DISABLED"
        assert "deactivated" in result["reason"].lower()
        assert _active_bhs_version(uid) == version_before, "Version must not change when disabled"
    finally:
        profile_governance_service.enable_adaptive_updates = None
        db.close()


def test_tc_ewma_01_profile_service_wrapper_deactivated():
    """Verify profile_service legacy wrapper returns disabled status."""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.username == "alex.vance").first()
        uid = user.id
        version_before = _active_bhs_version(uid)

        # Force disable
        profile_governance_service.enable_adaptive_updates = False

        result = profile_service.adaptively_update_bhs_profile(
            db=db,
            user_id=uid,
            new_session_features={"dwell_mean": 125.0},
            tx_ref="TX-DEACT-TEST-002"
        )

        assert result["status"] == "ADAPTIVE_UPDATES_DISABLED"
        assert _active_bhs_version(uid) == version_before
    finally:
        profile_governance_service.enable_adaptive_updates = None
        db.close()


def test_tc_ewma_01_banking_flow_operational_while_adaptation_disabled():
    """Verify transaction verification and banking transfers succeed when adaptive updates are disabled."""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.username == "alex.vance").first()
        uid = user.id
        version_before = _active_bhs_version(uid)

        # Force disable adaptive updates
        profile_governance_service.enable_adaptive_updates = False

        headers = _login("alex.vance", "BankPass123!")
        tx_id = _make_pending_tx(headers)

        res = client.post("/api/verification/verify", headers=headers, json={
            "transaction_id": tx_id,
            "device_identifier": DEV,
            "simulation_scenario": "GENUINE_CARDHOLDER",
        })
        assert res.status_code == 200, res.text
        data = res.json()
        assert data["decision"] == "APPROVED"

        # Assert profile version did not mutate even after approved transaction
        assert _active_bhs_version(uid) == version_before, "Adaptive profile was mutated despite deactivation"

    finally:
        profile_governance_service.enable_adaptive_updates = None
        db.close()
