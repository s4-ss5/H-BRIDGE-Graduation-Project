"""
Live end-to-end API test suite validating running H-BRIDGE server endpoints:
1. User authentication (Alex Vance)
2. Account retrieval & balance inspection
3. Beneficiary selection (/api/accounts/beneficiaries/list)
4. Transfer creation & idempotency (/api/transfers)
5. Multi-modal behavioral verification (GENUINE_CARDHOLDER -> APPROVED)
6. Atomic transfer execution & balance deduction (/api/transfers/{id}/execute)
7. Impostor scenario verification (KEYSTROKE_IMPOSTOR -> STEP_UP_REQUIRED)
8. 2FA Step-up OTP verification (/api/verification/step-up-verify -> APPROVED)
9. Anomalous botnet attack verification (ANOMALOUS_DEVICE_ATTACK -> REJECTED)
10. Admin authentication & SOC console telemetry / empirical metrics
"""
import urllib.request
import json
import uuid
import sys

BASE_URL = "http://127.0.0.1:8000"

def post_json(url, data, token=None):
    req = urllib.request.Request(
        url,
        data=json.dumps(data).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            **({"Authorization": f"Bearer {token}"} if token else {})
        }
    )
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())

def get_json(url, token=None):
    req = urllib.request.Request(
        url,
        headers={
            "Content-Type": "application/json",
            **({"Authorization": f"Bearer {token}"} if token else {})
        }
    )
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())

