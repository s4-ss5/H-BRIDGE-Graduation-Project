"""
crypto_service.py
ADR-11: Field-level encryption at rest for sensitive database columns.

Scope (spec v2.3 errata B2 - "at minimum"):
  - Account balances          -> accounts.balance_enc
  - Biometric templates       -> behavior_profiles.mean_vector_json / std_vector_json
  - Static hardware profiles  -> device_static_profiles.indicators_enc

Key custody:
  - Preferred: environment variable HBRIDGE_FIELD_KEY (urlsafe base64 Fernet key,
    or any passphrase - it is derived to a key via SHA-256).
  - Development fallback: auto-generated key file at
    %LOCALAPPDATA%\\HBRIDGE\\field_key.bin (outside the repository and the
    database directory; never committed to version control).
  - Production (spec): OS keystore / SQLCipher for SQLite; pgcrypto + full-disk
    encryption for PostgreSQL.

Honesty notes:
  - This is application-level field encryption on SQLite for the prototype.
  - Legacy plaintext values (rows written before ADR-11) are detected on read,
    logged as a security warning, and transparently re-encrypted on next write.
"""

import base64
import hashlib
import json
import os
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

KEY_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "HBRIDGE"
KEY_FILE = KEY_DIR / "field_key.bin"
ENV_KEY_NAME = "HBRIDGE_FIELD_KEY"


class CryptoService:
    def __init__(self):
        self._fernet = None
        self.key_source = None

    def _get_fernet(self) -> Fernet:
        if self._fernet is not None:
            return self._fernet

        env_key = os.environ.get(ENV_KEY_NAME)
        if env_key:
            try:
                key = base64.urlsafe_b64decode(env_key.encode("ascii"))
                Fernet(key)  # validates length
            except Exception:
                # Not a raw Fernet key - derive one deterministically.
                digest = hashlib.sha256(env_key.encode("utf-8")).digest()
                key = base64.urlsafe_b64encode(digest)
            self.key_source = f"environment:{ENV_KEY_NAME}"
        else:
            if KEY_FILE.exists():
                key = KEY_FILE.read_bytes().strip()
                self.key_source = f"file:{KEY_FILE}"
            else:
                key = Fernet.generate_key()
                KEY_DIR.mkdir(parents=True, exist_ok=True)
                KEY_FILE.write_bytes(key)
                self.key_source = f"file:{KEY_FILE} (auto-generated)"
                print(f"[Crypto ADR-11] Development field key generated at {KEY_FILE}")
                print("[Crypto ADR-11] WARNING: set HBRIDGE_FIELD_KEY in production; "
                      "deleting this file makes existing encrypted rows unreadable.")
        try:
            self._fernet = Fernet(key)
        except Exception as e:
            raise RuntimeError(f"Field encryption key invalid ({self.key_source}): {e}")
        return self._fernet

    # ------------------------------------------------------------------ JSON
    def encrypt_json(self, obj, field_name: str = "") -> str:
        payload = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return self._get_fernet().encrypt(payload).decode("ascii")

    def decrypt_json(self, token, field_name: str = ""):
        if token is None or token == "":
            return None
        try:
            raw = self._get_fernet().decrypt(token.encode("ascii"))
            return json.loads(raw.decode("utf-8"))
        except (InvalidToken, ValueError, UnicodeEncodeError):
            pass
        # Legacy plaintext detection (ADR-11 migration path): log loudly,
        # return the value, and let the next write re-encrypt it.
        try:
            value = json.loads(token)
        except Exception as e:
            raise ValueError(
                f"Field '{field_name}' is neither a valid encrypted token nor "
                f"readable plaintext (wrong key?): {e}")
        print(f"[Crypto ADR-11] WARNING: legacy PLAINTEXT detected in '{field_name}' "
              "- it will be re-encrypted on the next write.")
        return value

    # ----------------------------------------------------------------- float
    def encrypt_float(self, value: float, field_name: str = "") -> str:
        return self.encrypt_json(float(value), field_name)

    def decrypt_float(self, token, field_name: str = "") -> float:
        value = self.decrypt_json(token, field_name)
        return float(value)


crypto_service = CryptoService()
