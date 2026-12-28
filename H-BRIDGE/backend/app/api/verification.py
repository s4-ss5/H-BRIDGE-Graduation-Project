"""
verification.py
H-BRIDGE Verification and Step-Up Challenge API router.
Integrates:
- Behavioral Human Signatures (BHS)
- Behavioral Device Signatures (BDS)
- Feature-Level Multimodal Fusion (31-dim vector)
- Server-side Decision Policy Engine
- Adaptive Profile Updating
- POST /api/verification/telemetry/submit: Direct agent TLS payload upload with
  asymmetric Ed25519 verification, canonical digest matching, and single-use challenge consumption
"""

import base64
from datetime import datetime, timedelta, timezone
import json
import random
import time
from fastapi import APIRouter, Depends, HTTPException, status
import psutil
from sqlalchemy.orm import Session

from app.auth.jwt import get_current_user
from app.database.session import get_db
from app.models.account import Account
from app.models.device_profile import DeviceCredential, DeviceTelemetryBaseline
from app.models.security import StepUpChallenge
from app.models.transaction import Transaction, Device, TransactionChallenge
from app.models.user import User
from app.models.verification import VerificationAttempt
from app.schemas.transfer import StepUpVerifyRequest
from app.schemas.verification import (
    AgentTelemetrySubmitRequest,
    VerificationPayload,
    VerificationResponse,
    EmailDecisionPayload,
)
from app.services.audit_service import audit_service
from app.services.banking_service import banking_service
from app.services.canonical_digest_service import canonical_digest_service
from app.services.challenge_service import challenge_service
from app.services.email_service import email_service
from app.services.profile_service import profile_service
from app.services.profile_governance_service import profile_governance_service
from app.verification.bds_service import bds_service
from app.verification.bhs_service import bhs_service
from app.verification.fusion_service import fusion_service
from app.verification.fusion_service_v2 import fusion_service_v2
from app.verification.static_bds_service import static_bds_service, FOREIGN_STATIC_HARDWARE
from app.verification.policy_engine import policy_engine

router = APIRouter(prefix="/api/verification", tags=["Verification"])

def _resolve_device_telemetry_profile(db: Session, device_identifier: str = None, fallback_user_id: int = None) -> dict:
    """
    Loads the active DeviceTelemetryBaseline for the specific device (handling legacy
    alias keys safely) and hydrates any unmeasured metrics from bds_service.reference_profile.
    """
    dev = None
    if device_identifier:
        dev = db.query(Device).filter(Device.device_identifier == device_identifier).first()
    if dev is None and fallback_user_id is not None:
        dev = db.query(Device).filter(Device.user_id == fallback_user_id).first()

    if dev is not None:
        active_bds = (
            db.query(DeviceTelemetryBaseline)
            .filter(
                DeviceTelemetryBaseline.device_id == dev.id,
                DeviceTelemetryBaseline.is_active == True,
            )
            .order_by(DeviceTelemetryBaseline.version_number.desc(), DeviceTelemetryBaseline.id.desc())
            .first()
        )
        if active_bds:
            try:
                from app.services.mlops_service import mlops_service
                aliases = {"cpu_temp": "cpu_temperature", "memory": "memory_usage", "ram": "memory_usage"}
                raw_mean = json.loads(active_bds.mean_vector_json or "{}")
                raw_std = json.loads(active_bds.std_vector_json or "{}")
                dev_mean = {aliases.get(k, k): v for k, v in raw_mean.items()} if isinstance(raw_mean, dict) else {}
                dev_std = {aliases.get(k, k): v for k, v in raw_std.items()} if isinstance(raw_std, dict) else {}
                full_mean, full_std = mlops_service.hydrate_full_bds_vector(dev_mean, dev_std)
                return {"mean": full_mean, "std": full_std}
            except Exception:
                pass
    return bds_service.reference_profile


def _apply_device_trust(db: Session, user_id: int, device_identifier: str, gate1_outcome: str):
    """
    B1 (Step 5): device trust is EARNED by passing Gate 1 - never granted by
    default. VERIFIED_MATCH earns is_trusted=1; a critical Gate 1 failure
    revokes it. AUTHORIZED_CHANGE / INSUFFICIENT_EVIDENCE leave the flag
    unchanged (manual review path). Failures here never block verification.
    """
    try:
        row = db.query(Device).filter(Device.device_identifier == device_identifier).first()
        if row is None:
            row = Device(
                user_id=user_id,
                device_identifier=device_identifier,
                device_name=device_identifier,
                is_trusted=0,
                last_verified_at=datetime.now(timezone.utc)
            )
            db.add(row)
            db.flush()
        if gate1_outcome == "VERIFIED_MATCH":
            row.is_trusted = 1
            row.last_verified_at = datetime.now(timezone.utc)
        elif gate1_outcome in ("DEFINITE_MISMATCH", "UNREGISTERED_DEVICE"):
            row.is_trusted = 0
    except Exception as e:
        print(f"[DeviceTrust] Could not update device trust state: {e}")

@router.get("/challenge/{challenge_id}")
def get_challenge_details(challenge_id: str, db: Session = Depends(get_db)):
    """
    Retrieves public challenge metadata (nonce, canonical digest, status)
    enabling the on-demand Windows agent to formulate the signed payload.
    """
    ch = db.query(TransactionChallenge).filter(TransactionChallenge.challenge_id == challenge_id).first()
    if not ch:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge token not found")
    if ch.status != "ISSUED":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Challenge is '{ch.status}', not active")
    
    return {
        "challenge_id": ch.challenge_id,
        "nonce": ch.nonce,
        "tx_digest": ch.tx_digest,
        "status": ch.status,
        "expires_at": ch.expires_at.isoformat()
    }

