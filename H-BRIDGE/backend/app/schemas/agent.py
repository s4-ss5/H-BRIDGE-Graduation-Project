"""
agent.py
Pydantic v2 schemas for the endpoint-agent (H-BRIDGE agent phase):
device key enrollment (challenge-response proof-of-possession) and
challenge pickup for the hbridge-agent:// deep link.
"""

from typing import Optional
from pydantic import BaseModel


class AgentEnrollStartRequest(BaseModel):
    device_identifier: str
    device_name: Optional[str] = None
    public_key_hex: str          # Ed25519 public key, raw 32 bytes as 64 hex chars
    algorithm: str = "Ed25519"


class AgentEnrollStartResponse(BaseModel):
    device_identifier: str
    nonce: str
    expires_in_seconds: int = 300
    algorithm: str = "Ed25519"
    message: str


class AgentEnrollConfirmRequest(BaseModel):
    device_identifier: str
    nonce: str
    public_key_hex: str
    signature: str               # hex (128 chars) or base64 Ed25519 signature
    storage_type: Optional[str] = "DPAPI_USER"


class AgentEnrollConfirmResponse(BaseModel):
    status: str
    device_identifier: str
    key_version: int
    algorithm: str = "Ed25519"
    message: str


class AgentChallengeResponse(BaseModel):
    """Challenge bundle the agent fetches after being launched via the
    hbridge-agent://verify?challenge={challenge_id} deep link."""
    challenge_id: str
    nonce: str
    tx_digest: str
    transaction_ref: str
    amount: float
    currency: str
    recipient_name: str
    device_hint: Optional[str] = None
    expires_in_seconds: int