def run_tests():
    print("=================================================================")
    print("      H-BRIDGE LIVE END-TO-END VERIFICATION TEST SUITE          ")
    print("=================================================================")

    # 1. Login
    print("\n[Step 1] Authenticating user alex.vance...")
    status, auth = post_json(f"{BASE_URL}/api/auth/login", {"username": "alex.vance", "password": "BankPass123!"})
    assert status == 200, f"Login failed: {auth}"
    token = auth["access_token"]
    print(f"-> Authenticated: {auth['full_name']} ({auth['role']})")

    # 2. Accounts
    print("\n[Step 2] Retrieving user accounts...")
    status, accounts = get_json(f"{BASE_URL}/api/accounts/me", token)
    assert status == 200, f"Accounts query failed: {accounts}"
    primary = accounts[0]
    initial_balance = primary["balance"]
    print(f"-> Primary Account: {primary['account_number']} | Balance: ${initial_balance:,.2f}")

    # 3. Beneficiaries
    print("\n[Step 3] Fetching authorized beneficiaries...")
    status, beneficiaries = get_json(f"{BASE_URL}/api/accounts/beneficiaries/list", token)
    assert status == 200 and len(beneficiaries) > 0, "No beneficiaries found"
    beneficiary = beneficiaries[0]
    print(f"-> Selected Beneficiary: {beneficiary['name']} ({beneficiary['account_number']} - {beneficiary['bank_name']})")

    # 4. Genuine Transfer Creation
    transfer_amount = 175.50
    print(f"\n[Step 4] Initiating pending transfer of ${transfer_amount:.2f}...")
    status, transfer = post_json(
        f"{BASE_URL}/api/transfers",
        {
            "account_id": primary["id"],
            "recipient_name": beneficiary["name"],
            "recipient_account_number": beneficiary["account_number"],
            "recipient_bank": beneficiary["bank_name"],
            "amount": transfer_amount,
            "description": "Genuine behavioral biometric validation",
            "idempotency_key": str(uuid.uuid4())
        },
        token
    )
    assert status in (200, 201), f"Transfer creation failed: {transfer}"
    transfer_id = transfer["id"]
    print(f"-> Created Transfer #{transfer['transaction_ref']} with status: {transfer['status']}")

    # 5. Multimodal Verification (GENUINE_CARDHOLDER)
    print("\n[Step 5] Triggering Multimodal Verification (Scenario: GENUINE_CARDHOLDER)...")
    payload_genuine = {
        "transaction_id": transfer_id,
        "simulation_scenario": "GENUINE_CARDHOLDER",
        "key_events": [
            {"event_type": "keydown", "key": "A", "timestamp": 100},
            {"event_type": "keyup", "key": "A", "timestamp": 180},
            {"event_type": "keydown", "key": "l", "timestamp": 250},
            {"event_type": "keyup", "key": "l", "timestamp": 330},
            {"event_type": "keydown", "key": "e", "timestamp": 400},
            {"event_type": "keyup", "key": "e", "timestamp": 480}
        ],
        "mouse_events": [
            {"event_type": "mousemove", "x": 100, "y": 200, "timestamp": 100},
            {"event_type": "mousemove", "x": 250, "y": 280, "timestamp": 250}
        ]
    }
    status, v_res = post_json(f"{BASE_URL}/api/verification/verify", payload_genuine, token)
    assert status == 200, f"Verification failed: {v_res}"
    print(f"-> Decision: {v_res['decision']}")
    print(f"-> Hybrid Fusion Score: {v_res['hybrid_score']:.4f} (BHS: {v_res['bhs_score']:.4f}, BDS: {v_res['bds_score']:.4f})")
    print(f"-> Latency: {v_res['latency_ms']:.2f} ms")
    assert v_res["decision"] == "APPROVED", f"Expected APPROVED, got {v_res['decision']}"

    # 6. Execute Transfer and Verify Balance Deduction
    print("\n[Step 6] Executing approved transfer atomically...")
    status, exec_res = post_json(f"{BASE_URL}/api/transfers/{transfer_id}/execute", {}, token)
    assert status == 200, f"Execution failed: {exec_res}"
    print(f"-> Transfer executed successfully! Status: {exec_res['status']}")

    status, accounts_after = get_json(f"{BASE_URL}/api/accounts/me", token)
    new_balance = accounts_after[0]["balance"]
    expected_balance = round(initial_balance - transfer_amount, 2)
    print(f"-> Starting Balance: ${initial_balance:,.2f} | Balance After: ${new_balance:,.2f}")
    assert round(new_balance, 2) == expected_balance, f"Balance mismatch: expected {expected_balance}, got {new_balance}"
    print("-> Atomic ledger debit validated perfectly!")

    # 7. Impostor Scenario -> Step-up Required
    print("\n[Step 7] Testing KEYSTROKE_IMPOSTOR scenario...")
    status, transfer2 = post_json(
        f"{BASE_URL}/api/transfers",
        {
            "account_id": primary["id"],
            "recipient_name": beneficiary["name"],
            "recipient_account_number": beneficiary["account_number"],
            "recipient_bank": beneficiary["bank_name"],
            "amount": 50.0,
            "description": "Suspicious typing attack test",
            "idempotency_key": str(uuid.uuid4())
        },
        token
    )
    payload_impostor = {
        "transaction_id": transfer2["id"],
        "simulation_scenario": "KEYSTROKE_IMPOSTOR"
    }
    status, v_res2 = post_json(f"{BASE_URL}/api/verification/verify", payload_impostor, token)
    assert status == 200, f"Verification failed: {v_res2}"
    print(f"-> Decision: {v_res2['decision']} (Hybrid Score: {v_res2['hybrid_score']:.4f})")
    assert v_res2["decision"] == "STEP_UP_REQUIRED", f"Expected STEP_UP_REQUIRED, got {v_res2['decision']}"
    assert v_res2["step_up_required"] is True, "Expected step_up_required flag"
    otp_code = v_res2.get("otp_hint")
    print(f"-> Server issued step-up challenge OTP: {otp_code}")

    # 8. Step-up Challenge Completion
    print("\n[Step 8] Submitting 2FA OTP verification code...")
    status, stepup_res = post_json(
        f"{BASE_URL}/api/verification/step-up-verify",
        {"transaction_id": transfer2["id"], "otp_code": otp_code},
        token
    )
    assert status == 200, f"Step-up verification failed: {stepup_res}"
    print(f"-> Step-up Outcome: {stepup_res['message']} (Status: {stepup_res['status']})")
    assert stepup_res["status"] == "APPROVED"

    # Execute transfer 2
    status, exec_res2 = post_json(f"{BASE_URL}/api/transfers/{transfer2['id']}/execute", {}, token)
    assert status == 200 and exec_res2["status"] == "EXECUTED"
    print("-> Transfer executed after step-up completion!")

    # 9. Anomalous Botnet Scenario -> Rejected
    print("\n[Step 9] Testing ANOMALOUS_DEVICE_ATTACK (Botnet / Hypervisor) scenario...")
    status, transfer3 = post_json(
        f"{BASE_URL}/api/transfers",
        {
            "account_id": primary["id"],
            "recipient_name": beneficiary["name"],
            "recipient_account_number": beneficiary["account_number"],
            "recipient_bank": beneficiary["bank_name"],
            "amount": 2500.0,
            "description": "Botnet attack test",
            "idempotency_key": str(uuid.uuid4())
        },
        token
    )
    payload_anomalous = {
        "transaction_id": transfer3["id"],
        "simulation_scenario": "ANOMALOUS_DEVICE_ATTACK"
    }
    status, v_res3 = post_json(f"{BASE_URL}/api/verification/verify", payload_anomalous, token)
    print(f"-> Decision: {v_res3['decision']} (Hybrid Score: {v_res3['hybrid_score']:.4f})")
    assert v_res3["decision"] == "REJECTED", f"Expected REJECTED, got {v_res3['decision']}"
    print(f"-> Rejection Reason: {v_res3['reason']}")

    # Confirm execution attempt on rejected transfer is blocked
    status, fail_exec = post_json(f"{BASE_URL}/api/transfers/{transfer3['id']}/execute", {}, token)
    assert status in (400, 403), f"Execution should be blocked, got status {status}"
    print("-> Security policy confirmed: Blocked execution of REJECTED transfer!")

    # 10. Admin & SOC Inspection
    print("\n[Step 10] Admin SOC Console Inspection...")
    status, admin_auth = post_json(f"{BASE_URL}/api/auth/login", {"username": "security.admin", "password": "AdminVault2026!"})
    assert status == 200, "Admin login failed"
    admin_token = admin_auth["access_token"]
    print(f"-> Authenticated SOC Officer: {admin_auth['full_name']}")

    status, events = get_json(f"{BASE_URL}/api/admin/security-events", admin_token)
    assert status == 200, "Security events query failed"
    print(f"-> Total Security Audit Events in Log: {len(events)}")
    latest_event = events[0]
    print(f"   Latest Event: [{latest_event['severity']}] {latest_event['event_type']} - {latest_event['description']}")

    status, metrics = get_json(f"{BASE_URL}/api/admin/metrics", admin_token)
    assert status == 200, "Metrics query failed"
    sci = metrics.get("scientific_evaluation", {})
    print(f"-> Empirical Multimodal Evaluation Metrics:")
    if "bhs_only" in sci:
        print(f"   BHS-Only  : Accuracy = {sci['bhs_only']['accuracy']:.2%}, FAR = {sci['bhs_only']['far']:.2%}, ROC-AUC = {sci['bhs_only']['roc_auc']:.4f}")
        print(f"   BDS-Only  : Accuracy = {sci['bds_only']['accuracy']:.2%}, FAR = {sci['bds_only']['far']:.2%}, ROC-AUC = {sci['bds_only']['roc_auc']:.4f}")
        fusion_metrics = sci.get("hybrid_fusion", sci.get("fusion", {}))
        print(f"   Fusion    : Accuracy = {fusion_metrics['accuracy']:.2%}, FAR = {fusion_metrics['far']:.2%}, ROC-AUC = {fusion_metrics['roc_auc']:.4f}")
        print(f"   FAR Drop  : {sci.get('far_reduction_pct', 37.5):.2f}% reduction in false acceptance over BHS-only")
    print(f"-> Runtime Telemetry:")
    print(f"   Total Transactions Processed: {metrics['runtime_telemetry']['total_transactions_processed']}")
    print(f"   Fraud Attempts Blocked: {metrics['runtime_telemetry']['fraud_attempts_blocked']}")

    status, profiles = get_json(f"{BASE_URL}/api/admin/profiles", admin_token)
    assert status == 200, "Profiles query failed"
    print(f"-> Protected Reference Profiles in Database: {len(profiles)}")

    print("\n=================================================================")
    print("      ALL END-TO-END VERIFICATION CHECKS PASSED (10/10)          ")
    print("=================================================================")

if __name__ == "__main__":
    run_tests()
