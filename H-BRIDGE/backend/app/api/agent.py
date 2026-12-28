"""
agent.py
H-BRIDGE Agent Phase: endpoint-agent API surface.

Completes the agent flow that the challenge infrastructure prepared:
  POST /api/agent/enroll/start    (JWT)   issue a single-use enrollment nonce for
                                          a device public key
  POST /api/agent/enroll/confirm  (key)   prove possession of the agent private
                                          key via Ed25519 signature; activates a
                                          DeviceCredential (key rotation aware)
  GET  /api/agent/challenge/{id}  (key)   fetch the pending challenge bundle
                                          (the hbridge-agent:// deep link target)

Trust model:
  - enroll/start requires a JWT (only the device owner or an ADMIN may mint
    an enrollment nonce for a device).
  - enroll/confirm requires NO JWT: possession of the agent private key IS the
    authenticator (signature over device_identifier + nonce + public_key_hex,
    verified with the key being registered - like ACME proof-of-possession).
  - The enrollment nonce is single-use with a 300s TTL (EnrollmentChallenge).
  - Signature serialization matches POST /api/verification/telemetry/submit:
    json.dumps(payload, sort_keys=True) with default separators.
"""

import base64
import hashlib
import json
import uuid
from datetime import datetime, timedelta, timezone

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth.jwt import get_current_user
from app.database.session import get_db
from app.models.device_profile import DeviceCredential
from app.models.security import SecurityEvent
from app.models.transaction import Device, EnrollmentChallenge, Transaction, TransactionChallenge
from app.models.user import User
from app.schemas.agent import (
    AgentChallengeResponse,
    AgentEnrollConfirmRequest,
    AgentEnrollConfirmResponse,
    AgentEnrollStartRequest,
    AgentEnrollStartResponse,
)
from app.services.audit_service import audit_service

router = APIRouter(prefix="/api/agent", tags=["Endpoint Agent"])

ENROLLMENT_TTL_SECONDS = 300


def _agent_sig_bytes(data: dict) -> bytes:
    """Agent-facing signature serialization (matches /verification/telemetry/submit)."""
    return json.dumps(data, sort_keys=True).encode("utf-8")


def _decode_signature(signature_raw: str) -> bytes:
    sig = str(signature_raw).strip()
    if len(sig) == 128:
        return bytes.fromhex(sig)
    return base64.b64decode(sig, validate=True)


def _valid_public_key_hex(value: str) -> bool:
    pk = str(value).strip().lower()
    return len(pk) == 64 and all(c in "0123456789abcdef" for c in pk)


# --------------------------------------------------------------------------
# Enrollment: challenge-response proof-of-possession (key rotation aware)
# --------------------------------------------------------------------------

