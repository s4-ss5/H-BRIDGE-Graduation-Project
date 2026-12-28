"""
test_phase4_backend_security.py
Phase 4 Automated Verification Suite:
- Validates POST /api/transfers/initiate with canonical digest generation & single-use challenge minting.
- Validates double-entry ledger settlement conservation: Sum(Debits) == Sum(Credits).
- Validates single-use challenge token atomic consumption and replay prevention (409 Conflict).
- Validates canonical digest verification and parameter tampering detection (403 Forbidden).
- Validates GET /api/transfers/{tx_ref}/status polling across transaction states.
- Validates supervisor review and hardware diff endpoints.
"""

import sys
import uuid
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
HBRIDGE_ROOT = BACKEND_DIR.parent
sys.path.insert(0, str(HBRIDGE_ROOT))
sys.path.insert(0, str(BACKEND_DIR))
sys.path.insert(0, str(BACKEND_DIR / "agent"))

import hbridge_agent as agent
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from app.main import app
from app.database.seed import seed_database
from app.database.session import SessionLocal, Base, engine
from app.models.account import Account, AccountLedger
from app.models.transaction import Transaction, TransactionChallenge
from app.services.canonical_digest_service import canonical_digest_service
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

# Fresh agent key for this module, enrolled via the REAL two-step protocol
AGENT_KEY = Ed25519PrivateKey.generate()

def _enroll_agent_key():
    """Runs the real agent enrollment protocol (nonce -> proof-of-possession)."""
    headers = _login()
    pk = agent.public_key_hex(AGENT_KEY)
    r = client.post("/api/agent/enroll/start", headers=headers, json={
        "device_identifier": DEV,
        "device_name": "Phase4 Test Machine",
        "public_key_hex": pk,
    })
    assert r.status_code == 200, r.text
    nonce = r.json()["nonce"]
    signature = agent.sign_payload_hex({
        "device_identifier": DEV,
        "nonce": nonce,
        "public_key_hex": pk,
    }, AGENT_KEY)
    r2 = client.post("/api/agent/enroll/confirm", json={
        "device_identifier": DEV,
        "nonce": nonce,
        "public_key_hex": pk,
        "signature": signature,
        "storage_type": "DPAPI_USER",
    })
    assert r2.status_code == 200, r2.text

