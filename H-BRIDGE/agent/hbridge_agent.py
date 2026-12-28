"""
hbridge_agent.py
H-BRIDGE On-Demand Windows Endpoint Agent.
"""

import argparse
import json
import math
import os
import socket
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

# Ensure package import
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

# Console-safe reporting: Windows consoles may use legacy codepages (cp1252,
# cp1256, ...) that cannot encode the agent's status glyphs. Reconfigure to
# UTF-8 with a loss-safe fallback so a report line can NEVER crash the agent
# after its security work is already done.
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from config import agent_config
from crypto import agent_key_manager
from hardware import hardware_extractor
from protocol import protocol_parser
from client import agent_client

def load_or_create_private_key(path=None):
    if path and Path(path).exists():
        data = Path(path).read_bytes()
        if len(data) == 32:
            return Ed25519PrivateKey.from_private_bytes(data)
        from cryptography.hazmat.primitives import serialization
        try:
            return serialization.load_pem_private_key(data, password=None)
        except Exception:
            return Ed25519PrivateKey.from_private_bytes(data[:32])
    key = Ed25519PrivateKey.generate()
    if path:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        from cryptography.hazmat.primitives import serialization
        pem = key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        )
        p.write_bytes(pem)
    return key

def public_key_hex(key) -> str:
    return key.public_key().public_bytes_raw().hex()

def sign_payload_hex(payload: dict, key) -> str:
    data = json.dumps(payload, sort_keys=True).encode("utf-8")
    return key.sign(data).hex()

def collect_telemetry():
    from telemetry import telemetry_collector
    t, m = telemetry_collector.collect_live_telemetry()
    return {"telemetry": t, "missing_sensors": m}

def build_submission(bundle, device_id, key=None, telemetry_result=None, static_result=None):
    challenge_id = bundle.get("challenge_id")
    nonce = bundle.get("nonce")
    tx_digest = bundle.get("tx_digest")
    ts = datetime.now(timezone.utc).isoformat()

    if key is None:
        key = load_or_create_private_key()

    telemetry_data = (telemetry_result.get("telemetry") if isinstance(telemetry_result, dict) and "telemetry" in telemetry_result else telemetry_result) or {}
    missing_sensors = (telemetry_result.get("missing_sensors") if isinstance(telemetry_result, dict) else []) or []

    payload = {
        "challenge_id": challenge_id,
        "nonce": nonce,
        "device_id": device_id,
        "tx_digest": tx_digest,
        "timestamp": ts,
        "telemetry": telemetry_data,
        "static_hardware": static_result or {},
        "missing_sensors": missing_sensors,
    }

    # Agent phase signature scope: the signature covers the FULL evidence
    # payload (challenge binding AND the attested telemetry/static hardware).
    # Must match the reconstruction in
    # app/api/verification.py::submit_agent_telemetry.
    sig_data = json.dumps(payload, sort_keys=True).encode("utf-8")
    payload["signature"] = key.sign(sig_data).hex()
    return payload

def enroll_device(uri_or_token: str, force: bool = False) -> dict:
    """
    Enrolls THIS machine as a verified endpoint (real agent enrollment):
      1. Parses the pairing URI (or uses the raw nonce + configured device id).
      2. Extracts the REAL static hardware indicators (never fabricated).
      3. Signs the proof-of-possession message with the DPAPI-sealed key.
      4. POSTs to /api/enrollment/device-pairing/complete.
    """
    raw = (uri_or_token or "").strip()
    if raw.lower().startswith("hbridge-agent://enroll"):
        token, device_id = protocol_parser.parse_enroll_pair(raw)
    else:
        token = raw
        device_id = agent_config.device_id
    if not token:
        raise ValueError("A pairing token or 'hbridge-agent://enroll?...' URI is required")

    print(f"[+] Pairing device '{device_id}' (real static hardware, proof-of-possession)...")
    indicators, status_report = hardware_extractor.collect_with_status()
    for name, state in status_report.items():
        mark = "[MEASURED]  " if state == "MEASURED" else "[UNMEASURED]"
        val = indicators.get(name)
        shown = json.dumps(val) if isinstance(val, list) else val
        print(f"    {mark} {name:22}: {shown}")
    unmeasured = [k for k, s in status_report.items() if s != "MEASURED"]
    if unmeasured and not force:
        print("[!] Some indicators could not be measured on this machine (fail-closed).")
        print("    Re-run with --force to enroll with AGENT_UNMEASURED sentinels recorded honestly.")
        raise SystemExit(2)

    proof = {
        "device_identifier": device_id,
        "nonce": token,
        "public_key_hex": agent_key_manager.public_key_hex,
    }
    signature = agent_key_manager.sign(json.dumps(proof, sort_keys=True).encode("utf-8"))
    body = {
        "device_identifier": device_id,
        "device_name": socket.gethostname(),
        "nonce": token,
        "public_key_hex": agent_key_manager.public_key_hex,
        "signature": signature,
        "static_hardware": {"indicators": indicators},
        "storage_type": "DPAPI_USER",
    }
    result = agent_client.post_json("/api/enrollment/device-pairing/complete", body)
    print(f"[OK] Pairing complete: key_version={result.get('key_version')} "
          f"bds_enrolled={result.get('bds_enrolled')} account_status={result.get('account_status')}")
    print("[i]  Next step: calibrate the dynamic telemetry baseline:")
    print("         python agent/hbridge_agent.py --calibrate")
    return result


