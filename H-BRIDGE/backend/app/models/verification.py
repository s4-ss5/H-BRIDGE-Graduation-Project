"""
verification.py
SQLAlchemy models for Verification Attempts and Behavioral Profiles.
Nullable score columns allow recording Gate 1 rejections before Gate 2 runs.
"""

from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.database.session import Base

def utcnow():
    return datetime.now(timezone.utc)

class VerificationAttempt(Base):
    __tablename__ = "verification_attempts"

    id = Column(Integer, primary_key=True, index=True)
    transaction_id = Column(Integer, ForeignKey("transactions.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    device_identifier = Column(String(64), nullable=False)

    # Modality Scores [0.0 - 1.0] (Nullable if Gate 1 rejects before Gate 2 runs)
    bhs_score = Column(Float, nullable=True)
    bds_score = Column(Float, nullable=True)
    hybrid_score = Column(Float, nullable=True)

    # Decision: "APPROVED", "STEP_UP_REQUIRED", "HOLD_FOR_REVIEW", "REJECTED", "TECHNICAL_FAILURE"
    decision = Column(String(30), nullable=False)
    risk_level = Column(String(20), nullable=False)  # "LOW", "MEDIUM", "HIGH", "CRITICAL"
    latency_ms = Column(Float, nullable=False)

    # Gate 1 deterministic static hardware identity outcome:
    # "VERIFIED_MATCH", "AUTHORIZED_CHANGE", "DEFINITE_MISMATCH", "UNREGISTERED_DEVICE"
    gate1_outcome = Column(String(40), nullable=True)

    # Model Version Tracking
    bhs_model_version = Column(String(50), default="BHS-RF-Champion-v2.1", nullable=False)
    bds_model_version = Column(String(50), default="BDS-RF-Champion-v1.0", nullable=False)
    fusion_model_version = Column(String(50), default="HBRIDGE-Fusion-v2.5", nullable=False)

    # JSON Snapshots
    bhs_features_json = Column(Text, nullable=True)
    bds_features_json = Column(Text, nullable=True)
    top_deviations_json = Column(Text, nullable=True)

    timestamp = Column(DateTime, default=utcnow, nullable=False)

    transaction = relationship("Transaction", back_populates="verification_attempts")
    user = relationship("User", back_populates="verification_attempts")

class BHSProfile(Base):
    __tablename__ = "bhs_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    version_number = Column(Integer, default=1, nullable=False)
    sample_count = Column(Integer, default=5, nullable=False)
    mean_vector_json = Column(Text, nullable=False)
    std_vector_json = Column(Text, nullable=False)
    variance_floors_json = Column(Text, nullable=False)  # POP_PRIORS
    is_active = Column(Integer, default=1, nullable=False)
    last_updated_at = Column(DateTime, default=utcnow, nullable=False)
    update_reason = Column(String(100), default="Initial Enrollment", nullable=False)
