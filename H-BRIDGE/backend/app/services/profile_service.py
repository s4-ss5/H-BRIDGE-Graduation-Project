"""
profile_service.py
Reference Profile Management and Adaptive Updating (Phase 11).
Rules:
1. Profiles are versioned and tied strictly to user / device identity.
2. Contamination Prevention: Updates ONLY occur upon confirmed APPROVED transactions.
3. Adaptive EWMA update rule: mu_new = (1 - alpha) * mu_old + alpha * x_new
4. Supports version rollback in case of anomalous drift.

Step 5 additions:
5. ADR-11: mean/std vectors are encrypted at rest (crypto_service).
6. ADR-12: adaptive updates go through profile_governance_service (rate
   limiting, bounded drift, versioned rows, signatures, audit).
"""

from datetime import datetime
import json
from sqlalchemy.orm import Session
from app.models.security import BehaviorProfile, SecurityEvent
from app.models.user import User
from app.services.crypto_service import crypto_service
from app.services.signing_service import signing_service
from app.verification.bhs_service import bhs_service
from app.verification.bds_service import bds_service

class ProfileService:
    ALPHA = 0.10 # Conservative adaptive learning rate to prevent poisoning

    @classmethod
    def get_or_create_bhs_profile(cls, db: Session, user: User) -> dict:
        """Retrieves active BHS profile or enrolls initial template."""
        from app.services.mlops_service import mlops_service

        active = db.query(BehaviorProfile).filter(
            BehaviorProfile.user_id == user.id,
            BehaviorProfile.profile_type == "BHS_KEYSTROKE",
            BehaviorProfile.is_active == True
        ).order_by(BehaviorProfile.version.desc(), BehaviorProfile.id.desc()).first()

        if active:
            raw_mean = crypto_service.decrypt_json(active.mean_vector_json, "bhs.mean") or {}
            raw_std = crypto_service.decrypt_json(active.std_vector_json, "bhs.std") or {}
            full_mean, full_std = mlops_service.hydrate_full_bhs_vector(raw_mean, raw_std)
            # Sync runtime cache
            mlops_service.sync_runtime_model_artifacts(user.id, {
                "user_id": user.id,
                "code": f"U{user.id:04d}",
                "name": user.full_name or user.username,
                "mean": full_mean,
                "std": full_std
            })
            return {
                "mean": full_mean,
                "std": full_std,
                "version": active.version,
                "profile_id": active.id
            }

        # Initialize from enrolled baseline
        template_id = user.bhs_template_id
        base_template = None
        if template_id:
            base_template = bhs_service.enrolled_templates.get(template_id)
        if not base_template:
            # Check user-specific template allocations
            for candidate in (1000 + user.id, user.id, str(user.id)):
                if candidate in bhs_service.enrolled_templates:
                    base_template = bhs_service.enrolled_templates[candidate]
                    break
        if not base_template:
            # Fallback for seed demo user or general baseline
            base_template = bhs_service.enrolled_templates.get(1, {"mean": {}, "std": {}})

        full_mean, full_std = mlops_service.hydrate_full_bhs_vector(
            base_template.get("mean", {}),
            base_template.get("std", {})
        )

        new_profile = BehaviorProfile(
            user_id=user.id,
            profile_type="BHS_KEYSTROKE",
            version=1,
            # ADR-11: encrypted at rest
            mean_vector_json=crypto_service.encrypt_json(full_mean, "bhs.mean"),
            std_vector_json=crypto_service.encrypt_json(full_std, "bhs.std"),
            sample_count=5,
            is_active=True,
            last_update_reason="Initial enrollment template",
            update_reason_code="INITIAL_ENROLLMENT",
            last_updated=datetime.utcnow()
        )
        # ADR-12: every profile row carries a signing-service signature, even
        # runtime enrollments (the backend only verifies signatures elsewhere).
        new_profile.profile_signature = signing_service.sign_payload({
            "user_id": new_profile.user_id,
            "profile_type": new_profile.profile_type,
            "version": new_profile.version,
            "mean": full_mean,
            "std": full_std,
            "update_reason_code": new_profile.update_reason_code,
        })
        db.add(new_profile)
        db.commit()
        db.refresh(new_profile)

        mlops_service.sync_runtime_model_artifacts(user.id, {
            "user_id": user.id,
            "code": f"U{user.id:04d}",
            "name": user.full_name or user.username,
            "mean": full_mean,
            "std": full_std
        })

        return {
            "mean": full_mean,
            "std": full_std,
            "version": 1,
            "profile_id": new_profile.id
        }

    @classmethod
    def adaptively_update_bhs_profile(cls, db: Session, user_id: int, new_session_features: dict, tx_ref: str):
        """
        Deprecated direct-EWMA path (kept for interface compatibility).
        ADR-12: all adaptive updates must pass governance - rate limiting,
        bounded drift, versioned rows, signature, audit.
        """
        from app.services.profile_governance_service import profile_governance_service
        return profile_governance_service.request_bhs_update(
            db=db, user_id=user_id, new_session_features=new_session_features, tx_ref=tx_ref)

    @classmethod
    def rollback_profile(cls, db: Session, user_id: int, target_version: int):
        """Rolls back behavior profile to a historical version."""
        target = db.query(BehaviorProfile).filter(
            BehaviorProfile.user_id == user_id,
            BehaviorProfile.version == target_version
        ).first()

        if not target:
            raise ValueError(f"Profile version {target_version} not found")

        # Deactivate all
        db.query(BehaviorProfile).filter(BehaviorProfile.user_id == user_id).update({"is_active": False})
        target.is_active = True
        db.commit()

profile_service = ProfileService()
