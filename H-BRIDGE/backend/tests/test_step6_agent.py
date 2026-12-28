"""
test_step6_agent.py
Agent phase tests: endpoint-agent enrollment (challenge-response
proof-of-possession, key rotation), the signed agent telemetry submission
pipeline (challenge consume -> digest -> Ed25519 -> Gate 1 -> fusion ->
policy -> settlement), and the agent-facing attack/rejection branches.

The agent module (backend/agent/hbridge_agent.py) is exercised directly for
key custody and signature building, so the tests validate the REAL protocol
the Windows agent speaks.
"""

import os
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(BACKEND / "agent"))

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from app.main import app
from app.database.seed import seed_database
from app.database.session import Base, engine, SessionLocal
from app.models.device_profile import DeviceCredential
from app.models.security import SecurityEvent
from app.models.transaction import Device, TransactionChallenge
from app.verification.static_bds_service import static_bds_service, FOREIGN_STATIC_HARDWARE
from app.verification.bds_service import bds_service
import hbridge_agent as agent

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
UNKNOWN_DEV = "DEV_UNKNOWN_STEP6"

# One stable agent key for this test module (temp file, deleted process-locally)
AGENT_KEY_PATH = Path(os.environ.get("TEMP", ".")) / f"hbridge_agent_test_{uuid.uuid4().hex[:8]}.pem"
AGENT_KEY = agent.load_or_create_private_key(AGENT_KEY_PATH)


