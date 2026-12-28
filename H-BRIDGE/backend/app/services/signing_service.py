"""
signing_service.py
ADR-12 Two-Key Invariant: profile and baseline signatures are produced by a
signing role that is SEPARATE from the backend application. The backend only
VERIFIES signatures - it never signs.

Prototype realization:
  - This module stands in for the separate signing service/role. Its private
    key is held OUTSIDE the repository and the database directory.
  - Custody: environment variable HBRIDGE_PROFILE_SIGNING_KEY (unencrypted PEM)
    or development key file %LOCALAPPDATA%\\HBRIDGE\\profile_signing_key.pem
    (auto-generated Ed25519 private key on first run).
  - Consumers:
      * seed_database / profile_governance_service -> call sign_payload() ONLY
        when acting in the signing-service role (enrollment, supervised update).
      * backend runtime verification -> verify_payload() only.
  - Production (spec v2.2 Part 4): the Windows agent signs static hardware
    payloads with Ed25519; the signing service signs profile changes; the
    backend ships with only the corresponding PUBLIC keys.
"""

import base64
import os
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.exceptions import InvalidSignature

KEY_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "HBRIDGE"
KEY_FILE = KEY_DIR / "profile_signing_key.pem"
ENV_KEY_NAME = "HBRIDGE_PROFILE_SIGNING_KEY"


def canonical_payload_bytes(payload: dict) -> bytes:
    """Canonical serialization: sorted keys, compact separators, UTF-8."""
    import json
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")


class SigningService:
    def __init__(self):
        self._private = None
        self.key_source = None

    def _get_private_key(self) -> Ed25519PrivateKey:
        if self._private is not None:
            return self._private

        env_pem = os.environ.get(ENV_KEY_NAME)
        if env_pem:
            from cryptography.hazmat.primitives import serialization
            self._private = serialization.load_pem_private_key(
                env_pem.encode("utf-8"), password=None)
            self.key_source = f"environment:{ENV_KEY_NAME}"
        else:
            if KEY_FILE.exists():
                self._private = Ed25519PrivateKey.from_private_bytes(
                    KEY_FILE.read_bytes().strip())
                self.key_source = f"file:{KEY_FILE}"
            else:
                key = Ed25519PrivateKey.generate()
                KEY_DIR.mkdir(parents=True, exist_ok=True)
                KEY_FILE.write_bytes(
                    key.private_bytes_raw() + b"\n")
                self._private = key
                self.key_source = f"file:{KEY_FILE} (auto-generated)"
                print(f"[Signing ADR-12] Signing-service private key generated at {KEY_FILE}")
                print("[Signing ADR-12] WARNING: set HBRIDGE_PROFILE_SIGNING_KEY in "
                      "production; deleting this file invalidates existing signatures.")
        return self._private

    def get_public_key(self):
        return self._get_private_key().public_key()

    # ------------------------------------------------------------------ sign
    def sign_payload(self, payload: dict) -> str:
        """Signing-service role only. Returns base64 Ed25519 signature."""
        sig = self._get_private_key().sign(canonical_payload_bytes(payload))
        return base64.b64encode(sig).decode("ascii")

    # ---------------------------------------------------------------- verify
    def verify_payload(self, payload: dict, signature_b64) -> bool:
        """Backend-side verification (public key only). Never raises."""
        if not signature_b64:
            return False
        try:
            sig = base64.b64decode(str(signature_b64), validate=True)
            self.get_public_key().verify(sig, canonical_payload_bytes(payload))
            return True
        except (InvalidSignature, ValueError, TypeError):
            return False


signing_service = SigningService()
