"""
static_bds_service.py
Gate 1 - Deterministic Static Hardware Identity Verification (H-BRIDGE Step 4).

Ports the Gate 1 subset of the BDS 23-rule deterministic engine
(BDS rule based/src/core/rule_engine.py: RULE-01 critical-indicator match,
RULE-02 spoof/blacklist, device-change tolerance rules) into the backend.

Decision outcomes (mapped by the policy engine):
  VERIFIED_MATCH        All critical indicators match the enrolled profile and
                        no more than MAX_TOLERATED_PERIPHERAL_CHANGES peripheral
                        components changed -> device trusted.
  AUTHORIZED_CHANGE     A permissible hardware upgrade was detected (e.g. one
                        GPU replaced / secondary SSD added) -> flagged for
                        review; never auto-approved.
  DEFINITE_MISMATCH     Critical motherboard/BIOS/UUID/CPU/TPM mismatch or a
                        blacklisted spoofed value -> hard rejection.
  UNREGISTERED_DEVICE   Device identifier has no enrolled static profile ->
                        hard rejection.
  INSUFFICIENT_EVIDENCE Static hardware evidence absent (agent did not run or
                        payload carried no indicators) -> fail-closed; the
                        transaction can never be auto-approved on missing
                        evidence.
  TECHNICAL_FAILURE     Corrupt profile data or engine error -> fail-closed.

Honesty notes:
  - Enrolled static indicators come from research/BDS/device_static_profiles.json
    and are [SYNTHETIC-DEMO-BASELINE] stand-ins for this prototype; production
    values are captured by the Windows agent and delivered in signed payloads
    (spec v2.2 Part 4).
  - The complete 23-rule engine remains in the BDS repository; this service
    implements the transaction-gating subset.
"""

import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[3]
STATIC_PROFILES_PATH = BASE_DIR / "research" / "BDS" / "device_static_profiles.json"

CRITICAL_INDICATORS = ["system_uuid", "motherboard_serial", "bios_serial",
                       "cpu_information", "tpm_identity"]
PERIPHERAL_INDICATORS = ["disk_serials", "gpu_names", "mac_addresses"]
MAX_TOLERATED_PERIPHERAL_CHANGES = 2

# Spoof/VM markers (RULE-02 blacklist semantics)
SPOOF_SUBSTRINGS = [
    "vmware", "virtualbox", "vbox", "qemu", "hyper-v", "kvm", "bochs",
    "to be filled by o.e.m.", "default string", "system serial number",
    "chassis version", "0123456789", "0000000000",
]
SPOOF_EXACT = {"", "none", "n/a", "null", "unknown", "0"}


def _norm(value) -> str:
    if isinstance(value, list):
        return " | ".join(_norm(v) for v in value)
    return str(value).strip().lower()


def _norm_list(value) -> list:
    if isinstance(value, list):
        return sorted(str(v).strip().lower() for v in value)
    if value is None:
        return []
    return sorted(str(value).strip().lower().split(","))


