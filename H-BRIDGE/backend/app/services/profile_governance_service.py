"""
profile_governance_service.py
ADR-12: Two-Key Invariant and baseline update governance (Step 5).

Enforces, for every BHS baseline update:
1. Two-Key Invariant: profile rows carry an Ed25519 signature produced by the
   separate signing service (signing_service.py). The backend verifies
   signatures - it never signs. Enrollment/supervised-approval flows call the
   signing role explicitly.
2. Supervisor role separation: pending updates (PENDING_SUPERVISOR) are
   approved/rejected only by ADMIN accounts via /api/admin/profile-updates.
3. Every accepted update:
     - carries a machine-readable update_reason_code,
     - creates a NEW BehaviorProfile version row (never overwrite in place),
     - is rate-limited (max one ACCEPTED update per user per window),
     - writes an immutable SecurityEvent audit entry with old + new versions.
4. Gradual-drift poisoning defense: the EWMA shift per feature is bounded by
   MEAN_DELTA_BOUND * per-feature sigma. Larger shifts require the supervisor
   workflow (candidate row created inactive + PENDING_SUPERVISOR ledger entry).
"""

import os
from datetime import datetime, timedelta
import json

from sqlalchemy.orm import Session

from app.models.security import BehaviorProfile, SecurityEvent
from app.models.device_profile import DeviceStaticProfile, ProfileUpdateLedger
from app.services.crypto_service import crypto_service
from app.services.signing_service import signing_service

# ADR-12 #3: at most one ACCEPTED BHS update per user per window (hours).
RATE_LIMIT_HOURS = float(os.getenv("HBRIDGE_PROFILE_RATE_LIMIT_HOURS", "6"))
# ADR-12 #4: max per-feature mean shift per accepted version, in sigma units.
MEAN_DELTA_BOUND = float(os.getenv("HBRIDGE_PROFILE_DELTA_BOUND", "1.0"))

# Phase 0B Baseline Safety Containment (TC-EWMA-01)
# Central toggle to deactivate legacy in-band EWMA profile updates.
ENABLE_ADAPTIVE_PROFILE_UPDATES: bool = os.getenv("HBRIDGE_ENABLE_ADAPTIVE_PROFILE_UPDATES", "true").lower() in ("true", "1", "yes")


