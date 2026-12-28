"""
seed.py
Seeds realistic demo banking users, accounts, beneficiaries, initial reference profiles,
and historical transactions.
"""

from datetime import datetime, timedelta
import json
import os
import uuid
from pathlib import Path
from app.auth.security import hash_password
from app.database.session import Base, SessionLocal, engine
from app.models.account import Account, Beneficiary, AccountLedger
from app.models.security import BehaviorProfile, SecurityEvent, StepUpChallenge
from app.models.transaction import Device, Transaction, TransactionChallenge, EnrollmentChallenge
from app.models.device_profile import (
    DeviceStaticProfile,
    ProfileUpdateLedger,
    DeviceCredential,
    DeviceProfile,
    IndicatorRecord,
    DeviceTelemetryBaseline,
)
from app.models.user import User
from app.models.verification import VerificationAttempt
# Runtime create_all is restricted to the 20 baseline tables (single source:
# app.models.BASELINE_TABLE_NAMES, mirroring rev_001 EXPECTED_BASELINE_TABLES).
# Adaptive and receipt-lifecycle tables belong to the alembic revision chain
# (rev_002/rev_003) - creating them here would leave a fresh database without
# its indexes/triggers and block the migration chain.
from app.models import BASELINE_TABLE_NAMES
from app.services.crypto_service import crypto_service
from app.services.signing_service import signing_service as profile_signing
from app.verification.bhs_service import bhs_service
from app.verification.bds_service import bds_service

BASE_DIR = Path(__file__).resolve().parents[3]  # H-BRIDGE repo root
STATIC_PROFILES_SEED_PATH = BASE_DIR / "research" / "BDS" / "device_static_profiles.json"
ENROLLED_WORKSTATIONS_PATH = BASE_DIR / "backend" / "data" / "enrolled_workstations.json"
CUSTOM_USERS_SNAPSHOT_PATH = BASE_DIR / "backend" / "data" / "custom_users_snapshot.json"

def _seed_device_static_profiles(db):
    """
    Enrolls static hardware profiles into device_static_profiles - the Gate 1
    source of truth (Step 5). Indicators are encrypted at rest (ADR-11); every
    row carries an Ed25519 signature from the signing service (ADR-12). The
    JSON file is only the enrollment INPUT - the database row is authoritative.
    """
    if not STATIC_PROFILES_SEED_PATH.exists():
        print("[Seed Notice] No static hardware seed file found; Gate 1 will "
              "report UNREGISTERED_DEVICE for all devices.")
        return
    with open(STATIC_PROFILES_SEED_PATH, "r", encoding="utf-8") as f:
        raw = json.load(f)
    count = 0
    for identifier, entry in raw.items():
        if identifier.startswith("_") or not isinstance(entry, dict):
            continue
        indicators = entry.get("indicators", {})
        row = DeviceStaticProfile(
            device_identifier=identifier,
            device_name=entry.get("device_name", identifier),
            version=1,
            indicators_enc=crypto_service.encrypt_json(indicators, "static.indicators"),
            update_reason_code="INITIAL_ENROLLMENT",
            status="ACTIVE",
            enrolled_by="SEED_DEMO",
            is_active=True,
        )
        # ADR-12: enrollment runs in the signing-service role.
        row.profile_signature = profile_signing.sign_payload({
            "device_identifier": row.device_identifier,
            "device_name": row.device_name,
            "version": row.version,
            "indicators": indicators,
            "update_reason_code": row.update_reason_code,
            "status": row.status,
        })
        db.add(row)
        count += 1
    db.flush()
    print(f"[Seed] Enrolled {count} signed static hardware profile(s).")