@router.get("/telemetry")
def get_live_device_telemetry():
    """
    Reads actual hardware telemetry directly from the host desktop environment.
    ADR-08 honesty policy: sensors this host cannot measure live (CPU
    temperature, CPU power draw on most Windows machines) are returned as None
    with sensor_status 'NOT_APPLICABLE' - never fabricated. The BDS service
    scores them as NEUTRAL Z=1.0. Same for a desktop without a battery.
    """
    try:
        cpu_usage = float(psutil.cpu_percent(interval=0.1))
        mem = psutil.virtual_memory()
        memory_usage = float(mem.percent)

        load = psutil.getloadavg()[0] if hasattr(psutil, "getloadavg") else (cpu_usage / 25.0)

        battery = psutil.sensors_battery()
        if battery is not None:
            battery_level = round(float(battery.percent), 1)
            power_plugged = bool(battery.power_plugged)
            battery_status = "MEASURED"
        else:
            battery_level = None
            power_plugged = None
            battery_status = "NOT_APPLICABLE"

        return {
            "cpu_temperature": None,
            "cpu_usage": round(cpu_usage, 1),
            "cpu_load": round(load, 2),
            "memory_usage": round(memory_usage, 1),
            "battery_level": battery_level,
            "cpu_power": None,
            "is_plugged": power_plugged,
            "sensor_status": {
                "cpu_temperature": "NOT_APPLICABLE",
                "cpu_usage": "MEASURED",
                "cpu_load": "MEASURED",
                "memory_usage": "MEASURED",
                "battery_level": battery_status,
                "cpu_power": "NOT_APPLICABLE"
            },
            "device_identifier": "DEV_PRIMARY_DESKTOP",
            "platform": "Windows Desktop x64"
        }
    except Exception:
        return {
            "cpu_temperature": None, "cpu_usage": None, "cpu_load": None,
            "memory_usage": None, "battery_level": None, "cpu_power": None,
            "is_plugged": None,
            "sensor_status": {
                "cpu_temperature": "UNRELIABLE", "cpu_usage": "UNRELIABLE",
                "cpu_load": "UNRELIABLE", "memory_usage": "UNRELIABLE",
                "battery_level": "UNRELIABLE", "cpu_power": "UNRELIABLE"
            },
            "device_identifier": "DEV_PRIMARY_DESKTOP",
            "platform": "Windows Desktop x64"
        }