def _login(username="alex.vance", password="BankPass123!"):
    r = client.post("/api/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _admin():
    return _login("security.admin", "AdminVault2026!")


def _initiate(headers, device_id=DEV, amount=120.00):
    accounts = client.get("/api/accounts/me", headers=headers).json()
    chk = next(a for a in accounts if a["account_type"] == "CHECKING")
    r = client.post("/api/transfers/initiate", headers=headers, json={
        "account_id": chk["id"],
        "recipient_name": "Step6 Agent Test Recipient",
        "recipient_account_number": "US88-CHAS-4412-STEP6",
        "recipient_bank": "JPMorgan Chase Bank N.A.",
        "amount": amount,
        "description": "agent phase test",
        "idempotency_key": f"agent-{uuid.uuid4().hex[:16]}",
        "device_fingerprint": device_id,
    })
    assert r.status_code == 200, r.text
    return r.json()


def _enroll_agent(device_id=DEV, key=None):
    """Runs the real two-step enrollment protocol via the API."""
    key = key or AGENT_KEY
    headers = _login()
    pk = agent.public_key_hex(key)
    r = client.post("/api/agent/enroll/start", headers=headers, json={
        "device_identifier": device_id,
        "device_name": "Agent Test Machine",
        "public_key_hex": pk,
    })
    assert r.status_code == 200, r.text
    nonce = r.json()["nonce"]
    signature = agent.sign_payload_hex({
        "device_identifier": device_id,
        "nonce": nonce,
        "public_key_hex": pk,
    }, key)
    return client.post("/api/agent/enroll/confirm", json={
        "device_identifier": device_id,
        "nonce": nonce,
        "public_key_hex": pk,
        "signature": signature,
        "storage_type": "DPAPI_USER",
    })


def _submit(bundle, device_id=DEV, static_indicators=None, telemetry_result=None,
            key=None, tamper=False):
    """Builds a signed submission with the REAL agent module and posts it."""
    key = key or AGENT_KEY
    static = {"indicators": static_indicators} if static_indicators is not None else {"indicators": {}}
    payload = agent.build_submission(
        bundle, device_id, key=key,
        telemetry_result=telemetry_result or agent.collect_telemetry(),
        static_result=static)
    if tamper:
        payload["signature"] = ("ab" + payload["signature"][2:])
    return client.post("/api/verification/telemetry/submit", json=payload)


def _enrolled_baseline(device_id=DEV):
    baseline = static_bds_service.get_enrolled_static_hardware(device_id)
    assert baseline, f"no enrolled static profile for {device_id}"
    return baseline


# ---------------------------------------------------------------------------
# Enrollment: proof-of-possession + rotation
# ---------------------------------------------------------------------------

def test_enroll_start_requires_auth():
    r = client.post("/api/agent/enroll/start", json={
        "device_identifier": DEV,
        "public_key_hex": agent.public_key_hex(AGENT_KEY),
    })
    assert r.status_code == 401, r.text


def test_enroll_challenge_response_flow():
    r = _enroll_agent()
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "ACTIVE"
    assert body["device_identifier"] == DEV

    # Credential persisted with the enrolled public key
    db = SessionLocal()
    try:
        dev = db.query(Device).filter(Device.device_identifier == DEV).first()
        cred = db.query(DeviceCredential).filter(
            DeviceCredential.device_id == dev.id).order_by(
            DeviceCredential.key_version.desc()).first()
        assert cred is not None and cred.is_revoked is False
        assert cred.public_key_hex == agent.public_key_hex(AGENT_KEY)
        version_first = cred.key_version
    finally:
        db.close()

    # Rotation: a second enrollment bumps the key_version
    r2 = _enroll_agent()
    assert r2.status_code == 200
    assert r2.json()["key_version"] == version_first + 1


def test_enroll_confirm_rejects_wrong_signature():
    # Submit key A in start, but prove possession with key B -> 403
    headers = _login()
    pk = agent.public_key_hex(AGENT_KEY)
    r = client.post("/api/agent/enroll/start", headers=headers, json={
        "device_identifier": "DEV_WRONG_SIG_STEP6",
        "public_key_hex": pk,
    })
    assert r.status_code == 200
    nonce = r.json()["nonce"]

    impostor_key = Ed25519PrivateKey.generate()
    bad_sig = agent.sign_payload_hex({
        "device_identifier": "DEV_WRONG_SIG_STEP6",
        "nonce": nonce,
        "public_key_hex": pk,
    }, impostor_key)

    r2 = client.post("/api/agent/enroll/confirm", json={
        "device_identifier": "DEV_WRONG_SIG_STEP6",
        "nonce": nonce,
        "public_key_hex": pk,
        "signature": bad_sig,
    })
    assert r2.status_code == 403, r2.text
    assert "INVALID_SIGNATURE" in r2.json()["detail"]

    db = SessionLocal()
    try:
        ev = db.query(SecurityEvent).filter(
            SecurityEvent.event_type == "AGENT_ENROLLMENT_SIGNATURE_REJECTED").first()
        assert ev is not None, "rejected enrollment must be audited"
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Challenge pickup (deep-link target)
# ---------------------------------------------------------------------------

def test_agent_challenge_pickup_and_consumption():
    headers = _login()
    bundle = _initiate(headers)

    # Pickup before consumption: full bundle, no auth needed
    r = client.get(f"/api/agent/challenge/{bundle['challenge_id']}")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["nonce"] == bundle["nonce"]
    assert body["tx_digest"] == bundle["tx_digest"]
    assert body["amount"] == 120.00
    assert body["device_hint"] == DEV

    # Consume it with a valid submission, then pickup must be blocked (409)
    r2 = _submit(bundle, static_indicators=_enrolled_baseline())
    assert r2.status_code == 200, r2.text
    r3 = client.get(f"/api/agent/challenge/{bundle['challenge_id']}")
    assert r3.status_code == 409


# ---------------------------------------------------------------------------
# The signed agent telemetry decision pipeline
# ---------------------------------------------------------------------------

def test_agent_submission_happy_path():
    headers = _login()
    bundle = _initiate(headers)

    # Controlled telemetry at the device reference baseline (deterministic;
    # mirrors the legacy GENUINE_CARDHOLDER scenario). The behavior under
    # test here is the signed submission pipeline, not live sensor variance.
    baseline = {
        "telemetry": dict(bds_service.reference_profile["mean"]),
        "missing_sensors": [],
    }
    r = _submit(bundle, static_indicators=_enrolled_baseline(), telemetry_result=baseline)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["decision"] == "APPROVED", body
    assert body["gate1_outcome"] == "VERIFIED_MATCH"
    assert body["hybrid_score"] is not None and body["hybrid_score"] >= 0.65

    # Transaction settled, challenge single-use consumed
    tx = client.get(f"/api/transfers/{bundle['transaction_id']}", headers=headers).json()
    assert tx["status"] == "EXECUTED", tx

    db = SessionLocal()
    try:
        ch = db.query(TransactionChallenge).filter(
            TransactionChallenge.challenge_id == bundle["challenge_id"]).first()
        assert ch.status == "CONSUMED" and ch.consumed_at is not None
        dev = db.query(Device).filter(Device.device_identifier == DEV).first()
        assert dev.is_trusted == 1, "Gate 1 VERIFIED_MATCH must EARN device trust (B1)"
    finally:
        db.close()


def test_tampered_signature_rejected():
    headers = _login()
    bundle = _initiate(headers)
    r = _submit(bundle, static_indicators=_enrolled_baseline(), tamper=True)
    assert r.status_code == 403, r.text
    assert "INVALID_SIGNATURE" in r.json()["detail"]

    tx = client.get(f"/api/transfers/{bundle['transaction_id']}", headers=headers).json()
    assert tx["status"] == "REJECTED", tx


def test_replay_blocked():
    headers = _login()
    bundle = _initiate(headers)
    first = _submit(bundle, static_indicators=_enrolled_baseline(), tamper=True)
    assert first.status_code == 403  # consumed even on signature failure
    replay = client.post("/api/verification/telemetry/submit", json={
        "challenge_id": bundle["challenge_id"],
        "nonce": bundle["nonce"],
        "device_id": DEV,
        "tx_digest": bundle["tx_digest"],
        "timestamp": "2026-01-01T00:00:00+00:00",
        "telemetry": {"cpu_usage": 12.0},
        "static_hardware": {"indicators": {}},
        "missing_sensors": [],
        "signature": "AA" + "0" * 126,
    })
    assert replay.status_code == 409, replay.text
    assert "replay" in replay.json()["detail"].lower()


def test_expired_challenge_rejected():
    headers = _login()
    bundle = _initiate(headers)
    db = SessionLocal()
    try:
        ch = db.query(TransactionChallenge).filter(
            TransactionChallenge.challenge_id == bundle["challenge_id"]).first()
        ch.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        db.commit()
    finally:
        db.close()
    r = _submit(bundle, static_indicators=_enrolled_baseline())
    assert r.status_code == 400, r.text
    assert "expired" in r.json()["detail"].lower()


def test_digest_mismatch_rejected():
    headers = _login()
    bundle = _initiate(headers)
    forged = dict(bundle)
    forged["tx_digest"] = "f" * 64  # attacker-submitted digest
    r = _submit(forged, static_indicators=_enrolled_baseline())
    assert r.status_code == 403, r.text
    assert "DIGEST_MISMATCH" in r.json()["detail"]


def test_foreign_static_hardware_rejected():
    headers = _login()
    bundle = _initiate(headers)
    r = _submit(bundle, static_indicators=FOREIGN_STATIC_HARDWARE["indicators"])
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["decision"] == "REJECTED", body
    assert body["gate1_outcome"] == "DEFINITE_MISMATCH"

    db = SessionLocal()
    try:
        dev = db.query(Device).filter(Device.device_identifier == DEV).first()
        assert dev.is_trusted == 0, "critical Gate 1 failure must revoke device trust (B1)"
    finally:
        db.close()


def test_anomalous_telemetry_not_approved():
    # Own device passes Gate 1, but the hardware telemetry is hostile
    headers = _login()
    bundle = _initiate(headers)
    hostile = {
        "telemetry": {
            "cpu_temperature": 92.5, "cpu_usage": 98.4, "cpu_load": 12.8,
            "memory_usage": 96.0, "battery_level": None, "cpu_power": None,
        },
        "missing_sensors": [],
    }
    r = _submit(bundle, static_indicators=_enrolled_baseline(), telemetry_result=hostile)
    assert r.status_code == 200, r.text
    assert r.json()["decision"] != "APPROVED", r.json()


def test_unregistered_device_rejected():
    headers = _login()
    bundle = _initiate(headers, device_id=UNKNOWN_DEV)
    r = _submit(bundle, device_id=UNKNOWN_DEV,
                static_indicators=_enrolled_baseline())  # even genuine-looking hardware
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["decision"] == "REJECTED", body
    assert body["gate1_outcome"] == "UNREGISTERED_DEVICE"

    db = SessionLocal()
    try:
        dev = db.query(Device).filter(Device.device_identifier == UNKNOWN_DEV).first()
        assert dev is not None and dev.is_trusted == 0
    finally:
        db.close()


def test_revoked_key_rejected():
    _enroll_agent()  # ensure a credential exists for DEV
    admin = _admin()
    r = client.post(f"/api/admin/devices/{DEV}/revoke-key", headers=admin,
                    params={"reason": "Step6 revocation test"})
    assert r.status_code == 200, r.text

    headers = _login()
    bundle = _initiate(headers)
    r2 = _submit(bundle, static_indicators=_enrolled_baseline())
    assert r2.status_code == 403, r2.text
    assert "CREDENTIAL_REVOKED" in r2.json()["detail"]


def test_admin_hardware_diff_endpoint():
    r = client.get(f"/api/admin/devices/{DEV}/hardware-diff", headers=_admin())
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["device_id"] == DEV
    assert body["verdict"] in ("MATCH", "AUTHORIZED_DIFF", "UNAUTHORIZED_CHANGE")
    assert "system_uuid" in body["baseline_indicators"]


def test_unenrolled_device_submission_rejected_fail_closed():
    """
    Step 8 hardening: a registered device WITHOUT an active credential can
    no longer bypass signature verification (fail-closed DEVICE_NOT_ENROLLED).
    Runs last in this module: it deletes DEV's credentials.
    """
    headers = _login()
    bundle = _initiate(headers)
    db = SessionLocal()
    try:
        dev = db.query(Device).filter(Device.device_identifier == DEV).first()
        assert dev is not None
        db.query(DeviceCredential).filter(DeviceCredential.device_id == dev.id).delete()
        db.commit()
    finally:
        db.close()

    r = _submit(bundle, static_indicators=_enrolled_baseline())
    assert r.status_code == 403, r.text
    assert "DEVICE_NOT_ENROLLED" in r.json()["detail"]

    tx = client.get(f"/api/transfers/{bundle['transaction_id']}", headers=headers).json()
    assert tx["status"] == "REJECTED", tx


def test_device_pairing_rejects_invalid_proof_signature():
    """Pairing completion must verify the agent proof-of-possession signature."""
    headers = _login()
    dev_id = f"DEV_PAIR_{uuid.uuid4().hex[:8]}"
    r = client.post("/api/enrollment/device-pairing/initiate", headers=headers,
                    json={"device_identifier": dev_id, "device_name": "Pair Proof Test"})
    assert r.status_code == 200, r.text
    nonce = r.json()["nonce"]

    impostor_key = Ed25519PrivateKey.generate()
    imposter_pub = agent.public_key_hex(impostor_key)
    # Signature made by the impostor key over a message naming the REAL key
    bad_payload = {
        "device_identifier": dev_id,
        "nonce": nonce,
        "public_key_hex": imposter_pub,
        "signature": agent.sign_payload_hex({
            "device_identifier": dev_id,
            "nonce": nonce,
            "public_key_hex": agent.public_key_hex(AGENT_KEY),
        }, impostor_key),
        "static_hardware": {"indicators": {}},
    }
    r2 = client.post("/api/enrollment/device-pairing/complete", json=bad_payload)
    assert r2.status_code == 403, r2.text
    assert "INVALID_SIGNATURE" in r2.json()["detail"]
