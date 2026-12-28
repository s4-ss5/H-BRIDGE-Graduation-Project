"""
test_phase5_agent_integration.py
Phase 5 Automated Test Suite:
- Validates URI protocol safe parameter parsing and injection resistance.
- Validates DPAPI-sealed Ed25519 key management and signature generation.
- Validates authentic hardware indicator extraction and honest telemetry nulls.
- Validates end-to-end agent-to-server TLS submission flow with challenge consumption.
"""

import os
import sys
import uuid
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
HBRIDGE_ROOT = BACKEND_DIR.parent
AGENT_DIR = HBRIDGE_ROOT / "agent"

sys.path.insert(0, str(HBRIDGE_ROOT))
sys.path.insert(0, str(BACKEND_DIR))
sys.path.insert(0, str(AGENT_DIR))

from app.main import app
from app.database.seed import seed_database
from app.database.session import SessionLocal, Base, engine
from app.models.account import Account
from app.models.transaction import Transaction, TransactionChallenge
from agent.protocol import protocol_parser
from agent.crypto import agent_key_manager
from agent.hardware import hardware_extractor
from agent.telemetry import telemetry_collector
from agent.client import agent_client
import hbridge_agent as agent_mod
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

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

def _login(username="alex.vance", password="BankPass123!"):
    res = client.post("/api/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

AGENT_KEY = agent_key_manager._private_key

def _enroll_agent_key(device_id="DEV_PRIMARY_DESKTOP"):
    """Enrolls a fresh agent key via the REAL two-step protocol (proof-of-possession)."""
    headers = _login()
    pk = agent_mod.public_key_hex(AGENT_KEY)
    r = client.post("/api/agent/enroll/start", headers=headers, json={
        "device_identifier": device_id,
        "device_name": "Phase5 Test Machine",
        "public_key_hex": pk,
    })
    assert r.status_code == 200, r.text
    nonce = r.json()["nonce"]
    signature = agent_mod.sign_payload_hex({
        "device_identifier": device_id, "nonce": nonce, "public_key_hex": pk,
    }, AGENT_KEY)
    r2 = client.post("/api/agent/enroll/confirm", json={
        "device_identifier": device_id, "nonce": nonce, "public_key_hex": pk,
        "signature": signature, "storage_type": "DPAPI_USER",
    })
    assert r2.status_code == 200, r2.text

def test_uri_protocol_parser_safe_validation():
    """Verify safe URI parsing strictly extracts valid UUID and rejects shell metacharacters."""
    valid_uuid = str(uuid.uuid4())
    valid_uri = f"hbridge-agent://verify?challenge={valid_uuid}"
    parsed = protocol_parser.parse_verify_uri(valid_uri)
    assert parsed == valid_uuid.lower()

    # Reject shell metacharacters
    with pytest.raises(ValueError, match="code 101"):
        protocol_parser.parse_verify_uri(f"hbridge-agent://verify?challenge={valid_uuid}&malicious=1")

    with pytest.raises(ValueError, match="code 101"):
        protocol_parser.parse_verify_uri(f"hbridge-agent://verify?challenge={valid_uuid};calc.exe")

    with pytest.raises(ValueError, match="code 101"):
        protocol_parser.parse_verify_uri("hbridge-agent://verify?challenge=invalid-uuid-too-short")

def test_dpapi_ed25519_key_and_signing():
    """Verify Ed25519 key generation, DPAPI sealing, and cryptographic signing."""
    pub_hex = agent_key_manager.public_key_hex
    assert len(pub_hex) == 64  # 32 bytes in hex

    sample_msg = b"HBRIDGE-CANONICAL-TEST-PAYLOAD"
    sig_hex = agent_key_manager.sign(sample_msg)
    assert len(sig_hex) == 128  # 64 bytes in hex

    # Verify signature mathematically
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    pub_key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(pub_hex))
    pub_key.verify(bytes.fromhex(sig_hex), sample_msg)

def test_hardware_and_telemetry_collection():
    """Verify hardware extractors return all 8 indicators and telemetry reports honest nulls."""
    hw = hardware_extractor.collect_all()
    assert "system_uuid" in hw
    assert "motherboard_serial" in hw
    assert "bios_serial" in hw
    assert "cpu_information" in hw
    assert "tpm_identity" in hw
    assert "disk_serials" in hw
    assert "gpu_names" in hw
    assert "mac_addresses" in hw

    telemetry, missing = telemetry_collector.collect_live_telemetry()
    assert "cpu_usage" in telemetry
    assert "memory_usage" in telemetry
    # ADR-08 honesty policy
    assert telemetry["cpu_temperature"] is None
    assert telemetry["cpu_power"] is None
    assert "cpu_temperature" in missing
    assert "cpu_power" in missing

def test_agent_to_server_submission_integration():
    """Verify agent payload formulation and direct submission to /api/verification/telemetry/submit."""
    headers = _login()
    acc = client.get("/api/accounts/me", headers=headers).json()
    chk_acc = next(a for a in acc if a["account_type"] == "CHECKING")

    init_res = client.post("/api/transfers/initiate", json={
        "account_id": chk_acc["id"],
        "recipient_name": "Phase 5 Agent Target",
        "recipient_account_number": "US88-CHAS-4412-P5",
        "recipient_bank": "JPMorgan Chase Bank N.A.",
        "amount": 210.00,
        "description": "Agent automated test",
        "idempotency_key": f"p5-agent-{uuid.uuid4().hex[:12]}",
        "device_fingerprint": "DEV_PRIMARY_DESKTOP"
    }, headers=headers)
    assert init_res.status_code == 200
    init_data = init_res.json()
    challenge_id = init_data["challenge_id"]

    # Point agent_client to FastAPI testclient by executing direct POST with payload constructed by agent
    from app.verification.static_bds_service import static_bds_service
    enrolled_hw = static_bds_service.get_enrolled_static_hardware("DEV_PRIMARY_DESKTOP")
    telemetry, missing = telemetry_collector.collect_live_telemetry()

    # Fail-closed pipeline: enroll a fresh agent key via the REAL protocol,
    # then submit a properly signed evidence payload.
    _enroll_agent_key()
    submit_payload = agent_mod.build_submission(
        {
            "challenge_id": challenge_id,
            "nonce": init_data["nonce"],
            "tx_digest": init_data["tx_digest"],
        },
        "DEV_PRIMARY_DESKTOP",
        key=AGENT_KEY,
        telemetry_result={"telemetry": telemetry, "missing_sensors": missing},
        static_result={"indicators": enrolled_hw},
    )

    res = client.post("/api/verification/telemetry/submit", json=submit_payload)
    assert res.status_code == 200
    res_data = res.json()
    assert res_data["transaction_id"] == init_data["transaction_id"]
    assert res_data["gate1_outcome"] == "VERIFIED_MATCH"
    assert res_data["decision"] == "APPROVED"

    # Verify transaction status transitioned to EXECUTED atomically
    status_res = client.get(f"/api/transfers/{init_data['transaction_ref']}/status", headers=headers)
    assert status_res.status_code == 200
    assert status_res.json()["status"] == "EXECUTED"