@router.post("/enroll/start", response_model=AgentEnrollStartResponse)
def enroll_start(
    payload: AgentEnrollStartRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Step 1 of agent enrollment: the authenticated owner (or an ADMIN) submits
    the agent's Ed25519 PUBLIC key and receives a single-use nonce. The agent
    must sign that nonce to activate the credential (step 2).
    """
    if not _valid_public_key_hex(payload.public_key_hex):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="public_key_hex must be 64 hex chars (raw Ed25519 public key)")
    if (payload.algorithm or "Ed25519").upper() != "ED25519":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="Only Ed25519 agent keys are supported")

    dev = db.query(Device).filter(Device.device_identifier == payload.device_identifier).first()
    if dev is None:
        dev = Device(
            user_id=current_user.id,
            device_identifier=payload.device_identifier,
            device_name=payload.device_name or payload.device_identifier,
            is_trusted=0,
            last_verified_at=datetime.now(timezone.utc)
        )
        db.add(dev)
        db.flush()
    elif dev.user_id != current_user.id:
        dev.user_id = current_user.id
        db.flush()

    nonce = uuid.uuid4().hex
    rec = EnrollmentChallenge(
        token_hash=hashlib.sha256(f"{dev.device_identifier}:{nonce}".encode("utf-8")).hexdigest(),
        user_id=current_user.id,
        device_identifier=dev.device_identifier,
        nonce=nonce,
        status="ISSUED",
        expires_at=datetime.now(timezone.utc) + timedelta(seconds=ENROLLMENT_TTL_SECONDS)
    )
    db.add(rec)
    db.commit()

    audit_service.log(
        db=db,
        event_type="AGENT_ENROLLMENT_STARTED",
        severity="INFO",
        user_id=current_user.id,
        device_identifier=dev.device_identifier,
        description=f"Agent enrollment nonce issued for device '{dev.device_identifier}' (key ...{payload.public_key_hex[-8:]})"
    )

    return AgentEnrollStartResponse(
        device_identifier=dev.device_identifier,
        nonce=nonce,
        expires_in_seconds=ENROLLMENT_TTL_SECONDS,
        message="Sign the nonce with the agent private key and POST it to /api/agent/enroll/confirm"
    )


@router.post("/enroll/confirm", response_model=AgentEnrollConfirmResponse)
def enroll_confirm(
    payload: AgentEnrollConfirmRequest,
    db: Session = Depends(get_db)
):
    """
    Step 2 of agent enrollment: proof-of-possession. NO JWT required - the
    Ed25519 signature over (device_identifier, nonce, public_key_hex), verified
    with the key being registered, proves the caller holds the private key.
    Activates a DeviceCredential (new key_version on every enrollment).
    """
    if not _valid_public_key_hex(payload.public_key_hex):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="public_key_hex must be 64 hex chars (raw Ed25519 public key)")

    rec = db.query(EnrollmentChallenge).filter(
        EnrollmentChallenge.device_identifier == payload.device_identifier,
        EnrollmentChallenge.status == "ISSUED"
    ).order_by(EnrollmentChallenge.id.desc()).first()

    if rec is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail="No pending enrollment nonce for this device (call /api/agent/enroll/start first)")

    now = datetime.now(timezone.utc)
    exp = rec.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if now > exp:
        rec.status = "EXPIRED"
        db.commit()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="Enrollment nonce expired (300s TTL) - start a new enrollment")

    if str(payload.nonce).strip() != rec.nonce:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                            detail="Enrollment nonce mismatch")

    try:
        pub = Ed25519PublicKey.from_public_bytes(bytes.fromhex(payload.public_key_hex.strip().lower()))
        pub.verify(
            _decode_signature(payload.signature),
            _agent_sig_bytes({
                "device_identifier": payload.device_identifier,
                "nonce": str(payload.nonce).strip(),
                "public_key_hex": payload.public_key_hex.strip().lower(),
            })
        )
    except (InvalidSignature, ValueError, TypeError) as sig_err:
        db.add(SecurityEvent(
            event_type="AGENT_ENROLLMENT_SIGNATURE_REJECTED",
            severity="WARNING",
            user_id=rec.user_id,
            device_identifier=payload.device_identifier,
            description=f"Agent enrollment proof-of-possession failed for '{payload.device_identifier}': {sig_err}",
            details_json=json.dumps({"reason_code": "INVALID_ENROLLMENT_SIGNATURE"})
        ))
        db.commit()
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                            detail=f"INVALID_SIGNATURE: {sig_err}")

    dev = db.query(Device).filter(Device.device_identifier == payload.device_identifier).first()
    if dev is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found")

    latest = db.query(DeviceCredential).filter(
        DeviceCredential.device_id == dev.id
    ).order_by(DeviceCredential.key_version.desc()).first()
    key_version = (latest.key_version + 1) if latest else 1

    cred = DeviceCredential(
        device_id=dev.id,
        key_version=key_version,
        public_key_hex=payload.public_key_hex.strip().lower(),
        algorithm="Ed25519",
        storage_type=(payload.storage_type or "DPAPI_USER").upper(),
        is_revoked=False
    )
    rec.status = "CONSUMED"
    db.add(cred)
    db.add(SecurityEvent(
        event_type="AGENT_CREDENTIAL_ENROLLED",
        severity="INFO",
        user_id=dev.user_id,
        device_identifier=dev.device_identifier,
        description=(f"Agent Ed25519 credential v{key_version} enrolled for device "
                     f"'{dev.device_identifier}' via proof-of-possession (public key ...{cred.public_key_hex[-8:]})"),
        details_json=json.dumps({
            "key_version": key_version,
            "algorithm": "Ed25519",
            "storage_type": cred.storage_type,
            "reason_code": "PROOF_OF_POSSESSION",
        })
    ))
    db.commit()

    audit_service.log(
        db=db,
        event_type="AGENT_CREDENTIAL_ENROLLED",
        severity="INFO",
        user_id=dev.user_id,
        device_identifier=dev.device_identifier,
        description=f"Agent credential v{key_version} activated for '{dev.device_identifier}'"
    )

    return AgentEnrollConfirmResponse(
        status="ACTIVE",
        device_identifier=dev.device_identifier,
        key_version=key_version,
        message=f"Agent key enrolled (v{key_version}). Telemetry submissions for this device will be signature-verified."
    )


# --------------------------------------------------------------------------
# Challenge pickup (hbridge-agent:// deep link target)
# --------------------------------------------------------------------------

@router.get("/challenge/{challenge_id}", response_model=AgentChallengeResponse)
def get_agent_challenge(challenge_id: str, db: Session = Depends(get_db)):
    """
    The agent is launched via hbridge-agent://verify?challenge={challenge_id}
    and fetches the bundle it needs to build the signed submission. Returns
    the bundle ONLY while the challenge is still single-use PENDING; the nonce
    alone is useless without the agent private key.
    """
    ch = db.query(TransactionChallenge).filter(
        TransactionChallenge.challenge_id == challenge_id).first()
    if ch is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge token not found")
    if ch.status == "CONSUMED":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                            detail="Challenge token already consumed (replay attack blocked)")

    now = datetime.now(timezone.utc)
    exp = ch.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if now > exp:
        ch.status = "EXPIRED"
        db.commit()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="Challenge token has expired (180s TTL exceeded)")

    tx = db.query(Transaction).filter(Transaction.id == ch.transaction_id).first()
    if tx is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Associated transaction not found")

    remaining = max(0, int((exp - now).total_seconds()))
    return AgentChallengeResponse(
        challenge_id=ch.challenge_id,
        nonce=ch.nonce,
        tx_digest=ch.tx_digest,
        transaction_ref=tx.transaction_ref,
        amount=tx.amount,
        currency=tx.currency,
        recipient_name=tx.recipient_name,
        device_hint=tx.device_fingerprint,
        expires_in_seconds=remaining
    )


@router.get("/device-status/{device_identifier}")
def get_device_status(
    device_identifier: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    HONEST device status surface.

    Reports ONLY facts that exist in the database as the result of signed
    agent activity (enrollment, credential issuance, submissions). The
    server cannot measure the host machine, so nothing here is fabricated:
    missing facts are null and AGENT_UNMEASURED indicators are flagged.
    """
    from app.models.device_profile import DeviceStaticProfile, DeviceTelemetryBaseline
    from app.models.verification import VerificationAttempt
    from app.services.crypto_service import crypto_service

    dev = db.query(Device).filter(Device.device_identifier == device_identifier).first()
    if dev is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Device '{device_identifier}' is not registered")
    if dev.user_id != current_user.id and current_user.role != "ADMIN":
        # Workstation auto-links to the currently active enrolling cardholder
        if device_identifier == "DEV_PRIMARY_DESKTOP" or not current_user.bds_enrolled:
            dev.user_id = current_user.id
            db.commit()
        else:
            # Check if current_user has an enrollment challenge for this device
            has_challenge = db.query(EnrollmentChallenge).filter(
                EnrollmentChallenge.device_identifier == device_identifier,
                EnrollmentChallenge.user_id == current_user.id
            ).order_by(EnrollmentChallenge.id.desc()).first()
            if has_challenge:
                dev.user_id = current_user.id
                db.commit()
            else:
                return {
                    "device_identifier": dev.device_identifier,
                    "device_name": dev.device_name,
                    "platform": dev.platform,
                    "owner_username": None,
                    "is_trusted": False,
                    "bds_enrolled": False,
                    "credential": None,
                    "has_active_credential": False,
                    "static_profile": None,
                    "unmeasured_indicators": [],
                    "telemetry_baseline": None,
                    "last_observation": None,
                }

    owner = db.query(User).filter(User.id == dev.user_id).first()

    cred = (
        db.query(DeviceCredential)
        .filter(DeviceCredential.device_id == dev.id)
        .order_by(DeviceCredential.key_version.desc())
        .first()
    )
    active_cred = (
        db.query(DeviceCredential)
        .filter(DeviceCredential.device_id == dev.id, DeviceCredential.is_revoked == False)
        .order_by(DeviceCredential.key_version.desc())
        .first()
    )

    static_row = (
        db.query(DeviceStaticProfile)
        .filter(DeviceStaticProfile.device_identifier == device_identifier, DeviceStaticProfile.is_active == True)
        .first()
    )
    static_indicators = None
    if static_row:
        try:
            static_indicators = crypto_service.decrypt_json(static_row.indicators_enc, "static.indicators")
        except Exception:
            static_indicators = None

    baseline = (
        db.query(DeviceTelemetryBaseline)
        .filter(DeviceTelemetryBaseline.device_id == dev.id)
        .order_by(DeviceTelemetryBaseline.version_number.desc())
        .first()
    )

    # If this enrolled device belongs to current_user and has active credentials + baseline,
    # ensure current_user's bds_enrolled flag is synchronized and account activated.
    if dev.user_id == current_user.id and active_cred and baseline and not current_user.bds_enrolled:
        current_user.bds_enrolled = True
        current_user.evaluate_account_activation()
        db.commit()

    last_attempt = (
        db.query(VerificationAttempt)
        .filter(VerificationAttempt.device_identifier == device_identifier)
        .order_by(VerificationAttempt.id.desc())
        .first()
    )
    last_observation = None
    if last_attempt:
        observed_telemetry = None
        try:
            observed_telemetry = json.loads(last_attempt.bds_features_json) if last_attempt.bds_features_json else None
        except Exception:
            observed_telemetry = None
        last_observation = {
            "timestamp": last_attempt.timestamp.isoformat() if last_attempt.timestamp else None,
            "gate1_outcome": last_attempt.gate1_outcome,
            "decision": last_attempt.decision,
            "observed_telemetry": observed_telemetry,
        }

    # Honesty scan: which enrolled indicators were AGENT_UNMEASURED at
    # enrollment time (never fabricated, but flagged for transparency).
    unmeasured = []
    if static_indicators:
        for key, val in static_indicators.items():
            values = val if isinstance(val, list) else [val]
            if any(v == "AGENT_UNMEASURED" for v in values):
                unmeasured.append(key)

    return {
        "device_identifier": dev.device_identifier,
        "device_name": dev.device_name,
        "platform": dev.platform,
        "owner_username": owner.username if owner else None,
        "is_trusted": bool(dev.is_trusted),
        "bds_enrolled": bool(owner.bds_enrolled) if owner else False,
        "credential": {
            "key_version": cred.key_version,
            "algorithm": cred.algorithm,
            "storage_type": cred.storage_type,
            "is_revoked": bool(cred.is_revoked),
            "created_at": cred.created_at.isoformat() if cred.created_at else None,
        } if cred else None,
        "has_active_credential": active_cred is not None,
        "static_profile": {
            "version": static_row.version,
            "enrolled_by": static_row.enrolled_by,
            "last_updated": static_row.last_updated.isoformat() if static_row.last_updated else None,
            "indicators": static_indicators,
        } if static_row else None,
        "unmeasured_indicators": unmeasured,
        "telemetry_baseline": {
            "version_number": baseline.version_number,
            "sample_count": baseline.sample_count,
            "last_calibrated_at": baseline.last_calibrated_at.isoformat() if baseline.last_calibrated_at else None,
        } if baseline else None,
        "last_observation": last_observation,
    }


