"""
verification.py
Pydantic v2 schemas for behavioral biometrics, endpoint agent telemetry, and multi-tier verification.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict

class AgentTelemetrySubmitRequest(BaseModel):
    challenge_id: str
    nonce: str
    device_id: str
    tx_digest: str
    timestamp: str
    telemetry: Dict[str, Any]
    static_hardware: Dict[str, Any]
    missing_sensors: Optional[List[str]] = []
    signature: str

class VerificationPayload(BaseModel):
    transaction_id: int
    device_identifier: Optional[str] = "DEV_PRIMARY_DESKTOP"
    key_events: Optional[List[Dict[str, Any]]] = []
    mouse_events: Optional[List[Dict[str, Any]]] = []
    device_telemetry: Optional[Dict[str, Any]] = None
    static_hardware: Optional[Dict[str, Any]] = None
    simulation_scenario: Optional[str] = None

class EmailDecisionPayload(BaseModel):
    transaction_id: int
    action: str  # "APPROVE" or "DENY"
    otp_code: Optional[str] = None

class VerificationResponse(BaseModel):
    transaction_id: int
    transaction_ref: str
    decision: str  # "APPROVED", "STEP_UP_REQUIRED", "HOLD_FOR_REVIEW", "REJECTED", "TECHNICAL_FAILURE"
    gate1_outcome: Optional[str] = None
    risk_level: str  # "LOW", "MEDIUM", "HIGH", "CRITICAL"
    reason: str
    
    # Modality Scores (Nullable if Gate 1 rejects before Gate 2 runs)
    bhs_score: Optional[float] = None
    bds_score: Optional[float] = None
    hybrid_score: Optional[float] = None

    # Performance SLA
    latency_ms: float
    
    # Forensic Explanations
    top_deviations: Optional[List[Dict[str, Any]]] = None
    step_up_required: bool = False
    otp_hint: Optional[str] = None
    user_email: Optional[str] = None
    security_email_sent: bool = False

    model_config = ConfigDict(from_attributes=True)

class HardwareDiffResponse(BaseModel):
    device_id: str
    baseline_version: int
    observed_indicators: Dict[str, Any]
    baseline_indicators: Dict[str, Any]
    mismatches: List[str]
    verdict: str  # "MATCH", "AUTHORIZED_DIFF", "UNAUTHORIZED_CHANGE"
