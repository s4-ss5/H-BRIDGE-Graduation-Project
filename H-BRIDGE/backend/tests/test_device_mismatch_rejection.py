"""
test_device_mismatch_rejection.py
Validates that:
1. An unauthorized device attempting a transaction on an enrolled account is REJECTED by Gate 1 (DEFINITE_MISMATCH).
2. The authentic enrolled device matches and is APPROVED.
3. BDS dynamic telemetry remains stable under normal desktop load variance.
"""

import time
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_device_mismatch_rejection_and_stability():
    # 1. Register a new user from their device (Device A)
    unique_user = f"user_bds_test_{int(time.time())}"
    enroll_payload = {
        "full_name": "Device Test User",
        "username": unique_user,
        "email": f"{unique_user}@apexbank.internal",
        "password": "Password123!",
        "device_info": {
            "device_identifier": f"DEV_{unique_user.upper()}_LAPTOP",
            "device_name": "Legitimate User Laptop",
            "platform": "Windows Desktop",
            "browser": "Chrome Browser",
            "hardware_concurrency": 8,
            "device_memory": 16,
            "screen_resolution": "1920x1080",
            "gpu_renderer": "Intel(R) Iris(R) Xe Graphics",
            "gpu_vendor": "Intel",
            "device_token": f"DEV_{unique_user.upper()}_LAPTOP",
            "device_hardware_hash": "a1b2c3d4"
        },
        "collect_agent_hardware": False,
        "calibration_sessions": [
            {
                "key_events": [
                    {"Key": "a", "Event": "keydown", "Epoch": 100.0},
                    {"Key": "a", "Event": "keyup", "Epoch": 100.12},
                    {"Key": "p", "Event": "keydown", "Epoch": 100.25},
                    {"Key": "p", "Event": "keyup", "Epoch": 100.37}
                ],
                "mouse_events": []
            }
        ]
    }

    enroll_res = client.post("/api/auth/enroll", json=enroll_payload)
    assert enroll_res.status_code == 200, f"Enroll failed: {enroll_res.text}"
    token = enroll_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Retrieve user account
    acc_res = client.get("/api/accounts/me", headers=headers)
    assert acc_res.status_code == 200
    account_id = acc_res.json()[0]["id"]

    # 3. Create a wire transfer
    tx_res = client.post("/api/transfers", headers=headers, json={
        "account_id": account_id,
        "recipient_name": "Test Beneficiary",
        "recipient_account_number": "US99NEO0019283746",
        "recipient_bank": "Apex Core",
        "amount": 150.0,
        "description": "Device security test",
        "idempotency_key": f"tx-dev-test-{time.time()}"
    })
    assert tx_res.status_code == 200
    tx_id = tx_res.json()["id"]

    # 4. ATTEMPT 1: Stolen credentials from an UNAPPROVED foreign device (Device B)
    # The attacker passes a different device_identifier and different hardware (NVIDIA GPU, 16 cores)
    fraud_res = client.post("/api/verification/verify", headers=headers, json={
        "transaction_id": tx_id,
        "device_identifier": "DEV_ATTACKER_MACHINE_99",
        "static_hardware": {
            "platform": "Windows Desktop",
            "browser": "Chrome",
            "gpu_renderer": "NVIDIA GeForce RTX 4090",
            "hardware_concurrency": 16,
            "device_memory": 32,
            "screen_resolution": "3840x2160",
            "device_token": "DEV_ATTACKER_MACHINE_99",
            "device_hardware_hash": "f9e8d7c6"
        },
        "device_telemetry": {
            "cpu_usage": 25.0,
            "memory_usage": 45.0,
            "cpu_load": 1.1,
            "sensor_status": {
                "cpu_usage": "MEASURED",
                "memory_usage": "MEASURED",
                "cpu_load": "ESTIMATED",
                "cpu_temperature": "NOT_APPLICABLE",
                "battery_level": "NOT_APPLICABLE",
                "cpu_power": "NOT_APPLICABLE"
            }
        }
    })
    assert fraud_res.status_code == 200
    f_data = fraud_res.json()
    assert f_data["decision"] == "REJECTED", f"Expected REJECTED on foreign device but got {f_data['decision']}"
    assert f_data["gate1_outcome"] == "DEFINITE_MISMATCH"
    assert "Gate 1 hardware identity check failed" in f_data["reason"]

    # 5. ATTEMPT 2: Legitimate transfer from the ENROLLED device (Device A)
    # Create another transfer
    tx2_res = client.post("/api/transfers", headers=headers, json={
        "account_id": account_id,
        "recipient_name": "Test Beneficiary",
        "recipient_account_number": "US99NEO0019283746",
        "recipient_bank": "Apex Core",
        "amount": 50.0,
        "description": "Legitimate device wire",
        "idempotency_key": f"tx-dev-ok-{time.time()}"
    })
    assert tx2_res.status_code == 200
    tx2_id = tx2_res.json()["id"]

    # Match keystrokes to user baseline
    keys = []
    t = time.time()
    for i in range(20):
        k = chr(ord('a') + (i % 26))
        keys.append({"Key": k, "Event": "keydown", "Epoch": t})
        t += 0.12
        keys.append({"Key": k, "Event": "keyup", "Epoch": t})
        t += 0.15

    ok_res = client.post("/api/verification/verify", headers=headers, json={
        "transaction_id": tx2_id,
        "device_identifier": f"DEV_{unique_user.upper()}_LAPTOP",
        "static_hardware": {
            "platform": "Windows Desktop",
            "browser": "Chrome Browser",
            "gpu_renderer": "Intel(R) Iris(R) Xe Graphics",
            "gpu_vendor": "Intel",
            "hardware_concurrency": 8,
            "device_memory": 16,
            "screen_resolution": "1920x1080",
            "device_token": f"DEV_{unique_user.upper()}_LAPTOP",
            "device_hardware_hash": "a1b2c3d4"
        },
        "key_events": keys,
        # Fluctuation in CPU from 15% to 26% should NOT crash BDS score:
        "device_telemetry": {
            "cpu_usage": 26.0,
            "memory_usage": 44.0,
            "cpu_load": 1.2,
            "sensor_status": {
                "cpu_usage": "MEASURED",
                "memory_usage": "MEASURED",
                "cpu_load": "ESTIMATED",
                "cpu_temperature": "NOT_APPLICABLE",
                "battery_level": "NOT_APPLICABLE",
                "cpu_power": "NOT_APPLICABLE"
            }
        }
    })
    assert ok_res.status_code == 200
    ok_data = ok_res.json()
    assert ok_data["gate1_outcome"] == "VERIFIED_MATCH", f"Expected VERIFIED_MATCH on legitimate device: {ok_data.get('reason')}"
    assert ok_data["bds_score"] >= 0.85, f"BDS score should remain high and stable: {ok_data.get('bds_score')}"
    assert ok_data["decision"] in ["APPROVED", "SETTLED"], f"Expected APPROVED but got {ok_data['decision']}"
