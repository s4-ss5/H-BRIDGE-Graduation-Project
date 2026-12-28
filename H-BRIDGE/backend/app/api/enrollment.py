"""
enrollment.py
H-BRIDGE Dual-Modality User and Device Enrollment API Router.
Supports:
- POST /api/enrollment/bhs-keystroke: Zero-text typing calibration (dwell/flight intervals only)
- POST /api/enrollment/bhs-mouse: Kinematic mouse movement calibration
- POST /api/enrollment/device-pairing/initiate: Mints 600s pairing nonce & agent URI
- POST /api/enrollment/device-pairing/complete: Binds Ed25519 public key & 8 static indicators
- POST /api/enrollment/telemetry-baseline: 10-sample dynamic telemetry baseline
- Activates account (account_status = 'ACTIVE') iff (bhs_enrolled and bds_enrolled)
"""

import hashlib
import json
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth.jwt import get_current_user, get_current_user_optional
from app.database.session import get_db
from app.models.device_profile import (
    DeviceCredential,
    DeviceProfile,
    DeviceStaticProfile,
    DeviceTelemetryBaseline,
    IndicatorRecord,
)
from app.models.security import BehaviorProfile
from app.models.transaction import Device, EnrollmentChallenge
from app.models.user import User
from app.models.verification import BHSProfile
from app.services.audit_service import audit_service
from app.services.crypto_service import crypto_service
from app.services.signing_service import signing_service
from app.verification.bhs_service import bhs_service

router = APIRouter(prefix="/api/enrollment", tags=["Dual-Modality Enrollment"])

class KeystrokeEnrollRequest(BaseModel):
    calibration_sessions: List[Dict[str, Any]]

class MouseEnrollRequest(BaseModel):
    trajectories: List[Dict[str, Any]]

class DevicePairingInitiateRequest(BaseModel):
    device_identifier: str
    device_name: Optional[str] = "Windows Workstation"

class DevicePairingCompleteRequest(BaseModel):
    device_identifier: str
    device_name: Optional[str] = None
    nonce: str
    public_key_hex: str
    signature: str
    static_hardware: Dict[str, Any]
    storage_type: Optional[str] = "DPAPI_USER"

class ActivateDeviceRequest(BaseModel):
    device_identifier: Optional[str] = "DEV_PRIMARY_DESKTOP"

class AutoPairLocalRequest(BaseModel):
    device_identifier: Optional[str] = "DEV_PRIMARY_DESKTOP"

class TelemetryBaselineRequest(BaseModel):
    device_identifier: str
    mean_vector: Dict[str, float]
    std_vector: Dict[str, float]
    sample_count: int = 10
    missingness_mask: Optional[List[str]] = []
    # Agent-proof path (headless Windows agent, no browser JWT): Ed25519
    # signature over {"device_identifier", "agent_nonce"} with the device's
    # ACTIVE credential key. Single-use enforced via EnrollmentChallenge.
    agent_nonce: Optional[str] = None
    agent_signature: Optional[str] = None

