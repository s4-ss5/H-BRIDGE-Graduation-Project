"""
client.py
H-BRIDGE Windows Agent HTTP Client & Direct Upload Submitter.
Communicates strictly with allowlisted backend origin over TLS 1.3 / local test origin.
Uploads signed payload to POST /api/verification/telemetry/submit.
"""

from datetime import datetime, timezone
import json
import urllib.request
import urllib.error
from typing import Dict, Any, Optional

try:
    from .config import agent_config
    from .crypto import agent_key_manager
    from .hardware import hardware_extractor
    from .telemetry import telemetry_collector
except ImportError:
    from config import agent_config
    from crypto import agent_key_manager
    from hardware import hardware_extractor
    from telemetry import telemetry_collector

class AgentClient:
    def __init__(self, server_url: Optional[str] = None):
        self.server_url = (server_url or agent_config.trusted_backend_origin).rstrip("/")

    def get_challenge_info(self, challenge_id: str) -> Dict[str, Any]:
        url = f"{self.server_url}/api/verification/challenge/{challenge_id}"
        req = urllib.request.Request(url, headers={"Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=agent_config.request_timeout_seconds) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8")
            raise RuntimeError(f"Server returned HTTP {e.code}: {error_body}")
        except Exception as ex:
            raise RuntimeError(f"Network error querying challenge: {ex}")

    def post_json(self, path: str, body: Dict[str, Any]) -> Dict[str, Any]:
        """
        POSTs a JSON body to an allowlisted backend path (used by the agent
        enrollment / calibration flows). Raises RuntimeError with the server
        detail on HTTP errors.
        """
        url = f"{self.server_url}{path}"
        req = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json", "User-Agent": "HBRIDGE-Windows-Agent/2.5"}
        )
        try:
            with urllib.request.urlopen(req, timeout=agent_config.request_timeout_seconds) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            error_msg = e.read().decode("utf-8")
            try:
                detail = json.loads(error_msg).get("detail", error_msg)
            except Exception:
                detail = error_msg
            raise RuntimeError(f"Server returned HTTP {e.code}: {detail}")
        except Exception as ex:
            raise RuntimeError(f"Network error calling {path}: {ex}")

    def execute_and_submit_verification(
        self,
        challenge_id: str,
        nonce: Optional[str] = None,
        tx_digest: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Orchestrates complete agent verification:
        1. Resolves challenge nonce & canonical digest.
        2. Captures Gate 1 static indicators and live telemetry.
        3. Signs canonical bytes with User-Scoped DPAPI sealed Ed25519 key.
        4. Uploads payload to /api/verification/telemetry/submit.
        """
        # Resolve challenge metadata if not provided
        if not nonce or not tx_digest:
            ch_info = self.get_challenge_info(challenge_id)
            nonce = ch_info["nonce"]
            tx_digest = ch_info["tx_digest"]

        # Capture static hardware and dynamic telemetry
        static_hw = hardware_extractor.collect_all()
        telemetry, missing_sensors = telemetry_collector.collect_live_telemetry()

        now_str = datetime.now(timezone.utc).isoformat()
        device_id = agent_config.device_id

        payload = {
            "challenge_id": challenge_id,
            "nonce": nonce,
            "device_id": device_id,
            "tx_digest": tx_digest,
            "timestamp": now_str,
            "telemetry": telemetry,
            "static_hardware": {"indicators": static_hw},
            "missing_sensors": missing_sensors,
        }

        # Agent phase signature scope: the signature covers the FULL evidence
        # payload (challenge binding AND the telemetry/static hardware the
        # agent attests to - non-repudiation, not just transport binding).
        # Must match the reconstruction in
        # app/api/verification.py::submit_agent_telemetry.
        sig_data = json.dumps(
            {k: v for k, v in payload.items() if k != "signature"},
            sort_keys=True
        ).encode("utf-8")
        payload["signature"] = agent_key_manager.sign(sig_data)

        # Dispatch direct TLS POST request to allowlisted backend
        submit_url = f"{self.server_url}/api/verification/telemetry/submit"
        post_bytes = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            submit_url,
            data=post_bytes,
            headers={
                "Content-Type": "application/json",
                "User-Agent": "HBRIDGE-Windows-Agent/2.5"
            }
        )

        try:
            with urllib.request.urlopen(req, timeout=agent_config.request_timeout_seconds) as resp:
                result = json.loads(resp.read().decode("utf-8"))
                return result
        except urllib.error.HTTPError as e:
            error_msg = e.read().decode("utf-8")
            try:
                err_json = json.loads(error_msg)
                detail = err_json.get("detail", error_msg)
            except Exception:
                detail = error_msg
            if "DEVICE_NOT_ENROLLED" in str(detail):
                raise RuntimeError(
                    f"Verification rejected (HTTP {e.code}): {detail}\n"
                    "[Heal] The device key is not enrolled on the server.\n"
                    "       1) Copy the pairing command shown in the web portal.\n"
                    "       2) Run: python agent/hbridge_agent.py --enroll \"<pairing URI>\"\n"
                    "       3) Run: python agent/hbridge_agent.py --calibrate\n"
                    "       4) Retry the verification."
                )
            raise RuntimeError(f"Verification rejected (HTTP {e.code}): {detail}")
        except Exception as ex:
            raise RuntimeError(f"Network error uploading telemetry: {ex}")

agent_client = AgentClient()
