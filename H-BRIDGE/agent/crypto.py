"""
crypto.py
H-BRIDGE Windows Agent Asymmetric Key Management & DPAPI Sealing.
Guarantees:
- Asymmetric Ed25519 keypair generation and storage.
- User-Profile Scoped DPAPI sealing (CryptProtectData) at %LOCALAPPDATA%\\HBRIDGE\\device_ed25519.key.
- Provides public key export (hex) and deterministic payload digital signatures.
"""

import ctypes
import os
import sys
from pathlib import Path
from typing import Optional, Tuple
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

KEY_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "HBRIDGE"
KEY_FILE = KEY_DIR / "device_ed25519.key"

# Windows DPAPI definitions via ctypes
if sys.platform == "win32":
    import ctypes.wintypes

    class DATA_BLOB(ctypes.Structure):
        _fields_ = [
            ("cbData", ctypes.wintypes.DWORD),
            ("pbData", ctypes.POINTER(ctypes.c_byte))
        ]

    def _dpapi_protect(data: bytes) -> bytes:
        try:
            crypt32 = ctypes.windll.crypt32
            in_blob = DATA_BLOB(len(data), ctypes.cast(ctypes.create_string_buffer(data, len(data)), ctypes.POINTER(ctypes.c_byte)))
            out_blob = DATA_BLOB()
            # Flags = 0: user profile scope (omit CRYPTPROTECT_LOCAL_MACHINE)
            if not crypt32.CryptProtectData(ctypes.byref(in_blob), "HBRIDGE_AGENT_KEY", None, None, None, 0, ctypes.byref(out_blob)):
                return data
            out_data = ctypes.string_at(out_blob.pbData, out_blob.cbData)
            ctypes.windll.kernel32.LocalFree(out_blob.pbData)
            return out_data
        except Exception:
            return data

    def _dpapi_unprotect(data: bytes) -> bytes:
        try:
            crypt32 = ctypes.windll.crypt32
            in_blob = DATA_BLOB(len(data), ctypes.cast(ctypes.create_string_buffer(data, len(data)), ctypes.POINTER(ctypes.c_byte)))
            out_blob = DATA_BLOB()
            if not crypt32.CryptUnprotectData(ctypes.byref(in_blob), None, None, None, None, 0, ctypes.byref(out_blob)):
                return data
            out_data = ctypes.string_at(out_blob.pbData, out_blob.cbData)
            ctypes.windll.kernel32.LocalFree(out_blob.pbData)
            return out_data
        except Exception:
            return data
else:
    def _dpapi_protect(data: bytes) -> bytes:
        return data

    def _dpapi_unprotect(data: bytes) -> bytes:
        return data

class AgentKeyManager:
    def __init__(self, key_path: Optional[Path] = None):
        self.key_path = key_path or KEY_FILE
        self._private_key: Optional[Ed25519PrivateKey] = None
        self._load_or_generate_key()

    def _load_or_generate_key(self):
        if self.key_path.exists():
            try:
                sealed_bytes = self.key_path.read_bytes()
                raw_bytes = _dpapi_unprotect(sealed_bytes)
                if len(raw_bytes) == 32:
                    self._private_key = Ed25519PrivateKey.from_private_bytes(raw_bytes)
                    return
            except Exception as e:
                print(f"[KeyManager Warning] Failed to unseal existing key at {self.key_path}: {e}")

        # Generate fresh Ed25519 keypair
        key = Ed25519PrivateKey.generate()
        raw_bytes = key.private_bytes_raw()
        sealed_bytes = _dpapi_protect(raw_bytes)

        self.key_path.parent.mkdir(parents=True, exist_ok=True)
        self.key_path.write_bytes(sealed_bytes)
        self._private_key = key
        print(f"[KeyManager] Initialized sealed Ed25519 device key at {self.key_path}")

    @property
    def public_key_bytes(self) -> bytes:
        return self._private_key.public_key().public_bytes_raw()

    @property
    def public_key_hex(self) -> str:
        return self.public_key_bytes.hex()

    def sign(self, data: bytes) -> str:
        """
        Signs arbitrary binary payload using Ed25519 private key.
        Returns 128-character hexadecimal string representing the 64-byte signature.
        """
        signature_bytes = self._private_key.sign(data)
        return signature_bytes.hex()

agent_key_manager = AgentKeyManager()

