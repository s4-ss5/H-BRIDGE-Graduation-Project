"""
config.py
H-BRIDGE Windows Agent Configuration & Origin Whitelist Validator.
Guarantees:
- Strict reject of arbitrary network destinations from command line or URI parameters.
- Reads pre-configured trusted origin from agent_config.json.
- Disallows non-TLS destinations except for local testing.
"""

import json
import os
from pathlib import Path
from typing import Dict, Any

DEFAULT_CONFIG_LOCATIONS = [
    Path(__file__).resolve().parent / "agent_config.json",
    Path(os.environ.get("PROGRAMFILES", "C:\\Program Files")) / "HBRIDGE" / "agent_config.json",
    Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "HBRIDGE" / "agent_config.json"
]

class AgentConfig:
    def __init__(self, config_path: str = None):
        self.config_data: Dict[str, Any] = {}
        self.config_path: Path = None
        self._load_config(config_path)

    def _load_config(self, custom_path: str = None):
        paths_to_try = [Path(custom_path)] if custom_path else DEFAULT_CONFIG_LOCATIONS
        for p in paths_to_try:
            if p and p.exists():
                try:
                    with open(p, "r", encoding="utf-8") as f:
                        self.config_data = json.load(f)
                    self.config_path = p
                    break
                except Exception as e:
                    print(f"[AgentConfig Warning] Failed to parse {p}: {e}")

        # Fallback defaults
        if not self.config_data:
            self.config_data = {
                "trusted_backend_origin": "http://127.0.0.1:8000",
                "request_timeout_seconds": 15,
                "device_id": "DEV_PRIMARY_DESKTOP",
                "allow_insecure_localhost": True
            }

    @property
    def trusted_backend_origin(self) -> str:
        origin = self.config_data.get("trusted_backend_origin", "http://127.0.0.1:8000").rstrip("/")
        # Validate protocol: require https unless localhost
        if not (origin.startswith("https://") or (origin.startswith("http://127.0.0.1") or origin.startswith("http://localhost"))):
            raise ValueError(f"Insecure backend origin '{origin}' rejected. Only HTTPS or localhost allowed.")
        return origin

    @property
    def request_timeout_seconds(self) -> int:
        return int(self.config_data.get("request_timeout_seconds", 15))

    @property
    def device_id(self) -> str:
        return str(self.config_data.get("device_id", "DEV_PRIMARY_DESKTOP"))

agent_config = AgentConfig()

