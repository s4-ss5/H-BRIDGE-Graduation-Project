"""
backend/agent/hbridge_agent.py
Forwarding stub to canonical agent implementation in agent/hbridge_agent.py
"""
import importlib.util
import os
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
AGENT_DIR = ROOT_DIR / "agent"
CANONICAL_PATH = AGENT_DIR / "hbridge_agent.py"

if str(AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AGENT_DIR))

spec = importlib.util.spec_from_file_location("canonical_agent", str(CANONICAL_PATH))
_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(_mod)

load_or_create_private_key = _mod.load_or_create_private_key
public_key_hex = _mod.public_key_hex
sign_payload_hex = _mod.sign_payload_hex
collect_telemetry = _mod.collect_telemetry
build_submission = _mod.build_submission
register_windows_protocol = _mod.register_windows_protocol
show_info = _mod.show_info
main = _mod.main
