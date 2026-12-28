"""
device_profile.py
SQLAlchemy models for physical device hardware identity baselines, asymmetric credentials,
and dynamic telemetry reference profiles.
"""

from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text
from app.database.session import Base

def utcnow():
    return datetime.now(timezone.utc)

class DeviceCredential(Base):
    __tablename__ = "device_credentials"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(Integer, ForeignKey("devices.id", ondelete="CASCADE"), nullable=False)
    key_version = Column(Integer, default=1, nullable=False)
    public_key_hex = Column(String(64), nullable=False)
    algorithm = Column(String(20), default="Ed25519", nullable=False)
    storage_type = Column(String(30), default="DPAPI_USER", nullable=False)  # "DPAPI_USER", "TPM_2_0"
    is_revoked = Column(Boolean, default=False, nullable=False)
    revocation_reason = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    revoked_at = Column(DateTime, nullable=True)

class DeviceProfile(Base):
    __tablename__ = "device_profiles"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(Integer, ForeignKey("devices.id", ondelete="CASCADE"), nullable=False)
    version_number = Column(Integer, default=1, nullable=False)
    profile_hash = Column(String(64), nullable=False)
    is_active_reference = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    created_by = Column(String(50), default="ENROLLMENT_AGENT", nullable=False)

class IndicatorRecord(Base):
    __tablename__ = "indicator_records"

    id = Column(Integer, primary_key=True, index=True)
    profile_id = Column(Integer, ForeignKey("device_profiles.id", ondelete="CASCADE"), nullable=False)
    indicator_name = Column(String(30), nullable=False)  # UUID, MOTHERBOARD, BIOS, CPU, DISK, NETWORK_MAC, GPU, TPM
    extracted_value = Column(Text, nullable=False)
    normalized_value = Column(String(255), nullable=False)
    stability_class = Column(String(20), default="STATIC", nullable=False)
    extracted_at = Column(DateTime, default=utcnow, nullable=False)

class DeviceTelemetryBaseline(Base):
    __tablename__ = "device_telemetry_baselines"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(Integer, ForeignKey("devices.id", ondelete="CASCADE"), nullable=False)
    version_number = Column(Integer, default=1, nullable=False)
    sample_count = Column(Integer, default=10, nullable=False)
    mean_vector_json = Column(Text, nullable=False)
    std_vector_json = Column(Text, nullable=False)
    variance_floors_json = Column(Text, nullable=False)
    missingness_mask_json = Column(Text, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    last_calibrated_at = Column(DateTime, default=utcnow, nullable=False)

# Backward Compatibility Models
class DeviceStaticProfile(Base):
    __tablename__ = "device_static_profiles"

    id = Column(Integer, primary_key=True, index=True)
    device_identifier = Column(String(64), index=True, nullable=False)
    device_name = Column(String(100), nullable=False)
    version = Column(Integer, default=1, nullable=False)
    indicators_enc = Column(Text, nullable=False)
    profile_signature = Column(Text, nullable=False)
    update_reason_code = Column(String(40), default="INITIAL_ENROLLMENT", nullable=False)
    status = Column(String(20), default="ACTIVE", nullable=False)
    enrolled_by = Column(String(30), default="SEED_DEMO", nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    last_updated = Column(DateTime, default=utcnow, nullable=False)

class ProfileUpdateLedger(Base):
    __tablename__ = "profile_update_ledger"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True, nullable=False)
    profile_type = Column(String(30), nullable=False)
    old_version = Column(Integer, nullable=True)
    new_version = Column(Integer, nullable=True)
    update_reason_code = Column(String(40), nullable=False)
    max_mean_shift_sigma = Column(Float, nullable=True)
    delta_bound_sigma = Column(Float, nullable=True)
    status = Column(String(30), nullable=False)
    tx_ref = Column(String(40), nullable=True)
    signature_verified = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