def calibrate_device(device_id: str = None, samples: int = 10) -> dict:
    """
    Samples live telemetry N times, computes the honest mean/std baseline
    (variance floors keep a quiet machine from producing zero-width
    distributions), and posts it with agent proof-of-possession (single-use
    nonce, no browser JWT needed).
    """
    from telemetry import telemetry_collector
    device_id = device_id or agent_config.device_id
    print(f"[+] Calibrating dynamic telemetry baseline for '{device_id}' ({samples} samples)...")
    collected = []
    last_missing = []
    for i in range(samples):
        t, missing = telemetry_collector.collect_live_telemetry()
        collected.append(t)
        last_missing = missing
        print(f"    sample {i + 1:>2}/{samples}: cpu={t.get('cpu_usage')}% mem={t.get('memory_usage')}% load={t.get('cpu_load')}")
        if i < samples - 1:
            time.sleep(1.0)

    keys = sorted({k for v in collected for k, val in v.items()
                   if isinstance(val, (int, float)) and val is not None})
    floors = {"cpu_temperature": 1.0, "cpu_usage": 2.0, "cpu_load": 0.5,
              "memory_usage": 1.0, "battery_level": 1.0, "cpu_power": 1.5}
    mean_vec, std_vec = {}, {}
    for k in keys:
        vals = [float(v[k]) for v in collected if v.get(k) is not None]
        if not vals:
            continue
        mu = sum(vals) / len(vals)
        sigma = math.sqrt(sum((x - mu) ** 2 for x in vals) / len(vals))
        mean_vec[k] = round(mu, 4)
        std_vec[k] = round(max(sigma, floors.get(k, 0.5)), 4)

    agent_nonce = uuid.uuid4().hex
    proof = json.dumps({"device_identifier": device_id, "agent_nonce": agent_nonce},
                       sort_keys=True).encode("utf-8")
    body = {
        "device_identifier": device_id,
        "mean_vector": mean_vec,
        "std_vector": std_vec,
        "sample_count": len(collected),
        "missingness_mask": sorted(set(last_missing)),
        "agent_nonce": agent_nonce,
        "agent_signature": agent_key_manager.sign(proof),
    }
    result = agent_client.post_json("/api/enrollment/telemetry-baseline", body)
    print(f"[OK] Baseline enrolled: bds_enrolled={result.get('bds_enrolled')} "
          f"account_status={result.get('account_status')}")
    return result


def register_windows_protocol():
    """Registers the hbridge-agent:// custom URI scheme in Windows Registry (HKCU)."""
    if sys.platform != "win32":
        print("[!] Protocol registration is only supported on Windows.")
        return False
    try:
        import winreg
        python_exe = sys.executable
        script_path = os.path.abspath(__file__)
        command = f'"{python_exe}" "{script_path}" "%1"'

        key_path = r"Software\Classes\hbridge-agent"
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            winreg.SetValue(key, "", winreg.REG_SZ, "URL:H-BRIDGE Agent Protocol")
            winreg.SetValueEx(key, "URL Protocol", 0, winreg.REG_SZ, "")
            with winreg.CreateKey(key, r"shell\open\command") as cmd_key:
                winreg.SetValue(cmd_key, "", winreg.REG_SZ, command)

        print("[✓] Custom protocol 'hbridge-agent://' registered successfully in HKCU.")
        return True
    except Exception as e:
        print(f"[!] Failed to register protocol: {e}")
        return False