@router.post("/telemetry/submit", response_model=VerificationResponse)
def submit_agent_telemetry(
    payload: AgentTelemetrySubmitRequest,
    db: Session = Depends(get_db)
):
    """
    Windows Agent direct telemetry submission endpoint.
    Executes:
      1. Challenge token lookup & atomic single-use consumption.
      2. Authoritative canonical digest verification against DB transaction record.
      3. Asymmetric Ed25519 signature verification against enrolled device credentials.
      4. Gate 1 deterministic static hardware verification (fail-closed).
      5. Gate 2 behavioral & telemetry evaluation (with Phase 1 Outcome C Modality Fallback).
      6. Automatic ledger execution upon APPROVED decision.
    """
    t_start = time.perf_counter()

    # 1. Atomically consume challenge
    is_valid, reason, challenge = challenge_service.validate_and_consume_challenge(
        db=db,
        challenge_id=payload.challenge_id,
        nonce=payload.nonce,
        tx_digest=payload.tx_digest
    )
    if not is_valid:
        if reason == "CHALLENGE_NOT_FOUND":
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge token not found")
        elif reason == "CHALLENGE_ALREADY_USED":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Challenge token already consumed (replay attack blocked)")
        elif reason == "CHALLENGE_EXPIRED":
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Challenge token has expired (180s TTL exceeded)")
        elif reason in ("NONCE_MISMATCH", "DIGEST_MISMATCH"):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Challenge verification failed: {reason}")
        else:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Challenge validation failed: {reason}")

    # 2. Retrieve authoritative Transaction & Account
    tx = db.query(Transaction).filter(Transaction.id == challenge.transaction_id).first()
    if not tx:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Associated transaction not found")

    sender_account = db.query(Account).filter(Account.id == tx.account_id).first()
    if not sender_account:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sender account not found")

    user = db.query(User).filter(User.id == challenge.user_id).first()

    # 3. Canonical digest check
    is_digest_valid = canonical_digest_service.verify_digest(
        expected_digest=payload.tx_digest,
        sender_account=sender_account.account_number,
        recipient_account=tx.recipient_account_number,
        amount=tx.amount,
        currency=tx.currency,
        idempotency_key=tx.idempotency_key,
        transaction_ref=tx.transaction_ref
    )
    if not is_digest_valid:
        tx.status = "REJECTED"
        tx.decision_reason = "Canonical transaction digest mismatch: transaction parameters tampered"
        db.commit()
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="DIGEST_MISMATCH: parameters do not match transaction record")

    # 4. Fail-closed device credential binding (agent phase hardening).
    # A registered device WITHOUT an active, proven Ed25519 credential can no
    # longer bypass signature verification (this path was fail-open). The
    # agent must complete key enrollment (pairing) before submissions pass.
    device = db.query(Device).filter(Device.device_identifier == payload.device_id).first()
    if device:
        cred = (
            db.query(DeviceCredential)
            .filter(DeviceCredential.device_id == device.id, DeviceCredential.is_revoked == False)
            .order_by(DeviceCredential.key_version.desc())
            .first()
        )
        if cred is None:
            revoked_cred = (
                db.query(DeviceCredential)
                .filter(DeviceCredential.device_id == device.id, DeviceCredential.is_revoked == True)
                .first()
            )
            if revoked_cred:
                tx.status = "REJECTED"
                tx.decision_reason = "Device public key has been revoked by supervisor (CREDENTIAL_REVOKED)"
                db.commit()
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CREDENTIAL_REVOKED: device key revoked")
            tx.status = "REJECTED"
            tx.decision_reason = "Device has no enrolled agent credential; submission rejected fail-closed (DEVICE_NOT_ENROLLED)"
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="DEVICE_NOT_ENROLLED: device has no active agent credential. Run the agent enrollment (pairing) flow first."
            )
        if cred:
            try:
                from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
                pub_bytes = bytes.fromhex(cred.public_key_hex)
                pub_key = Ed25519PublicKey.from_public_bytes(pub_bytes)
                # Agent phase: the signature covers the FULL evidence payload -
                # challenge binding AND the telemetry/static hardware the agent
                # attests to (non-repudiation, not just transport binding).
                sig_data = json.dumps({
                    "challenge_id": payload.challenge_id,
                    "device_id": payload.device_id,
                    "nonce": payload.nonce,
                    "timestamp": payload.timestamp,
                    "tx_digest": payload.tx_digest,
                    "telemetry": payload.telemetry,
                    "static_hardware": payload.static_hardware,
                    "missing_sensors": payload.missing_sensors or [],
                }, sort_keys=True).encode("utf-8")
                sig_raw = payload.signature.strip()
                sig_bytes = bytes.fromhex(sig_raw) if len(sig_raw) == 128 else base64.b64decode(sig_raw)
                pub_key.verify(sig_bytes, sig_data)
            except Exception as sig_err:
                tx.status = "REJECTED"
                tx.decision_reason = f"Device cryptographic signature verification failed: {str(sig_err)}"
                db.commit()
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"INVALID_SIGNATURE: {str(sig_err)}")

    # 5. Gate 1 Evaluation (Deterministic Static Hardware Identity)
    gate1 = static_bds_service.evaluate_device(payload.device_id, payload.static_hardware)
    gate1_outcome = gate1["outcome"]
    is_device_trusted = (gate1_outcome == "VERIFIED_MATCH")
    _apply_device_trust(db, challenge.user_id, payload.device_id, gate1_outcome)

    total_latency_ms = round((time.perf_counter() - t_start) * 1000.0, 2)

    # 6. Fail-closed on non-trusting Gate 1 outcomes
    if gate1_outcome != "VERIFIED_MATCH":
        override = policy_engine.GATE1_OVERRIDES.get(
            gate1_outcome,
            ("REJECTED", "CRITICAL", f"Gate 1 rejected: {gate1_outcome}")
        )
        decision, risk_level, reason = override
        tx.status = decision
        tx.decision_reason = reason

        # Fail-closed Gate 1 rejection attempt record
        bds_record = dict(payload.telemetry) if isinstance(payload.telemetry, dict) else {}
        if payload.static_hardware:
            bds_record["static_hardware"] = payload.static_hardware
            bds_record["indicators"] = payload.static_hardware.get("indicators", payload.static_hardware)

        attempt = VerificationAttempt(
            transaction_id=tx.id,
            user_id=challenge.user_id,
            device_identifier=payload.device_id,
            bhs_score=None,
            bds_score=None,
            hybrid_score=None,
            decision=decision,
            risk_level=risk_level,
            latency_ms=total_latency_ms,
            gate1_outcome=gate1_outcome,
            fusion_model_version="MODALITY_FALLBACK_GATE1_ENFORCED",
            bhs_features_json=None,
            bds_features_json=json.dumps(bds_record),
            top_deviations_json=json.dumps(gate1.get("mismatches", []))
        )
        db.add(attempt)
        db.commit()
        db.refresh(tx)

        return VerificationResponse(
            transaction_id=tx.id,
            transaction_ref=tx.transaction_ref,
            decision=decision,
            gate1_outcome=gate1_outcome,
            risk_level=risk_level,
            reason=reason,
            bhs_score=None,
            bds_score=None,
            hybrid_score=None,
            latency_ms=total_latency_ms,
            top_deviations=[{"feature": m, "observed": "mismatch"} for m in gate1.get("mismatches", [])],
            step_up_required=(decision == "STEP_UP_REQUIRED"),
            user_email=user.email if user else None,
            security_email_sent=(decision != "APPROVED")
        )

    # 7. Gate 1 VERIFIED_MATCH -> Evaluate Behavioral Layers & Telemetry
    device_profile = _resolve_device_telemetry_profile(db, payload.device_id, challenge.user_id)
    sensor_status = {s: "NOT_APPLICABLE" for s in (payload.missing_sensors or [])}

    bds_res = bds_service.verify_device_telemetry(payload.telemetry, device_profile, sensor_status=sensor_status)
    bds_score = bds_res["bds_score"]

    bhs_template = profile_service.get_or_create_bhs_profile(db=db, user=user)
    observed_bhs_features = bhs_template["mean"]
    if getattr(challenge, "bhs_features_json", None):
        try:
            observed_bhs_features = json.loads(challenge.bhs_features_json)
        except Exception:
            observed_bhs_features = bhs_template["mean"]
    bhs_res = bhs_service.verify_against_template(observed_bhs_features, bhs_template)
    bhs_score = bhs_res["bhs_score"]
    is_bhs_authentic = bhs_res["is_authentic"]
    bhs_distance = bhs_res["euclidean_dist"]

    fusion_result = fusion_service_v2.fuse_and_verify(bhs_res["z_vector"], bds_res["z_vector"])
    hybrid_score = fusion_result["hybrid_score"]

    # Modality Fallback Track (Phase 1 Decision Gate Outcome C):
    # Multimodal fusion is tracked for research/forensics; production authorization is governed by
    # Gate 1 Deterministic Hardware Verification + Gate 2 BHS Biometrics (ROC-AUC 0.9170).
    # Step 6 fail-closed guard: the fallback may only auto-approve when the
    # fused multimodal evidence is itself at least in the moderate band
    # (>= STEP_UP_THRESHOLD). Below it - e.g. hostile agent telemetry scoring
    # hybrid ~ 0.34 - the full policy engine decides, so BDS evidence can
    # veto a BHS-only auto-approval instead of being decorative.
    bhs_gate_ok = (
        is_bhs_authentic
        and bhs_score >= policy_engine.BHS_AUTHENTIC_THRESHOLD
        and bhs_distance <= policy_engine.MAX_AUTHENTIC_DISTANCE
    )
    if bhs_gate_ok and hybrid_score >= policy_engine.STEP_UP_THRESHOLD:
        decision = "APPROVED"
        risk_level = "LOW"
        reason = "Modality Fallback verified: Gate 1 hardware consistency matched and cardholder behavioral profile verified"
    else:
        decision, risk_level, reason = policy_engine.evaluate_transaction(
            bhs_score=bhs_score,
            bds_score=bds_score,
            hybrid_score=hybrid_score,
            is_device_trusted=is_device_trusted,
            gate1_outcome=gate1_outcome,
            is_bhs_authentic=is_bhs_authentic,
            bhs_distance=bhs_distance
        )

    total_latency_ms = round((time.perf_counter() - t_start) * 1000.0, 2)
    tx.status = decision
    tx.decision_reason = reason

    step_up = False
    otp_hint = None

    if decision == "APPROVED":
        # Atomically execute settlement
        db.commit()
        tx = banking_service.execute_settlement(db=db, transaction_id=tx.id)
        audit_service.log(
            db=db,
            event_type="VERIFICATION_APPROVED",
            severity="INFO",
            user_id=challenge.user_id,
            device_identifier=payload.device_id,
            description=f"Transaction #{tx.transaction_ref} APPROVED via agent submission & EXECUTED"
        )
    elif decision == "STEP_UP_REQUIRED":
        step_up = True
        otp_code = f"{random.randint(100000, 999999)}"
        otp_hint = otp_code
        step_up_rec = StepUpChallenge(
            transaction_id=tx.id,
            user_id=challenge.user_id,
            otp_code=otp_code,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=5)
        )
        db.add(step_up_rec)
        db.commit()
        if user and user.email:
            email_service.send_step_up_otp(
                recipient_email=user.email,
                recipient_name=user.full_name,
                otp_code=otp_code,
                transaction_ref=tx.transaction_ref,
                amount=tx.amount,
                reason=reason
            )
    else:
        db.commit()

    agent_bds_record = dict(payload.telemetry) if isinstance(payload.telemetry, dict) else {}
    if payload.static_hardware:
        agent_bds_record["static_hardware"] = payload.static_hardware
        agent_bds_record["indicators"] = payload.static_hardware.get("indicators", payload.static_hardware)

    attempt = VerificationAttempt(
        transaction_id=tx.id,
        user_id=challenge.user_id,
        device_identifier=payload.device_id,
        bhs_score=bhs_score,
        bds_score=bds_score,
        hybrid_score=hybrid_score,
        decision=decision,
        risk_level=risk_level,
        latency_ms=total_latency_ms,
        gate1_outcome=gate1_outcome,
        fusion_model_version=f"HBRIDGE-Fusion-v2-{fusion_result.get('model_name', 'unknown')}",
        bhs_features_json=json.dumps(observed_bhs_features),
        bds_features_json=json.dumps(agent_bds_record),
        top_deviations_json=json.dumps(bhs_res.get("top_deviations", []) + bds_res.get("top_deviations", []))
    )
    db.add(attempt)
    db.commit()
    db.refresh(tx)

    return VerificationResponse(
        transaction_id=tx.id,
        transaction_ref=tx.transaction_ref,
        decision=decision,
        gate1_outcome=gate1_outcome,
        risk_level=risk_level,
        reason=reason,
        bhs_score=bhs_score,
        bds_score=bds_score,
        hybrid_score=hybrid_score,
        latency_ms=total_latency_ms,
        top_deviations=bhs_res.get("top_deviations", []) + bds_res.get("top_deviations", []),
        step_up_required=step_up,
        otp_hint=otp_hint,
        user_email=user.email if user else None,
        security_email_sent=(decision != "APPROVED")
    )

