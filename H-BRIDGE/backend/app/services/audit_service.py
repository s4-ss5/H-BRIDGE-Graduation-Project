"""
audit_service.py
Structured audit logging service for compliance and security forensics.
"""

from datetime import datetime
import json
from sqlalchemy.orm import Session
from app.models.security import SecurityEvent

class AuditService:
    @staticmethod
    def log(
        db: Session,
        event_type: str,
        description: str,
        severity: str = "INFO",
        user_id: int = None,
        ip_address: str = "127.0.0.1",
        device_identifier: str = None,
        details: dict = None
    ):
        ts = datetime.utcnow()
        details_str = json.dumps(details or {})
        last_hash_row = (
            db.query(SecurityEvent.entry_hash)
            .order_by(SecurityEvent.id.desc())
            .first()
        )
        previous_hash = last_hash_row[0] if (last_hash_row and last_hash_row[0]) else ("0" * 64)
        entry_hash = SecurityEvent.calculate_entry_hash(
            previous_hash=previous_hash,
            event_type=event_type,
            user_id=user_id,
            timestamp=ts,
            details_json=details_str,
        )
        event = SecurityEvent(
            event_type=event_type,
            severity=severity,
            user_id=user_id,
            ip_address=ip_address,
            device_identifier=device_identifier,
            description=description,
            details_json=details_str,
            previous_hash=previous_hash,
            entry_hash=entry_hash,
            timestamp=ts,
        )
        db.add(event)
        db.commit()
        return event

audit_service = AuditService()
