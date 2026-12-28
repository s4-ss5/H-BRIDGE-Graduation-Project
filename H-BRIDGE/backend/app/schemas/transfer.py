"""
transfer.py
Pydantic v2 schemas for wire transfer initiation, status tracking, and step-up challenges.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict

class TransferInitiateRequest(BaseModel):
    account_id: int
    recipient_name: str
    recipient_account_number: str
    recipient_bank: str
    amount: float
    currency: str = "USD"
    description: Optional[str] = "Online Wire Transfer"
    idempotency_key: str
    device_fingerprint: Optional[str] = "DEV_PRIMARY_DESKTOP"
    
    # Zero-Text Biometric Event Capture (Timestamps only)
    key_events: Optional[List[Dict[str, Any]]] = []
    mouse_events: Optional[List[Dict[str, Any]]] = []
    has_mouse: bool = True

# Alias for backward compatibility
TransferCreate = TransferInitiateRequest

class TransferInitiateResponse(BaseModel):
    transaction_id: int
    transaction_ref: str
    challenge_id: str
    nonce: str
    tx_digest: str
    agent_uri: str
    status: str
    expires_in_seconds: int = 180

class StepUpVerifyRequest(BaseModel):
    transaction_id: int
    otp_code: str

class TransferResponse(BaseModel):
    id: int
    transaction_ref: str
    account_id: int
    recipient_name: str
    recipient_account_number: str
    recipient_bank: str
    amount: float
    currency: str
    description: Optional[str] = None
    status: str
    decision_reason: Optional[str] = None
    idempotency_key: str
    created_at: datetime
    executed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
