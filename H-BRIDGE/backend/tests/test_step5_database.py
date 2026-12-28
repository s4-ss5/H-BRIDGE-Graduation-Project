"""
test_step5_database.py
Step 5 (database phase) tests: B1 trust-by-earning, ADR-11 encryption at
rest, ADR-12 Two-Key Invariant + baseline update governance.

Covers:
- devices.is_trusted earned/revoked by Gate 1 outcomes (never default-granted)
- new beneficiaries default to UNTRUSTED (B1)
- balances, BHS templates and static hardware indicators encrypted at rest
  (raw database file contains no plaintext of the protected values)
- every profile row signature verifies (public key only) and tampering
  breaks verification (fail-closed Gate 1)
- two-key custody: signing key lives outside the repository/DB directory
- governance ledger: ACCEPTED update creates a new versioned, signed profile
  row + audit with old/new versions; rate limit blocks a second immediate
  update; bounded drift violations go to PENDING_SUPERVISOR and are activated
  only by an ADMIN (supervisor) via the admin API
- admin governance endpoints reject non-ADMIN users
"""

import sys
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.main import app
from app.database.seed import seed_database
from app.database.session import Base, engine, SessionLocal
from app.models.account import Account, Beneficiary
from app.models.transaction import Device
from app.models.security import BehaviorProfile
from app.models.device_profile import DeviceStaticProfile, ProfileUpdateLedger
from app.services.crypto_service import crypto_service
from app.services import signing_service as signing_service_module
from app.services.signing_service import signing_service
from app.services.profile_governance_service import profile_governance_service
from app.services.profile_service import profile_service
from app.verification.static_bds_service import static_bds_service

# Restricted to the 20 baseline tables (app.models.BASELINE_TABLE_NAMES):
# adaptive and receipt-lifecycle tables are owned by the alembic revision
# chain (rev_002/rev_003); a full-metadata create_all here would create them
# without their indexes/triggers and drift the live database at rev_002.
from app.models import BASELINE_TABLE_NAMES
Base.metadata.create_all(
    bind=engine,
    tables=[Base.metadata.tables[n] for n in BASELINE_TABLE_NAMES
            if n in Base.metadata.tables],
)
seed_database()

client = TestClient(app)

DEV = "DEV_PRIMARY_DESKTOP"
DB_PATH = Path(__file__).resolve().parent.parent / "data" / "hbridge_bank.db"


