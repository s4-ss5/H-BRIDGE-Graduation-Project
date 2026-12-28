"""
canonical_digest_service.py
Deterministic serialization and cryptographic hashing for transaction parameter binding.
Enforces H-BRIDGE v2.5 canonical digest specification:
  Format: HBRIDGE-TX-v1:SENDER=<acc>|RECIP=<acc>|AMOUNT=<fixed_2_decimals>|CURR=<ISO4217>|IDEM=<key>|TXID=<tx_ref>
"""

import hashlib
from typing import Union

class CanonicalDigestService:
    @staticmethod
    def format_canonical_string(
        sender_account: str,
        recipient_account: str,
        amount: Union[float, int, str],
        currency: str,
        idempotency_key: str,
        transaction_ref: str
    ) -> str:
        """
        Formats a versioned, unambiguous canonical transaction string with strict normalization.
        """
        # Normalize amount to strict 2 decimal places (e.g. 10.00)
        norm_amount = f"{float(amount):.2f}"
        
        # Normalize currency to uppercase ISO 4217
        norm_currency = currency.strip().upper()
        
        # Sanitize all fields to reject delimiter character '|'
        for field_name, val in [
            ("sender_account", sender_account),
            ("recipient_account", recipient_account),
            ("currency", norm_currency),
            ("idempotency_key", idempotency_key),
            ("transaction_ref", transaction_ref)
        ]:
            if "|" in str(val):
                raise ValueError(f"Delimiter '|' is illegal in canonical field: {field_name}")
                
        canonical_str = (
            f"HBRIDGE-TX-v1:"
            f"SENDER={sender_account}|"
            f"RECIP={recipient_account}|"
            f"AMOUNT={norm_amount}|"
            f"CURR={norm_currency}|"
            f"IDEM={idempotency_key}|"
            f"TXID={transaction_ref}"
        )
        return canonical_str

    @classmethod
    def compute_digest(
        cls,
        sender_account: str,
        recipient_account: str,
        amount: Union[float, int, str],
        currency: str,
        idempotency_key: str,
        transaction_ref: str
    ) -> str:
        """Computes SHA-256 hex digest of the canonical transaction string."""
        canonical_str = cls.format_canonical_string(
            sender_account=sender_account,
            recipient_account=recipient_account,
            amount=amount,
            currency=currency,
            idempotency_key=idempotency_key,
            transaction_ref=transaction_ref
        )
        return hashlib.sha256(canonical_str.encode("utf-8")).hexdigest()

    @classmethod
    def verify_digest(
        cls,
        expected_digest: str,
        sender_account: str,
        recipient_account: str,
        amount: Union[float, int, str],
        currency: str,
        idempotency_key: str,
        transaction_ref: str
    ) -> bool:
        """Reconstructs canonical digest from authoritative parameters and compares with expected digest."""
        computed = cls.compute_digest(
            sender_account=sender_account,
            recipient_account=recipient_account,
            amount=amount,
            currency=currency,
            idempotency_key=idempotency_key,
            transaction_ref=transaction_ref
        )
        return computed.lower() == expected_digest.lower()

canonical_digest_service = CanonicalDigestService()