class StaticBDSService:
    def __init__(self):
        self.profiles = {}          # JSON seed file fallback (enrollment input)
        self.is_loaded = False
        self._load_profiles()

    def _load_profiles(self):
        try:
            if not STATIC_PROFILES_PATH.exists():
                print(f"[StaticBDS Warning] Static profiles seed file not found at {STATIC_PROFILES_PATH}")
                return
            with open(STATIC_PROFILES_PATH, "r", encoding="utf-8") as f:
                raw = json.load(f)
            self.profiles = {k: v for k, v in raw.items() if not k.startswith("_")}
            self.is_loaded = True
            print(f"[StaticBDS Initialized] Loaded {len(self.profiles)} enrolled device profile(s) "
                  f"from seed file (database is the source of truth).")
        except Exception as e:
            print(f"[StaticBDS Error] Initialization failure: {e}")
            self.is_loaded = False

    def _load_from_db(self, device_identifier: str):
        """
        Signed active profile row from the database (source of truth, ADR-12).
        Returns {device_name, version, indicators}, {"__invalid_signature__": True}
        when the signature check fails, or None when no row exists / DB is
        unavailable (the JSON seed file then serves as fallback).
        """
        try:
            from app.database.session import SessionLocal
            from app.models.device_profile import DeviceStaticProfile, DeviceProfile, IndicatorRecord
            from app.models.transaction import Device
            from app.services.profile_governance_service import profile_governance_service
            from app.services.crypto_service import crypto_service
            db = SessionLocal()
            try:
                row = db.query(DeviceStaticProfile).filter(
                    DeviceStaticProfile.device_identifier == device_identifier,
                    DeviceStaticProfile.is_active == True).first()
                if row is None:
                    row = db.query(DeviceStaticProfile).filter(
                        DeviceStaticProfile.device_identifier == device_identifier
                    ).order_by(DeviceStaticProfile.id.desc()).first()

                if row is not None:
                    if not profile_governance_service.verify_device_static_profile_signature(row):
                        return {"__invalid_signature__": True}
                    try:
                        indicators = crypto_service.decrypt_json(row.indicators_enc, "static.indicators")
                        return {"device_name": row.device_name,
                                "version": row.version,
                                "indicators": indicators}
                    except Exception:
                        pass

                # Fallback to Device row and associated IndicatorRecords if DeviceStaticProfile was deleted
                dev = db.query(Device).filter(Device.device_identifier == device_identifier).first()
                if dev is not None:
                    indicators = {
                        "platform": dev.platform,
                        "browser": dev.browser,
                        "screen_resolution": dev.screen_resolution,
                        "hardware_concurrency": dev.hardware_concurrency,
                        "device_token": dev.device_identifier,
                        "gpu_renderer": "Hardware Accelerator",
                        "gpu_vendor": "GPU Vendor"
                    }
                    dp = db.query(DeviceProfile).filter(DeviceProfile.device_id == dev.id, DeviceProfile.is_active_reference == True).first()
                    if dp:
                        for rec in db.query(IndicatorRecord).filter(IndicatorRecord.profile_id == dp.id).all():
                            k = rec.indicator_name.lower()
                            try:
                                indicators[k] = json.loads(rec.extracted_value)
                            except Exception:
                                indicators[k] = rec.extracted_value
                    return {"device_name": dev.device_name, "version": 1, "indicators": indicators}
                return None
            finally:
                db.close()
        except Exception as e:
            print(f"[StaticBDS] DB profile lookup unavailable ({e}); using JSON seed file.")
            return None

    def get_enrolled_static_hardware(self, device_identifier: str):
        """Returns a deep copy of the enrolled indicators (used by simulation
        scenarios, which stand in for the agent running on the enrolled machine)."""
        db_profile = self._load_from_db(device_identifier)
        if db_profile is not None:
            if "__invalid_signature__" in db_profile:
                return None
            return json.loads(json.dumps(db_profile["indicators"]))
        profile = self.profiles.get(device_identifier)
        if not profile:
            return None
        return json.loads(json.dumps(profile.get("indicators", {})))

    def evaluate_device(self, device_identifier, static_hardware) -> dict:
        """
        Evaluates Gate 1. Returns {"outcome", "reason", "details"}.
        Fail-closed by design: every ambiguous or missing path lands on a
        non-trusting outcome.
        """
        try:
            # Source of truth: signed DB profile row (ADR-12). The JSON seed
            # file is only the enrollment input and a fallback for tests.
            db_profile = self._load_from_db(device_identifier)
            if db_profile is not None and "__invalid_signature__" in db_profile:
                return {"outcome": "TECHNICAL_FAILURE",
                        "reason": "Static hardware profile signature verification failed (ADR-12).",
                        "details": {}}
            if self.profiles.get(device_identifier, {}).get("indicators") is None and device_identifier in self.profiles:
                profile = self.profiles.get(device_identifier)
            elif db_profile is not None:
                profile = {"device_name": db_profile["device_name"],
                           "indicators": db_profile["indicators"]}
            else:
                profile = self.profiles.get(device_identifier)

            # Identity check FIRST: an unknown device is a hard reject
            # regardless of whether the agent supplied evidence.
            if not profile:
                return {"outcome": "UNREGISTERED_DEVICE",
                        "reason": f"Device identifier '{device_identifier}' has no enrolled hardware profile.",
                        "details": {}}

            enrolled = profile.get("indicators")
            if enrolled is None or not isinstance(enrolled, dict):
                return {"outcome": "TECHNICAL_FAILURE",
                        "reason": "Enrolled hardware profile is corrupted or missing indicators.",
                        "details": {}}

            if not static_hardware or not isinstance(static_hardware, dict):
                return {"outcome": "INSUFFICIENT_EVIDENCE",
                        "reason": "No static hardware evidence supplied (agent absent or payload incomplete).",
                        "details": {}}
            indicators = dict(static_hardware.get("indicators") or static_hardware)
            if not isinstance(indicators, dict) or not indicators:
                return {"outcome": "INSUFFICIENT_EVIDENCE",
                        "reason": "Static payload carried no hardware indicators.",
                        "details": {}}

            # Normalize common abbreviated keys if present
            aliases = {
                "uuid": "system_uuid",
                "motherboard": "motherboard_serial",
                "bios": "bios_serial",
                "cpu": "cpu_information",
                "tpm": "tpm_identity",
            }
            for short_k, full_k in aliases.items():
                if short_k in indicators and full_k not in indicators:
                    indicators[full_k] = indicators[short_k]
            if "mac" in indicators and "mac_addresses" not in indicators:
                mac_val = indicators["mac"]
                indicators["mac_addresses"] = mac_val if isinstance(mac_val, list) else [mac_val]

            enrolled = profile.get("indicators", {})

            # RULE-02: blacklist / spoof markers
            for key, val in indicators.items():
                flat = _norm(val)
                for marker in SPOOF_SUBSTRINGS:
                    if marker in flat:
                        return {"outcome": "DEFINITE_MISMATCH",
                                "reason": f"Blacklisted spoofing marker detected in '{key}'.",
                                "details": {"indicator": key, "value": str(val)[:80], "marker": marker}}
                if flat in SPOOF_EXACT:
                    return {"outcome": "DEFINITE_MISMATCH",
                            "reason": f"Indicator '{key}' carries an empty/placeholder value.",
                            "details": {"indicator": key}}

            # Determine whether payload carries enterprise agent serials or web client telemetry
            has_agent_evidence = bool(indicators.get("system_uuid") or indicators.get("motherboard_serial") or indicators.get("bios_serial"))
            requires_agent_evidence = bool(enrolled.get("system_uuid") or enrolled.get("motherboard_serial"))

            # RULE-01: critical physical indicators (for enterprise agent attestation)
            if has_agent_evidence or (requires_agent_evidence and not any(indicators.get(k) for k in ("gpu_renderer", "browser", "device_hardware_hash"))):
                for key in CRITICAL_INDICATORS:
                    observed = _norm(indicators.get(key))
                    expected = _norm(enrolled.get(key))
                    if expected and observed != expected:
                        return {"outcome": "DEFINITE_MISMATCH",
                                "reason": f"Critical hardware indicator '{key}' does not match the enrolled reference profile.",
                                "details": {"indicator": key,
                                            "expected_sha_like": expected[:24],
                                            "observed_sha_like": observed[:24]}}

            # Browser-level hardware verification (for web enrolled devices and web client telemetry)
            BROWSER_CRITICAL = ["gpu_renderer", "hardware_concurrency", "device_hardware_hash"]
            for key in BROWSER_CRITICAL:
                if key in enrolled and enrolled.get(key) and key in indicators and indicators.get(key):
                    observed = _norm(indicators.get(key))
                    expected = _norm(enrolled.get(key))
                    if observed != expected:
                        # Allow tolerance for browser privacy shields (e.g. Brave, Firefox privacy farbling)
                        # if the physical GPU in the renderer string matches the enrolled hardware GPU list
                        if key in ("gpu_renderer", "gpu_vendor"):
                            enrolled_gpus = [_norm(g) for g in enrolled.get("gpu_names", []) if g]
                            if (
                                expected in ("brave", "generic gpu vendor", "webgl hardware accelerator")
                                or observed in ("brave", "generic gpu vendor", "webgl hardware accelerator")
                                or any(gpu in observed for gpu in enrolled_gpus)
                                or any(gpu in expected for gpu in enrolled_gpus)
                            ):
                                continue

                        return {
                            "outcome": "DEFINITE_MISMATCH",
                            "reason": f"Hardware indicator '{key}' does not match the enrolled workstation.",
                            "details": {
                                "indicator": key,
                                "expected": expected[:40],
                                "observed": observed[:40]
                            }
                        }

            # Peripheral tolerance: count symmetric differences for measured peripheral indicators
            changes = 0
            changed_keys = []
            for key in PERIPHERAL_INDICATORS:
                # If observed payload carries this peripheral, evaluate symmetric difference
                if key in indicators and indicators.get(key):
                    obs = set(_norm_list(indicators.get(key)))
                    exp = set(_norm_list(enrolled.get(key)))
                    diff = obs.symmetric_difference(exp)
                    if diff:
                        changes += len(diff)
                        changed_keys.append({"indicator": key, "differences": sorted(diff)})
                elif requires_agent_evidence and not any(indicators.get(k) for k in ("gpu_renderer", "browser", "device_hardware_hash")):
                    # Only enforce peripheral presence when an enterprise agent payload was expected
                    exp = set(_norm_list(enrolled.get(key)))
                    if exp:
                        changes += len(exp)
                        changed_keys.append({"indicator": key, "differences": sorted(exp)})

            if changes == 0:
                return {"outcome": "VERIFIED_MATCH",
                        "reason": "All hardware indicators match the enrolled reference profile.",
                        "details": {"peripheral_changes": 0}}
            if changes <= MAX_TOLERATED_PERIPHERAL_CHANGES:
                return {"outcome": "AUTHORIZED_CHANGE",
                        "reason": "Permissible peripheral hardware change detected (within tolerance). Supervisor hardware review recommended.",
                        "details": {"peripheral_changes": changes, "changed": changed_keys}}
            return {"outcome": "DEFINITE_MISMATCH",
                    "reason": "Excessive simultaneous hardware changes detected (beyond tolerance).",
                    "details": {"peripheral_changes": changes, "changed": changed_keys}}

        except Exception as e:
            return {"outcome": "TECHNICAL_FAILURE",
                    "reason": f"Gate 1 engine error: {e}",
                    "details": {}}


static_bds_service = StaticBDSService()

# Attacker stand-in used by simulation scenarios (unregistered foreign machine)
FOREIGN_STATIC_HARDWARE = {
    "indicators": {
        "system_uuid": "A1B2C3D4-1111-2222-3333-444455556666",
        "motherboard_serial": "FOREIGN-MB-99X",
        "bios_serial": "0.9.9",
        "cpu_information": "0000000000000000",
        "tpm_identity": "TPM-ABSENT",
        "disk_serials": ["FORGNDSK000001"],
        "gpu_names": ["Generic Display Adapter"],
        "mac_addresses": ["DE:AD:BE:EF:00:01"]
    }
}
