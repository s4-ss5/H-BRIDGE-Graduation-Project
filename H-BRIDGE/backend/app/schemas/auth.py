"""
auth.py
Pydantic v2 schemas for authentication, session governance, and independent dual enrollment.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, EmailStr

class LoginRequest(BaseModel):
    username: str
    password: str

class CalibrationSession(BaseModel):
    key_events: List[Dict[str, Any]] = []
    mouse_events: List[Dict[str, Any]] = []

class RegisterRequest(BaseModel):
    full_name: str
    username: str
    email: EmailStr
    password: str

class EnrollRequest(BaseModel):
    full_name: str
    username: str
    email: str
    password: str
    phone_number: Optional[str] = None
    date_of_birth: Optional[str] = None
    street_address: Optional[str] = None
    city: Optional[str] = None
    postal_code: Optional[str] = None
    calibration_sessions: List[CalibrationSession] = []
    device_info: Optional[Dict[str, Any]] = None
    collect_agent_hardware: Optional[bool] = True

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    username: str
    full_name: str
    role: str
    bhs_enrolled: bool = False
    bds_enrolled: bool = False
    account_status: str = "PENDING_ENROLLMENT"

class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    full_name: str
    phone_number: Optional[str] = "+1 (555) 382-9104"
    role: str
    bhs_enrolled: bool = False
    bds_enrolled: bool = False
    account_status: str = "PENDING_ENROLLMENT"
    enrolled_device_id: Optional[str] = None
    is_active: bool = True
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
