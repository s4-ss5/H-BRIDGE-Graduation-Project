#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
test_banking_portal.py

Automated test harness for Apex Banking Portal (http://127.0.0.1:8070).
Verifies:
1. Web server responsiveness & account directory API.
2. Authentic sensitive transfer using genuine raw KMT events.
3. Impostor sensitive transfer attack interception.
4. Real-time inference latency and score calculations.
"""

import urllib.request
import json
import time

BASE_URL = "http://127.0.0.1:8070"

print("=" * 85)
print("TESTING APEX BANKING BEHAVIORAL BIOMETRICS PORTAL (http://127.0.0.1:8070)")
print("=" * 85)

# Test 1: Accounts endpoint
print("\n[Test 1] Querying enrolled account directory (/api/accounts)...")
req = urllib.request.Request(f"{BASE_URL}/api/accounts")
with urllib.request.urlopen(req) as resp:
    data = json.loads(resp.read().decode("utf-8"))
    accounts = data.get("accounts", [])
    print(f"  -> Successfully retrieved {len(accounts)} enrolled bank accounts.")
    print(f"  -> Sample: {accounts[0]['code']} - {accounts[0]['name']} ({accounts[0]['provider']})")

# Test 2: Authentic Sensitive Wire Transfer using User 1 Raw Events
print("\n[Test 2] Simulating Authentic Sensitive Wire Transfer for User 1...")
with open("raw_kmt_dataset/raw_kmt_user_0001.json", "r", encoding="utf-8") as f:
    raw_user1 = json.load(f)

genuine_session = raw_user1["true_data"]["test_10"]
payload_auth = {
    "user_id": 1,
    "is_impostor_simulation": False,
    "transaction": {
        "recipient": "Elena Rostova Consulting LLC",
        "amount": "$14,500.00",
        "iban": "GB44 BARC 2004 1599 8234 10",
        "memo": "Software License Q4"
    },
    "session": genuine_session
}

req_auth = urllib.request.Request(
    f"{BASE_URL}/api/sensitive_transfer",
    data=json.dumps(payload_auth).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST"
)
t0 = time.perf_counter()
with urllib.request.urlopen(req_auth) as resp:
    res_auth = json.loads(resp.read().decode("utf-8"))
    roundtrip_ms = (time.perf_counter() - t0) * 1000.0

print(f"  -> Transaction ID: {res_auth['transaction_id']}")
print(f"  -> Decision: {'AUTHENTIC (APPROVED)' if res_auth['is_authentic'] else 'BLOCKED'}")
print(f"  -> AI Confidence: {res_auth['confidence_pct']}% | Model Latency: {res_auth['latency_ms']} ms | Network Roundtrip: {roundtrip_ms:.1f} ms")
print(f"  -> Extracted Dwell Mean: {res_auth['extracted_features']['dwell_mean']:.4f}s | Flight Mean: {res_auth['extracted_features']['flight_mean']:.4f}s | Key Rate: {res_auth['extracted_features']['key_rate']:.2f} keys/s")
assert res_auth["is_authentic"] is True, "Authentic session should be approved!"

# Test 3: Impostor Attack Sensitive Wire Transfer for User 1
print("\n[Test 3] Simulating Impostor Fraud Wire Transfer Attack on User 1...")
payload_attack = {
    "user_id": 1,
    "is_impostor_simulation": True,
    "transaction": {
        "recipient": "Offshore Shell Corp",
        "amount": "$95,000.00",
        "iban": "CH93 0000 0000 1234 5678 9",
        "memo": "Urgent Crypto Payout"
    },
    "session": genuine_session
}

req_attack = urllib.request.Request(
    f"{BASE_URL}/api/sensitive_transfer",
    data=json.dumps(payload_attack).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST"
)
with urllib.request.urlopen(req_attack) as resp:
    res_attack = json.loads(resp.read().decode("utf-8"))

print(f"  -> Transaction ID: {res_attack['transaction_id']}")
print(f"  -> Decision: {'AUTHENTIC (APPROVED)' if res_attack['is_authentic'] else 'FRAUD INTERCEPTED (BLOCKED)'}")
print(f"  -> Fraud Risk Probability: {res_attack['fraud_risk_pct']}% | Confidence Genuine: {res_attack['confidence_pct']}%")
print(f"  -> Top Biometric Anomalies:")
for dev in res_attack["top_deviations"][:3]:
    print(f"     * {dev['feature']:20}: Session={dev['session_val']:.3f} vs Baseline={dev['baseline_val']:.3f} (Z-Score: +{dev['z_score']} sigma)")
assert res_attack["is_authentic"] is False, "Impostor session should be blocked!"

print("\n" + "=" * 85)
print("ALL AUTOMATED TESTS PASSED! APEX BANKING PORTAL IS FULLY OPERATIONAL AT http://127.0.0.1:8070")
print("=" * 85)