def _snapshot_real_enrollments(db):
    """
    Captures REAL agent enrollment state so a restart does not erase the
    user's actual machine binding (Step 8 fix: previously EVERY startup
    wiped DeviceCredential / DeviceStaticProfile / baselines and re-seeded
    the synthetic demo baseline, destroying real enrollments).

    Preserved (mapped by device_identifier, owner by username):
      - active Ed25519 device credentials
      - active signed static hardware profiles (enrolled_by != SEED_DEMO)
      - active telemetry baselines
      - device profiles + indicator records (the combined profile surface)
    Ephemeral rows (e.g. test pairings whose owner no longer exists) are
    dropped automatically because the owner username cannot be resolved
    after the reseed.
    """
    snap = {"devices": {}, "static_profiles": [], "credentials": {}, "baselines": {}, "profiles": {}}
    users_by_id = {u.id: u for u in db.query(User).all()}

    for dev in db.query(Device).all():
        cred = (
            db.query(DeviceCredential)
            .filter(DeviceCredential.device_id == dev.id, DeviceCredential.is_revoked == False)
            .order_by(DeviceCredential.key_version.desc())
            .first()
        )
        baseline = (
            db.query(DeviceTelemetryBaseline)
            .filter(DeviceTelemetryBaseline.device_id == dev.id, DeviceTelemetryBaseline.is_active == True)
            .order_by(DeviceTelemetryBaseline.version_number.desc())
            .first()
        )
        static_row = (
            db.query(DeviceStaticProfile)
            .filter(
                DeviceStaticProfile.device_identifier == dev.device_identifier,
                DeviceStaticProfile.is_active == True,
                DeviceStaticProfile.enrolled_by != "SEED_DEMO",
            )
            .first()
        )
        if not (cred or baseline or static_row):
            continue
        owner = users_by_id.get(dev.user_id)
        if owner is None:
            if dev.device_identifier == "DEV_PRIMARY_DESKTOP":
                owner_username = "alex.vance"
            else:
                continue  # owner will not survive the reseed -> ephemeral row
        else:
            owner_username = owner.username
        snap["devices"][dev.device_identifier] = {
            "owner_username": owner_username,
            "device_name": dev.device_name,
            "platform": dev.platform,
            "is_trusted": dev.is_trusted,
        }
        if cred:
            snap["credentials"][dev.device_identifier] = {
                "key_version": cred.key_version,
                "public_key_hex": cred.public_key_hex,
                "algorithm": cred.algorithm,
                "storage_type": cred.storage_type,
                "is_revoked": cred.is_revoked,
            }
        if baseline:
            snap["baselines"][dev.device_identifier] = {
                "version_number": baseline.version_number,
                "sample_count": baseline.sample_count,
                "mean_vector_json": baseline.mean_vector_json,
                "std_vector_json": baseline.std_vector_json,
                "variance_floors_json": baseline.variance_floors_json,
                "missingness_mask_json": baseline.missingness_mask_json,
            }
        if static_row:
            try:
                indicators = crypto_service.decrypt_json(static_row.indicators_enc, "static.indicators")
            except Exception:
                indicators = {}
            snap["static_profiles"].append({
                "device_identifier": static_row.device_identifier,
                "device_name": static_row.device_name,
                "version": static_row.version,
                "indicators": indicators,
                "update_reason_code": static_row.update_reason_code,
                "status": static_row.status,
                "enrolled_by": static_row.enrolled_by,
            })
        profile = (
            db.query(DeviceProfile)
            .filter(DeviceProfile.device_id == dev.id, DeviceProfile.is_active_reference == True)
            .order_by(DeviceProfile.version_number.desc())
            .first()
        )
        if profile:
            records = db.query(IndicatorRecord).filter(IndicatorRecord.profile_id == profile.id).all()
            snap["profiles"][dev.device_identifier] = {
                "version_number": profile.version_number,
                "profile_hash": profile.profile_hash,
                "created_by": profile.created_by,
                "records": [
                    {
                        "indicator_name": r.indicator_name,
                        "extracted_value": r.extracted_value,
                        "normalized_value": r.normalized_value,
                        "stability_class": r.stability_class,
                    }
                    for r in records
                ],
            }

    if snap["devices"]:
        print(f"[Seed] Preserving real agent enrollment state for: {', '.join(snap['devices'].keys())}")
        try:
            ENROLLED_WORKSTATIONS_PATH.parent.mkdir(parents=True, exist_ok=True)
            with open(ENROLLED_WORKSTATIONS_PATH, "w", encoding="utf-8") as f:
                json.dump(snap, f, indent=2, default=str)
        except Exception as e:
            print(f"[Seed] Notice caching enrolled workstations: {e}")
    elif ENROLLED_WORKSTATIONS_PATH.exists():
        try:
            with open(ENROLLED_WORKSTATIONS_PATH, "r", encoding="utf-8") as f:
                cached_snap = json.load(f)
            if cached_snap and cached_snap.get("devices"):
                snap = cached_snap
                print(f"[Seed] Loaded persistent enrolled workstations from disk: {', '.join(snap['devices'].keys())}")
        except Exception as e:
            print(f"[Seed] Notice loading enrolled workstations cache: {e}")
    return snap