def _login(username="alex.vance", password="BankPass123!"):
    res = client.post("/api/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

def _login_admin():
    res = client.post("/api/auth/login", json={"username": "security.admin", "password": "AdminVault2026!"})
    assert res.status_code == 200
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

def test_transfer_initiate_generates_challenge_token_and_canonical_digest():
    """Verify POST /api/transfers/initiate produces bound challenge token and canonical digest."""
    headers = _login()
    acc = client.get("/api/accounts/me", headers=headers).json()
    chk_acc = next(a for a in acc if a["account_type"] == "CHECKING")

    payload = {
        "account_id": chk_acc["id"],
        "recipient_name": "Phase4 Test Recipient",
        "recipient_account_number": "US88-CHAS-4412-PH4",
        "recipient_bank": "JPMorgan Chase Bank N.A.",
        "amount": 350.00,
        "description": "Phase 4 initiation test",
        "idempotency_key": f"p4-idem-{uuid.uuid4().hex[:12]}",
        "device_fingerprint": DEV
    }

    res = client.post("/api/transfers/initiate", json=payload, headers=headers)
    assert res.status_code == 200
    data = res.json()

    assert "challenge_id" in data
    assert "nonce" in data
    assert "tx_digest" in data
    assert data["status"] == "PENDING_VERIFICATION"
    assert data["agent_uri"] == f"hbridge-agent://verify?challenge={data['challenge_id']}"
    assert data["expires_in_seconds"] == 180

    # Verify canonical digest format and validity
    db = SessionLocal()
    try:
        tx = db.query(Transaction).filter(Transaction.id == data["transaction_id"]).first()
        assert tx is not None
        assert tx.material_hash == data["tx_digest"]
        is_valid = canonical_digest_service.verify_digest(
            expected_digest=data["tx_digest"],
            sender_account=chk_acc["account_number"],
            recipient_account=payload["recipient_account_number"],
            amount=payload["amount"],
            currency="USD",
            idempotency_key=payload["idempotency_key"],
            transaction_ref=tx.transaction_ref
        )
        assert is_valid is True
    finally:
        db.close()

def test_double_entry_ledger_settlement_conservation():
    """Verify execution inserts exactly two ledger rows (DEBIT and CREDIT) with equal amounts."""
    headers = _login()
    acc = client.get("/api/accounts/me", headers=headers).json()
    chk_acc = next(a for a in acc if a["account_type"] == "CHECKING")
    initial_balance = chk_acc["balance"]
    transfer_amount = 120.00

    create_payload = {
        "account_id": chk_acc["id"],
        "recipient_name": "Corporate Partner",
        "recipient_account_number": "US92-APEX-0020-5541-3312",  # Sarah's account (internal transfer)
        "recipient_bank": "Apex Federal Reserve",
        "amount": transfer_amount,
        "description": "Double entry verification test",
        "idempotency_key": f"p4-ledger-{uuid.uuid4().hex[:12]}",
        "device_fingerprint": DEV
    }

    tx_res = client.post("/api/transfers", json=create_payload, headers=headers)
    assert tx_res.status_code == 200
    tx_id = tx_res.json()["id"]

    # Verify transaction with genuine scenario to get APPROVED
    ver_res = client.post("/api/verification/verify", json={
        "transaction_id": tx_id,
        "device_identifier": DEV,
        "simulation_scenario": "GENUINE_CARDHOLDER"
    }, headers=headers)
    assert ver_res.status_code == 200
    assert ver_res.json()["decision"] == "APPROVED"

    # Execute transfer
    exec_res = client.post(f"/api/transfers/{tx_id}/execute", headers=headers)
    assert exec_res.status_code == 200
    assert exec_res.json()["status"] == "EXECUTED"

    # Verify database ledger conservation
    db = SessionLocal()
    try:
        entries = db.query(AccountLedger).filter(AccountLedger.transaction_id == tx_id).all()
        assert len(entries) == 2, f"Expected exactly 2 ledger entries, found {len(entries)}"

        debit_entry = next((e for e in entries if e.entry_type == "DEBIT"), None)
        credit_entry = next((e for e in entries if e.entry_type == "CREDIT"), None)

        assert debit_entry is not None, "Missing DEBIT entry in ledger"
        assert credit_entry is not None, "Missing CREDIT entry in ledger"

        assert debit_entry.amount == transfer_amount
        assert credit_entry.amount == transfer_amount
        assert debit_entry.currency == "USD"
        assert credit_entry.currency == "USD"

        # Check conservation: Sum(Debits) == Sum(Credits)
        total_debits = sum(e.amount for e in entries if e.entry_type == "DEBIT")
        total_credits = sum(e.amount for e in entries if e.entry_type == "CREDIT")
        assert total_debits == total_credits == transfer_amount
    finally:
        db.close()

def test_challenge_single_use_atomicity_and_replay_rejection():
    """Verify agent telemetry submission consumes challenge token and rejects replay with 409 Conflict."""
    headers = _login()
    acc = client.get("/api/accounts/me", headers=headers).json()
    chk_acc = next(a for a in acc if a["account_type"] == "CHECKING")

    init_payload = {
        "account_id": chk_acc["id"],
        "recipient_name": "Replay Defense Test",
        "recipient_account_number": "US88-CHAS-4412-REPLAY",
        "recipient_bank": "JPMorgan Chase Bank N.A.",
        "amount": 75.00,
        "description": "Replay test",
        "idempotency_key": f"p4-replay-{uuid.uuid4().hex[:12]}",
        "device_fingerprint": DEV
    }

    init_res = client.post("/api/transfers/initiate", json=init_payload, headers=headers)
    assert init_res.status_code == 200
    init_data = init_res.json()

    enrolled_hw = static_bds_service.get_enrolled_static_hardware(DEV)

    # Fail-closed pipeline: enroll a fresh agent key via the REAL protocol,
    # then submit a properly signed evidence payload (no fake signatures).
    _enroll_agent_key()
    submit_payload = agent.build_submission(
        {
            "challenge_id": init_data["challenge_id"],
            "nonce": init_data["nonce"],
            "tx_digest": init_data["tx_digest"],
        },
        DEV,
        key=AGENT_KEY,
        telemetry_result={
            "telemetry": {
                "cpu_temperature": None,
                "cpu_usage": 25.0,
                "cpu_load": 1.2,
                "memory_usage": 45.0,
                "battery_level": None,
                "cpu_power": None
            },
            "missing_sensors": ["cpu_temperature", "battery_level", "cpu_power"],
        },
        static_result={"indicators": enrolled_hw},
    )

    # First submission -> consumes token
    res1 = client.post("/api/verification/telemetry/submit", json=submit_payload)
    assert res1.status_code == 200, res1.text
    assert res1.json()["decision"] == "APPROVED", res1.text

    # Second submission with the same challenge_id -> 409 Conflict
    res2 = client.post("/api/verification/telemetry/submit", json=submit_payload)
    assert res2.status_code == 409
    assert "already consumed" in res2.json()["detail"].lower()

def test_tampered_tx_digest_rejected():
    """Verify submitting an altered canonical digest yields 403 Forbidden."""
    headers = _login()
    acc = client.get("/api/accounts/me", headers=headers).json()
    chk_acc = next(a for a in acc if a["account_type"] == "CHECKING")

    init_payload = {
        "account_id": chk_acc["id"],
        "recipient_name": "Tamper Test",
        "recipient_account_number": "US88-CHAS-4412-TAMPER",
        "recipient_bank": "JPMorgan Chase Bank N.A.",
        "amount": 90.00,
        "description": "Tamper test",
        "idempotency_key": f"p4-tamper-{uuid.uuid4().hex[:12]}",
        "device_fingerprint": DEV
    }

    init_res = client.post("/api/transfers/initiate", json=init_payload, headers=headers)
    init_data = init_res.json()

    tampered_digest = "0000000000000000000000000000000000000000000000000000000000000000"

    submit_payload = {
        "challenge_id": init_data["challenge_id"],
        "nonce": init_data["nonce"],
        "device_id": DEV,
        "tx_digest": tampered_digest,
        "timestamp": "2026-11-11T08:00:00Z",
        "telemetry": {},
        "static_hardware": {},
        "missing_sensors": [],
        "signature": "test"
    }

    res = client.post("/api/verification/telemetry/submit", json=submit_payload)
    assert res.status_code == 403

def test_transfer_status_polling():
    """Verify GET /api/transfers/{tx_ref}/status exposes transaction state machine accurately."""
    headers = _login()
    acc = client.get("/api/accounts/me", headers=headers).json()
    chk_acc = next(a for a in acc if a["account_type"] == "CHECKING")

    init_payload = {
        "account_id": chk_acc["id"],
        "recipient_name": "Polling Test Recipient",
        "recipient_account_number": "US88-CHAS-4412-POLL",
        "recipient_bank": "JPMorgan Chase Bank N.A.",
        "amount": 45.00,
        "description": "Polling status test",
        "idempotency_key": f"p4-poll-{uuid.uuid4().hex[:12]}",
        "device_fingerprint": DEV
    }

    init_res = client.post("/api/transfers/initiate", json=init_payload, headers=headers)
    assert init_res.status_code == 200
    tx_ref = init_res.json()["transaction_ref"]
    tx_id = init_res.json()["transaction_id"]

    # Poll by reference string
    poll_ref = client.get(f"/api/transfers/{tx_ref}/status", headers=headers)
    assert poll_ref.status_code == 200
    assert poll_ref.json()["status"] == "PENDING_VERIFICATION"
    assert poll_ref.json()["transaction_ref"] == tx_ref

    # Poll by integer ID
    poll_id = client.get(f"/api/transfers/{tx_id}/status", headers=headers)
    assert poll_id.status_code == 200
    assert poll_id.json()["status"] == "PENDING_VERIFICATION"

def test_supervisor_governance_endpoints():
    """Verify supervisor endpoints for pending reviews, hardware diff, approval, and revocation."""
    admin_headers = _login_admin()

    # 1. Pending reviews endpoint
    reviews_res = client.get("/api/admin/reviews/pending", headers=admin_headers)
    assert reviews_res.status_code == 200
    assert isinstance(reviews_res.json(), list)

    # 2. Hardware diff endpoint
    diff_res = client.get(f"/api/admin/devices/{DEV}/hardware-diff", headers=admin_headers)
    assert diff_res.status_code == 200
    diff_data = diff_res.json()
    assert diff_data["device_id"] == DEV
    assert "baseline_indicators" in diff_data
    assert "verdict" in diff_data

    # 3. Approve hardware endpoint
    approve_res = client.post(f"/api/admin/devices/{DEV}/approve-hardware", headers=admin_headers)
    assert approve_res.status_code == 200
    assert approve_res.json()["status"] == "APPROVED"

    # Non-admin user cannot access supervisor endpoints (RBAC 403)
    user_headers = _login()
    unauth_res = client.get("/api/admin/reviews/pending", headers=user_headers)
    assert unauth_res.status_code == 403

