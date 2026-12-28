"""
transaction.py
SQLAlchemy models for Financial Transactions, Devices, and Single-Use Challenges.
Enforces the formal 8-state transaction state machine:
  - PENDING_VERIFICATION
  - APPROVED
  - STEP_UP_REQUIRED
  - HOLD_FOR_REVIEW
  - EXECUTED
  - REJECTED
  - FAILED
  - TECHNICAL_FAILURE
"""

from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, CheckConstraint
from sqlalchemy.orm import relationship
from app.database.session import Base

def utcnow():
    return datetime.now(timezone.utc)

class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    transaction_ref = Column(String(36), unique=True, index=True, nullable=False)
    account_id = Column(Integer, ForeignKey("accounts.id", ondelete="RESTRICT"), nullable=False)
    recipient_name = Column(String(100), nullable=False)
    recipient_account_number = Column(String(32), nullable=False)
    recipient_bank = Column(String(100), nullable=False)
    amount = Column(Float, nullable=False)
    currency = Column(String(3), default="USD", nullable=False)
    description = Column(String(255), nullable=True)
    
    # State Machine
    status = Column(String(30), default="PENDING_VERIFICATION", nullable=False)
    decision_reason = Column(String(255), nullable=True)
    idempotency_key = Column(String(64), unique=True, index=True, nullable=False)
    device_fingerprint = Column(String(64), nullable=True)
    
    # Material hash locks details to ensure transaction cannot be altered post-approval
    material_hash = Column(String(64), nullable=False)

    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)
    executed_at = Column(DateTime, nullable=True)

    account = relationship("Account", back_populates="transactions")
    verification_attempts = relationship("VerificationAttempt", back_populates="transaction", cascade="all, delete-orphan")
    ledger_entries = relationship("AccountLedger", back_populates="transaction", cascade="all, delete-orphan")
    challenges = relationship("TransactionChallenge", back_populates="transaction", cascade="all, delete-orphan")

class TransactionChallenge(Base):
    __tablename__ = "transaction_challenges"

    id = Column(Integer, primary_key=True, index=True)
    challenge_id = Column(String(36), unique=True, index=True, nullable=False)
    challenge_token_hash = Column(String(64), unique=True, index=True, nullable=False)
    transaction_id = Column(Integer, ForeignKey("transactions.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)
    device_id = Column(Integer, nullable=True)
    tx_digest = Column(String(64), nullable=False)
    nonce = Column(String(64), unique=True, nullable=False)
    
    # Challenge lifecycle: 'ISSUED', 'CONSUMED', 'EXPIRED'
    status = Column(String(20), default="ISSUED", nullable=False)
    issued_at = Column(DateTime, default=utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    consumed_at = Column(DateTime, nullable=True)
    bhs_features_json = Column(Text, nullable=True)

    transaction = relationship("Transaction", back_populates="challenges")

class EnrollmentChallenge(Base):
    __tablename__ = "enrollment_challenges"

    id = Column(Integer, primary_key=True, index=True)
    token_hash = Column(String(64), unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    device_identifier = Column(String(64), nullable=False)
    nonce = Column(String(64), unique=True, nullable=False)
    status = Column(String(20), default="ISSUED", nullable=False)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

class Device(Base):
    __tablename__ = "devices"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    device_identifier = Column(String(64), unique=True, index=True, nullable=False)
    device_name = Column(String(100), nullable=False)
    platform = Column(String(50), default="Windows 11 Desktop", nullable=False)
    browser = Column(String(50), default="Chrome/Edge Desktop", nullable=False)
    screen_resolution = Column(String(30), default="1920x1080", nullable=False)
    hardware_concurrency = Column(Integer, default=8, nullable=False)
    is_trusted = Column(Integer, default=0, nullable=False)  # 1=Trusted, 0=Unproven
    last_verified_at = Column(DateTime, default=utcnow, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    user = relationship("User", back_populates="devices")