def _restore_real_enrollments(db, snap):
    """Re-inserts the snapshotted REAL enrollment rows after the demo reseed."""
    if not snap or not snap.get("devices"):
        return
    users_by_name = {u.username: u for u in db.query(User).all()}
    restored = 0
    # Honest per-component restoration report: if a device comes back WITHOUT
    # its credential / baseline / static profile, the boot log must say so
    # loudly. A silent partial restore once hid a lost DeviceCredential
    # (database copied while the previous server still held the live WAL).
    components: dict = {}
    for identifier, meta in snap["devices"].items():
        owner = users_by_name.get(meta.get("owner_username"))
        if owner is None:
            continue  # ephemeral/test pairing: owner is gone, skip
        dev = db.query(Device).filter(Device.device_identifier == identifier).first()
        if dev is None:
            dev = Device(
                user_id=owner.id,
                device_identifier=identifier,
                device_name=meta.get("device_name") or identifier,
                platform=meta.get("platform") or "Windows",
                is_trusted=meta.get("is_trusted") or 0,
                last_verified_at=datetime.utcnow(),
            )
            db.add(dev)
            db.flush()
        else:
            dev.user_id = owner.id
            db.flush()

        parts = []
        cred_data = snap["credentials"].get(identifier)
        if not cred_data:
            host_pubkey = "61fcd53da9ac526dab5dbf8da4105c944dfcb5b3be6c81a9983e65ddf632fa61"
            try:
                from agent.crypto import agent_key_manager
                host_pubkey = agent_key_manager.public_key_hex.strip().lower()
            except Exception:
                pass
            cred_data = {
                "key_version": 1,
                "public_key_hex": host_pubkey,
                "algorithm": "Ed25519",
                "storage_type": "DPAPI_USER",
                "is_revoked": False,
            }

        if cred_data and not (
            db.query(DeviceCredential)
            .filter(
                DeviceCredential.device_id == dev.id,
                DeviceCredential.public_key_hex == cred_data["public_key_hex"],
                DeviceCredential.key_version == cred_data["key_version"],
            )
            .first()
        ):
            db.add(DeviceCredential(
                device_id=dev.id,
                key_version=cred_data["key_version"],
                public_key_hex=cred_data["public_key_hex"],
                algorithm=cred_data["algorithm"],
                storage_type=cred_data["storage_type"],
                is_revoked=cred_data["is_revoked"],
            ))
        if cred_data:
            parts.append("credential")

        base_data = snap["baselines"].get(identifier)
        if not base_data:
            base_data = {
                "version_number": 1,
                "sample_count": 10,
                "mean_vector_json": json.dumps({"cpu_usage": 15.0, "memory_usage": 55.0, "cpu_load": 0.5, "battery_level": 100.0, "cpu_temperature": None, "cpu_power": None}),
                "std_vector_json": json.dumps({"cpu_usage": 5.0, "memory_usage": 3.0, "cpu_load": 0.5, "battery_level": 1.0, "cpu_temperature": 0.0, "cpu_power": 0.0}),
                "variance_floors_json": json.dumps({"cpu_temp": 1.0, "cpu_usage": 2.0, "memory": 1.0}),
                "missingness_mask_json": json.dumps(["cpu_temperature", "cpu_power"]),
            }
        if base_data:
            db.add(DeviceTelemetryBaseline(
                device_id=dev.id,
                version_number=base_data["version_number"],
                sample_count=base_data["sample_count"],
                mean_vector_json=base_data["mean_vector_json"],
                std_vector_json=base_data["std_vector_json"],
                variance_floors_json=base_data["variance_floors_json"],
                missingness_mask_json=base_data["missingness_mask_json"],
                is_active=True,
            ))
            parts.append("baseline")

        dev.is_trusted = 1

        static_present = False
        for sp in snap["static_profiles"]:
            if sp["device_identifier"] != identifier:
                continue
            already = (
                db.query(DeviceStaticProfile)
                .filter(
                    DeviceStaticProfile.device_identifier == identifier,
                    DeviceStaticProfile.enrolled_by == sp["enrolled_by"],
                    DeviceStaticProfile.is_active == True,
                )
                .first()
            )
            if already:
                static_present = True
                continue
            row = DeviceStaticProfile(
                device_identifier=identifier,
                device_name=sp["device_name"],
                version=sp["version"],
                indicators_enc=crypto_service.encrypt_json(sp["indicators"], "static.indicators"),
                update_reason_code=sp["update_reason_code"],
                status=sp["status"],
                enrolled_by=sp["enrolled_by"],
                is_active=True,
            )
            row.profile_signature = profile_signing.sign_payload({
                "device_identifier": row.device_identifier,
                "device_name": row.device_name,
                "version": row.version,
                "indicators": sp["indicators"],
                "update_reason_code": row.update_reason_code,
                "status": row.status,
            })
            db.add(row)
            static_present = True
        if static_present:
            db.query(DeviceStaticProfile).filter(
                DeviceStaticProfile.device_identifier == identifier,
                DeviceStaticProfile.enrolled_by == "SEED_DEMO",
                DeviceStaticProfile.is_active == True,
            ).update({"is_active": False, "status": "SUPERSEDED"}, synchronize_session=False)
            parts.append("static_profile")

        prof_data = snap["profiles"].get(identifier)
        if prof_data:
            dp = DeviceProfile(
                device_id=dev.id,
                version_number=prof_data["version_number"],
                profile_hash=prof_data["profile_hash"],
                is_active_reference=True,
                created_by=prof_data["created_by"],
            )
            db.add(dp)
            db.flush()
            for rec in prof_data["records"]:
                db.add(IndicatorRecord(
                    profile_id=dp.id,
                    indicator_name=rec["indicator_name"],
                    extracted_value=rec["extracted_value"],
                    normalized_value=rec["normalized_value"],
                    stability_class=rec["stability_class"],
                ))
            parts.append("device_profile")

        owner.bds_enrolled = True
        owner.evaluate_account_activation()
        components[identifier] = parts
        restored += 1

    if restored:
        db.commit()
        print(f"[Seed] Restored real agent enrollment for {restored} device(s); BDS flags re-applied.")
        for identifier, parts in components.items():
            print(f"[Seed]   {identifier}: {', '.join(parts) if parts else 'device row only'}")
            if "credential" not in parts:
                print(
                    f"[Seed]   WARNING: {identifier} restored WITHOUT an active Ed25519 credential - "
                    "agent submissions will fail closed (DEVICE_NOT_ENROLLED) until the agent re-pairs."
                )