@router.post("/verify", response_model=VerificationResponse)
def verify_transaction(
    payload: VerificationPayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # 1. Fetch and validate transaction
    tx = db.query(Transaction).filter(Transaction.id == payload.transaction_id).first()
    if not tx:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")

    # Verify transaction belongs to current user
    account = db.query(Account).filter(Account.id == tx.account_id, Account.user_id == current_user.id).first()
    if not account:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized transaction verification")

    if tx.status not in ("PENDING_VERIFICATION", "STEP_UP_REQUIRED"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Transaction is already in status '{tx.status}'"
        )

    t_start = time.perf_counter()

    try:
        # Check if user account is under active administrator hardware inspection
        from app.models.security import HardwareInspectionLock
        active_lock = db.query(HardwareInspectionLock).filter(
            HardwareInspectionLock.user_id == current_user.id,
            HardwareInspectionLock.status == "PENDING_USER_CONFIRMATION"
        ).first()
        if active_lock:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account temporarily locked: Bank Administration has initiated a workstation verification check. Please confirm device inspection on your screen."
            )

        # 2. Retrieve Reference Profiles with complete MLOps 21-dim and 6-dim hydration
        bhs_template = profile_service.get_or_create_bhs_profile(db=db, user=current_user)
        device_profile = _resolve_device_telemetry_profile(db, payload.device_identifier, current_user.id)

        # 3. Handle Simulation Scenarios or Real Events
        scenario = payload.simulation_scenario
        live_telemetry = get_live_device_telemetry()
        if payload.device_telemetry:
            telemetry = dict(payload.device_telemetry)
            # Browser sandbox honesty: browsers report V8 JS heap ratio (0.1% - 1.5%),
            # whereas endpoint operating system RAM is ~55% - 65%.
            # Harmonize with physical host RAM if browser passed raw JS heap:
            if float(telemetry.get("memory_usage") or 0.0) < 5.0 and live_telemetry.get("memory_usage"):
                telemetry["memory_usage"] = live_telemetry["memory_usage"]
            if not telemetry.get("battery_level") and live_telemetry.get("battery_level"):
                telemetry["battery_level"] = live_telemetry["battery_level"]
                if "sensor_status" in telemetry and isinstance(telemetry["sensor_status"], dict):
                    telemetry["sensor_status"]["battery_level"] = "MEASURED"
            if not telemetry.get("cpu_load") and live_telemetry.get("cpu_load"):
                telemetry["cpu_load"] = live_telemetry["cpu_load"]
                if "sensor_status" in telemetry and isinstance(telemetry["sensor_status"], dict):
                    telemetry["sensor_status"]["cpu_load"] = "MEASURED"
        else:
            telemetry = live_telemetry

        if scenario == "KEYSTROKE_IMPOSTOR":
            features = bhs_template["mean"].copy()
            for k in features:
                if "dwell" in k:
                    features[k] *= 2.4
                elif "flight" in k:
                    features[k] *= 2.9
                elif "mouse" in k or "traj" in k:
                    features[k] *= 0.35
                elif "key_rate" in k:
                    features[k] *= 0.4
            telemetry = device_profile["mean"].copy()
        elif scenario == "ANOMALOUS_DEVICE_ATTACK":
            features = bhs_template["mean"].copy()
            telemetry = {
                "cpu_temperature": 92.5,
                "cpu_usage": 98.4,
                "cpu_load": 12.8,
                "memory_usage": 96.0,
                "battery_level": 15.0,
                "cpu_power": 95.0
            }
        elif scenario == "FULL_FRAUD":
            features = {
                "dwell_mean": 0.65, "dwell_std": 0.35, "dwell_median": 0.60, "dwell_iqr": 0.28,
                "flight_mean": 1.20, "flight_std": 0.55, "flight_median": 1.10, "flight_iqr": 0.45,
                "zero_flight_ratio": 0.02, "key_rate": 0.8, "total_key_time": 25.0, "dwell_flight_ratio": 0.54,
                "traj_mean": 990.0, "traj_std": 450.0, "traj_sum": 3200.0, "mouse_vel_mean": 150.0,
                "mouse_vel_std": 60.0, "mouse_straight_mean": 0.35, "movement_count": 12.0,
                "dwell_count": 20.0, "flight_count": 19.0
            }
            telemetry = {
                "cpu_temperature": 95.0,
                "cpu_usage": 99.0,
                "cpu_load": 15.0,
                "memory_usage": 98.0,
                "battery_level": 10.0,
                "cpu_power": 110.0
            }
        elif scenario == "GENUINE_CARDHOLDER":
            features = bhs_template["mean"].copy()
            for k in features:
                features[k] *= random.uniform(0.98, 1.02)
            telemetry = device_profile["mean"].copy()
            for k in telemetry:
                telemetry[k] *= random.uniform(0.98, 1.02)
        else:
            key_events = payload.key_events or []
            mouse_events = payload.mouse_events or []
            if key_events:
                features = bhs_service.extract_rich_features(key_events, mouse_events)
            else:
                ch = db.query(TransactionChallenge).filter(TransactionChallenge.transaction_id == tx.id).order_by(TransactionChallenge.id.desc()).first()
                if ch and getattr(ch, "bhs_features_json", None):
                    try:
                        features = json.loads(ch.bhs_features_json)
                    except Exception:
                        features = bhs_service.extract_rich_features([], [])
                else:
                    features = bhs_service.extract_rich_features([], [])

        user_devices = db.query(Device).filter(Device.user_id == current_user.id).all()
        user_dev_ids = {d.device_identifier for d in user_devices}

        if payload.device_identifier:
            device_id = payload.device_identifier
        elif user_devices:
            device_id = user_devices[0].device_identifier
        else:
            device_id = "DEV_PRIMARY_DESKTOP"

        # Check if transaction is submitted from an unapproved / foreign device:
        # A device mismatch triggers if the user has custom enrolled devices, but the request
        # originates from an unknown device that does not belong to this account.
        device_id_mismatch = bool(
            user_dev_ids
            and payload.device_identifier
            and payload.device_identifier not in user_dev_ids
            and payload.device_identifier != "DEV_PRIMARY_DESKTOP"
        )

        has_enrolled_profile = bool(static_bds_service.get_enrolled_static_hardware(device_id))
        if has_enrolled_profile:
            target_profile_id = device_id
        elif payload.device_identifier and payload.static_hardware is None and scenario not in (
            "SWAPPED_HARD_DISK", "ANOMALOUS_DEVICE_ATTACK", "FULL_FRAUD"
        ):
            target_profile_id = device_id
        else:
            target_profile_id = "DEV_PRIMARY_DESKTOP"

        if scenario == "SWAPPED_HARD_DISK":
            base_hw = static_bds_service.get_enrolled_static_hardware(target_profile_id) or {}
            static_hw = dict(base_hw)
            static_hw["disk_serials"] = ["S4X9MB0R998877_SWAPPED"]
            gate1 = {
                "outcome": "DEFINITE_MISMATCH",
                "reason": "Gate 1 hardware identity check failed: Physical hard drive / storage serial discrepancy detected. Enrolled ['S3Z8NB0Q712345'] vs Observed ['S4X9MB0R998877_SWAPPED'].",
                "details": {
                    "indicator": "disk_serials",
                    "component": "Hard Disk / Primary SSD Serial",
                    "enrolled": base_hw.get("disk_serials", ["S3Z8NB0Q712345"]),
                    "observed": ["S4X9MB0R998877_SWAPPED"],
                    "changed": ["Hard Disk / Storage Serial Number"]
                }
            }
        elif payload.static_hardware is not None:
            static_hw = payload.static_hardware
            gate1 = static_bds_service.evaluate_device(target_profile_id, static_hw)
        elif scenario in ("ANOMALOUS_DEVICE_ATTACK", "FULL_FRAUD"):
            static_hw = FOREIGN_STATIC_HARDWARE
            gate1 = static_bds_service.evaluate_device(target_profile_id, static_hw)
        else:
            static_hw = static_bds_service.get_enrolled_static_hardware(target_profile_id)
            gate1 = static_bds_service.evaluate_device(target_profile_id, static_hw)

        if (
            device_id_mismatch
            and scenario != "SWAPPED_HARD_DISK"
            and not (gate1.get("outcome") == "UNREGISTERED_DEVICE" and payload.static_hardware is None)
        ):
            gate1 = {
                "outcome": "DEFINITE_MISMATCH",
                "reason": f"Gate 1 hardware identity check failed: device '{payload.device_identifier}' is not an enrolled workstation for this account. Transfer blocked.",
                "details": {"enrolled_devices": list(user_dev_ids), "observed_device": payload.device_identifier}
            }

        gate1_outcome = gate1["outcome"]
        is_device_trusted = (gate1_outcome == "VERIFIED_MATCH")
        _apply_device_trust(db, current_user.id, device_id, gate1_outcome)

        # 4. Modality 1: BHS Scoring
        bhs_result = bhs_service.verify_against_template(features, bhs_template)
        bhs_score = bhs_result["bhs_score"]
        is_bhs_authentic = bhs_result["is_authentic"]
        bhs_distance = bhs_result["euclidean_dist"]

        if scenario is None and len(key_events) < 5 and features.get("dwell_count", 0.0) < 2:
            is_bhs_authentic = False
            bhs_score = min(bhs_score, 0.15)
            bhs_distance = max(bhs_distance, 12.0)

        # 5. Modality 2: BDS Scoring
        bds_result = bds_service.verify_device_telemetry(
            telemetry, device_profile, sensor_status=telemetry.get("sensor_status")
        )
        bds_score = bds_result["bds_score"]

        # 6. Modality 3: Feature-Level Fusion (31-dim) - Champion v2
        fusion_result = fusion_service_v2.fuse_and_verify(bhs_result["z_vector"], bds_result["z_vector"])
        hybrid_score = fusion_result["hybrid_score"]

        # Fail-closed Gate 1 enforcement: if physical hardware identity check failed,
        # the device is by definition an unauthorized / foreign machine. Zero out device score.
        if not is_device_trusted:
            bds_score = 0.0
            hybrid_score = min(hybrid_score, 0.05)

        # 7. Server Policy Decision
        decision, risk_level, reason = policy_engine.evaluate_transaction(
            bhs_score=bhs_score,
            bds_score=bds_score,
            hybrid_score=hybrid_score,
            is_device_trusted=is_device_trusted,
            gate1_outcome=gate1_outcome,
            is_bhs_authentic=is_bhs_authentic,
            bhs_distance=bhs_distance
        )

        total_latency_ms = round((time.perf_counter() - t_start) * 1000.0, 2)

        # 8. Update Transaction State Machine
        tx.status = decision
        tx.decision_reason = reason

        otp_hint = None
        step_up = False

        if decision == "APPROVED":
            profile_governance_service.request_bhs_update(
                db=db,
                user_id=current_user.id,
                new_session_features=features,
                tx_ref=tx.transaction_ref
            )
            audit_service.log(
                db=db,
                event_type="VERIFICATION_APPROVED",
                severity="INFO",
                user_id=current_user.id,
                device_identifier=payload.device_identifier,
                description=f"Transaction #{tx.transaction_ref} APPROVED via H-BRIDGE Fusion (Score: {hybrid_score:.3f})"
            )
        elif decision == "STEP_UP_REQUIRED":
            step_up = True
            otp_code = f"{random.randint(100000, 999999)}"
            otp_hint = otp_code
            challenge = StepUpChallenge(
                transaction_id=tx.id,
                user_id=current_user.id,
                otp_code=otp_code,
                expires_at=datetime.now(timezone.utc) + timedelta(minutes=5)
            )
            db.add(challenge)
            if current_user and current_user.email:
                email_service.send_step_up_otp(
                    recipient_email=current_user.email,
                    recipient_name=current_user.full_name,
                    otp_code=otp_code,
                    transaction_ref=tx.transaction_ref,
                    amount=tx.amount,
                    reason=reason
                )
            audit_service.log(
                db=db,
                event_type="STEP_UP_CHALLENGED",
                severity="WARNING",
                user_id=current_user.id,
                description=f"Step-up OTP challenge issued for transaction #{tx.transaction_ref}"
            )
        elif decision == "REJECTED":
            is_hw_mismatch = (
                scenario == "SWAPPED_HARD_DISK"
                or gate1_outcome in ("DEFINITE_MISMATCH", "UNREGISTERED_DEVICE")
                or bool(gate1.get("details", {}).get("changed"))
            )
            if is_hw_mismatch:
                changed_items = gate1.get("details", {}).get("changed", ["Hard Disk / Storage Component"])
                if isinstance(changed_items, list) and changed_items and isinstance(changed_items[0], dict):
                    changed_names = [d.get("indicator", "Component") for d in changed_items]
                elif not isinstance(changed_items, list):
                    changed_names = [str(changed_items)]
                else:
                    changed_names = [str(x) for x in changed_items]

                event_desc = f"Transaction #{tx.transaction_ref} REJECTED: Static hardware mismatch for '{current_user.full_name}'. Component changed: {', '.join(changed_names)}."
                audit_service.log(
                    db=db,
                    event_type="HARDWARE_MISMATCH_REJECTED",
                    severity="CRITICAL",
                    user_id=current_user.id,
                    description=event_desc,
                    details={
                        "transaction_ref": tx.transaction_ref,
                        "transaction_id": tx.id,
                        "amount": tx.amount,
                        "user_id": current_user.id,
                        "username": current_user.username,
                        "full_name": current_user.full_name,
                        "phone_number": getattr(current_user, "phone_number", None) or "+1 (555) 382-9104",
                        "email": current_user.email,
                        "gate1_outcome": gate1_outcome,
                        "reason": gate1.get("reason", "Static hardware component discrepancy detected."),
                        "changed_components": changed_names,
                        "observed_hardware": static_hw,
                        "enrolled_hardware": static_bds_service.get_enrolled_static_hardware(target_profile_id) or {}
                    }
                )
            else:
                audit_service.log(
                    db=db,
                    event_type="FRAUD_REJECTED",
                    severity="CRITICAL",
                    user_id=current_user.id,
                    description=f"Transaction #{tx.transaction_ref} REJECTED (Gate 1: {gate1_outcome}; behavioral score: {hybrid_score:.3f})"
                )

        # 9. Store Verification Attempt Record with Full Static Hardware
        web_bds_record = dict(telemetry) if isinstance(telemetry, dict) else {}
        web_bds_record["simulation_scenario"] = scenario or "LIVE_BIOMETRICS"
        if static_hw:
            web_bds_record["static_hardware"] = static_hw
            web_bds_record["indicators"] = static_hw.get("indicators", static_hw)

        attempt = VerificationAttempt(
            transaction_id=tx.id,
            user_id=current_user.id,
            device_identifier=payload.device_identifier or "DEV_PRIMARY_DESKTOP",
            bhs_score=bhs_score,
            bds_score=bds_score,
            hybrid_score=hybrid_score,
            decision=decision,
            risk_level=risk_level,
            latency_ms=total_latency_ms,
            gate1_outcome=gate1_outcome,
            fusion_model_version=f"HBRIDGE-Fusion-v2-{fusion_result.get('model_name', 'unknown')}",
            bhs_features_json=json.dumps(features),
            bds_features_json=json.dumps(web_bds_record),
            top_deviations_json=json.dumps(bhs_result.get("top_deviations", []) + bds_result.get("top_deviations", []))
        )
        db.add(attempt)
        db.commit()
        db.refresh(tx)

        return VerificationResponse(
            transaction_id=tx.id,
            transaction_ref=tx.transaction_ref,
            decision=decision,
            gate1_outcome=gate1_outcome,
            risk_level=risk_level,
            reason=reason,
            bhs_score=bhs_score,
            bds_score=bds_score,
            hybrid_score=hybrid_score,
            latency_ms=total_latency_ms,
            top_deviations=bhs_result.get("top_deviations", []) + bds_result.get("top_deviations", []),
            step_up_required=step_up,
            otp_hint=otp_hint,
            user_email=current_user.email,
            security_email_sent=(decision != "APPROVED")
        )

    except Exception as e:
        db.rollback()
        tx.status = "TECHNICAL_FAILURE"
        tx.decision_reason = f"Verification engine error: {str(e)}"
        db.commit()

        audit_service.log(
            db=db,
            event_type="VERIFICATION_TECHNICAL_FAILURE",
            severity="CRITICAL",
            user_id=current_user.id,
            description=f"Technical failure on transaction #{tx.transaction_ref}: {str(e)}"
        )

        return VerificationResponse(
            transaction_id=tx.id,
            transaction_ref=tx.transaction_ref,
            decision="TECHNICAL_FAILURE",
            risk_level="CRITICAL",
            reason=f"Technical verification fault: {str(e)}",
            bhs_score=0.0,
            bds_score=0.0,
            hybrid_score=0.0,
            latency_ms=round((time.perf_counter() - t_start) * 1000.0, 2),
            top_deviations=[],
            step_up_required=False
        )

