"""
user.py
SQLAlchemy models for Users, User Sessions, and Enrollment Lifecycle.
Implements Version 2.5 independent boolean enrollment flags:
  - bhs_enrolled: bool (keystroke & mouse dynamics calibrated)
  - bds_enrolled: bool (endpoint device paired and telemetry calibrated)
  - account_status: PENDING_ENROLLMENT -> ACTIVE iff (bhs_enrolled and bds_enrolled)
"""

from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.orm import relationship
from app.database.session import Base

def utcnow():
    return datetime.now(timezone.utc)

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(120), unique=True, index=True, nullable=False)
    full_name = Column(String(100), nullable=False)
    phone_number = Column(String(30), nullable=True, default="+1 (555) 382-9104")
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), default="USER", nullable=False)  # "USER", "SUPERVISOR", "ADMIN"
    
    # Independent Dual Enrollment Flags
    bhs_enrolled = Column(Boolean, default=False, nullable=False)
    bds_enrolled = Column(Boolean, default=False, nullable=False)
    
    # Account Lifecycle Status: 'PENDING_ENROLLMENT', 'ACTIVE', 'SUSPENDED', 'FROZEN'
    account_status = Column(String(20), default="PENDING_ENROLLMENT", nullable=False)
    
    bhs_template_id = Column(Integer, nullable=True)  # Linked BHS synthetic user ID (e.g. 1-88)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    accounts = relationship("Account", back_populates="owner", cascade="all, delete-orphan")
    beneficiaries = relationship("Beneficiary", back_populates="user", cascade="all, delete-orphan")
    devices = relationship("Device", back_populates="user", cascade="all, delete-orphan")
    verification_attempts = relationship("VerificationAttempt", back_populates="user")
    behavior_profiles = relationship("BehaviorProfile", back_populates="user")

    def evaluate_account_activation(self) -> bool:
        """Transitions account_status to ACTIVE iff both modalities are enrolled."""
        if self.bhs_enrolled and self.bds_enrolled:
            self.account_status = "ACTIVE"
            return True
        else:
            self.account_status = "PENDING_ENROLLMENT"
            return False

class UserSession(Base):
    __tablename__ = "sessions"

    id = Column(Integer, primary_key=True, index=True)
    session_token = Column(String(128), unique=True, index=True, nullable=False)
    user_id = Column(Integer, nullable=False)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(255), nullable=True)
    device_identifier = Column(String(64), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=False)
