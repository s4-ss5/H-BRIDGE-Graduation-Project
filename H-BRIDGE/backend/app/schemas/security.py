"""
security.py
Pydantic v2 schemas for Security Events, Audit Logs, and Model Health Metrics.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict

class SecurityEventResponse(BaseModel):
    id: int
    event_type: str
    severity: str
    user_id: Optional[int] = None
    ip_address: Optional[str] = None
    device_identifier: Optional[str] = None
    description: str
    details_json: Optional[str] = None
    previous_hash: Optional[str] = None
    entry_hash: Optional[str] = None
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)

class ModelHealthResponse(BaseModel):
    status: str
    bhs_available: bool
    bds_available: bool
    fusion_available: bool
    bhs_model_version: str
    bds_model_version: str
    fusion_model_version: str
    active_user_templates_count: int
    active_device_profiles_count: int
    evaluation_metrics: Dict[str, Any]