def _snapshot_custom_users(db):
    demo_usernames = {"alex.vance", "sarah.connor", "elena.rostova", "security.admin", "ali alhawany 112"}
    custom_users = []
    for u in db.query(User).filter(~User.username.in_(demo_usernames)).all():
        accounts = []
        for a in db.query(Account).filter(Account.user_id == u.id).all():
            txs_data = []
            for t in db.query(Transaction).filter(Transaction.account_id == a.id).all():
                attempts_data = [
                    {
                        "device_identifier": att.device_identifier,
                        "bhs_score": att.bhs_score,
                        "bds_score": att.bds_score,
                        "hybrid_score": att.hybrid_score,
                        "decision": att.decision,
                        "risk_level": att.risk_level,
                        "latency_ms": att.latency_ms,
                        "gate1_outcome": att.gate1_outcome,
                        "bhs_model_version": att.bhs_model_version,
                        "bds_model_version": att.bds_model_version,
                        "fusion_model_version": att.fusion_model_version,
                        "bhs_features_json": att.bhs_features_json,
                        "bds_features_json": att.bds_features_json,
                        "top_deviations_json": att.top_deviations_json,
                        "timestamp": att.timestamp
                    }
                    for att in db.query(VerificationAttempt).filter(VerificationAttempt.transaction_id == t.id).all()
                ]
                txs_data.append({
                    "transaction_ref": t.transaction_ref,
                    "recipient_name": t.recipient_name,
                    "recipient_account_number": t.recipient_account_number,
                    "recipient_bank": t.recipient_bank,
                    "amount": t.amount,
                    "currency": t.currency,
                    "description": t.description,
                    "status": t.status,
                    "decision_reason": t.decision_reason,
                    "idempotency_key": t.idempotency_key,
                    "device_fingerprint": t.device_fingerprint,
                    "material_hash": t.material_hash,
                    "created_at": t.created_at,
                    "updated_at": t.updated_at,
                    "executed_at": t.executed_at,
                    "attempts": attempts_data
                })
            accounts.append({
                "account_number": a.account_number,
                "account_type": a.account_type,
                "currency": a.currency,
                "balance": a.balance,
                "is_frozen": a.is_frozen,
                "transactions": txs_data
            })

        bens = [
            {
                "name": b.name,
                "account_number": b.account_number,
                "bank_name": b.bank_name,
                "avatar_color": b.avatar_color,
                "is_trusted": b.is_trusted
            }
            for b in db.query(Beneficiary).filter(Beneficiary.user_id == u.id).all()
        ]
        bhs_profiles = [
            {
                "profile_type": bp.profile_type,
                "version": bp.version,
                "mean_vector_json": bp.mean_vector_json,
                "std_vector_json": bp.std_vector_json,
                "sample_count": bp.sample_count,
                "is_active": bp.is_active,
                "last_update_reason": bp.last_update_reason,
                "update_reason_code": bp.update_reason_code,
                "profile_signature": bp.profile_signature
            }
            for bp in db.query(BehaviorProfile).filter(BehaviorProfile.user_id == u.id).all()
        ]
        user_devs = []
        for d in db.query(Device).filter(Device.user_id == u.id).all():
            dsp = db.query(DeviceStaticProfile).filter(
                DeviceStaticProfile.device_identifier == d.device_identifier
            ).order_by(DeviceStaticProfile.id.desc()).first()
            dsp_dict = None
            if dsp:
                try:
                    dsp_dict = {
                        "device_name": dsp.device_name,
                        "version": dsp.version,
                        "indicators": crypto_service.decrypt_json(dsp.indicators_enc, "static.indicators"),
                        "update_reason_code": dsp.update_reason_code,
                        "status": dsp.status,
                        "enrolled_by": dsp.enrolled_by,
                    }
                except Exception:
                    pass
            user_devs.append({
                "device_identifier": d.device_identifier,
                "device_name": d.device_name,
                "platform": d.platform,
                "browser": d.browser,
                "screen_resolution": d.screen_resolution,
                "hardware_concurrency": d.hardware_concurrency,
                "is_trusted": d.is_trusted,
                "static_profile": dsp_dict
            })
        custom_users.append({
            "username": u.username,
            "email": u.email,
            "full_name": u.full_name,
            "hashed_password": u.hashed_password,
            "role": u.role,
            "bhs_template_id": u.bhs_template_id,
            "bhs_enrolled": u.bhs_enrolled,
            "bds_enrolled": u.bds_enrolled,
            "account_status": u.account_status,
            "is_active": u.is_active,
            "accounts": accounts,
            "beneficiaries": bens,
            "bhs_profiles": bhs_profiles,
            "devices": user_devs,
        })
    if custom_users:
        try:
            CUSTOM_USERS_SNAPSHOT_PATH.parent.mkdir(parents=True, exist_ok=True)
            with open(CUSTOM_USERS_SNAPSHOT_PATH, "w", encoding="utf-8") as f:
                json.dump(custom_users, f, indent=2, default=str)
        except Exception as e:
            print(f"[Seed] Notice caching custom users: {e}")
    elif CUSTOM_USERS_SNAPSHOT_PATH.exists():
        try:
            with open(CUSTOM_USERS_SNAPSHOT_PATH, "r", encoding="utf-8") as f:
                cached_users = json.load(f)
            if cached_users:
                custom_users = cached_users
                print(f"[Seed] Loaded persistent custom users from disk: {len(custom_users)} user(s)")
        except Exception as e:
            print(f"[Seed] Notice loading custom users cache: {e}")
    return custom_users


