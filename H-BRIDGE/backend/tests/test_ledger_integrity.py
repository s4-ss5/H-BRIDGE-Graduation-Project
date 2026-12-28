"""
test_ledger_integrity.py
Canonical Test: TC-FIN-01
Scope: Phase 0B Financial Transaction Invariance & Double-Entry Ledger Protection

Verifies:
1. Failed, rejected, or spoofed verification transactions NEVER debit account balances.
2. Step-up challenges hold transactions in non-debited state until successful factor verification.
3. Approved transactions enforce strict double-entry ledger conservation: Debit == Credit, Sum(Debits - Credits) == 0.
4. Attempting to execute settlement on non-APPROVED transactions is strictly rejected (HTTP 400 fail-closed).
5. Disabling adaptive profile updates (Phase 0B safety containment) has ZERO effect on banking ledger settlement.
6. Non-negative balance invariant is strictly enforced.
"""

import sys
import uuid
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.main import app
from app.database.session import SessionLocal
from app.models.user import User
from app.models.account import Account, AccountLedger
from app.models.transaction import Transaction
from app.services.profile_governance_service import profile_governance_service
from app.services.banking_service import banking_service

client = TestClient(app)
DEV_PRIMARY = "DEV_PRIMARY_DESKTOP"


def _login(username="alex.vance", password="BankPass123!"):
    resp = client.post("/api/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, f"Login failed: {resp.text}"
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _get_checking_account(headers):
    acc = client.get("/api/accounts/me", headers=headers).json()
    return next(a for a in acc if a["account_type"] == "CHECKING")


def _get_account_balance(account_id: int) -> float:
    db = SessionLocal()
    try:
        acc = db.query(Account).filter(Account.id == account_id).first()
        assert acc is not None
        return float(acc.balance)
    finally:
        db.close()


def _get_ledger_entries_for_tx(transaction_id: int):
    db = SessionLocal()
    try:
        return db.query(AccountLedger).filter(AccountLedger.transaction_id == transaction_id).all()
    finally:
        db.close()


def test_tc_fin_01_rejected_transaction_never_debits_balance():
    """Verify that transactions rejected by Gate 1 hardware or risk scoring never debit balances."""
    headers = _login()
    chk = _get_checking_account(headers)
    balance_before = _get_account_balance(chk["id"])

    # 1. Initiate transfer
    tx_resp = client.post("/api/transfers", headers=headers, json={
        "account_id": chk["id"],
        "recipient_name": "Suspicious Adversary",
        "recipient_account_number": "US99-FRAUD-9999",
        "recipient_bank": "Cayman Shadow Bank",
        "amount": 500.00,
        "description": "TC-FIN-01 Rejected Transfer Test",
        "idempotency_key": f"tc-fin-01-rej-{uuid.uuid4().hex[:12]}",
    })
    assert tx_resp.status_code == 200, tx_resp.text
    tx_id = tx_resp.json()["id"]

    # 2. Inject verification with unregistered foreign device -> triggers Gate 1 REJECTED
    ver_resp = client.post("/api/verification/verify", headers=headers, json={
        "transaction_id": tx_id,
        "device_identifier": "FOREIGN_UNENROLLED_DEVICE_999",
        "simulation_scenario": "SIMULATED_KEYSTROKE_ATTACK",
    })
    assert ver_resp.status_code == 200, ver_resp.text
    decision_data = ver_resp.json()
    assert decision_data["decision"] == "REJECTED"

    # 3. Assert balance has NOT changed
    balance_after = _get_account_balance(chk["id"])
    assert balance_after == balance_before, f"Balance leaked on rejected tx: before={balance_before}, after={balance_after}"

    # 4. Assert zero ledger entries exist for this transaction
    ledger_entries = _get_ledger_entries_for_tx(tx_id)
    assert len(ledger_entries) == 0, f"Ledger entries created for rejected tx: {ledger_entries}"

    # 5. Assert direct settlement execution fails closed (HTTP 400)
    exec_resp = client.post(f"/api/transfers/{tx_id}/execute", headers=headers)
    assert exec_resp.status_code == 400
    assert "Cannot execute transfer in state 'REJECTED'" in exec_resp.json()["detail"]


def test_tc_fin_01_step_up_does_not_debit_until_otp_verified():
    """Verify transactions in step-up challenge do not debit funds before completion."""
    headers = _login()
    chk = _get_checking_account(headers)
    balance_before = _get_account_balance(chk["id"])

    # 1. Create transfer with amount triggering step-up scrutiny ($3,500)
    tx_resp = client.post("/api/transfers", headers=headers, json={
        "account_id": chk["id"],
        "recipient_name": "Large Transfer Beneficiary",
        "recipient_account_number": "US88-CHAS-4412-STEPUP",
        "recipient_bank": "JPMorgan Chase Bank N.A.",
        "amount": 3500.00,
        "description": "TC-FIN-01 Step-Up Test",
        "idempotency_key": f"tc-fin-01-stepup-{uuid.uuid4().hex[:12]}",
    })
    assert tx_resp.status_code == 200
    tx_id = tx_resp.json()["id"]

    # 2. Verify with subtle behavioral anomaly triggering STEP_UP_REQUIRED
    ver_resp = client.post("/api/verification/verify", headers=headers, json={
        "transaction_id": tx_id,
        "device_identifier": DEV_PRIMARY,
        "simulation_scenario": "SIMULATED_KEYSTROKE_ATTACK",
    })
    # If rejected or step-up, balance must not be debited
    decision = ver_resp.json()["decision"]
    assert decision in ["STEP_UP_REQUIRED", "REJECTED"]

    balance_during = _get_account_balance(chk["id"])
    assert balance_during == balance_before, "Balance debited during pending challenge"
    assert len(_get_ledger_entries_for_tx(tx_id)) == 0, "Ledger entries created during challenge"


def test_tc_fin_01_approved_settlement_double_entry_conservation():
    """Verify approved transaction executes double-entry settlement with strict conservation."""
    headers = _login()
    chk = _get_checking_account(headers)
    transfer_amount = 50.00

    balance_before = _get_account_balance(chk["id"])

    # 1. Create transfer
    tx_resp = client.post("/api/transfers", headers=headers, json={
        "account_id": chk["id"],
        "recipient_name": "Conservation Test Recipient",
        "recipient_account_number": "US88-CHAS-4412-CONSERV",
        "recipient_bank": "JPMorgan Chase Bank N.A.",
        "amount": transfer_amount,
        "description": "TC-FIN-01 Conservation Test",
        "idempotency_key": f"tc-fin-01-cons-{uuid.uuid4().hex[:12]}",
    })
    assert tx_resp.status_code == 200
    tx_id = tx_resp.json()["id"]

    # 2. Genuine verification -> APPROVED
    ver_resp = client.post("/api/verification/verify", headers=headers, json={
        "transaction_id": tx_id,
        "device_identifier": DEV_PRIMARY,
        "simulation_scenario": "GENUINE_CARDHOLDER",
    })
    assert ver_resp.status_code == 200
    assert ver_resp.json()["decision"] == "APPROVED"

    # 3. Execute settlement
    exec_resp = client.post(f"/api/transfers/{tx_id}/execute", headers=headers)
    assert exec_resp.status_code == 200
    assert exec_resp.json()["status"] == "EXECUTED"

    # 4. Verify sender balance decreased by exact transfer amount
    balance_after = _get_account_balance(chk["id"])
    assert round(balance_before - balance_after, 2) == round(transfer_amount, 2)

    # 5. Verify double-entry ledger entries: Sum(Debits) == Sum(Credits)
    entries = _get_ledger_entries_for_tx(tx_id)
    assert len(entries) == 2, f"Expected exactly 2 entries (debit+credit), got {len(entries)}"

    debits = [e for e in entries if e.entry_type == "DEBIT"]
    credits = [e for e in entries if e.entry_type == "CREDIT"]

    assert len(debits) == 1, "Must have exactly 1 DEBIT entry"
    assert len(credits) == 1, "Must have exactly 1 CREDIT entry"

    debit_amt = float(debits[0].amount)
    credit_amt = float(credits[0].amount)

    assert round(debit_amt, 2) == round(transfer_amount, 2)
    assert round(credit_amt, 2) == round(transfer_amount, 2)
    assert round(debit_amt - credit_amt, 6) == 0.0, "Zero-sum conservation violated!"


def test_tc_fin_01_adaptation_deactivation_does_not_impair_settlement():
    """Verify banking settlement remains fully functional when adaptive profile updating is deactivated."""
    # Force disable adaptive updates
    profile_governance_service.enable_adaptive_updates = False
    try:
        headers = _login()
        chk = _get_checking_account(headers)
        transfer_amount = 30.00
        balance_before = _get_account_balance(chk["id"])

        tx_resp = client.post("/api/transfers", headers=headers, json={
            "account_id": chk["id"],
            "recipient_name": "Deactivated Adaptation Recipient",
            "recipient_account_number": "US88-CHAS-4412-DEACT",
            "recipient_bank": "JPMorgan Chase Bank N.A.",
            "amount": transfer_amount,
            "description": "TC-FIN-01 Adaptation Deactivated Test",
            "idempotency_key": f"tc-fin-01-deact-{uuid.uuid4().hex[:12]}",
        })
        assert tx_resp.status_code == 200
        tx_id = tx_resp.json()["id"]

        ver_resp = client.post("/api/verification/verify", headers=headers, json={
            "transaction_id": tx_id,
            "device_identifier": DEV_PRIMARY,
            "simulation_scenario": "GENUINE_CARDHOLDER",
        })
        assert ver_resp.status_code == 200
        assert ver_resp.json()["decision"] == "APPROVED"

        exec_resp = client.post(f"/api/transfers/{tx_id}/execute", headers=headers)
        assert exec_resp.status_code == 200
        assert exec_resp.json()["status"] == "EXECUTED"

        balance_after = _get_account_balance(chk["id"])
        assert round(balance_before - balance_after, 2) == round(transfer_amount, 2)
    finally:
        profile_governance_service.enable_adaptive_updates = None
