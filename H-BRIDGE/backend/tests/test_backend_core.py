"""
test_backend_core.py
End-to-end automated test suite for H-BRIDGE Banking Simulation & Behavioral Engine.
Validates:
- Health checks and model readiness
- Authentication and session security
- Accounts and balance integrity
- Transfer initiation and idempotency
- BHS, BDS, and Multimodal Feature-Level Fusion inference
- Decision policy enforcement and Step-Up challenges
- Atomic balance debit execution
"""

import sys
from pathlib import Path
import pytest 
from fastapi.testclient import TestClient

# Add backend directory to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.main import app
from app.database.seed import seed_database
from app.database.session import SessionLocal, Base, engine
from app.verification.bhs_service import bhs_service
from app.verification.bds_service import bds_service
from app.verification.fusion_service import fusion_service

# Initialize test database and reload models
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
bhs_service._load_artifacts()
bds_service._load_artifacts()
fusion_service._load_artifacts()

client = TestClient(app)

def test_system_health():
    """Verify backend and all 3 model services are loaded."""
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "HEALTHY"
    assert data["bhs_service_active"] is True
    assert data["bds_service_active"] is True
    assert data["fusion_service_active"] is True

def test_models_health():
    """Verify BHS, BDS, and Fusion model metadata."""
    response = client.get("/api/health/models")
    assert response.status_code == 200
    data = response.json()
    assert data["bhs"]["loaded"] is True
    assert data["bds"]["loaded"] is True
    assert data["fusion"]["fused_dimensions"] == 31

def test_auth_flow():
    """Verify login with valid and invalid credentials."""
    # Invalid password
    bad_res = client.post("/api/auth/login", json={"username": "alex.vance", "password": "WrongPassword!"})
    assert bad_res.status_code == 401

    # Valid login
    good_res = client.post("/api/auth/login", json={"username": "alex.vance", "password": "BankPass123!"})
    assert good_res.status_code == 200
    token_data = good_res.json()
    assert "access_token" in token_data
    assert token_data["username"] == "alex.vance"

    token = token_data["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Verify /me endpoint
    me_res = client.get("/api/auth/me", headers=headers)
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "alex.vance@apexbank.internal"

def test_accounts_and_transfers_flow():
    """Verify complete transfer creation, multimodal verification, and atomic balance deduction."""
    # 1. Login
    login_res = client.post("/api/auth/login", json={"username": "alex.vance", "password": "BankPass123!"})
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Get user accounts
    acc_res = client.get("/api/accounts/me", headers=headers)
    assert acc_res.status_code == 200
    accounts = acc_res.json()
    assert len(accounts) >= 1
    chk_acc = next(a for a in accounts if a["account_type"] == "CHECKING")
    initial_balance = chk_acc["balance"]
    assert initial_balance >= 1000.0

    # 3. Initiate Transfer
    transfer_amount = 250.00
    idem_key = "test-idem-key-99901"
    create_payload = {
        "account_id": chk_acc["id"],
        "recipient_name": "Apex International Clearing Ltd.",
        "recipient_account_number": "US88-CHAS-4412-9901",
        "recipient_bank": "JPMorgan Chase Bank N.A.",
        "amount": transfer_amount,
        "description": "Integration Test Wire",
        "idempotency_key": idem_key
    }

    tx_res = client.post("/api/transfers", json=create_payload, headers=headers)
    assert tx_res.status_code == 200
    tx_data = tx_res.json()
    assert tx_data["status"] == "PENDING_VERIFICATION"
    tx_id = tx_data["id"]

    # 4. Multimodal Verification (Simulating Genuine Cardholder)
    verify_payload = {
        "transaction_id": tx_id,
        "device_identifier": "DEV_PRIMARY_DESKTOP",
        "simulation_scenario": "GENUINE_CARDHOLDER"
    }

    ver_res = client.post("/api/verification/verify", json=verify_payload, headers=headers)
    assert ver_res.status_code == 200
    v_data = ver_res.json()
    assert v_data["decision"] == "APPROVED"
    assert v_data["risk_level"] == "LOW"
    assert v_data["hybrid_score"] >= 0.65
    assert v_data["latency_ms"] < 1500.0 # Sub-1.5s total request SLA

    # 5. Execute Transfer Atomically
    exec_res = client.post(f"/api/transfers/{tx_id}/execute", headers=headers)
    assert exec_res.status_code == 200
    assert exec_res.json()["status"] == "EXECUTED"

    # 6. Verify account balance deducted atomically
    acc_after = client.get(f"/api/accounts/{chk_acc['id']}", headers=headers).json()
    assert acc_after["balance"] == initial_balance - transfer_amount

def test_fraud_impostor_rejection():
    """Verify that an impostor simulation scenario is rejected and cannot be executed."""
    login_res = client.post("/api/auth/login", json={"username": "alex.vance", "password": "BankPass123!"})
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    acc = client.get("/api/accounts/me", headers=headers).json()[0]

    # Create transfer
    create_payload = {
        "account_id": acc["id"],
        "recipient_name": "Shady Offshore Brokerage",
        "recipient_account_number": "KY99-UNKNOWN-9999",
        "recipient_bank": "Cayman Island Trust",
        "amount": 5000.00,
        "description": "Suspicious wire",
        "idempotency_key": "fraud-test-key-77712"
    }
    tx_res = client.post("/api/transfers", json=create_payload, headers=headers)
    tx_id = tx_res.json()["id"]

    # Run verification under FULL_FRAUD attack scenario
    ver_payload = {
        "transaction_id": tx_id,
        "device_identifier": "DEV_UNKNOWN_ROGUE",
        "simulation_scenario": "FULL_FRAUD"
    }
    ver_res = client.post("/api/verification/verify", json=ver_payload, headers=headers)
    assert ver_res.status_code == 200
    v_data = ver_res.json()
    assert v_data["decision"] in ("REJECTED", "STEP_UP_REQUIRED")
    # Step 4: an unregistered device is now hard-blocked by Gate 1 with
    # CRITICAL risk (was: behavioral-only STEP_UP/HIGH). Accept both tiers.
    assert v_data["risk_level"] in ("HIGH", "CRITICAL")
    # Behavioral layer must still consider the session fraudulent, unless
    # Gate 1 already rejected deterministically (hybrid is informational then).
    assert v_data["hybrid_score"] < 0.35 or v_data["gate1_outcome"] in (
        "UNREGISTERED_DEVICE", "DEFINITE_MISMATCH")

    # Verify execute fails safely
    exec_res = client.post(f"/api/transfers/{tx_id}/execute", headers=headers)
    assert exec_res.status_code == 400
    assert "Cannot execute transfer in state" in exec_res.json()["detail"]