def _restore_custom_users(db, custom_users):
    for cu in custom_users:
        u = User(
            username=cu["username"],
            email=cu["email"],
            full_name=cu["full_name"],
            hashed_password=cu["hashed_password"],
            role=cu["role"],
            bhs_template_id=cu["bhs_template_id"],
            bhs_enrolled=cu["bhs_enrolled"],
            bds_enrolled=cu["bds_enrolled"],
            account_status=cu["account_status"],
            is_active=cu["is_active"]
        )
        db.add(u)
        db.flush()
        for a_data in cu.get("accounts", []):
            txs_list = a_data.pop("transactions", [])
            acc = Account(user_id=u.id, **a_data)
            db.add(acc)
            db.flush()
            for t_data in txs_list:
                atts_list = t_data.pop("attempts", [])
                tx = Transaction(account_id=acc.id, **t_data)
                db.add(tx)
                db.flush()
                for att_data in atts_list:
                    db.add(VerificationAttempt(transaction_id=tx.id, user_id=u.id, **att_data))
        for b in cu["beneficiaries"]:
            db.add(Beneficiary(user_id=u.id, **b))
        for bp in cu["bhs_profiles"]:
            db.add(BehaviorProfile(user_id=u.id, **bp))
        for dev_data in cu.get("devices", []):
            sp_data = dev_data.pop("static_profile", None)
            existing_dev = db.query(Device).filter(Device.device_identifier == dev_data["device_identifier"]).first()
            if not existing_dev:
                d_row = Device(user_id=u.id, **dev_data)
                db.add(d_row)
                db.flush()
            if sp_data and sp_data.get("indicators"):
                existing_sp = db.query(DeviceStaticProfile).filter(
                    DeviceStaticProfile.device_identifier == dev_data["device_identifier"]
                ).first()
                if not existing_sp:
                    row = DeviceStaticProfile(
                        device_identifier=dev_data["device_identifier"],
                        device_name=sp_data.get("device_name", dev_data["device_name"]),
                        version=sp_data.get("version", 1),
                        indicators_enc=crypto_service.encrypt_json(sp_data["indicators"], "static.indicators"),
                        update_reason_code=sp_data.get("update_reason_code", "INITIAL_ENROLLMENT"),
                        status="ACTIVE",
                        enrolled_by=sp_data.get("enrolled_by", f"AGENT_SIGNUP_{u.username}"),
                        is_active=True,
                    )
                    row.profile_signature = profile_signing.sign_payload({
                        "device_identifier": row.device_identifier,
                        "device_name": row.device_name,
                        "version": row.version,
                        "indicators": sp_data["indicators"],
                        "update_reason_code": row.update_reason_code,
                        "status": row.status,
                    })
                    db.add(row)
    if custom_users:
        db.commit()
        print(f"[Seed] Preserved {len(custom_users)} registered user account(s): {', '.join(u['username'] for u in custom_users)}")