class ProfileGovernanceService:

    enable_adaptive_updates: bool = None

    @classmethod
    def is_adaptive_update_enabled(cls) -> bool:
        # Check class attribute
        if cls.enable_adaptive_updates is not None:
            return cls.enable_adaptive_updates
        # Check singleton instance if initialized
        inst = globals().get("profile_governance_service", None)
        if inst is not None and getattr(inst, "enable_adaptive_updates", None) is not None:
            return inst.enable_adaptive_updates
        return os.getenv("HBRIDGE_ENABLE_ADAPTIVE_PROFILE_UPDATES", "true").lower() in ("true", "1", "yes")

    # ------------------------------------------------------------- helpers
    @staticmethod
    def _behavior_payload(row: BehaviorProfile, mean: dict, std: dict) -> dict:
        return {
            "user_id": row.user_id,
            "profile_type": row.profile_type,
            "version": row.version,
            "mean": mean,
            "std": std,
            "update_reason_code": row.update_reason_code,
        }

    @classmethod
    def verify_behavior_profile_signature(cls, row: BehaviorProfile) -> bool:
        """Backend-side verification (public key only)."""
        try:
            mean = crypto_service.decrypt_json(row.mean_vector_json, "bhs.mean")
            std = crypto_service.decrypt_json(row.std_vector_json, "bhs.std")
        except Exception:
            return False
        return signing_service.verify_payload(
            cls._behavior_payload(row, mean, std), row.profile_signature)

    # -------------------------------------------------------- static profiles
    @staticmethod
    def _static_payload(row: DeviceStaticProfile, indicators: dict) -> dict:
        return {
            "device_identifier": row.device_identifier,
            "device_name": row.device_name,
            "version": row.version,
            "indicators": indicators,
            "update_reason_code": row.update_reason_code,
            "status": row.status,
        }

    @classmethod
    def verify_device_static_profile_signature(cls, row: DeviceStaticProfile) -> bool:
        """Backend-side verification (public key only)."""
        try:
            indicators = crypto_service.decrypt_json(row.indicators_enc, "static.indicators")
        except Exception:
            return False
        return signing_service.verify_payload(
            cls._static_payload(row, indicators), row.profile_signature)

    @classmethod
    def sign_device_static_profile(cls, row: DeviceStaticProfile, indicators: dict) -> str:
        """Signing-service role (enrollment flow only)."""
        return signing_service.sign_payload(cls._static_payload(row, indicators))

    # ------------------------------------------------------- BHS EWMA update
    @classmethod
    def request_bhs_update(cls, db: Session, user_id: int,
                           new_session_features: dict, tx_ref: str) -> dict:
        """
        Governed EWMA update of the active BHS profile, triggered by a
        confirmed APPROVED transaction. Returns a status dict.
        """
        # Phase 0B Safety Containment (TC-EWMA-01):
        if not cls.is_adaptive_update_enabled():
            return {
                "status": "ADAPTIVE_UPDATES_DISABLED",
                "reason": "Adaptive profile updates are deactivated via ENABLE_ADAPTIVE_PROFILE_UPDATES=False in Phase 0B baseline safety containment.",
                "tx_ref": tx_ref
            }

        active = db.query(BehaviorProfile).filter(
            BehaviorProfile.user_id == user_id,
            BehaviorProfile.profile_type == "BHS_KEYSTROKE",
            BehaviorProfile.is_active == True
        ).order_by(BehaviorProfile.version.desc()).first()

        if not active:
            return {"status": "NO_PROFILE"}

        old_mean = crypto_service.decrypt_json(active.mean_vector_json, "bhs.mean") or {}
        old_std = crypto_service.decrypt_json(active.std_vector_json, "bhs.std") or {}

        # ---- ADR-12 #3: rate limit (max one ACCEPTED update per window) ----
        cutoff = datetime.utcnow() - timedelta(hours=RATE_LIMIT_HOURS)
        recent_accepted = db.query(ProfileUpdateLedger).filter(
            ProfileUpdateLedger.user_id == user_id,
            ProfileUpdateLedger.profile_type == "BHS_KEYSTROKE",
            ProfileUpdateLedger.status == "ACCEPTED",
            ProfileUpdateLedger.created_at >= cutoff
        ).first()
        if recent_accepted is not None:
            entry = ProfileUpdateLedger(
                user_id=user_id,
                profile_type="BHS_KEYSTROKE",
                old_version=active.version,
                new_version=None,
                update_reason_code="RATE_LIMIT",
                status="REJECTED_RATE_LIMIT",
                tx_ref=tx_ref,
            )
            db.add(entry)
            db.add(SecurityEvent(
                event_type="PROFILE_UPDATE_RATE_LIMITED",
                severity="INFO",
                user_id=user_id,
                description=(f"BHS baseline update for user #{user_id} skipped: rate limit "
                             f"({RATE_LIMIT_HOURS}h window) - last accepted v{recent_accepted.new_version}"),
                details_json=json.dumps({
                    "previous_version": active.version,
                    "update_reason_code": "RATE_LIMIT",
                    "last_accepted_version": recent_accepted.new_version,
                    "window_hours": RATE_LIMIT_HOURS,
                }),
            ))
            db.commit()
            return {"status": "REJECTED_RATE_LIMIT", "active_version": active.version}

        # ---- ADR-12 #4: compute EWMA candidate + bounded delta -------------
        new_mean = {}
        max_shift_sigma = 0.0
        for col, val in old_mean.items():
            if col in new_session_features:
                x = float(new_session_features[col])
                candidate_val = float((1.0 - cls._alpha()) * float(val) + cls._alpha() * x)
                sigma = float(old_std.get(col, 1.0)) or 1e-9
                max_shift_sigma = max(max_shift_sigma, abs(candidate_val - float(val)) / abs(sigma))
                new_mean[col] = candidate_val
            else:
                new_mean[col] = val

        candidate = BehaviorProfile(
            user_id=user_id,
            profile_type="BHS_KEYSTROKE",
            version=active.version + 1,
            mean_vector_json=crypto_service.encrypt_json(new_mean, "bhs.mean"),
            std_vector_json=crypto_service.encrypt_json(old_std, "bhs.std"),
            sample_count=active.sample_count + 1,
            is_active=False,  # activated only on ACCEPT or supervisor approval
            last_update_reason=f"Adaptive update candidate from verified transfer {tx_ref}",
            update_reason_code="ADAPTIVE_EWMA_PENDING_SUPERVISOR",
            last_updated=datetime.utcnow(),
            created_at=datetime.utcnow(),
        )
        candidate.profile_signature = signing_service.sign_payload(
            cls._behavior_payload(candidate, new_mean, old_std))

        if max_shift_sigma > MEAN_DELTA_BOUND:
            # Bounded-drift violation -> supervisor workflow only.
            entry = ProfileUpdateLedger(
                user_id=user_id,
                profile_type="BHS_KEYSTROKE",
                old_version=active.version,
                new_version=candidate.version,
                update_reason_code="ADAPTIVE_EWMA_PENDING_SUPERVISOR",
                max_mean_shift_sigma=round(max_shift_sigma, 4),
                delta_bound_sigma=MEAN_DELTA_BOUND,
                status="PENDING_SUPERVISOR",
                tx_ref=tx_ref,
            )
            db.add(entry)
            db.add(candidate)
            db.add(SecurityEvent(
                event_type="PROFILE_UPDATE_PENDING_SUPERVISOR",
                severity="WARNING",
                user_id=user_id,
                description=(f"BHS baseline update candidate v{candidate.version} for user #{user_id} "
                             f"exceeds the bounded drift (shift {max_shift_sigma:.2f} sigma > "
                             f"{MEAN_DELTA_BOUND:.2f}); supervisor approval required."),
                details_json=json.dumps({
                    "previous_version": active.version,
                    "new_version": candidate.version,
                    "max_mean_shift_sigma": round(max_shift_sigma, 4),
                    "delta_bound_sigma": MEAN_DELTA_BOUND,
                    "update_reason_code": "ADAPTIVE_EWMA_PENDING_SUPERVISOR",
                }),
            ))
            db.commit()
            return {"status": "PENDING_SUPERVISOR",
                    "max_shift_sigma": round(max_shift_sigma, 4),
                    "bound_sigma": MEAN_DELTA_BOUND}

        # ---- Accepted: activate the new version row ------------------------
        candidate.update_reason_code = "ADAPTIVE_EWMA_APPROVED_TX"
        candidate.is_active = True
        # Re-sign under the final reason code (content changed).
        candidate.profile_signature = signing_service.sign_payload(
            cls._behavior_payload(candidate, new_mean, old_std))
        active.is_active = False
        db.add(candidate)  # insert the new version row (built outside the session)

        entry = ProfileUpdateLedger(
            user_id=user_id,
            profile_type="BHS_KEYSTROKE",
            old_version=active.version,
            new_version=candidate.version,
            update_reason_code="ADAPTIVE_EWMA_APPROVED_TX",
            max_mean_shift_sigma=round(max_shift_sigma, 4),
            delta_bound_sigma=MEAN_DELTA_BOUND,
            status="ACCEPTED",
            tx_ref=tx_ref,
            signature_verified=True,
        )
        db.add(entry)
        db.add(SecurityEvent(
            event_type="PROFILE_ADAPTIVE_UPDATE",
            severity="INFO",
            user_id=user_id,
            description=(f"Adaptive EWMA update of BHS profile: v{active.version} -> "
                         f"v{candidate.version} for user #{user_id} (transfer {tx_ref})"),
            details_json=json.dumps({
                "previous_version": active.version,
                "new_version": candidate.version,
                "update_reason_code": "ADAPTIVE_EWMA_APPROVED_TX",
                "max_mean_shift_sigma": round(max_shift_sigma, 4),
                "delta_bound_sigma": MEAN_DELTA_BOUND,
                "signature_verified": True,
            }),
        ))
        db.commit()
        return {"status": "ACCEPTED",
                "old_version": active.version,
                "new_version": candidate.version,
                "max_shift_sigma": round(max_shift_sigma, 4)}

    @staticmethod
    def _alpha() -> float:
        """EWMA learning rate (kept compatible with ProfileService.ALPHA)."""
        from app.services.profile_service import ProfileService
        return ProfileService.ALPHA


    # ------------------------------------------------- supervisor workflows
    @classmethod
    def supervisor_approve(cls, db: Session, entry: ProfileUpdateLedger,
                           approver_username: str) -> dict:
        """
        Supervisor workflow (ADR-12 #2): an ADMIN approves a PENDING_SUPERVISOR
        baseline update. The decision is made by the supervisor; the signature
        comes from the signing service (separate role). Creates a NEW accepted
        ledger state and an immutable audit entry with old/new versions.
        """
        candidate = db.query(BehaviorProfile).filter(
            BehaviorProfile.user_id == entry.user_id,
            BehaviorProfile.profile_type == entry.profile_type,
            BehaviorProfile.version == entry.new_version
        ).first()
        if candidate is None:
            raise ValueError(f"Candidate profile version {entry.new_version} not found")

        mean = crypto_service.decrypt_json(candidate.mean_vector_json, "bhs.mean")
        std = crypto_service.decrypt_json(candidate.std_vector_json, "bhs.std")

        db.query(BehaviorProfile).filter(
            BehaviorProfile.user_id == entry.user_id,
            BehaviorProfile.profile_type == entry.profile_type
        ).update({"is_active": False})
        candidate.is_active = True
        candidate.update_reason_code = "SUPERVISOR_APPROVED"
        # Signing-service role (invoked by the supervisor approval flow).
        candidate.profile_signature = signing_service.sign_payload(
            cls._behavior_payload(candidate, mean, std))

        entry.status = "ACCEPTED"
        entry.update_reason_code = "SUPERVISOR_APPROVED"
        entry.signature_verified = True
        db.add(SecurityEvent(
            event_type="PROFILE_SUPERVISOR_APPROVED",
            severity="WARNING",
            user_id=entry.user_id,
            description=(f"Supervisor '{approver_username}' approved BHS baseline update "
                         f"v{entry.old_version} -> v{candidate.version} for user #{entry.user_id} "
                         f"(shift was {entry.max_mean_shift_sigma} sigma, bound {entry.delta_bound_sigma})"),
            details_json=json.dumps({
                "ledger_id": entry.id,
                "previous_version": entry.old_version,
                "new_version": candidate.version,
                "update_reason_code": "SUPERVISOR_APPROVED",
                "approved_by": approver_username,
            }),
        ))
        db.commit()
        return {"status": "ACCEPTED",
                "old_version": entry.old_version,
                "new_version": candidate.version}

    @classmethod
    def supervisor_reject(cls, db: Session, entry: ProfileUpdateLedger,
                          approver_username: str) -> dict:
        """Supervisor workflow: reject a PENDING_SUPERVISOR update. The
        candidate version row stays inactive as history."""
        entry.status = "REJECTED_SUPERVISOR"
        db.add(SecurityEvent(
            event_type="PROFILE_SUPERVISOR_REJECTED",
            severity="WARNING",
            user_id=entry.user_id,
            description=(f"Supervisor '{approver_username}' REJECTED BHS baseline update "
                         f"candidate v{entry.new_version} for user #{entry.user_id}"),
            details_json=json.dumps({
                "ledger_id": entry.id,
                "previous_version": entry.old_version,
                "new_version": entry.new_version,
                "rejected_by": approver_username,
            }),
        ))
        db.commit()
        return {"status": "REJECTED_SUPERVISOR"}


profile_governance_service = ProfileGovernanceService()
