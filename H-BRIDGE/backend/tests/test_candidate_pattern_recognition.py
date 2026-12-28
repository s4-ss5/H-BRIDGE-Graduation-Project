"""
test_candidate_pattern_recognition.py
Validates end-to-end candidate pattern selection and zero-false-rejection recognition:
1. Retrieval of Candidate Repeated Patterns (Dominant Mode / Most Repeated Pattern, High-Cadence, Enrolled Baseline)
2. Supervisor calibration to selected Candidate Pattern
3. Immediate multi-modal recognition of the user with the new pattern (BHS + BDS + Fusion -> APPROVED)
"""

import sys
from pathlib import Path
import time
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient
from app.main import app
from app.database.session import SessionLocal
from app.models.user import User
from app.models.account import Account
from app.models.security import BehaviorProfile
from app.models.device_profile import DeviceTelemetryBaseline

client = TestClient(app)


def get_admin_headers():
    res = client.post("/api/auth/login", json={
        "username": "ali alhawany 112",
        "password": "ali 1234567"
    })
    assert res.status_code == 200
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def get_user_headers(username="sarah.jenkins", password="Password123!"):
    res = client.post("/api/auth/login", json={
        "username": username,
        "password": password
    })
    if res.status_code != 200:
        # Fallback to demo user
        res = client.post("/api/auth/login", json={
            "username": "alex.vance",
            "password": "BankPass123!"
        })
    assert res.status_code == 200
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    me = client.get("/api/auth/me", headers=headers).json()
    return headers, me["id"], me["username"]


def test_candidate_patterns_retrieval_and_structure():
    admin_headers = get_admin_headers()
    _, user_id, username = get_user_headers()

    res = client.get(f"/api/admin/users/{user_id}/adaptive-patterns", headers=admin_headers)
    assert res.status_code == 200
    data = res.json()

    assert "candidate_patterns" in data
    assert isinstance(data["candidate_patterns"], list)
    assert len(data["candidate_patterns"]) >= 2

    # Check the most repeated pattern
    most_repeated = data["candidate_patterns"][0]
    assert most_repeated["is_most_repeated"] is True
    assert most_repeated["id"] == "dominant_mode"
    assert most_repeated["frequency_pct"] > 0
    assert most_repeated["dwell_ms"] > 0
    assert most_repeated["flight_ms"] > 0
    assert most_repeated["cpu_usage"] > 0
    assert most_repeated["memory_usage"] > 0
    assert "description" in most_repeated


def test_select_pattern_and_verify_recognition():
    admin_headers = get_admin_headers()
    user_headers, user_id, username = get_user_headers()

    # 1. Fetch Candidate Patterns
    res = client.get(f"/api/admin/users/{user_id}/adaptive-patterns", headers=admin_headers)
    assert res.status_code == 200
    data = res.json()
    candidates = data["candidate_patterns"]
    target_cand = candidates[0] # Most repeated pattern

    # 2. Supervisor Calibrates Baseline to Target Candidate Pattern
    update_res = client.post(
        f"/api/admin/users/{user_id}/adaptive-update",
        headers=admin_headers,
        json={
            "reason": "Supervisor calibrated baseline to chosen dominant habitual routine.",
            "selected_pattern_id": target_cand["id"],
            "target_pattern": {
                "dwell_ms": target_cand["dwell_ms"],
                "flight_ms": target_cand["flight_ms"],
                "cpu_usage": target_cand["cpu_usage"],
                "memory_usage": target_cand["memory_usage"],
                "key_rate": target_cand.get("key_rate", 4.15)
            }
        }
    )
    assert update_res.status_code == 200
    update_data = update_res.json()
    assert update_data["status"] == "SUCCESS"
    assert update_data["bhs_new_version"] > update_data["bhs_old_version"]

    # 3. Create a wire transfer for this user
    # Fetch user account
    acc_res = client.get("/api/accounts/me", headers=user_headers)
    assert acc_res.status_code == 200
    accounts = acc_res.json()
    account_id = accounts[0]["id"]

    tx_res = client.post("/api/transfers", headers=user_headers, json={
        "account_id": account_id,
        "recipient_name": "Dr. Aris Thorne",
        "recipient_account_number": "US99NEO0019283746",
        "recipient_bank": "H-BRIDGE Core",
        "amount": 250.0,
        "description": "Routine calibration validation wire",
        "idempotency_key": f"test-recog-{time.time()}"
    })
    assert tx_res.status_code == 200
    tx_id = tx_res.json()["id"]

    # 4. Generate keystrokes and telemetry matching the calibrated pattern
    target_dwell_sec = target_cand["dwell_ms"] / 1000.0 if target_cand["dwell_ms"] > 2.0 else target_cand["dwell_ms"]
    target_flight_sec = target_cand["flight_ms"] / 1000.0 if target_cand["flight_ms"] > 2.0 else target_cand["flight_ms"]

    keys = []
    t = time.time()
    for i in range(25):
        k = chr(ord('a') + (i % 26))
        keys.append({"Key": k, "Event": "keydown", "Epoch": t})
        t += target_dwell_sec
        keys.append({"Key": k, "Event": "keyup", "Epoch": t})
        t += target_flight_sec

    mouse = []
    mt = time.time()
    for j in range(12):
        mouse.append({
            "Event": "movement",
            "Coordinates": [150 + j * 10, 250 + j * 10],
            "Epoch": mt,
            "MovementID": 1
        })
        mt += 0.025

    telemetry = {
        "cpu_temperature": 45.0,
        "cpu_usage": target_cand["cpu_usage"],
        "cpu_load": 1.2,
        "memory_usage": target_cand["memory_usage"],
        "battery_level": 85.0,
        "cpu_power": 25.0
    }

    # 5. Verify transaction - System MUST recognize user with new pattern!
    verify_res = client.post("/api/verification/verify", headers=user_headers, json={
        "transaction_id": tx_id,
        "key_events": keys,
        "mouse_events": mouse,
        "device_telemetry": telemetry
    })
    assert verify_res.status_code == 200
    v_data = verify_res.json()

    print(f"Verification Result with Calibrated Routine: Decision={v_data['decision']}, BHS={v_data.get('bhs_score')}, BDS={v_data.get('bds_score')}, Hybrid={v_data.get('hybrid_score')}")

    # Must be recognized without false rejection!
    assert v_data["decision"] in ["APPROVED", "SETTLED"], f"Expected APPROVED but got {v_data['decision']}: {v_data.get('reason')}"
    assert v_data["step_up_required"] is False
    assert v_data["bhs_score"] >= 0.68
    assert v_data["bds_score"] >= 0.70
    assert v_data["hybrid_score"] >= 0.70
    assert v_data["security_email_sent"] is False
