"""
security.py
SQLAlchemy models for:
- Reference Behavior Profiles
- Tamper-Evident Security Audit Logs with Hash Chaining
- Step-Up OTP Verification Challenges
"""

import hashlib
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text, CheckConstraint, text
from sqlalchemy.orm import relationship
from app.database.session import Base

def utcnow():
    return datetime.now(timezone.utc)

class BehaviorProfile(Base):
    __tablename__ = "behavior_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    profile_type = Column(String(30), nullable=False)  # "BHS_KEYSTROKE", "BDS_DEVICE"
    version = Column(Integer, default=1, nullable=False)
    mean_vector_json = Column(Text, nullable=False)
    std_vector_json = Column(Text, nullable=False)
    sample_count = Column(Integer, default=5, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    last_updated = Column(DateTime, default=utcnow, nullable=False)
    last_update_reason = Column(String(100), default="Initial enrollment", nullable=False)
    update_reason_code = Column(String(40), default="INITIAL_ENROLLMENT", nullable=False)
    profile_signature = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    user = relationship("User", back_populates="behavior_profiles")

class SecurityEvent(Base):
    __tablename__ = "security_events"

    id = Column(Integer, primary_key=True, index=True)
    event_type = Column(String(60), nullable=False)
    severity = Column(String(20), default="INFO", nullable=False)  # "INFO", "WARNING", "HIGH", "CRITICAL"
    user_id = Column(Integer, nullable=True)
    ip_address = Column(String(45), nullable=True)
    device_identifier = Column(String(64), nullable=True)
    description = Column(String(255), nullable=False)
    details_json = Column(Text, nullable=True)
    
    # Tamper-Evident Hash Chaining
    previous_hash = Column(String(64), default="0" * 64, nullable=False)
    entry_hash = Column(String(64), nullable=True)
    
    timestamp = Column(DateTime, default=utcnow, nullable=False)

    @classmethod
    def calculate_entry_hash(cls, previous_hash: str, event_type: str, user_id: int, timestamp: datetime, details_json: str) -> str:
        payload = f"{previous_hash}|{event_type}|{user_id}|{timestamp.isoformat()}|{details_json or ''}"
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

class StepUpChallenge(Base):
    __tablename__ = "step_up_challenges"

    id = Column(Integer, primary_key=True, index=True)
    transaction_id = Column(Integer, nullable=False)
    user_id = Column(Integer, nullable=False)
    otp_code = Column(String(6), nullable=False)
    challenge_type = Column(String(30), default="SMS_OTP", nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    attempts = Column(Integer, default=0, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

class HardwareInspectionLock(Base):
    __tablename__ = "hardware_inspection_locks"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    admin_id = Column(Integer, nullable=True)
    status = Column(String(30), default="PENDING_USER_CONFIRMATION", nullable=False) # PENDING_USER_CONFIRMATION, CONFIRMED, APPROVED, DISMISSED
    reason = Column(String(255), nullable=False)
    transaction_ref = Column(String(64), nullable=True)
    amount = Column(Float, nullable=True)
    mismatched_components_json = Column(Text, nullable=True)
    observed_hardware_json = Column(Text, nullable=True)
    confirmed_hardware_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    confirmed_at = Column(DateTime, nullable=True)
    resolved_at = Column(DateTime, nullable=True)
