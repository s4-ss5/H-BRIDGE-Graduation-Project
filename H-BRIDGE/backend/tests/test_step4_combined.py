"""
test_step4_combined.py
Step 4 integration tests: Gate 1 static hardware identity + Fusion v2 +
Policy Engine wiring, proved through the real FastAPI API.

Covers:
- Gate 1 unit outcomes (all 6, fail-closed semantics)
- Policy Engine Gate 1 override table
- GENUINE_CARDHOLDER -> APPROVED (Gate 1 VERIFIED_MATCH + fusion v2)
- KEYSTROKE_IMPOSTOR -> not APPROVED (own device, behavioral layer catches)
- ANOMALOUS_DEVICE_ATTACK -> REJECTED via Gate 1 (foreign machine)
- FULL_FRAUD -> REJECTED via Gate 1
- Own device + extreme telemetry -> not APPROVED (behavioral layer works
  even when Gate 1 passes)
- Missing static evidence -> fail-closed STEP_UP_REQUIRED
- Explicit foreign static payload overrides GENUINE scenario -> REJECTED
- Unregistered device identifier -> REJECTED
- Honest live telemetry (no fabricated CPU temperature/power)
- Corrupt static profile -> TECHNICAL_FAILURE (fail-closed)
"""

import sys
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.main import app
from app.database.seed import seed_database
from app.database.session import Base, engine
from app.verification.bds_service import bds_service
from app.verification.fusion_service_v2 import fusion_service_v2
from app.verification.static_bds_service import (
    static_bds_service,
    FOREIGN_STATIC_HARDWARE,
)
from app.verification.policy_engine import policy_engine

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
bds_service._load_artifacts()
fusion_service_v2._load_artifacts()
static_bds_service._load_profiles()

client = TestClient(app)

DEV = "DEV_PRIMARY_DESKTOP"


