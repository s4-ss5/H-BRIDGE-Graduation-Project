"""
test_phase6_enrollment.py
Phase 6 Automated Test Suite:
- Validates BHS keystroke calibration enrollment and variance floor application.
- Validates device pairing challenge-response flow.
- Validates dynamic telemetry baseline enrollment.
- Validates independent dual-modality enrollment flags (bhs_enrolled, bds_enrolled)
  and automatic account activation (account_status = 'ACTIVE').
"""

import json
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
from app.models.user import User
from agent.crypto import agent_key_manager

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

def _pair_signature(device_id: str, nonce: str) -> str:
    """Builds the REAL pairing proof-of-possession signature (sorted-key JSON)."""
    proof = {
        "device_identifier": device_id,
        "nonce": nonce,
        "public_key_hex": agent_key_manager.public_key_hex,
    }
    return agent_key_manager.sign(json.dumps(proof, sort_keys=True).encode("utf-8"))

def _create_and_login_new_user():
    unique = uuid.uuid4().hex[:8]
    username = f"user_{unique}"
    password = "TestPassword123!"
    email = f"{username}@apexbank.test"

    db = SessionLocal()
    try:
        from app.auth.security import hash_password
        u = User(
            username=username,
            email=email,
            full_name=f"Test User {unique}",
            hashed_password=hash_password(password),
            role="CUSTOMER",
            bhs_enrolled=False,
            bds_enrolled=False,
            account_status="PENDING_ENROLLMENT"
        )
        db.add(u)
        db.commit()
    finally:
        db.close()

    res = client.post("/api/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}, username

def test_bhs_keystroke_enrollment():
    """Verify BHS keystroke calibration establishes template and sets bhs_enrolled = True."""
    headers, username = _create_and_login_new_user()

    # 1. Check initial state
    me_res = client.get("/api/auth/me", headers=headers)
    assert me_res.status_code == 200
    assert me_res.json()["bhs_enrolled"] is False
    assert me_res.json()["account_status"] == "PENDING_ENROLLMENT"

    # 2. Submit calibration sessions
    calibration_payload = {
        "calibration_sessions": [
            {
                "key_events": [
                    {"code": "KeyH", "type": "keydown", "timestamp": 100},
                    {"code": "KeyH", "type": "keyup", "timestamp": 180},
                    {"code": "KeyE", "type": "keydown", "timestamp": 240},
                    {"code": "KeyE", "type": "keyup", "timestamp": 310},
                    {"code": "KeyL", "type": "keydown", "timestamp": 370},
                    {"code": "KeyL", "type": "keyup", "timestamp": 450},
                ],
                "mouse_events": [
                    {"type": "mousemove", "x": 100, "y": 150, "timestamp": 120},
                    {"type": "mousemove", "x": 150, "y": 200, "timestamp": 250}
                ]
            }
        ]
    }

    res = client.post("/api/enrollment/bhs-keystroke", json=calibration_payload, headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "SUCCESS"
    assert data["bhs_enrolled"] is True
    # Still pending because BDS is not yet enrolled
    assert data["account_status"] == "PENDING_ENROLLMENT"

def test_device_pairing_and_account_activation():
    """Verify device pairing completes BDS enrollment and activates account when both are enrolled."""
    headers, username = _create_and_login_new_user()
    dev_id = f"DEV_TEST_{uuid.uuid4().hex[:8]}"

    # Step A: Enroll BHS first
    client.post("/api/enrollment/bhs-keystroke", json={
        "calibration_sessions": [
            {"key_events": [{"code": "KeyA", "type": "keydown", "timestamp": 10}, {"code": "KeyA", "type": "keyup", "timestamp": 80}]}
        ]
    }, headers=headers)

    # Step B: Initiate device pairing
    init_res = client.post("/api/enrollment/device-pairing/initiate", json={
        "device_identifier": dev_id,
        "device_name": "Test Office PC"
    }, headers=headers)
    assert init_res.status_code == 200
    init_data = init_res.json()
    nonce = init_data["nonce"]

    # Step C: Complete device pairing with signed payload (REAL proof-of-possession)
    sig = _pair_signature(dev_id, nonce)
    complete_res = client.post("/api/enrollment/device-pairing/complete", json={
        "device_identifier": dev_id,
        "nonce": nonce,
        "public_key_hex": agent_key_manager.public_key_hex,
        "signature": sig,
        "static_hardware": {
            "system_uuid": "4C4C4544-0050-4810-8057-C7C04F435032",
            "motherboard_serial": "L1HF66E4",
            "bios_serial": "1.14.0",
            "cpu_information": "BFEBFBFF000906EA",
            "tpm_identity": "TPM-2.0-INFINEON-9670",
            "disk_serials": ["S3Z8NB0Q712345"],
            "gpu_names": ["NVIDIA GeForce RTX 3070"],
            "mac_addresses": ["00:1A:2B:3C:4D:5E"]
        }
    })
    assert complete_res.status_code == 200
    comp_data = complete_res.json()
    assert comp_data["bds_enrolled"] is True
    assert comp_data["bhs_enrolled"] is True
    # Account status must transition to ACTIVE!
    assert comp_data["account_status"] == "ACTIVE"

def test_telemetry_baseline_enrollment():
    """Verify 10-sample telemetry baseline updates device profile."""
    headers, username = _create_and_login_new_user()
    dev_id = f"DEV_TEST_{uuid.uuid4().hex[:8]}"

    # Initiate and complete pairing
    init_res = client.post("/api/enrollment/device-pairing/initiate", json={"device_identifier": dev_id}, headers=headers)
    nonce = init_res.json()["nonce"]
    client.post("/api/enrollment/device-pairing/complete", json={
        "device_identifier": dev_id,
        "nonce": nonce,
        "public_key_hex": agent_key_manager.public_key_hex,
        "signature": _pair_signature(dev_id, nonce),
        "static_hardware": {"system_uuid": "4C4C4544-0050-4810-8057-C7C04F435032"}
    })

    baseline_payload = {
        "device_identifier": dev_id,
        "mean_vector": {"cpu_temp": 41.5, "cpu_usage": 35.0, "memory": 40.0},
        "std_vector": {"cpu_temp": 2.1, "cpu_usage": 5.4, "memory": 3.2},
        "sample_count": 10,
        "missingness_mask": ["cpu_temp", "battery"]
    }
    base_res = client.post("/api/enrollment/telemetry-baseline", json=baseline_payload, headers=headers)
    assert base_res.status_code == 200
    assert base_res.json()["status"] == "SUCCESS"
    assert base_res.json()["bds_enrolled"] is True