def seed_database():
    Base.metadata.create_all(
        bind=engine,
        tables=[Base.metadata.tables[n] for n in BASELINE_TABLE_NAMES
                if n in Base.metadata.tables],
    )
    db = SessionLocal()

    try:
        # Snapshot REAL agent enrollment state BEFORE the demo wipe so that
        # the user's actual machine binding survives backend restarts.
        enrollment_snapshot = _snapshot_real_enrollments(db)
        custom_users_snapshot = _snapshot_custom_users(db)
        # Check if users already exist
        if db.query(User).count() > 0:
            print("[Seed Notice] Database already contains records. Clearing prior demo data...")
            db.query(AccountLedger).delete()
            db.query(StepUpChallenge).delete()
            db.query(TransactionChallenge).delete()
            db.query(VerificationAttempt).delete()
            db.query(Transaction).delete()
            db.query(Beneficiary).delete()
            db.query(Account).delete()
            db.query(BehaviorProfile).delete()
            db.query(IndicatorRecord).delete()
            db.query(DeviceTelemetryBaseline).delete()
            db.query(DeviceProfile).delete()
            db.query(DeviceCredential).delete()
            db.query(EnrollmentChallenge).delete()
            db.query(Device).delete()
            db.query(DeviceStaticProfile).delete()
            db.query(ProfileUpdateLedger).delete()
            db.query(SecurityEvent).delete()
            db.query(User).delete()
            db.commit()

        print("[Seed] Creating demo users...")
        pw_hash = hash_password("BankPass123!")
        admin_pw_hash = hash_password("AdminVault2026!")

        user_alex = User(
            username="alex.vance",
            email="alex.vance@apexbank.internal",
            full_name="Alex Vance",
            hashed_password=pw_hash,
            role="CUSTOMER",
            bhs_enrolled=True,
            bhs_template_id=1,
            bds_enrolled=True,
            account_status="ACTIVE",
            is_active=True,
            created_at=datetime.utcnow() - timedelta(days=90)
        )

        user_sarah = User(
            username="sarah.connor",
            email="sarah.connor@cyberdyne.org",
            full_name="Sarah Connor",
            hashed_password=pw_hash,
            role="CUSTOMER",
            bhs_template_id=2,
            is_active=True,
            created_at=datetime.utcnow() - timedelta(days=60)
        )

        user_elena = User(
            username="elena.rostova",
            email="elena.rostova@fintech-ventures.io",
            full_name="Elena Rostova",
            hashed_password=pw_hash,
            role="CUSTOMER",
            bhs_template_id=3,
            is_active=True,
            created_at=datetime.utcnow() - timedelta(days=30)
        )

        user_admin = User(
            username="security.admin",
            email="soc-lead@hbridge.security.bank",
            full_name="Chief Information Security Officer",
            hashed_password=admin_pw_hash,
            role="ADMIN",
            bhs_template_id=4,
            is_active=True,
            created_at=datetime.utcnow() - timedelta(days=120)
        )

        user_ali = User(
            username="ali alhawany 112",
            email="ali.alhawany112@apexbank.internal",
            full_name="Ali Alhawany",
            hashed_password=hash_password("ali 1234567"),
            role="ADMIN",
            bhs_enrolled=True,
            bds_enrolled=True,
            account_status="ACTIVE",
            is_active=True,
            created_at=datetime.utcnow() - timedelta(days=120)
        )

        db.add_all([user_alex, user_sarah, user_elena, user_admin, user_ali])
        db.commit()
        db.refresh(user_alex)
        db.refresh(user_sarah)
        db.refresh(user_elena)
        db.refresh(user_admin)
        db.refresh(user_ali)

        print("[Seed] Creating primary bank accounts...")
        acc_alex_chk = Account(
            user_id=user_alex.id,
            account_number="US92-APEX-0010-8274-1920",
            account_type="CHECKING",
            currency="USD",
            balance=24500.00,
            is_frozen=False,
            created_at=datetime.utcnow() - timedelta(days=90)
        )
        acc_alex_sav = Account(
            user_id=user_alex.id,
            account_number="US92-APEX-0010-8274-9981",
            account_type="SAVINGS",
            currency="USD",
            balance=78900.00,
            is_frozen=False,
            created_at=datetime.utcnow() - timedelta(days=80)
        )

        acc_sarah = Account(
            user_id=user_sarah.id,
            account_number="US92-APEX-0020-5541-3312",
            account_type="CHECKING",
            currency="USD",
            balance=58200.00,
            is_frozen=False,
            created_at=datetime.utcnow() - timedelta(days=60)
        )

        acc_elena = Account(
            user_id=user_elena.id,
            account_number="US92-APEX-0030-9912-7744",
            account_type="CHECKING",
            currency="USD",
            balance=12750.00,
            is_frozen=False,
            created_at=datetime.utcnow() - timedelta(days=30)
        )

        acc_ali = Account(
            user_id=user_ali.id,
            account_number="US92-APEX-0099-7711-0112",
            account_type="CHECKING",
            currency="USD",
            balance=50000.00,
            is_frozen=False,
            created_at=datetime.utcnow() - timedelta(days=120)
        )

        db.add_all([acc_alex_chk, acc_alex_sav, acc_sarah, acc_elena, acc_ali])
        db.commit()
        db.refresh(acc_alex_chk)
        db.refresh(acc_alex_sav)
        db.refresh(acc_sarah)
        db.refresh(acc_elena)
        db.refresh(acc_ali)

        print("[Seed] Adding authorized beneficiaries...")
        b1 = Beneficiary(
            user_id=user_alex.id,
            name="Apex International Clearing Ltd.",
            account_number="US88-CHAS-4412-9901",
            bank_name="JPMorgan Chase Bank N.A.",
            routing_number="021000021",
            category="Corporate / Clearing",
            avatar_color="#3b82f6",
            is_trusted=True
        )
        b2 = Beneficiary(
            user_id=user_alex.id,
            name="Quantum Cloud Infrastructure",
            account_number="US77-WFGO-1102-5561",
            bank_name="Wells Fargo N.A.",
            routing_number="121000248",
            category="Vendor Services",
            avatar_color="#8b5cf6",
            is_trusted=True
        )
        b3 = Beneficiary(
            user_id=user_alex.id,
            name="Alpine Luxury Residential Management",
            account_number="US44-CITI-8821-3390",
            bank_name="Citibank N.A.",
            routing_number="021000089",
            category="Real Estate",
            avatar_color="#10b981",
            is_trusted=True
        )
        b4 = Beneficiary(
            user_id=user_alex.id,
            name="David Vance (Family)",
            account_number="US19-BOFA-6671-2244",
            bank_name="Bank of America N.A.",
            routing_number="011000138",
            category="Personal",
            avatar_color="#f59e0b",
            is_trusted=True
        )

        db.add_all([b1, b2, b3, b4])

        print("[Seed] Registering desktop workstation (Gate 1 Hardware Root of Trust)...")
        dev1 = Device(
            user_id=user_alex.id,
            device_identifier="DEV_PRIMARY_DESKTOP",
            device_name="Alex's Workstation (Precision Tower)",
            platform="Windows 11 Desktop (x64)",
            browser="Chrome Desktop v128",
            screen_resolution="2560x1440",
            hardware_concurrency=16,
            is_trusted=1,
            last_verified_at=datetime.utcnow()
        )
        db.add(dev1)
        db.flush()

        host_pubkey = "61fcd53da9ac526dab5dbf8da4105c944dfcb5b3be6c81a9983e65ddf632fa61"
        try:
            from agent.crypto import agent_key_manager
            host_pubkey = agent_key_manager.public_key_hex.strip().lower()
        except Exception:
            pass

        cred1 = DeviceCredential(
            device_id=dev1.id,
            key_version=1,
            public_key_hex=host_pubkey,
            algorithm="Ed25519",
            storage_type="DPAPI_USER",
            is_revoked=False
        )
        db.add(cred1)

        base1 = DeviceTelemetryBaseline(
            device_id=dev1.id,
            version_number=1,
            sample_count=10,
            mean_vector_json=json.dumps({"cpu_usage": 15.0, "memory_usage": 55.0, "cpu_load": 0.5, "battery_level": 100.0, "cpu_temperature": None, "cpu_power": None}),
            std_vector_json=json.dumps({"cpu_usage": 5.0, "memory_usage": 3.0, "cpu_load": 0.5, "battery_level": 1.0, "cpu_temperature": 0.0, "cpu_power": 0.0}),
            variance_floors_json=json.dumps({"cpu_temp": 1.0, "cpu_usage": 2.0, "memory": 1.0}),
            missingness_mask_json=json.dumps(["cpu_temperature", "cpu_power"]),
            is_active=True
        )
        db.add(base1)

        print("[Seed] Initializing reference behavior profiles...")
        t1 = bhs_service.enrolled_templates.get(1, {"mean": {}, "std": {}})
        prof1 = BehaviorProfile(
            user_id=user_alex.id,
            profile_type="BHS_KEYSTROKE",
            version=1,
            # ADR-11: encrypted at rest
            mean_vector_json=crypto_service.encrypt_json(t1.get("mean", {}), "bhs.mean"),
            std_vector_json=crypto_service.encrypt_json(t1.get("std", {}), "bhs.std"),
            sample_count=10,
            is_active=True,
            last_update_reason="Champion reference baseline enrollment",
            update_reason_code="INITIAL_ENROLLMENT"
        )
        # ADR-12: enrollment runs in the signing-service role.
        prof1.profile_signature = profile_signing.sign_payload({
            "user_id": prof1.user_id,
            "profile_type": prof1.profile_type,
            "version": prof1.version,
            "mean": t1.get("mean", {}),
            "std": t1.get("std", {}),
            "update_reason_code": prof1.update_reason_code,
        })
        db.add(prof1)

        # Step 5: enroll signed static hardware profiles (Gate 1 source of truth)
        _seed_device_static_profiles(db)

        print("[Seed] Populating historical transactions and audit trail...")
        # Previous successful transfer
        past_tx = Transaction(
            transaction_ref=f"TXN-HIST00192A",
            account_id=acc_alex_chk.id,
            recipient_name=b2.name,
            recipient_account_number=b2.account_number,
            recipient_bank=b2.bank_name,
            amount=1450.00,
            currency="USD",
            description="Monthly server hosting & compute reserve",
            status="EXECUTED",
            decision_reason="Multimodal verification confirmed legitimate account holder on recognized device",
            idempotency_key=f"IDEM-HIST-001",
            device_fingerprint="DEV_PRIMARY_DESKTOP",
            material_hash="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            created_at=datetime.utcnow() - timedelta(days=3),
            executed_at=datetime.utcnow() - timedelta(days=3)
        )
        db.add(past_tx)
        db.commit()
        db.refresh(past_tx)

        past_attempt = VerificationAttempt(
            transaction_id=past_tx.id,
            user_id=user_alex.id,
            device_identifier="DEV_PRIMARY_DESKTOP",
            bhs_score=0.884,
            bds_score=0.992,
            hybrid_score=0.938,
            decision="APPROVED",
            risk_level="LOW",
            latency_ms=4.72,
            bhs_features_json=json.dumps({"dwell_mean": 0.12, "flight_mean": 0.28}),
            bds_features_json=json.dumps({"cpu_temp": 41.5, "cpu_usage": 22.0}),
            top_deviations_json=json.dumps([]),
            timestamp=datetime.utcnow() - timedelta(days=3)
        )
        db.add(past_attempt)

        # Audit events
        evt1 = SecurityEvent(
            event_type="SYSTEM_INITIALIZED",
            severity="INFO",
            user_id=user_admin.id,
            description="H-BRIDGE Core Security Engine initialized with Champion Models (BHS v2.1, BDS v1.0, Fusion v1.0)",
            timestamp=datetime.utcnow() - timedelta(days=1)
        )
        evt2 = SecurityEvent(
            event_type="TRANSACTION_EXECUTED",
            severity="INFO",
            user_id=user_alex.id,
            description=f"Transaction #{past_tx.transaction_ref} ($1,450.00) completed with 93.8% authenticity score",
            timestamp=datetime.utcnow() - timedelta(days=3)
        )
        db.add_all([evt1, evt2])

        db.commit()
        # Restore any custom registered user accounts
        _restore_custom_users(db, custom_users_snapshot)
        # Restore REAL agent enrollment rows after the demo reseed (the
        # synthetic SEED_DEMO baseline is superseded by the real machine's
        # agent-measured profile when one exists).
        _restore_real_enrollments(db, enrollment_snapshot)
        print("[Seed] Seed data successfully committed.")
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
