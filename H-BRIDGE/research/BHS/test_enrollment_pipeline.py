#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
test_enrollment_pipeline.py

Verifies the Real-User Enrollment & Testing Pipeline:
1. Enrolls a real user ("Dr. Sarah Connor") with 3 training sessions.
2. Validates raw event persistence to raw_kmt_dataset/raw_kmt_user_0089.json.
3. Validates feature persistence to BHS_enhanced_feature_dataset.csv.
4. Validates baseline template persistence to custom_user_templates.json.
5. Performs real-time authentication test on this enrolled real user:
   - Authentic transfer -> Expected AUTHENTIC (APPROVED).
   - Impostor attack -> Expected FRAUD INTERCEPTED (BLOCKED).
"""

import json
import urllib.request
import time
from pathlib import Path
import pandas as pd

BASE_URL = "http://127.0.0.1:8070"
BASE_DIR = Path(__file__).resolve().parent

print("=" * 85)
print("TESTING REAL-USER ENROLLMENT, DATASET PERSISTENCE & VERIFICATION")
print("=" * 85)

# Load genuine session samples to use as training trials for the new user
with open(BASE_DIR / "raw_kmt_dataset" / "raw_kmt_user_0002.json", "r", encoding="utf-8") as f:
    sample_user2 = json.load(f)["true_data"]

session_1 = sample_user2["test_1"]
session_2 = sample_user2["test_2"]
session_3 = sample_user2["test_3"]
session_test_auth = sample_user2["test_4"]

# Step 1: Enroll New Real User
print("\n[Step 1] Enrolling Real User 'Dr. Sarah Connor' via POST /api/enroll_custom_user...")
enroll_payload = {
    "name": "Dr. Sarah Connor",
    "sessions": [session_1, session_2, session_3]
}

req_enroll = urllib.request.Request(
    f"{BASE_URL}/api/enroll_custom_user",
    data=json.dumps(enroll_payload).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST"
)

with urllib.request.urlopen(req_enroll) as resp:
    res_enroll = json.loads(resp.read().decode("utf-8"))

print(f"  -> Success: {res_enroll.get('success')}")
print(f"  -> Assigned User ID: {res_enroll.get('user_id')}")
print(f"  -> Assigned Account Code: {res_enroll.get('code')}")
print(f"  -> Computed Baseline Dwell Mean: {res_enroll['baseline']['dwell_mean']:.4f}s")
print(f"  -> Computed Baseline Flight Mean: {res_enroll['baseline']['flight_mean']:.4f}s")
print(f"  -> Computed Baseline Typing Speed: {res_enroll['baseline']['key_rate']:.2f} keys/s")

new_uid = res_enroll["user_id"]
assert res_enroll["success"] is True

# Step 2: Validate Raw Dataset Persistence
print(f"\n[Step 2] Validating Raw Event File (raw_kmt_dataset/raw_kmt_user_{new_uid:04d}.json)...")
raw_file = BASE_DIR / "raw_kmt_dataset" / f"raw_kmt_user_{new_uid:04d}.json"
assert raw_file.exists(), f"Raw file {raw_file.name} must exist on disk!"
with open(raw_file, "r", encoding="utf-8") as f:
    raw_saved = json.load(f)
assert raw_saved["details"]["Name"] == "Dr. Sarah Connor"
assert "test_1" in raw_saved["true_data"]
print(f"  -> File exists! Raw keys recorded in test_1: {len(raw_saved['true_data']['test_1']['key_events'])}")

# Step 3: Validate Enhanced Feature Dataset Persistence
print(f"\n[Step 3] Validating Feature Dataset CSV (BHS_enhanced_feature_dataset.csv)...")
df_feats = pd.read_csv(BASE_DIR / "BHS_enhanced_feature_dataset.csv")
user_rows = df_feats[df_feats["user_id"] == new_uid]
print(f"  -> Total Rows for User {new_uid} in dataset: {len(user_rows)}")
assert len(user_rows) >= 3, f"Expected at least 3 rows in BHS_enhanced_feature_dataset.csv, found {len(user_rows)}"
print(f"  -> Sample Feature Values from CSV: dwell_mean={user_rows.iloc[0]['dwell_mean']:.4f}, flight_mean={user_rows.iloc[0]['flight_mean']:.4f}")

# Step 4: Validate Custom Templates Persistence
print(f"\n[Step 4] Validating Template File (custom_user_templates.json)...")
tmpl_file = BASE_DIR / "custom_user_templates.json"
assert tmpl_file.exists(), "custom_user_templates.json must exist!"
with open(tmpl_file, "r", encoding="utf-8") as f:
    tmpls = json.load(f)
assert str(new_uid) in tmpls or new_uid in tmpls
print(f"  -> Template successfully persisted for User {new_uid}!")

# Step 5: Test Authentic Wire Transfer on this Enrolled Real User
print(f"\n[Step 5] Testing Authentic Sensitive Wire Transfer for Enrolled User {new_uid}...")
auth_payload = {
    "user_id": new_uid,
    "is_impostor_simulation": False,
    "transaction": {
        "recipient": "Geneva Treasury Vault",
        "amount": "$28,500.00",
        "iban": "CH93 0000 0000 9876 5432 1",
        "memo": "Treasury Allocation"
    },
    "session": session_test_auth
}

req_auth = urllib.request.Request(
    f"{BASE_URL}/api/sensitive_transfer",
    data=json.dumps(auth_payload).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST"
)
with urllib.request.urlopen(req_auth) as resp:
    res_auth = json.loads(resp.read().decode("utf-8"))

print(f"  -> Decision: {res_auth['decision'] if 'decision' in res_auth else ('AUTHENTIC (APPROVED)' if res_auth['is_authentic'] else 'BLOCKED')}")
print(f"  -> Genuine Confidence: {res_auth['confidence_pct']}% | Latency: {res_auth['latency_ms']} ms")
print(f"  -> Euclidean Distance to Baseline: {res_auth['euclidean_dist']}")
assert res_auth["is_authentic"] is True, "Authentic session must be authorized!"

# Step 6: Test Impostor Attack on this Enrolled Real User
print(f"\n[Step 6] Testing Impostor Fraud Wire Transfer Attack on Enrolled User {new_uid}...")
attack_payload = {
    "user_id": new_uid,
    "is_impostor_simulation": True,
    "transaction": {
        "recipient": "Unknown Offshore Entity",
        "amount": "$85,000.00",
        "iban": "CY12 8888 9999 1111 2222 3",
        "memo": "High-Risk Wire"
    },
    "session": session_test_auth
}

req_attack = urllib.request.Request(
    f"{BASE_URL}/api/sensitive_transfer",
    data=json.dumps(attack_payload).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST"
)
with urllib.request.urlopen(req_attack) as resp:
    res_attack = json.loads(resp.read().decode("utf-8"))

print(f"  -> Decision: {'AUTHENTIC (APPROVED)' if res_attack['is_authentic'] else 'HIGH-RISK FRAUD INTERCEPTED (BLOCKED)'}")
print(f"  -> Fraud Risk Probability: {res_attack['fraud_risk_pct']}%")
print(f"  -> Euclidean Distance to Baseline: {res_attack['euclidean_dist']}")
assert res_attack["is_authentic"] is False, "Impostor attack must be blocked!"

print("\n" + "=" * 85)
print("ALL PIPELINE TESTS PASSED! REAL-USER ENROLLMENT & PERSISTENCE FULLY OPERATIONAL!")
print("=" * 85)