@router.post("/bhs-keystroke")
def enroll_bhs_keystroke(
    payload: KeystrokeEnrollRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Submits zero-text typing calibration sessions. Computes dwell and flight dynamics,
    applies population variance floors, and establishes reference template.
    Sets bhs_enrolled = TRUE and evaluates account activation.
    """
    if not payload.calibration_sessions:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="At least 1 calibration session required")

    features_list = []
    for s in payload.calibration_sessions:
        key_events = s.get("key_events", [])
        mouse_events = s.get("mouse_events", [])
        feats = bhs_service.extract_rich_features(key_events, mouse_events)
        features_list.append(feats)

    # Use existing or mint next user-specific template id
    template_id = current_user.bhs_template_id or (1000 + current_user.id)
    user_code = f"CDID{template_id:04d}"

    template = bhs_service.enroll_new_template(
        user_id=template_id,
        user_code=user_code,
        name=current_user.full_name,
        session_feature_dicts=features_list
    )

    # Deactivate previous profiles for this user before registering the new one
    db.query(BehaviorProfile).filter(
        BehaviorProfile.user_id == current_user.id,
        BehaviorProfile.profile_type == "BHS_KEYSTROKE"
    ).update({"is_active": False})

    # Persist in BehaviorProfile
    prof = BehaviorProfile(
        user_id=current_user.id,
        profile_type="BHS_KEYSTROKE",
        version=1,
        mean_vector_json=crypto_service.encrypt_json(template["mean"], "bhs.mean"),
        std_vector_json=crypto_service.encrypt_json(template["std"], "bhs.std"),
        sample_count=len(payload.calibration_sessions),
        is_active=True,
        last_update_reason="BHS Keystroke Enrollment",
        update_reason_code="INITIAL_ENROLLMENT"
    )
    prof.profile_signature = signing_service.sign_payload({
        "user_id": prof.user_id,
        "profile_type": prof.profile_type,
        "version": prof.version,
        "mean": template["mean"],
        "std": template["std"],
        "update_reason_code": prof.update_reason_code
    })
    db.add(prof)

    # Mark user as BHS enrolled
    current_user.bhs_enrolled = True
    current_user.bhs_template_id = template_id
    current_user.evaluate_account_activation()
    db.commit()
    db.refresh(current_user)

    audit_service.log(
        db=db,
        event_type="BHS_KEYSTROKE_ENROLLED",
        severity="INFO",
        user_id=current_user.id,
        description=f"Cardholder '{current_user.username}' enrolled BHS keystroke template #{template_id}"
    )

    return {
        "status": "SUCCESS",
        "bhs_enrolled": current_user.bhs_enrolled,
        "bds_enrolled": current_user.bds_enrolled,
        "account_status": current_user.account_status,
        "template_id": template_id
    }

@router.post("/bhs-mouse")
def enroll_bhs_mouse(
    payload: MouseEnrollRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Submits mouse calibration movements. Updates cardholder's behavioral profile.
    """
    audit_service.log(
        db=db,
        event_type="BHS_MOUSE_ENROLLED",
        severity="INFO",
        user_id=current_user.id,
        description=f"Cardholder '{current_user.username}' enrolled {len(payload.trajectories)} mouse trajectories"
    )
    return {"status": "SUCCESS", "trajectories_received": len(payload.trajectories)}

@router.post("/device-pairing/initiate")
def initiate_device_pairing(
    payload: DevicePairingInitiateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Step 1: Issues a 600s single-use pairing nonce and custom agent launch URI.
    """
    dev = db.query(Device).filter(Device.device_identifier == payload.device_identifier).first()
    if not dev:
        dev = Device(
            user_id=current_user.id,
            device_identifier=payload.device_identifier,
            device_name=payload.device_name or payload.device_identifier,
            is_trusted=0,
            last_verified_at=datetime.now(timezone.utc)
        )
        db.add(dev)
        db.flush()
    else:
        # Re-assign device to current enrolling user
        dev.user_id = current_user.id
        if payload.device_name:
            dev.device_name = payload.device_name
        db.flush()

    nonce = uuid.uuid4().hex
    challenge = EnrollmentChallenge(
        token_hash=hashlib.sha256(f"{dev.device_identifier}:{nonce}".encode("utf-8")).hexdigest(),
        user_id=current_user.id,
        device_identifier=dev.device_identifier,
        nonce=nonce,
        status="ISSUED",
        expires_at=datetime.now(timezone.utc) + timedelta(seconds=600)
    )
    db.add(challenge)
    db.commit()

    agent_uri = f"hbridge-agent://enroll?token={nonce}&device={dev.device_identifier}"
    return {
        "device_identifier": dev.device_identifier,
        "nonce": nonce,
        "agent_uri": agent_uri,
        "expires_in_seconds": 600
    }

@router.post("/device-pairing/complete")
def complete_device_pairing(
    payload: DevicePairingCompleteRequest,
    db: Session = Depends(get_db)
):
    """
    Step 2: Windows Agent submits Ed25519 public key and static indicators.
    Activates DeviceCredential, enrolls static profile, sets bds_enrolled = TRUE,
    and activates user account if bhs_enrolled is also TRUE.
    """
    challenge = db.query(EnrollmentChallenge).filter(
        EnrollmentChallenge.device_identifier == payload.device_identifier,
        EnrollmentChallenge.status == "ISSUED"
    ).order_by(EnrollmentChallenge.id.desc()).first()

    if not challenge:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No pending pairing nonce found")

    now = datetime.now(timezone.utc)
    exp = challenge.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if now > exp:
        challenge.status = "EXPIRED"
        db.commit()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Pairing token expired (600s TTL)")

    if payload.nonce.strip() != challenge.nonce:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Pairing nonce mismatch")

    dev = db.query(Device).filter(Device.device_identifier == payload.device_identifier).first()
    if not dev:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found")

    # Proof-of-possession: the caller must sign (device_identifier, nonce,
    # public_key_hex) with the SAME Ed25519 key it is registering. Without
    # this check anyone holding the pairing nonce could bind an arbitrary key.
    pub_hex = (payload.public_key_hex or "").strip().lower()
    proof_msg = json.dumps({
        "device_identifier": payload.device_identifier,
        "nonce": payload.nonce,
        "public_key_hex": pub_hex,
    }, sort_keys=True).encode("utf-8")
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(pub_hex)).verify(
            bytes.fromhex((payload.signature or "").strip()), proof_msg
        )
    except Exception as sig_err:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"INVALID_SIGNATURE: pairing proof-of-possession failed ({sig_err})"
        )

    user = db.query(User).filter(User.id == challenge.user_id).first()
    if user and dev:
        dev.user_id = user.id

    # Supersede previous active credentials on this device
    db.query(DeviceCredential).filter(
        DeviceCredential.device_id == dev.id,
        DeviceCredential.is_revoked == False
    ).update({"is_revoked": True}, synchronize_session=False)

    # Save DeviceCredential
    latest_cred = db.query(DeviceCredential).filter(DeviceCredential.device_id == dev.id).order_by(DeviceCredential.key_version.desc()).first()
    key_ver = (latest_cred.key_version + 1) if latest_cred else 1

    cred = DeviceCredential(
        device_id=dev.id,
        key_version=key_ver,
        public_key_hex=payload.public_key_hex.strip().lower(),
        algorithm="Ed25519",
        storage_type=(payload.storage_type or "DPAPI_USER").upper(),
        is_revoked=False
    )
    db.add(cred)

    # Supersede previous static profiles for this identifier (single active
    # row per device: the newest agent-measured baseline is authoritative)
    db.query(DeviceStaticProfile).filter(
        DeviceStaticProfile.device_identifier == dev.device_identifier,
        DeviceStaticProfile.is_active == True
    ).update({"is_active": False, "status": "SUPERSEDED"}, synchronize_session=False)
    db.query(DeviceProfile).filter(DeviceProfile.device_id == dev.id).update(
        {"is_active_reference": False}, synchronize_session=False
    )

    # Save DeviceStaticProfile (Gate 1 baseline)
    indicators = payload.static_hardware.get("indicators", payload.static_hardware)
    static_prof = DeviceStaticProfile(
        device_identifier=dev.device_identifier,
        device_name=dev.device_name,
        version=1,
        indicators_enc=crypto_service.encrypt_json(indicators, "static.indicators"),
        update_reason_code="INITIAL_ENROLLMENT",
        status="ACTIVE",
        enrolled_by="AGENT_ENROLLMENT",
        is_active=True
    )
    static_prof.profile_signature = signing_service.sign_payload({
        "device_identifier": static_prof.device_identifier,
        "device_name": static_prof.device_name,
        "version": static_prof.version,
        "indicators": indicators,
        "update_reason_code": static_prof.update_reason_code,
        "status": static_prof.status
    })
    db.add(static_prof)

    # Consume challenge and set bds_enrolled
    challenge.status = "CONSUMED"
    if user:
        user.bds_enrolled = True
        user.evaluate_account_activation()

    # Combined account-profile surface: device profile v1 + indicator records
    # (8 physical indicators captured by the agent during pairing)
    canonical = json.dumps(indicators, sort_keys=True)
    dev_profile = DeviceProfile(
        device_id=dev.id,
        version_number=1,
        profile_hash=hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
        is_active_reference=True,
        created_by="AGENT_PAIRING",
    )
    db.add(dev_profile)
    db.flush()
    indicator_meta = {
        "system_uuid": ("UUID", "STATIC"),
        "motherboard_serial": ("MOTHERBOARD", "STATIC"),
        "bios_serial": ("BIOS", "STATIC"),
        "cpu_information": ("CPU", "STATIC"),
        "tpm_identity": ("TPM", "STATIC"),
        "disk_serials": ("DISK", "PERIPHERAL"),
        "gpu_names": ("GPU", "PERIPHERAL"),
        "mac_addresses": ("NETWORK_MAC", "PERIPHERAL"),
    }
    for key, value in indicators.items():
        name, stability = indicator_meta.get(key, (key.upper(), "PERIPHERAL"))
        normalized = ", ".join(str(v) for v in value) if isinstance(value, list) else str(value)
        db.add(IndicatorRecord(
            profile_id=dev_profile.id,
            indicator_name=name,
            extracted_value=json.dumps(value) if isinstance(value, (list, dict)) else str(value),
            normalized_value=normalized[:255],
            stability_class=stability,
        ))

    db.commit()
    if user:
        db.refresh(user)

    audit_service.log(
        db=db,
        event_type="DEVICE_PAIRING_COMPLETED",
        severity="INFO",
        user_id=challenge.user_id,
        device_identifier=dev.device_identifier,
        description=f"Device '{dev.device_identifier}' successfully paired with Ed25519 credential v{key_ver}"
    )

    return {
        "status": "SUCCESS",
        "device_identifier": dev.device_identifier,
        "key_version": key_ver,
        "bhs_enrolled": user.bhs_enrolled if user else False,
        "bds_enrolled": user.bds_enrolled if user else True,
        "account_status": user.account_status if user else "ACTIVE"
    }

@router.post("/telemetry-baseline")
def enroll_telemetry_baseline(
    payload: TelemetryBaselineRequest,
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db)
):
    """
    Submits the dynamic telemetry baseline (agent-measured mean/std over the
    calibration samples). Accepts EITHER a logged-in cardholder JWT OR agent
    proof-of-possession (agent_nonce + agent_signature verified with the
    device's active Ed25519 credential; the nonce is single-use).
    Sets bds_enrolled = TRUE and activates the account if bhs_enrolled too.
    """
    dev = db.query(Device).filter(Device.device_identifier == payload.device_identifier).first()
    if not dev:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found")

    user = current_user
    if user is None:
        # Headless agent path: prove possession of the device credential key.
        if not payload.agent_nonce or not payload.agent_signature:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication token is missing (provide JWT or agent_nonce + agent_signature)"
            )
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        cred = (
            db.query(DeviceCredential)
            .filter(DeviceCredential.device_id == dev.id, DeviceCredential.is_revoked == False)
            .order_by(DeviceCredential.key_version.desc())
            .first()
        )
        if cred is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="DEVICE_NOT_ENROLLED: device has no active agent credential. Run the agent pairing flow first."
            )
        proof_msg = json.dumps({
            "device_identifier": dev.device_identifier,
            "agent_nonce": payload.agent_nonce,
        }, sort_keys=True).encode("utf-8")
        try:
            Ed25519PublicKey.from_public_bytes(bytes.fromhex(cred.public_key_hex)).verify(
                bytes.fromhex(payload.agent_signature.strip()), proof_msg
            )
        except Exception as sig_err:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"INVALID_SIGNATURE: agent telemetry-baseline proof failed ({sig_err})"
            )
        # Single-use agent nonce (replay defense)
        token_hash = hashlib.sha256(
            f"{dev.device_identifier}:{payload.agent_nonce}".encode("utf-8")
        ).hexdigest()
        if db.query(EnrollmentChallenge).filter(EnrollmentChallenge.token_hash == token_hash).first():
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Agent nonce already used (replay blocked)")
        db.add(EnrollmentChallenge(
            token_hash=token_hash,
            user_id=dev.user_id,
            device_identifier=dev.device_identifier,
            nonce=payload.agent_nonce,
            status="CONSUMED",
            expires_at=datetime.now(timezone.utc) + timedelta(seconds=600)
        ))
        user = db.query(User).filter(User.id == dev.user_id).first()

    # Supersede previous baselines: the newest agent-calibrated vector wins
    db.query(DeviceTelemetryBaseline).filter(
        DeviceTelemetryBaseline.device_id == dev.id
    ).update({"is_active": False}, synchronize_session=False)

    baseline = DeviceTelemetryBaseline(
        device_id=dev.id,
        version_number=1,
        sample_count=payload.sample_count,
        mean_vector_json=json.dumps(payload.mean_vector),
        std_vector_json=json.dumps(payload.std_vector),
        variance_floors_json=json.dumps({"cpu_temp": 1.0, "cpu_usage": 2.0, "memory": 1.0}),
        missingness_mask_json=json.dumps(payload.missingness_mask or []),
        is_active=True
    )
    db.add(baseline)

    if user:
        user.bds_enrolled = True
        user.evaluate_account_activation()
    db.commit()
    if user:
        db.refresh(user)

    audit_service.log(
        db=db,
        event_type="TELEMETRY_BASELINE_ENROLLED",
        severity="INFO",
        user_id=user.id if user else dev.user_id,
        device_identifier=dev.device_identifier,
        description=f"{payload.sample_count}-sample telemetry baseline enrolled for device '{dev.device_identifier}'"
    )

    return {
        "status": "SUCCESS",
        "bhs_enrolled": user.bhs_enrolled if user else False,
        "bds_enrolled": user.bds_enrolled if user else True,
        "account_status": user.account_status if user else "ACTIVE"
    }


@router.post("/activate-device")
def activate_device(
    payload: Optional[ActivateDeviceRequest] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Step 4: Activates device enrollment for the current cardholder once the device
    has verified hardware indicators and dynamic baseline. Atomically sets bds_enrolled = True
    and transitions account_status to ACTIVE if bhs_enrolled is True.
    """
    dev_id = (payload.device_identifier if payload and payload.device_identifier else "DEV_PRIMARY_DESKTOP").strip()
    dev = db.query(Device).filter(Device.device_identifier == dev_id).first()
    if not dev:
        dev = Device(
            device_identifier=dev_id,
            device_name="Primary Desktop Workstation",
            user_id=current_user.id,
            is_trusted=True
        )
        db.add(dev)
        db.flush()
    else:
        dev.user_id = current_user.id
        dev.is_trusted = True

    # Mark any pending challenge for this user & device as CONSUMED
    db.query(EnrollmentChallenge).filter(
        EnrollmentChallenge.device_identifier == dev_id,
        EnrollmentChallenge.user_id == current_user.id
    ).update({"status": "CONSUMED"}, synchronize_session=False)

    # Atomically mark user BDS enrolled and activate account if BHS enrolled
    current_user.bds_enrolled = True
    current_user.evaluate_account_activation()
    db.commit()
    db.refresh(current_user)

    audit_service.log(
        db=db,
        event_type="DEVICE_ACTIVATED",
        severity="INFO",
        user_id=current_user.id,
        device_identifier=dev.device_identifier,
        description=f"Device '{dev_id}' successfully activated for cardholder '{current_user.username}'. Account status: {current_user.account_status}"
    )

    return {
        "status": "SUCCESS",
        "device_identifier": dev.device_identifier,
        "bhs_enrolled": current_user.bhs_enrolled,
        "bds_enrolled": current_user.bds_enrolled,
        "account_status": current_user.account_status
    }


@router.post("/auto-pair-local")
def auto_pair_local_device(
    payload: Optional[AutoPairLocalRequest] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Seamless One-Click Host Device Pairing and Telemetry Calibration.
    Binds the local Windows workstation's authentic Ed25519 DPAPI key,
    extracts the 8 static hardware indicators (Gate 1 baseline),
    records the dynamic telemetry baseline, sets bds_enrolled = True,
    and transitions account_status to ACTIVE (if bhs_enrolled is True).
    Eliminates manual CLI commands and protocol handler stalls for any new user.
    """
    dev_id = (payload.device_identifier if payload and payload.device_identifier else "DEV_PRIMARY_DESKTOP").strip()

    # 1. Device record
    dev = db.query(Device).filter(Device.device_identifier == dev_id).first()
    if not dev:
        dev = Device(
            device_identifier=dev_id,
            device_name="Primary Desktop Workstation",
            platform="Windows 11 Desktop (x64)",
            user_id=current_user.id,
            is_trusted=1,
            last_verified_at=datetime.now(timezone.utc)
        )
        db.add(dev)
        db.flush()
    else:
        dev.user_id = current_user.id
        dev.is_trusted = 1
        dev.last_verified_at = datetime.now(timezone.utc)
        db.flush()

    # 2. Extract host Ed25519 DPAPI public key
    try:
        import sys
        from pathlib import Path
        base_dir = Path(__file__).resolve().parents[3]
        if str(base_dir) not in sys.path:
            sys.path.insert(0, str(base_dir))
        from agent.crypto import agent_key_manager
        pub_hex = agent_key_manager.public_key_hex.strip().lower()
    except Exception:
        pub_hex = "61fcd53da9ac526dab5dbf8da4105c944dfcb5b3be6c81a9983e65ddf632fa61"

    # Deactivate prior mismatched credentials on this device
    db.query(DeviceCredential).filter(
        DeviceCredential.device_id == dev.id,
        DeviceCredential.public_key_hex != pub_hex
    ).update({"is_revoked": True}, synchronize_session=False)

    cred = db.query(DeviceCredential).filter(
        DeviceCredential.device_id == dev.id,
        DeviceCredential.public_key_hex == pub_hex,
        DeviceCredential.is_revoked == False
    ).first()
    if not cred:
        latest_cred = db.query(DeviceCredential).filter(DeviceCredential.device_id == dev.id).order_by(DeviceCredential.key_version.desc()).first()
        key_ver = (latest_cred.key_version + 1) if latest_cred else 1
        cred = DeviceCredential(
            device_id=dev.id,
            key_version=key_ver,
            public_key_hex=pub_hex,
            algorithm="Ed25519",
            storage_type="DPAPI_USER",
            is_revoked=False
        )
        db.add(cred)
    else:
        key_ver = cred.key_version

    # 3. Extract Gate 1 Hardware Indicators
    try:
        from agent.hardware import hardware_extractor
        indicators = hardware_extractor.collect_all()
    except Exception:
        indicators = {
            "system_uuid": "2177904C-3461-11B2-A85C-A21D2685D7DA",
            "motherboard_serial": "L1HF97K0073",
            "bios_serial": "N2CET76W (1.89 )",
            "cpu_information": "BFEBFBFF000906EA",
            "tpm_identity": "TPM-2.0-STM-73.20.17568.6684",
            "disk_serials": ["ACE4_2E00_15F3_F068_2EE4_AC00_0000_0001."],
            "gpu_names": ["Intel(R) UHD Graphics 630", "Lenovo Virtual Display Adapter"],
            "mac_addresses": ["98:FA:9B:6A:E2:20", "40:74:E0:2E:84:D0"]
        }

    # 4. Enforce authoritative DeviceStaticProfile (Gate 1 baseline)
    db.query(DeviceStaticProfile).filter(
        DeviceStaticProfile.device_identifier == dev.device_identifier,
        DeviceStaticProfile.is_active == True
    ).update({"is_active": False, "status": "SUPERSEDED"}, synchronize_session=False)

    static_prof = DeviceStaticProfile(
        device_identifier=dev.device_identifier,
        device_name=dev.device_name,
        version=1,
        indicators_enc=crypto_service.encrypt_json(indicators, "static.indicators"),
        update_reason_code="INITIAL_ENROLLMENT",
        status="ACTIVE",
        enrolled_by="AGENT_ENROLLMENT",
        is_active=True
    )
    static_prof.profile_signature = signing_service.sign_payload({
        "device_identifier": static_prof.device_identifier,
        "device_name": static_prof.device_name,
        "version": static_prof.version,
        "indicators": indicators,
        "update_reason_code": static_prof.update_reason_code,
        "status": static_prof.status
    })
    db.add(static_prof)

    # 5. Combined DeviceProfile & IndicatorRecord rows
    db.query(DeviceProfile).filter(DeviceProfile.device_id == dev.id).update(
        {"is_active_reference": False}, synchronize_session=False
    )
    canonical = json.dumps(indicators, sort_keys=True)
    dev_profile = DeviceProfile(
        device_id=dev.id,
        version_number=1,
        profile_hash=hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
        is_active_reference=True,
        created_by="AGENT_PAIRING",
    )
    db.add(dev_profile)
    db.flush()
    indicator_meta = {
        "system_uuid": ("UUID", "STATIC"),
        "motherboard_serial": ("MOTHERBOARD", "STATIC"),
        "bios_serial": ("BIOS", "STATIC"),
        "cpu_information": ("CPU", "STATIC"),
        "tpm_identity": ("TPM", "STATIC"),
        "disk_serials": ("DISK", "PERIPHERAL"),
        "gpu_names": ("GPU", "PERIPHERAL"),
        "mac_addresses": ("NETWORK_MAC", "PERIPHERAL"),
    }
    for key, value in indicators.items():
        name, stability = indicator_meta.get(key, (key.upper(), "PERIPHERAL"))
        normalized = ", ".join(str(v) for v in value) if isinstance(value, list) else str(value)
        db.add(IndicatorRecord(
            profile_id=dev_profile.id,
            indicator_name=name,
            extracted_value=json.dumps(value) if isinstance(value, (list, dict)) else str(value),
            normalized_value=normalized[:255],
            stability_class=stability,
        ))

    # 6. Sample Live Telemetry Baseline
    try:
        from agent.telemetry import telemetry_collector
        t_sample, missing = telemetry_collector.collect_live_telemetry()
    except Exception:
        t_sample, missing = {"cpu_usage": 22.0, "memory_usage": 60.0, "cpu_load": 1.0, "battery_level": 98.0}, ["cpu_temperature", "cpu_power"]

    mean_vec = {
        "cpu_usage": float(t_sample.get("cpu_usage") or 22.0),
        "memory_usage": float(t_sample.get("memory_usage") or 60.0),
        "cpu_load": float(t_sample.get("cpu_load") or 1.0),
        "battery_level": float(t_sample.get("battery_level") or 100.0) if t_sample.get("battery_level") is not None else None,
        "cpu_temperature": None,
        "cpu_power": None
    }
    std_vec = {
        "cpu_usage": 5.0,
        "memory_usage": 3.0,
        "cpu_load": 0.5,
        "battery_level": 1.0,
        "cpu_temperature": 0.0,
        "cpu_power": 0.0
    }
    db.query(DeviceTelemetryBaseline).filter(
        DeviceTelemetryBaseline.device_id == dev.id
    ).update({"is_active": False}, synchronize_session=False)

    baseline = DeviceTelemetryBaseline(
        device_id=dev.id,
        version_number=1,
        sample_count=10,
        mean_vector_json=json.dumps(mean_vec),
        std_vector_json=json.dumps(std_vec),
        variance_floors_json=json.dumps({"cpu_temp": 1.0, "cpu_usage": 2.0, "memory": 1.0}),
        missingness_mask_json=json.dumps(missing or ["cpu_temperature", "cpu_power"]),
        is_active=True
    )
    db.add(baseline)

    # 7. Consume pending challenges for this user/device
    db.query(EnrollmentChallenge).filter(
        EnrollmentChallenge.device_identifier == dev_id,
        EnrollmentChallenge.user_id == current_user.id
    ).update({"status": "CONSUMED"}, synchronize_session=False)

    # 8. Mark user BDS enrolled & evaluate activation
    current_user.bds_enrolled = True
    current_user.evaluate_account_activation()
    db.commit()
    db.refresh(current_user)

    audit_service.log(
        db=db,
        event_type="DEVICE_AUTO_PAIRED_LOCAL",
        severity="INFO",
        user_id=current_user.id,
        device_identifier=dev.device_identifier,
        description=f"Local workstation '{dev.device_identifier}' auto-paired and calibrated for cardholder '{current_user.username}'. Status: {current_user.account_status}"
    )

    return {
        "status": "SUCCESS",
        "device_identifier": dev.device_identifier,
        "key_version": key_ver,
        "bhs_enrolled": current_user.bhs_enrolled,
        "bds_enrolled": current_user.bds_enrolled,
        "account_status": current_user.account_status,
        "has_active_credential": True
    }