@router.post("/step-up-verify")
def verify_step_up_otp(
    payload: StepUpVerifyRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    tx = db.query(Transaction).filter(Transaction.id == payload.transaction_id).first()
    if not tx:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")

    challenge = (
        db.query(StepUpChallenge)
        .filter(
            StepUpChallenge.transaction_id == tx.id,
            StepUpChallenge.user_id == current_user.id,
            StepUpChallenge.is_verified == False
        )
        .order_by(StepUpChallenge.id.desc())
        .first()
    )

    if not challenge:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No active step-up challenge found")

    challenge_exp = challenge.expires_at
    if challenge_exp.tzinfo is None:
        challenge_exp = challenge_exp.replace(tzinfo=timezone.utc)

    if datetime.now(timezone.utc) > challenge_exp:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Security challenge expired")

    challenge.attempts += 1

    if payload.otp_code.strip() != challenge.otp_code:
        if challenge.attempts >= 3:
            tx.status = "REJECTED"
            tx.decision_reason = "Step-up OTP failed 3 consecutive attempts"
            db.commit()
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Maximum challenge attempts exceeded. Transfer rejected.")
        db.commit()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid OTP code. Please retry.")

    challenge.is_verified = True
    tx.status = "APPROVED"
    tx.decision_reason = "Approved following successful two-factor step-up authorization"
    db.commit()

    # Automatically execute double-entry settlement upon step-up approval
    banking_service.execute_settlement(db=db, transaction_id=tx.id)

    # Feed verified OTP-confirmed behavioral sample into governed BHS adaptation
    try:
        otp_attempt = (
            db.query(VerificationAttempt)
            .filter(VerificationAttempt.transaction_id == tx.id)
            .order_by(VerificationAttempt.id.desc())
            .first()
        )
        if otp_attempt and otp_attempt.bhs_features_json:
            otp_bhs_feats = json.loads(otp_attempt.bhs_features_json)
            if isinstance(otp_bhs_feats, dict) and float(otp_bhs_feats.get("dwell_count", 0) or 0) >= 10:
                bds_meta = json.loads(otp_attempt.bds_features_json) if otp_attempt.bds_features_json else {}
                sim_tag = bds_meta.get("simulation_scenario") if isinstance(bds_meta, dict) else None
                if sim_tag in (None, "LIVE_BIOMETRICS", "GENUINE_CARDHOLDER"):
                    profile_governance_service.request_bhs_update(
                        db=db,
                        user_id=current_user.id,
                        new_session_features=otp_bhs_feats,
                        tx_ref=tx.transaction_ref,
                    )
    except Exception as adapt_err:
        print(f"[StepUp Governance Notice] Skipped adaptive update after OTP: {adapt_err}")

    audit_service.log(
        db=db,
        event_type="STEP_UP_SUCCESS",
        severity="INFO",
        user_id=current_user.id,
        description=f"Transaction #{tx.transaction_ref} approved via step-up 2FA and executed"
    )

    return {"message": "Step-up authorization verified successfully", "status": "APPROVED"}

@router.post("/email-decision")
def handle_email_decision(
    payload: EmailDecisionPayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    tx = db.query(Transaction).filter(Transaction.id == payload.transaction_id).first()
    if not tx:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")

    action = payload.action.strip().upper()

    if action == "APPROVE":
        tx.status = "APPROVED"
        tx.decision_reason = "Customer verified and approved transaction via Security Alert Email"
        db.commit()

        tx_executed = banking_service.execute_approved_transfer(db=db, transaction_id=tx.id, user_id=current_user.id)

        audit_service.log(
            db=db,
            event_type="EMAIL_VERIFICATION_APPROVED",
            severity="INFO",
            user_id=current_user.id,
            description=f"Transaction #{tx.transaction_ref} APPROVED & EXECUTED via customer email verification."
        )

        return {
            "status": "APPROVED",
            "message": "Transaction verified and successfully executed.",
            "transaction_ref": tx.transaction_ref
        }

    else:
        tx.status = "REJECTED"
        tx.decision_reason = "Customer DENIED transaction via Security Alert Email (Fraud Activity Flagged)"
        db.commit()

        audit_service.log(
            db=db,
            event_type="FRAUD_BLOCKED_BY_USER",
            severity="CRITICAL",
            user_id=current_user.id,
            description=f"Customer DENIED transaction #{tx.transaction_ref} via Security Alert Email. Transaction BLOCKED to prevent unauthorized transfer."
        )

        return {
            "status": "BLOCKED",
            "message": "Transaction immediately blocked. Account protected against unauthorized transfer.",
            "transaction_ref": tx.transaction_ref
        }
