"""
banking_service.py
Core banking simulation service.
Guarantees:
- Atomic double-entry balance transfers with row-level locks / isolation (ORDER BY id ASC).
- Bounded retries (up to 3 retries with exponential backoff) for transient concurrency conflicts.
- Idempotency control to prevent double-spending or duplicate submission.
- Canonical parameter digest calculation via canonical_digest_service.
- Single-use transaction challenge minting (180s TTL) via challenge_service.
- Strict server-side verification binding: transfers can ONLY execute if status is APPROVED.
- Double-entry accounting ledger invariants:
    UniqueConstraint("transaction_id", "entry_type", name="uq_tx_ledger_entry")
    Sum(Debits) == Sum(Credits)
"""

import time
import uuid
from datetime import datetime, timezone
from typing import Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import DBAPIError

from app.models.account import Account, Beneficiary, AccountLedger
from app.models.transaction import Transaction, TransactionChallenge, Device
from app.models.user import User
from app.services.canonical_digest_service import canonical_digest_service
from app.services.challenge_service import challenge_service
from app.verification.policy_engine import policy_engine

class BankingService:
    @staticmethod
    def get_or_create_clearing_account(db: Session, currency: str = "USD") -> Account:
        """
        Locates or initializes the bank's central clearing omnibus account for external wires.
        Ensures strict double-entry ledger conservation (Sum(Debits) == Sum(Credits)).
        """
        clearing_number = f"APEX-CLEARING-{currency.upper()}"
        clearing = db.query(Account).filter(Account.account_number == clearing_number).first()
        if not clearing:
            admin_user = db.query(User).filter(User.role == "ADMIN").first()
            if not admin_user:
                admin_user = db.query(User).first()
            admin_id = admin_user.id if admin_user else 1
            clearing = Account(
                user_id=admin_id,
                account_number=clearing_number,
                account_type="CLEARING",
                currency=currency.upper(),
                balance_raw=0.0,
                is_frozen=False,
                created_at=datetime.now(timezone.utc)
            )
            db.add(clearing)
            db.flush()
        return clearing

    @staticmethod
    def create_pending_transfer(
        db: Session,
        user_id: int,
        account_id: int,
        recipient_name: str,
        recipient_account: str,
        recipient_bank: str,
        amount: float,
        description: str,
        idempotency_key: str,
        device_fingerprint: str = None
    ) -> Transaction:
        # 1. Validate sender account ownership & balance
        sender_account = db.query(Account).filter(
            Account.id == account_id,
            Account.user_id == user_id
        ).first()

        if not sender_account:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Source account not found or access denied"
            )

        if sender_account.is_frozen:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is frozen due to administrative security hold"
            )

        if amount <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Transfer amount must be strictly greater than $0.00"
            )

        if sender_account.balance < amount:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Insufficient funds: available balance is ${sender_account.balance:,.2f}"
            )

        # 2. Check Idempotency
        existing_tx = db.query(Transaction).filter(
            Transaction.idempotency_key == idempotency_key
        ).first()

        if existing_tx:
            ch = (
                db.query(TransactionChallenge)
                .filter(TransactionChallenge.transaction_id == existing_tx.id)
                .order_by(TransactionChallenge.id.desc())
                .first()
            )
            if ch:
                existing_tx._challenge_meta = {
                    "challenge_id": ch.challenge_id,
                    "nonce": ch.nonce,
                    "tx_digest": ch.tx_digest,
                    "agent_uri": f"hbridge-agent://verify?challenge={ch.challenge_id}"
                }
            return existing_tx

        # 3. Compute immutable canonical digest
        tx_ref = f"TXN-{uuid.uuid4().hex[:12].upper()}"
        canonical_digest = canonical_digest_service.compute_digest(
            sender_account=sender_account.account_number,
            recipient_account=recipient_account,
            amount=amount,
            currency=sender_account.currency,
            idempotency_key=idempotency_key,
            transaction_ref=tx_ref
        )

        # 4. Create Pending Transaction
        now = datetime.now(timezone.utc)
        tx = Transaction(
            transaction_ref=tx_ref,
            account_id=sender_account.id,
            recipient_name=recipient_name,
            recipient_account_number=recipient_account,
            recipient_bank=recipient_bank,
            amount=amount,
            currency=sender_account.currency,
            description=description,
            status="PENDING_VERIFICATION",
            idempotency_key=idempotency_key,
            device_fingerprint=device_fingerprint,
            material_hash=canonical_digest,
            created_at=now
        )

        db.add(tx)
        db.flush()

        # 5. Mint single-use transaction challenge (180s TTL)
        device_id = None
        if device_fingerprint:
            dev = db.query(Device).filter(Device.device_identifier == device_fingerprint).first()
            if dev:
                device_id = dev.id

        challenge_id, nonce, agent_uri = challenge_service.generate_challenge(
            db=db,
            transaction_id=tx.id,
            user_id=user_id,
            account_id=sender_account.id,
            device_id=device_id,
            tx_digest=canonical_digest
        )

        tx._challenge_meta = {
            "challenge_id": challenge_id,
            "nonce": nonce,
            "tx_digest": canonical_digest,
            "agent_uri": agent_uri
        }

        db.commit()
        db.refresh(tx)
        return tx

    @staticmethod
    def execute_settlement(db: Session, transaction_id: int, user_id: Optional[int] = None) -> Transaction:
        """
        Executes atomic double-entry ledger settlement with deterministic row locking (ORDER BY id ASC)
        and bounded retries (up to 3 attempts with exponential backoff on DB concurrency conflicts).
        Enforces double-entry financial ledger invariants:
          UniqueConstraint('transaction_id', 'entry_type', name='uq_tx_ledger_entry')
          Sum(Debits) == Sum(Credits)
        """
        max_retries = 3

        for attempt in range(max_retries):
            try:
                tx = db.query(Transaction).filter(Transaction.id == transaction_id).first()
                if not tx:
                    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")

                if user_id is not None:
                    account_check = db.query(Account).filter(Account.id == tx.account_id, Account.user_id == user_id).first()
                    if not account_check:
                        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized transaction execution")

                if tx.status == "EXECUTED":
                    return tx  # Idempotent repeat

                if tx.status != "APPROVED":
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Cannot execute transfer in state '{tx.status}'. Verification must be APPROVED first."
                    )

                # Locate or create recipient / clearing account
                recipient_account = db.query(Account).filter(Account.account_number == tx.recipient_account_number).first()
                if not recipient_account:
                    recipient_account = BankingService.get_or_create_clearing_account(db, tx.currency)

                # Deterministic row locking ORDER BY id ASC to avoid deadlocks
                account_ids = sorted([tx.account_id, recipient_account.id])
                locked_accounts = (
                    db.query(Account)
                    .filter(Account.id.in_(account_ids))
                    .order_by(Account.id.asc())
                    .with_for_update()
                    .all()
                )
                accounts_map = {acc.id: acc for acc in locked_accounts}
                sender = accounts_map.get(tx.account_id)
                recipient = accounts_map.get(recipient_account.id)

                if not sender:
                    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sender account not found")

                # Atomically re-verify balance
                if sender.balance < tx.amount:
                    tx.status = "REJECTED"
                    tx.decision_reason = "Insufficient balance at final execution time"
                    db.commit()
                    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Insufficient account balance")

                # Atomic balance adjustment
                sender.balance -= tx.amount
                if recipient:
                    recipient.balance += tx.amount

                # Insert double-entry ledger records
                now = datetime.now(timezone.utc)
                debit_entry = AccountLedger(
                    transaction_id=tx.id,
                    account_id=sender.id,
                    entry_type="DEBIT",
                    amount=tx.amount,
                    currency=tx.currency,
                    balance_after=sender.balance,
                    timestamp=now
                )
                credit_entry = AccountLedger(
                    transaction_id=tx.id,
                    account_id=recipient.id if recipient else sender.id,
                    entry_type="CREDIT",
                    amount=tx.amount,
                    currency=tx.currency,
                    balance_after=recipient.balance if recipient else sender.balance,
                    timestamp=now
                )
                db.add_all([debit_entry, credit_entry])

                # Transition transaction status
                tx.status = "EXECUTED"
                tx.executed_at = now
                db.commit()
                db.refresh(tx)
                return tx

            except DBAPIError as e:
                db.rollback()
                if attempt < max_retries - 1:
                    time.sleep(0.05 * (2 ** attempt))
                    continue
                else:
                    # Concurrency failure reached retry ceiling
                    try:
                        tx_fail = db.query(Transaction).filter(Transaction.id == transaction_id).first()
                        if tx_fail:
                            tx_fail.status = "TECHNICAL_FAILURE"
                            tx_fail.decision_reason = f"Database deadlock/concurrency failure during settlement: {str(e)}"
                            db.commit()
                    except Exception:
                        pass
                    raise HTTPException(
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        detail="Settlement failed due to concurrent lock conflict"
                    )

    @staticmethod
    def execute_approved_transfer(db: Session, transaction_id: int, user_id: int) -> Transaction:
        return BankingService.execute_settlement(db=db, transaction_id=transaction_id, user_id=user_id)

banking_service = BankingService()
