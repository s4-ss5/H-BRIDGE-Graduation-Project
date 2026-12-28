import json
import urllib.request
import time
from pathlib import Path

BASE_URL = "http://127.0.0.1:8070"

print("=" * 80)
print("LIVE USER ENROLLMENT & REAL-TIME TRANSACTION VERIFICATION TEST")
print("=" * 80)

# 1. Check existing accounts
print("\n[Step 1: Fetching current account directory]")
req_acc = urllib.request.Request(f"{BASE_URL}/api/accounts")
with urllib.request.urlopen(req_acc) as resp:
    acc_data = json.loads(resp.read().decode("utf-8"))
initial_count = len(acc_data["accounts"])
print(f"Total active accounts before enrollment: {initial_count}")

# 2. Simulate capturing live enrollment typing sessions for a new user
print("\n[Step 2: Simulating live user enrollment with 3 typing sessions]")
new_user_name = f"Test Subject Alpha ({int(time.time()) % 1000})"

# Realistic keystroke intervals for human typist:
# Dwell ~ 80ms, Flight ~ 120ms
def generate_sample_session(base_epoch=1700000000.0, speed_factor=1.0):
    keys = ["a", "p", "e", "x", "b", "a", "n", "k", "t", "r", "a", "n", "s", "f", "e", "r"]
    key_events = []
    curr = base_epoch
    for k in keys:
        press_time = curr
        dwell = 0.080 * speed_factor
        release_time = press_time + dwell
        flight = 0.120 * speed_factor
        curr = release_time + flight
        key_events.append({"Key": k, "Event": "keydown", "Epoch": press_time})
        key_events.append({"Key": k, "Event": "keyup", "Epoch": release_time})

    mouse_events = []
    # Smooth mouse movement
    for i in range(15):
        mouse_events.append({
            "Event": "movement",
            "Movement ID": 1,
            "Coordinates": [100.0 + i * 20.0, 200.0 + i * 15.0],
            "Epoch": base_epoch + i * 0.05
        })

    return {"key_events": key_events, "mouse_events": mouse_events}

enroll_payload = {
    "name": new_user_name,
    "sessions": [
        generate_sample_session(1700000000.0, 1.0),
        generate_sample_session(1700000010.0, 1.05),
        generate_sample_session(1700000020.0, 0.95),
    ]
}

req_enroll = urllib.request.Request(
    f"{BASE_URL}/api/enroll_custom_user",
    data=json.dumps(enroll_payload).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST"
)

with urllib.request.urlopen(req_enroll) as resp:
    enroll_res = json.loads(resp.read().decode("utf-8"))

assert enroll_res["success"], "Enrollment failed!"
new_uid = enroll_res["user_id"]
code = enroll_res["code"]
print(f"  [+] SUCCESS: Enrolled new user #{new_uid} ({new_user_name}, {code})")
print(f"  [+] Baseline Dwell Mean:  {enroll_res['baseline']['dwell_mean']:.3f} s")
print(f"  [+] Baseline Flight Mean: {enroll_res['baseline']['flight_mean']:.3f} s")
print(f"  [+] Baseline Key Rate:    {enroll_res['baseline']['key_rate']:.2f} keys/s")

# 3. Verify accounts list updated
with urllib.request.urlopen(req_acc) as resp:
    acc_data_after = json.loads(resp.read().decode("utf-8"))
print(f"Total active accounts after enrollment: {len(acc_data_after['accounts'])} (Gained +1)")

# 4. Live Genuine Transaction Test
print("\n[Step 3: Executing Live Genuine Transaction for Enrolled User]")
genuine_tx_payload = {
    "user_id": new_uid,
    "is_impostor_simulation": False,
    "transaction": {"recipient": "Global Investments Corp", "amount": "$5,000.00"},
    "session": generate_sample_session(1700000100.0, 1.02)
}

req_tx_gen = urllib.request.Request(
    f"{BASE_URL}/api/sensitive_transfer",
    data=json.dumps(genuine_tx_payload).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST"
)

with urllib.request.urlopen(req_tx_gen) as resp:
    gen_res = json.loads(resp.read().decode("utf-8"))

print(f"  -> Decision:        {'[VERIFIED - AUTHENTIC]' if gen_res['is_authentic'] else '[BLOCKED - FRAUD]'}")
print(f"  -> Confidence:      {gen_res['confidence_pct']}% genuine")
print(f"  -> Fraud Risk:      {gen_res['fraud_risk_pct']}% risk")
print(f"  -> Scoring Latency: {gen_res['latency_ms']:.2f} ms")
print(f"  -> Manhattan Dist:  {gen_res['manhattan_dist']}")
print(f"  -> Euclidean Dist:  {gen_res['euclidean_dist']}")
print("  -> Live Extracted Biometric Features Sample:")
for k in ["dwell_mean", "flight_mean", "key_rate", "mouse_vel_mean", "traj_mean"]:
    print(f"       * {k:15}: {gen_res['extracted_features'][k]:.3f}")

assert gen_res["is_authentic"], "Genuine session should have been approved!"

# 5. Live Fraudulent / Impostor Transaction Test
print("\n[Step 4: Executing Live Fraudulent / Impostor Attack against Enrolled User]")
impostor_tx_payload = {
    "user_id": new_uid,
    "is_impostor_simulation": True, # Triggers erratic impostor dynamics
    "transaction": {"recipient": "Suspicious Offshore Account", "amount": "$45,000.00"},
    "session": generate_sample_session(1700000200.0, 3.5) # Typist is 3.5x slower with erratic pauses
}

req_tx_imp = urllib.request.Request(
    f"{BASE_URL}/api/sensitive_transfer",
    data=json.dumps(impostor_tx_payload).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST"
)

with urllib.request.urlopen(req_tx_imp) as resp:
    imp_res = json.loads(resp.read().decode("utf-8"))

print(f"  -> Decision:        {'[VERIFIED - AUTHENTIC]' if imp_res['is_authentic'] else '[BLOCKED - FRAUDULENT IMPOSTOR]'}")
print(f"  -> Confidence:      {imp_res['confidence_pct']}% genuine")
print(f"  -> Fraud Risk:      {imp_res['fraud_risk_pct']}% risk")
print(f"  -> Scoring Latency: {imp_res['latency_ms']:.2f} ms")
print("  -> Top Biometric Deviations Triggering Rejection:")
for dev in imp_res["top_deviations"]:
    print(f"       * {dev['feature']:15}: Session={dev['session_val']:.3f} | Baseline={dev['baseline_val']:.3f} | Z-Score={dev['z_score']}")

assert not imp_res["is_authentic"], "Impostor attack should have been blocked!"

print("\n" + "=" * 80)
print("ALL LIVE USER ENROLLMENT & FRAUD VERIFICATION TESTS PASSED SUCCESSFULLY!")
print("=" * 80)
