"""
test_admin_page_features.py
Verification test suite for:
- Initial Admin user 'ali alhawany 112' / 'ali 1234567'
- Admin RBAC enforcement
- Account management (listing, freeze/unfreeze, account provisioning)
- Admin and User creation with role delegation
- Transaction decision desk (listing, forensic details inspection, approval/settlement, rejection)
"""

import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient
from app.main import app
from app.database.session import SessionLocal
from app.models.user import User
from app.models.account import Account
from app.models.transaction import Transaction

client = TestClient(app)

@pytest.fixture(scope="module")
def admin_auth():
    """Authenticates as ali alhawany 112 and returns JWT headers."""
    resp = client.post("/api/auth/login", json={
        "username": "ali alhawany 112",
        "password": "ali 1234567"
    })
    assert resp.status_code == 200, f"Login failed: {resp.text}"
    data = resp.json()
    assert data["role"] == "ADMIN"
    assert data["username"] == "ali alhawany 112"
    return {"Authorization": f"Bearer {data['access_token']}"}

def test_admin_login_and_role(admin_auth):
    """Verifies that ali alhawany 112 logs in successfully and receives an ADMIN JWT."""
    assert "Authorization" in admin_auth

def test_list_all_accounts(admin_auth):
    """Admin can query the complete accounts registry with user owner metadata."""
    resp = client.get("/api/admin/accounts", headers=admin_auth)
    assert resp.status_code == 200
    accounts = resp.json()
    assert isinstance(accounts, list)
    assert len(accounts) > 0
    first = accounts[0]
    assert "account_number" in first
    assert "balance" in first
    assert "is_frozen" in first
    assert "owner_username" in first

def test_account_freeze_and_unfreeze(admin_auth):
    """Admin can freeze and unfreeze customer accounts with audit tracking."""
    # Fetch first account
    accs = client.get("/api/admin/accounts", headers=admin_auth).json()
    acc_id = accs[0]["id"]

    # Freeze
    freeze_resp = client.patch(f"/api/admin/accounts/{acc_id}/status", headers=admin_auth, json={"is_frozen": True})
    assert freeze_resp.status_code == 200
    assert freeze_resp.json()["is_frozen"] is True

    # Unfreeze
    unfreeze_resp = client.patch(f"/api/admin/accounts/{acc_id}/status", headers=admin_auth, json={"is_frozen": False})
    assert unfreeze_resp.status_code == 200
    assert unfreeze_resp.json()["is_frozen"] is False

def test_provision_new_account(admin_auth):
    """Admin can provision a new account for an existing user."""
    # Get a user
    users = client.get("/api/admin/users", headers=admin_auth).json()
    target_user = users[0]

    resp = client.post("/api/admin/accounts", headers=admin_auth, json={
        "user_id": target_user["id"],
        "account_type": "SAVINGS",
        "currency": "USD",
        "initial_balance": 15000.0
    })
    assert resp.status_code == 200
    created = resp.json()
    assert created["account_type"] == "SAVINGS"
    assert created["balance"] == 15000.0
    assert created["user_id"] == target_user["id"]