def show_info():
    print(r"""
================================================================================
  H-BRIDGE Windows Agent v2.5 — Cryptographic Device Binding
================================================================================
    """)
    print(f"Device Identifier:    {agent_config.device_id}")
    print(f"Ed25519 Public Key:   {agent_key_manager.public_key_hex}")
    print(f"Allowlisted Origin:   {agent_config.trusted_backend_origin}")
    print("\nStatic Hardware Baseline Indicators:")
    hw = hardware_extractor.collect_all()
    for k, v in hw.items():
        print(f"  {k:22}: {v}")
    print("=" * 80)

def main():
    if len(sys.argv) > 1 and sys.argv[1].startswith("hbridge-agent://"):
        raw_uri = sys.argv[1]
        try:
            if raw_uri.lower().startswith("hbridge-agent://enroll"):
                enroll_device(raw_uri)
                sys.exit(0)
            challenge_id = protocol_parser.parse_verify_uri(raw_uri)
            print(f"[+] Invoked via URI handler. Challenge ID: {challenge_id}")
            result = agent_client.execute_and_submit_verification(challenge_id)
            print(f"[✓] Verification completed. Decision: {result.get('decision')} (Gate 1: {result.get('gate1_outcome')})")
            if result.get("reason"):
                print(f"[i] Engine reason: {result.get('reason')}")
            if result.get("decision") == "STEP_UP_REQUIRED" and result.get("otp_hint"):
                print(f"[i] Step-up OTP (simulated security email): {result.get('otp_hint')}")
                print("    Enter this code in the web portal to authorize the transfer.")
            sys.exit(0)
        except ValueError as ve:
            print(f"[🚨] Security Error: {ve}")
            sys.exit(101)
        except Exception as ex:
            print(f"[!] Verification failed: {ex}")
            sys.exit(1)

    parser = argparse.ArgumentParser(description="H-BRIDGE On-Demand Windows Endpoint Agent")
    parser.add_argument("--challenge", type=str, help="Single-use challenge token UUID")
    parser.add_argument("--info", action="store_true", help="Display device identity and hardware indicators")
    parser.add_argument("--register-protocol", action="store_true", help="Register hbridge-agent:// URI handler in Windows Registry")
    parser.add_argument("--enroll", type=str, metavar="URI_OR_TOKEN",
                        help="Enroll THIS machine with the pairing URI/nonce from the web portal")
    parser.add_argument("--calibrate", action="store_true",
                        help="Capture live telemetry samples and enroll the dynamic baseline")
    parser.add_argument("--samples", type=int, default=10, help="Telemetry sample count for --calibrate (default 10)")
    parser.add_argument("--device", type=str, default=None, help="Device identifier override for --calibrate")
    parser.add_argument("--force", action="store_true",
                        help="Enroll even when some indicators are UNMEASURED (honest sentinels kept)")
    parser.add_argument("uri", nargs="?", help="Optional URI argument")

    args = parser.parse_args()

    if args.register_protocol:
        register_windows_protocol()
        return

    if args.enroll:
        try:
            enroll_device(args.enroll, force=args.force)
        except SystemExit:
            raise
        except Exception as e:
            print(f"[!] Enrollment failed: {e}")
            sys.exit(1)
        return

    if args.calibrate:
        try:
            calibrate_device(args.device, samples=max(3, min(args.samples, 60)))
        except Exception as e:
            print(f"[!] Calibration failed: {e}")
            sys.exit(1)
        return

    if args.info:
        show_info()
        return

    challenge_to_run = args.challenge
    if not challenge_to_run and args.uri:
        try:
            challenge_to_run = protocol_parser.parse_verify_uri(args.uri)
        except ValueError as ve:
            print(f"[🚨] Security Error: {ve}")
            sys.exit(101)

    if challenge_to_run:
        try:
            print(f"[+] Submitting telemetry for challenge {challenge_to_run} ...")
            result = agent_client.execute_and_submit_verification(challenge_to_run)
            print(f"[✓] Success: Decision = {result.get('decision')} | Gate 1 = {result.get('gate1_outcome')}")
            sys.exit(0)
        except Exception as e:
            print(f"[!] Verification failed: {e}")
            sys.exit(1)

    parser.print_help()

if __name__ == "__main__":
    main()