def _login(username="alex.vance", password="BankPass123!"):
    res = client.post("/api/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _make_pending_tx(headers, amount=250.00):
    acc = client.get("/api/accounts/me", headers=headers).json()
    chk_acc = next(a for a in acc if a["account_type"] == "CHECKING")
    create_payload = {
        "account_id": chk_acc["id"],
        "recipient_name": "Step4 Test Recipient",
        "recipient_account_number": "US88-CHAS-4412-STEP4",
        "recipient_bank": "JPMorgan Chase Bank N.A.",
        "amount": amount,
        "description": "Step 4 combined integration test",
        "idempotency_key": f"step4-{uuid.uuid4().hex[:16]}",
    }
    tx_res = client.post("/api/transfers", json=create_payload, headers=headers)
    assert tx_res.status_code == 200
    tx = tx_res.json()
    assert tx["status"] == "PENDING_VERIFICATION"
    return tx["id"]


def _verify(headers, payload):
    res = client.post("/api/verification/verify", json=payload, headers=headers)
    assert res.status_code == 200, res.text
    return res.json()


# ---------------------------------------------------------------------------
# Unit level: Gate 1 engine + policy overrides
# ---------------------------------------------------------------------------

def test_gate1_all_outcomes():
    enrolled = static_bds_service.get_enrolled_static_hardware(DEV)

    assert static_bds_service.evaluate_device(
        DEV, {"indicators": enrolled})["outcome"] == "VERIFIED_MATCH"
    assert static_bds_service.evaluate_device(
        DEV, FOREIGN_STATIC_HARDWARE)["outcome"] == "DEFINITE_MISMATCH"
    assert static_bds_service.evaluate_device(
        DEV, None)["outcome"] == "INSUFFICIENT_EVIDENCE"
    assert static_bds_service.evaluate_device(
        DEV, {})["outcome"] == "INSUFFICIENT_EVIDENCE"
    assert static_bds_service.evaluate_device(
        "DEV_UNREGISTERED_LAPTOP", FOREIGN_STATIC_HARDWARE)["outcome"] == "UNREGISTERED_DEVICE"
    # Identity check takes precedence: unknown device with no evidence at all
    assert static_bds_service.evaluate_device(
        "DEV_UNREGISTERED_LAPTOP", None)["outcome"] == "UNREGISTERED_DEVICE"

    # Spoof marker in an indicator -> DEFINITE_MISMATCH (RULE-02)
    spoofed = dict(enrolled)
    spoofed["motherboard_serial"] = "To Be Filled By O.E.M."
    assert static_bds_service.evaluate_device(
        DEV, {"indicators": spoofed})["outcome"] == "DEFINITE_MISMATCH"

    # One peripheral change -> AUTHORIZED_CHANGE (within tolerance)
    changed = dict(enrolled)
    orig_macs = list(enrolled.get("mac_addresses", []))
    changed["mac_addresses"] = ["11:22:33:44:55:66"] + (orig_macs[1:] if len(orig_macs) > 1 else [])
    assert static_bds_service.evaluate_device(
        DEV, {"indicators": changed})["outcome"] == "AUTHORIZED_CHANGE"


def test_gate1_corrupt_profile_fails_closed():
    enrolled = static_bds_service.get_enrolled_static_hardware(DEV)
    original = dict(static_bds_service.profiles)
    try:
        static_bds_service.profiles = {DEV: {"indicators": None}}
        out = static_bds_service.evaluate_device(DEV, {"indicators": enrolled})
        assert out["outcome"] == "TECHNICAL_FAILURE"
    finally:
        static_bds_service.profiles = original


def test_policy_gate1_override_table():
    expected = {
        "DEFINITE_MISMATCH": "REJECTED",
        "UNREGISTERED_DEVICE": "REJECTED",
        "AUTHORIZED_CHANGE": "STEP_UP_REQUIRED",
        "INSUFFICIENT_EVIDENCE": "STEP_UP_REQUIRED",
        "TECHNICAL_FAILURE": "TECHNICAL_FAILURE",
    }
    for outcome, decision in expected.items():
        d, r, reason = policy_engine.evaluate_transaction(
            0.95, 0.95, 0.95, is_device_trusted=True, gate1_outcome=outcome)
        assert d == decision, f"{outcome} -> {d}, expected {decision}"
        assert reason  # non-empty explanation

    # No Gate 1 outcome -> behavioral path unchanged (backward compatible)
    d, r, _ = policy_engine.evaluate_transaction(0.9, 0.9, 0.9, gate1_outcome=None)
    assert d == "APPROVED"


# ---------------------------------------------------------------------------
# API level: full pipeline through the real endpoint
# ---------------------------------------------------------------------------

def test_genuine_cardholder_approved_with_gate1():
    headers = _login()
    tx_id = _make_pending_tx(headers)
    v = _verify(headers, {
        "transaction_id": tx_id,
        "device_identifier": DEV,
        "simulation_scenario": "GENUINE_CARDHOLDER",
    })
    assert v["decision"] == "APPROVED"
    assert v["gate1_outcome"] == "VERIFIED_MATCH"
    assert v["hybrid_score"] >= 0.65
    assert v["risk_level"] == "LOW"


def test_keystroke_impostor_on_own_device_not_approved():
    headers = _login()
    tx_id = _make_pending_tx(headers)
    v = _verify(headers, {
        "transaction_id": tx_id,
        "device_identifier": DEV,
        "simulation_scenario": "KEYSTROKE_IMPOSTOR",
    })
    # Hardware is the genuine enrolled machine (Gate 1 passes), but the
    # behavioral layer must refuse the impostor's typing pattern.
    assert v["gate1_outcome"] == "VERIFIED_MATCH"
    assert v["decision"] != "APPROVED"
    assert v["hybrid_score"] < 0.65


def test_anomalous_device_attack_rejected_by_gate1():
    headers = _login()
    tx_id = _make_pending_tx(headers)
    v = _verify(headers, {
        "transaction_id": tx_id,
        "device_identifier": DEV,
        "simulation_scenario": "ANOMALOUS_DEVICE_ATTACK",
    })
    assert v["decision"] == "REJECTED"
    assert v["gate1_outcome"] == "DEFINITE_MISMATCH"
    assert v["risk_level"] == "CRITICAL"


def test_full_fraud_rejected_by_gate1():
    headers = _login()
    tx_id = _make_pending_tx(headers)
    v = _verify(headers, {
        "transaction_id": tx_id,
        "device_identifier": DEV,
        "simulation_scenario": "FULL_FRAUD",
    })
    assert v["decision"] == "REJECTED"
    assert v["gate1_outcome"] == "DEFINITE_MISMATCH"


def test_own_device_extreme_telemetry_not_approved():
    """Gate 1 passes (enrolled static HW) but telemetry is hostile: the
    behavioral layers must still refuse. Proves Gate 1 does not mask BDS."""
    headers = _login()
    tx_id = _make_pending_tx(headers)
    v = _verify(headers, {
        "transaction_id": tx_id,
        "device_identifier": DEV,
        "simulation_scenario": "ANOMALOUS_DEVICE_ATTACK",
        "static_hardware": {
            "indicators": static_bds_service.get_enrolled_static_hardware(DEV)
        },
    })
    assert v["gate1_outcome"] == "VERIFIED_MATCH"
    assert v["decision"] != "APPROVED"


def test_missing_static_evidence_fails_closed():
    headers = _login()
    tx_id = _make_pending_tx(headers)
    v = _verify(headers, {
        "transaction_id": tx_id,
        "device_identifier": DEV,
        "simulation_scenario": "GENUINE_CARDHOLDER",
        "static_hardware": {},  # agent present but supplied nothing
    })
    assert v["gate1_outcome"] == "INSUFFICIENT_EVIDENCE"
    assert v["decision"] == "STEP_UP_REQUIRED"
    assert v["step_up_required"] is True
    assert v["risk_level"] == "HIGH"


def test_genuine_typing_with_foreign_static_payload_rejected():
    """Even with a perfect GENUINE_CARDHOLDER session, an explicit foreign
    static hardware payload must be hard-rejected (payload override wins)."""
    headers = _login()
    tx_id = _make_pending_tx(headers)
    v = _verify(headers, {
        "transaction_id": tx_id,
        "device_identifier": DEV,
        "simulation_scenario": "GENUINE_CARDHOLDER",
        "static_hardware": FOREIGN_STATIC_HARDWARE,
    })
    assert v["decision"] == "REJECTED"
    assert v["gate1_outcome"] == "DEFINITE_MISMATCH"


def test_unregistered_device_identifier_rejected():
    headers = _login()
    tx_id = _make_pending_tx(headers)
    v = _verify(headers, {
        "transaction_id": tx_id,
        "device_identifier": "DEV_UNKNOWN_TABLET",
        "simulation_scenario": "GENUINE_CARDHOLDER",
    })
    assert v["decision"] == "REJECTED"
    assert v["gate1_outcome"] == "UNREGISTERED_DEVICE"


def test_live_telemetry_is_honest():
    res = client.get("/api/verification/telemetry")
    assert res.status_code == 200
    t = res.json()
    # Fabricated values are gone; unmeasurable sensors are explicitly null
    assert t["cpu_temperature"] is None
    assert t["cpu_power"] is None
    assert t["sensor_status"]["cpu_temperature"] == "NOT_APPLICABLE"
    assert t["sensor_status"]["cpu_power"] == "NOT_APPLICABLE"
    # Measurable sensors remain numeric
    assert t["cpu_usage"] is not None
    assert t["memory_usage"] is not None
    assert t["sensor_status"]["cpu_usage"] == "MEASURED"


def test_neutral_z_for_missing_sensors():
    """Missing telemetry values must score NEUTRAL Z=1.0, not Z=0."""
    profile = bds_service.reference_profile
    telemetry = {}
    result = bds_service.verify_device_telemetry(telemetry, profile)
    assert len(result["z_vector"]) == 8
    assert all(z == 1.0 for z in result["z_vector"][:6])
    assert len(result["neutral_metrics"]) == 6

    # With explicit UNRELIABLE status on a present-but-bogus value:
    result2 = bds_service.verify_device_telemetry(
        {"cpu_usage": 999.0}, profile,
        sensor_status={"cpu_usage": "UNRELIABLE"})
    cpu_idx = bds_service.features.index("cpu_usage")
    assert result2["z_vector"][cpu_idx] == 1.0


def test_health_endpoint():
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "HEALTHY"


def test_fusion_v2_service_ready():
    assert fusion_service_v2.is_loaded is True
    assert fusion_service_v2.model_name == "gb_200_3"
    assert fusion_service_v2.fused_dim == 31