def _login(username="alex.vance", password="BankPass123!"):
    res = client.post("/api/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def _make_pending_tx(headers):
    acc = client.get("/api/accounts/me", headers=headers).json()
    chk = next(a for a in acc if a["account_type"] == "CHECKING")
    tx = client.post("/api/transfers", headers=headers, json={
        "account_id": chk["id"],
        "recipient_name": "Step5 DB Test Recipient",
        "recipient_account_number": "US88-CHAS-4412-STEP5",
        "recipient_bank": "JPMorgan Chase Bank N.A.",
        "amount": 110.00,
        "description": "Step 5 database phase test",
        "idempotency_key": f"step5-{uuid.uuid4().hex[:16]}",
    })
    assert tx.status_code == 200
    return tx.json()["id"]


def _verify_genuine(headers, device_id=DEV):
    tx_id = _make_pending_tx(headers)
    res = client.post("/api/verification/verify", headers=headers, json={
        "transaction_id": tx_id,
        "device_identifier": device_id,
        "simulation_scenario": "GENUINE_CARDHOLDER",
    })
    assert res.status_code == 200, res.text
    return res.json()


def _device_trust_flag(device_identifier):
    db = SessionLocal()
    try:
        row = db.query(Device).filter(Device.device_identifier == device_identifier).first()
        return None if row is None else row.is_trusted
    finally:
        db.close()


# ---------------------------------------------------------------------------
# B1: trust is earned by Gate 1, never granted by default
# ---------------------------------------------------------------------------

def test_seeded_device_starts_unproven():
    assert _device_trust_flag(DEV) == 0


def test_gate1_earns_and_revokes_device_trust():
    headers = _login()
    # 1. Genuine session on the enrolled device -> trust EARNED
    v = _verify_genuine(headers)
    assert v["decision"] == "APPROVED"
    assert v["gate1_outcome"] == "VERIFIED_MATCH"
    assert _device_trust_flag(DEV) == 1

    # 2. Critical Gate 1 failure (foreign machine) -> trust REVOKED
    res = client.post("/api/verification/verify", headers=headers, json={
        "transaction_id": _make_pending_tx(headers),
        "device_identifier": DEV,
        "simulation_scenario": "ANOMALOUS_DEVICE_ATTACK",
    })
    assert res.json()["decision"] == "REJECTED"
    assert _device_trust_flag(DEV) == 0

    # 3. Unregistered device -> row created UNPROVEN (never trusted)
    _verify_genuine(headers, device_id="DEV_UNKNOWN_STEP5")
    assert _device_trust_flag("DEV_UNKNOWN_STEP5") == 0


def test_new_beneficiary_defaults_untrusted():
    headers = _login()
    res = client.post("/api/accounts/beneficiaries/add", headers=headers, json={
        "name": "Step5 Unconfirmed Payee",
        "account_number": "US19-BOFA-0000-STEP5",
        "bank_name": "Bank of America N.A.",
    })
    assert res.status_code == 200
    assert res.json()["is_trusted"] is False


# ---------------------------------------------------------------------------
# ADR-11: encryption at rest
# ---------------------------------------------------------------------------

def test_balances_encrypted_at_rest():
    marker = 77731.17  # distinctive value no other test or JSON column can contain
    original = None
    db = SessionLocal()
    try:
        acc = db.query(Account).first()
        original = float(acc.balance)
        # Row-level: the stored token is a Fernet ciphertext, not plaintext
        assert str(acc.balance_enc).startswith("gAAAAA"), "balance_enc is not a Fernet token"
        # Transparent property round-trip
        assert acc.balance == original
        # Mutation re-encrypts transparently
        acc.balance = marker
        db.commit()
        db.refresh(acc)
        assert acc.balance == marker
        # Restore the pre-test value (suite isolation)
        acc.balance = original
        db.commit()
        db.refresh(acc)
        assert acc.balance == original
    finally:
        db.close()
    # Whole-file probe: the plaintext marker must never exist in the DB file
    if DB_PATH.exists():
        raw = DB_PATH.read_bytes()
        assert b"77731.17" not in raw, "plaintext balance found in database file"
        assert b"77731.170000" not in raw, "plaintext balance found in database file"


def test_bhs_template_encrypted_and_signed():
    db = SessionLocal()
    try:
        prof = db.query(BehaviorProfile).filter(
            BehaviorProfile.is_active == True).first()
        stored_mean = str(prof.mean_vector_json)
        assert "dwell_mean" not in stored_mean, "BHS template stored in plaintext"

        mean = crypto_service.decrypt_json(prof.mean_vector_json, "bhs.mean")
        assert isinstance(mean, dict) and "dwell_mean" in mean

        assert profile_governance_service.verify_behavior_profile_signature(prof) is True

        # Tampering breaks verification
        original_sig = prof.profile_signature
        prof.profile_signature = ("AAAA" + (original_sig or "")[4:])
        assert profile_governance_service.verify_behavior_profile_signature(prof) is False
        prof.profile_signature = original_sig
    finally:
        db.close()


def test_static_profile_encrypted_and_signed():
    db = SessionLocal()
    try:
        row = db.query(DeviceStaticProfile).filter(
            DeviceStaticProfile.is_active == True).first()
        stored = str(row.indicators_enc)
        assert "system_uuid" not in stored, "static indicators stored in plaintext"
        indicators = crypto_service.decrypt_json(row.indicators_enc, "static.indicators")
        assert "system_uuid" in indicators
        assert profile_governance_service.verify_device_static_profile_signature(row) is True
    finally:
        db.close()
    if DB_PATH and DB_PATH.exists():
        raw = DB_PATH.read_bytes()
        assert b'"system_uuid"' not in raw, "static indicators found in plaintext in DB file"


def test_tampered_static_profile_fails_closed_gate1():
    db = SessionLocal()
    row = None
    original_sig = None
    try:
        row = db.query(DeviceStaticProfile).filter(
            DeviceStaticProfile.device_identifier == DEV,
            DeviceStaticProfile.is_active == True).first()
        original_sig = row.profile_signature
        row.profile_signature = "AAAA" + original_sig[4:]
        db.commit()
        # Gate 1 must fail CLOSED on a tampered profile
        out = static_bds_service.evaluate_device(DEV, None)
        assert out["outcome"] == "TECHNICAL_FAILURE"
    finally:
        if row is not None and original_sig is not None:
            row.profile_signature = original_sig
            db.commit()
        db.close()
    out = static_bds_service.evaluate_device(DEV, None)
    # Registered device + no evidence supplied -> Step 4 Gate 1 mapping
    assert out["outcome"] == "INSUFFICIENT_EVIDENCE"
    enrolled = static_bds_service.get_enrolled_static_hardware(DEV)
    out = static_bds_service.evaluate_device(DEV, {"indicators": enrolled})
    assert out["outcome"] == "VERIFIED_MATCH"


def test_two_key_custody_outside_repo():
    key_file = signing_service_module.KEY_FILE
    assert key_file.exists(), "signing-service key file should exist (dev custody)"
    lowered = str(key_file).lower()
    # Not inside the H-BRIDGE repository (repo dir is '...graduation project\h-bridge')
    assert "h-bridge" not in lowered
    # Not beside the database
    if DB_PATH:
        assert key_file.parent.resolve() != DB_PATH.parent.resolve()
    # Public-key verification path works and rejects tampering
    payload = {"check": "two-key", "n": 1}
    sig = signing_service.sign_payload(payload)
    assert signing_service.verify_payload(payload, sig) is True
    assert signing_service.verify_payload({"check": "two-key", "n": 2}, sig) is False


# ---------------------------------------------------------------------------
# ADR-12: baseline update governance
# ---------------------------------------------------------------------------

def _clear_ledger():
    db = SessionLocal()
    try:
        db.query(ProfileUpdateLedger).delete()
        db.commit()
    finally:
        db.close()


def _active_profile_version(user_id):
    db = SessionLocal()
    try:
        row = db.query(BehaviorProfile).filter(
            BehaviorProfile.user_id == user_id,
            BehaviorProfile.profile_type == "BHS_KEYSTROKE",
            BehaviorProfile.is_active == True).first()
        return None if row is None else row.version
    finally:
        db.close()


def _ledger_latest():
    db = SessionLocal()
    try:
        return db.query(ProfileUpdateLedger).order_by(
            ProfileUpdateLedger.id.desc()).first()
    finally:
        db.close()


def _user_id_by_username(username):
    db = SessionLocal()
    try:
        from app.models.user import User
        return db.query(User).filter(User.username == username).first().id
    finally:
        db.close()


def test_governance_accepted_update_creates_signed_version():
    _clear_ledger()
    headers = _login()
    v = _verify_genuine(headers)
    assert v["decision"] == "APPROVED"

    uid = _user_id_by_username("alex.vance")
    before = _active_profile_version(uid)
    entry = _ledger_latest()
    assert entry.status == "ACCEPTED"
    assert entry.update_reason_code == "ADAPTIVE_EWMA_APPROVED_TX"
    assert entry.old_version == before - 1
    assert entry.new_version == before
    assert entry.signature_verified is True

    db = SessionLocal()
    try:
        active = db.query(BehaviorProfile).filter(
            BehaviorProfile.user_id == uid,
            BehaviorProfile.profile_type == "BHS_KEYSTROKE",
            BehaviorProfile.is_active == True).first()
        archived = db.query(BehaviorProfile).filter(
            BehaviorProfile.user_id == uid,
            BehaviorProfile.profile_type == "BHS_KEYSTROKE",
            BehaviorProfile.version == entry.old_version).first()
        assert archived.is_active is False, "old version must be archived, not overwritten"
        assert profile_governance_service.verify_behavior_profile_signature(active) is True
    finally:
        db.close()


def test_governance_rate_limit_blocks_immediate_second_update():
    uid = _user_id_by_username("alex.vance")
    version_before = _active_profile_version(uid)
    _verify_genuine(_login())  # second genuine approval right after the first
    entry = _ledger_latest()
    assert entry.status == "REJECTED_RATE_LIMIT"
    assert entry.update_reason_code == "RATE_LIMIT"
    assert _active_profile_version(uid) == version_before, "rate limit must prevent new version"


def test_governance_bounded_delta_pending_supervisor():
    uid = _user_id_by_username("sarah.connor")
    headers_sarah = _login("sarah.connor")
    db = SessionLocal()
    try:
        from app.models.user import User
        sarah = db.query(User).filter(User.username == "sarah.connor").first()
        profile_service.get_or_create_bhs_profile(db, sarah)
    finally:
        db.close()

    version_before = _active_profile_version(uid)
    # Poisoning attempt: features far outside the baseline
    db = SessionLocal()
    try:
        from app.models.user import User
        sarah = db.query(User).filter(User.username == "sarah.connor").first()
        result = profile_governance_service.request_bhs_update(
            db=db, user_id=sarah.id, new_session_features={
                "dwell_mean": 9.9, "flight_mean": 9.9, "key_rate": 9.9,
                "zero_flight_ratio": 0.99, "mouse_vel_mean": 99999.0,
            }, tx_ref="POISON-ATTEMPT-1")
    finally:
        db.close()
    assert result["status"] == "PENDING_SUPERVISOR"
    assert result["max_shift_sigma"] > result["bound_sigma"]
    assert _active_profile_version(uid) == version_before, "bound violation must not auto-activate"
    entry = _ledger_latest()
    assert entry.status == "PENDING_SUPERVISOR"
    assert entry.update_reason_code == "ADAPTIVE_EWMA_PENDING_SUPERVISOR"

    # Non-admin cannot approve
    res = client.post(f"/api/admin/profile-updates/{entry.id}/approve", headers=headers_sarah)
    assert res.status_code == 403

    # ADMIN (supervisor) approves -> activated
    admin_headers = _login("security.admin", "AdminVault2026!")
    res = client.post(f"/api/admin/profile-updates/{entry.id}/approve", headers=admin_headers)
    assert res.status_code == 200, res.text
    assert res.json()["status"] == "ACCEPTED"
    assert _active_profile_version(uid) == version_before + 1

    db = SessionLocal()
    try:
        active = db.query(BehaviorProfile).filter(
            BehaviorProfile.user_id == uid,
            BehaviorProfile.profile_type == "BHS_KEYSTROKE",
            BehaviorProfile.is_active == True).first()
        assert active.update_reason_code == "SUPERVISOR_APPROVED"
        assert profile_governance_service.verify_behavior_profile_signature(active) is True
    finally:
        db.close()


def test_admin_governance_endpoints_require_admin():
    headers = _login()  # CUSTOMER
    assert client.get("/api/admin/profile-updates", headers=headers).status_code == 403
    assert client.get("/api/admin/device-profiles", headers=headers).status_code == 403
    admin_headers = _login("security.admin", "AdminVault2026!")
    assert client.get("/api/admin/profile-updates", headers=admin_headers).status_code == 200
    dev_profiles = client.get("/api/admin/device-profiles", headers=admin_headers).json()
    assert any(p["device_identifier"] == DEV and p["signature_verified"] for p in dev_profiles)
