"""
account.py
SQLAlchemy models for Bank Accounts, Saved Beneficiaries, and Double-Entry Ledgers.
Enforces double-entry financial ledger invariants with composite uniqueness:
  UNIQUE(transaction_id, entry_type)
"""

from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import relationship
from app.database.session import Base
from app.services.crypto_service import crypto_service

def utcnow():
    return datetime.now(timezone.utc)

class Account(Base):
    __tablename__ = "accounts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    account_number = Column(String(32), unique=True, index=True, nullable=False)
    account_type = Column(String(20), default="CHECKING", nullable=False)  # "CHECKING", "SAVINGS"
    currency = Column(String(3), default="USD", nullable=False)

    # Balance storage: supports both encrypted at rest (balance_enc) and raw balance
    balance_raw = Column("balance", Float, default=1000.0, nullable=True)
    balance_enc = Column(Text, nullable=True)

    is_frozen = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    owner = relationship("User", back_populates="accounts")
    transactions = relationship("Transaction", back_populates="account")
    ledger_entries = relationship("AccountLedger", back_populates="account")

    @property
    def balance(self) -> float:
        if self.balance_enc:
            try:
                return crypto_service.decrypt_float(self.balance_enc, "accounts.balance_enc")
            except Exception:
                pass
        return float(self.balance_raw or 0.0)

    @balance.setter
    def balance(self, value: float) -> None:
        val = float(value)
        self.balance_raw = val
        try:
            self.balance_enc = crypto_service.encrypt_float(val, "accounts.balance_enc")
        except Exception:
            pass

class Beneficiary(Base):
    __tablename__ = "beneficiaries"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(100), nullable=False)
    account_number = Column(String(32), nullable=False)
    bank_name = Column(String(100), nullable=False)
    routing_number = Column(String(20), nullable=True)
    category = Column(String(50), default="Personal", nullable=False)
    avatar_color = Column(String(20), default="#3b82f6", nullable=False)
    is_trusted = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    user = relationship("User", back_populates="beneficiaries")

class AccountLedger(Base):
    __tablename__ = "account_ledgers"

    id = Column(Integer, primary_key=True, index=True)
    transaction_id = Column(Integer, ForeignKey("transactions.id", ondelete="RESTRICT"), nullable=False, index=True)
    account_id = Column(Integer, ForeignKey("accounts.id", ondelete="RESTRICT"), nullable=False, index=True)
    entry_type = Column(String(10), nullable=False)  # "DEBIT" or "CREDIT"
    amount = Column(Float, nullable=False)
    currency = Column(String(3), default="USD", nullable=False)
    balance_after = Column(Float, nullable=False)
    timestamp = Column(DateTime, default=utcnow, nullable=False)

    transaction = relationship("Transaction", back_populates="ledger_entries")
    account = relationship("Account", back_populates="ledger_entries")

    __table_args__ = (
        UniqueConstraint("transaction_id", "entry_type", name="uq_tx_ledger_entry"),
    )