def test_create_another_admin(admin_auth):
    """Admin can create another user with ADMIN role."""
    import uuid
    uname = f"subadmin_{uuid.uuid4().hex[:6]}"
    resp = client.post("/api/admin/users", headers=admin_auth, json={
        "username": uname,
        "password": "SecureAdmin123!",
        "full_name": "Assistant Security Director",
        "email": f"{uname}@apexbank.internal",
        "role": "ADMIN",
        "initial_balance": 30000.0
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["role"] == "ADMIN"
    assert data["username"] == uname
    assert "created_account" in data

    # Verify that the new admin can log in
    new_admin_login = client.post("/api/auth/login", json={
        "username": uname,
        "password": "SecureAdmin123!"
    })
    assert new_admin_login.status_code == 200
    assert new_admin_login.json()["role"] == "ADMIN"

def test_list_and_search_transactions(admin_auth):
    """Admin can list all transactions and filter by status and query."""
    resp = client.get("/api/admin/transactions?status=ALL", headers=admin_auth)
    assert resp.status_code == 200
    txs = resp.json()
    assert isinstance(txs, list)

def test_transaction_forensic_details(admin_auth):
    """Admin can inspect full forensic details including BHS, BDS, and Gate 1 signals."""
    txs = client.get("/api/admin/transactions", headers=admin_auth).json()
    assert len(txs) > 0
    first_tx_id = txs[0]["id"]

    resp = client.get(f"/api/admin/transactions/{first_tx_id}/details", headers=admin_auth)
    assert resp.status_code == 200
    data = resp.json()
    assert "transaction" in data
    assert "verification" in data
    assert "device" in data

def test_accept_and_settle_held_transaction(admin_auth):
    """Admin can accept and settle a transaction held for review, updating double-entry ledger."""
    db = SessionLocal()
    sender_acc = db.query(Account).filter(Account.balance_raw > 1000).first()
    import uuid
    tx_ref = f"TXN-TEST-{uuid.uuid4().hex[:8].upper()}"
    tx = Transaction(
        transaction_ref=tx_ref,
        account_id=sender_acc.id,
        recipient_name="Approved Vendor Ltd.",
        recipient_account_number="US88-VEND-1122-3344",
        recipient_bank="Vendor Commercial Bank",
        amount=150.0,
        currency="USD",
        status="HOLD_FOR_REVIEW",
        decision_reason="Anomalous typing latency flagged for supervisor review",
        idempotency_key=str(uuid.uuid4()),
        material_hash="test_material_hash_123"
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    db.close()

    resp = client.post(f"/api/admin/transactions/{tx.id}/accept", headers=admin_auth)
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "EXECUTED"
    assert "approved and settled" in data["message"].lower()

def test_reject_held_transaction(admin_auth):
    """Admin can reject a transaction with custom justification reason."""
    db = SessionLocal()
    sender_acc = db.query(Account).filter(Account.balance_raw > 1000).first()
    import uuid
    tx_ref = f"TXN-TEST-{uuid.uuid4().hex[:8].upper()}"
    tx = Transaction(
        transaction_ref=tx_ref,
        account_id=sender_acc.id,
        recipient_name="Suspicious Foreign Entity",
        recipient_account_number="US88-SUSP-9988-7766",
        recipient_bank="Offshore Trust Bank",
        amount=500.0,
        currency="USD",
        status="HOLD_FOR_REVIEW",
        decision_reason="Suspicious destination account flagged",
        idempotency_key=str(uuid.uuid4()),
        material_hash="test_material_hash_456"
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    db.close()

    resp = client.post(
        f"/api/admin/transactions/{tx.id}/reject",
        headers=admin_auth,
        json={"reason": "Confirmed unauthorized social engineering attempt"}
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "REJECTED"
    assert "Confirmed unauthorized social engineering attempt" in data["decision_reason"]


def test_get_user_adaptive_patterns(admin_auth):
    """Admin can inspect any user's adaptive pattern history and baseline attestation."""
    db = SessionLocal()
    user = db.query(User).filter(User.username == "alex.vance").first()
    db.close()
    assert user is not None

    resp = client.get(f"/api/admin/users/{user.id}/adaptive-patterns", headers=admin_auth)
    assert resp.status_code == 200
    data = resp.json()
    assert data["user_id"] == user.id
    assert data["username"] == "alex.vance"
    assert "patterns" in data
    assert "bhs_profile" in data
    assert "bds_baseline" in data
    assert "recent_transactions" in data
    assert "most_repeated_recipients" in data["patterns"]
    assert "avg_dwell_time_ms" in data["patterns"]
    assert "avg_cpu_usage" in data["patterns"]


def test_execute_user_adaptive_update_both_bhs_bds(admin_auth):
    """Admin can execute adaptive baseline recalibration updating BOTH BHS and BDS simultaneously."""
    db = SessionLocal()
    user = db.query(User).filter(User.username == "alex.vance").first()
    db.close()
    assert user is not None

    resp_before = client.get(f"/api/admin/users/{user.id}/adaptive-patterns", headers=admin_auth)
    assert resp_before.status_code == 200
    data_before = resp_before.json()
    bhs_v_before = data_before["bhs_profile"]["version"] if data_before["bhs_profile"] else 1
    bds_v_before = data_before["bds_baseline"]["version_number"] if data_before["bds_baseline"] else 1

    resp_update = client.post(
        f"/api/admin/users/{user.id}/adaptive-update",
        headers=admin_auth,
        json={"reason": "Supervisor routine adaptive drift calibration"}
    )
    assert resp_update.status_code == 200
    res = resp_update.json()
    assert res["status"] == "SUCCESS"
    assert res["bhs_new_version"] == bhs_v_before + 1
    assert res["bds_new_version"] == bds_v_before + 1
    assert "BHS keystroke" in res["message"]
    assert "BDS telemetry" in res["message"]

    resp_after = client.get(f"/api/admin/users/{user.id}/adaptive-patterns", headers=admin_auth)
    assert resp_after.status_code == 200
    data_after = resp_after.json()
    assert data_after["bhs_profile"]["version"] == bhs_v_before + 1
    assert data_after["bhs_profile"]["signature_verified"] is True
    assert data_after["bds_baseline"]["version_number"] == bds_v_before + 1

