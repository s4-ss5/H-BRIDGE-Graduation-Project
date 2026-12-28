import requests
import json
import time

BASE_URL = "http://127.0.0.1:8000"

def run_tests():
    print("=== STARTING LIVE END-TO-END VERIFICATION INTEGRITY TESTS ===")
    
    # 1. Login with demo user
    login_res = requests.post(f"{BASE_URL}/api/auth/login", json={
        "username": "alex.vance",
        "password": "BankPass123!"
    })
    assert login_res.status_code == 200, f"Login failed: {login_res.text}"
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print("[1] Authentication successful for demo user.")

    # 2. Get accounts
    acc_res = requests.get(f"{BASE_URL}/api/accounts/me", headers=headers)
    assert acc_res.status_code == 200, f"Accounts fetch failed: {acc_res.text}"
    accounts = acc_res.json()
    account_id = accounts[0]["id"]
    print(f"[2] Account fetched: ID {account_id}, balance: ${accounts[0]['balance']}")

    # 3. Test A: Transfer with INSUFFICIENT KEYSTROKES (e.g. 0 keys)
    tx_res = requests.post(f"{BASE_URL}/api/transfers", headers=headers, json={
        "account_id": account_id,
        "recipient_name": "Elena Rostova",
        "recipient_account_number": "US89APEX0092817462",
        "recipient_bank": "Silicon Valley Bank",
        "amount": 100.0,
        "description": "0-key test",
        "idempotency_key": f"test-0key-{time.time()}"
    })
    assert tx_res.status_code == 200, f"Transfer initiate failed: {tx_res.text}"
    tx_id = tx_res.json()["id"]

    verify_0key = requests.post(f"{BASE_URL}/api/verification/verify", headers=headers, json={
        "transaction_id": tx_id,
        "key_events": [],
        "mouse_events": []
    })
    assert verify_0key.status_code == 200, f"Verification failed: {verify_0key.text}"
    v_data = verify_0key.json()
    print(f"[3] Test A (0 keystrokes): Decision = {v_data['decision']}, Reason = {v_data['reason']}")
    assert v_data["decision"] == "STEP_UP_REQUIRED", f"Expected STEP_UP_REQUIRED, got {v_data['decision']}"
    assert v_data["security_email_sent"] is True, "Expected security_email_sent to be True"

    # 4. Test B: User Denies via Email Alert -> BLOCKED
    deny_res = requests.post(f"{BASE_URL}/api/verification/email-decision", headers=headers, json={
        "transaction_id": tx_id,
        "action": "DENY"
    })
    assert deny_res.status_code == 200, f"Email decision failed: {deny_res.text}"
    d_data = deny_res.json()
    print(f"[4] Test B (Email DENY): Status = {d_data['status']}, Message = {d_data['message']}")
    assert d_data["status"] == "BLOCKED", f"Expected BLOCKED, got {d_data['status']}"

    # Verify status in database
    chk_tx = requests.get(f"{BASE_URL}/api/transfers/{tx_id}", headers=headers).json()
    assert chk_tx["status"] == "REJECTED", f"Expected tx status REJECTED, got {chk_tx['status']}"
    print(f"[4] Verified transaction #{tx_id} is permanently REJECTED / BLOCKED in database.")

    # 5. Test C: Transfer with ANOMALOUS / GIBBERISH KEYSTROKES (Altered Dwells & Timings)
    # Synthesize 15 keystrokes with abnormal dwell time (350ms vs 100ms baseline) and abnormal flight time (600ms)
    anom_keys = []
    t = time.time()
    for i in range(15):
        key = chr(ord('a') + (i % 26))
        anom_keys.append({"Key": key, "Event": "keydown", "Epoch": t})
        t += 0.350  # 350ms dwell
        anom_keys.append({"Key": key, "Event": "keyup", "Epoch": t})
        t += 0.600  # 600ms flight

    tx_res2 = requests.post(f"{BASE_URL}/api/transfers", headers=headers, json={
        "account_id": account_id,
        "recipient_name": "Elena Rostova",
        "recipient_account_number": "US89APEX0092817462",
        "recipient_bank": "Silicon Valley Bank",
        "amount": 150.0,
        "description": "Anomalous typing test",
        "idempotency_key": f"test-anom-{time.time()}"
    })
    tx_id2 = tx_res2.json()["id"]

    verify_anom = requests.post(f"{BASE_URL}/api/verification/verify", headers=headers, json={
        "transaction_id": tx_id2,
        "key_events": anom_keys,
        "mouse_events": []
    })
    v2_data = verify_anom.json()
    print(f"[5] Test C (Anomalous typing pattern): Decision = {v2_data['decision']}, BHS Score = {v2_data['bhs_score']}")
    assert v2_data["decision"] == "STEP_UP_REQUIRED", f"Expected STEP_UP_REQUIRED, got {v2_data['decision']}"
    assert v2_data["security_email_sent"] is True

    # 6. Test D: User Approves via Email Alert -> APPROVED & EXECUTED
    approve_res = requests.post(f"{BASE_URL}/api/verification/email-decision", headers=headers, json={
        "transaction_id": tx_id2,
        "action": "APPROVE"
    })
    assert approve_res.status_code == 200, f"Approve failed: {approve_res.text}"
    app_data = approve_res.json()
    print(f"[6] Test D (Email APPROVE): Status = {app_data['status']}, Message = {app_data['message']}")
    assert app_data["status"] == "APPROVED", f"Expected APPROVED, got {app_data['status']}"

    chk_tx2 = requests.get(f"{BASE_URL}/api/transfers/{tx_id2}", headers=headers).json()
    assert chk_tx2["status"] in ("APPROVED", "EXECUTED"), f"Expected tx status APPROVED or EXECUTED, got {chk_tx2['status']}"
    print(f"[6] Verified transaction #{tx_id2} is APPROVED & EXECUTED in database.")

    # 7. Test E: Transfer with GENUINE KEYSTROKES matching enrolled profile
    prof_res = requests.get(f"{BASE_URL}/api/admin/profiles", headers=headers).json()
    my_prof = [p for p in prof_res if p["user_id"] == 1][0]
    print("my_prof structure:", my_prof)
    bhs_data = my_prof.get("bhs_profile", my_prof.get("profile", my_prof))
    dw = float(bhs_data.get("dwell_mean", 0.089))
    fl = float(bhs_data.get("flight_mean", 0.388))

    gen_keys = []
    t = time.time()
    for i in range(25):
        key = chr(ord('a') + (i % 26))
        gen_keys.append({"Key": key, "Event": "keydown", "Epoch": t})
        t += dw
        gen_keys.append({"Key": key, "Event": "keyup", "Epoch": t})
        t += fl

    # Add natural mouse movement
    gen_mouse = []
    mt = time.time()
    for j in range(12):
        gen_mouse.append({
            "Event": "movement",
            "Coordinates": [100 + j * 15, 200 + j * 10],
            "Epoch": mt,
            "MovementID": 1
        })
        mt += 0.025

    tx_res3 = requests.post(f"{BASE_URL}/api/transfers", headers=headers, json={
        "account_id": account_id,
        "recipient_name": "Elena Rostova",
        "recipient_account_number": "US89APEX0092817462",
        "recipient_bank": "Silicon Valley Bank",
        "amount": 75.0,
        "description": "Genuine typing test",
        "idempotency_key": f"test-gen-{time.time()}"
    })
    tx_id3 = tx_res3.json()["id"]

    verify_gen = requests.post(f"{BASE_URL}/api/verification/verify", headers=headers, json={
        "transaction_id": tx_id3,
        "key_events": gen_keys,
        "mouse_events": gen_mouse
    })
    v3_data = verify_gen.json()
    print(f"[7] Test E (Genuine matching pattern): Decision = {v3_data['decision']}, BHS Score = {v3_data['bhs_score']}, Hybrid = {v3_data['hybrid_score']}")
    assert v3_data["decision"] == "APPROVED", f"Expected APPROVED, got {v3_data['decision']}"
    assert v3_data["security_email_sent"] is False

    print("\n=======================================================")
    print(">>> ALL LIVE INTEGRATION TESTS PASSED 100% SUCCESSFULLY! <<<")
    print("=======================================================")

if __name__ == "__main__":
    run_tests()
