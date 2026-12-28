"""
challenge_service.py
Cryptographic single-use challenge token lifecycle management (180s TTL).
Binds transaction parameters, nonces, and device credentials with atomic replay defense.
"""

import uuid
import hashlib
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple
from sqlalchemy.orm import Session
from app.models.transaction import TransactionChallenge, Transaction

CHALLENGE_TTL_SECONDS = 180

class ChallengeService:
    @staticmethod
    def generate_challenge(
        db: Session,
        transaction_id: int,
        user_id: int,
        account_id: int,
        device_id: int,
        tx_digest: str
    ) -> Tuple[str, str, str]:
        """
        Mints a bound single-use transaction challenge.
        Returns: (challenge_id, nonce, agent_uri)
        """
        challenge_id = str(uuid.uuid4())
        nonce = uuid.uuid4().hex
        token_hash = hashlib.sha256(f"{challenge_id}:{nonce}".encode("utf-8")).hexdigest()
        
        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(seconds=CHALLENGE_TTL_SECONDS)
        
        challenge_record = TransactionChallenge(
            challenge_id=challenge_id,
            challenge_token_hash=token_hash,
            transaction_id=transaction_id,
            user_id=user_id,
            account_id=account_id,
            device_id=device_id,
            tx_digest=tx_digest,
            nonce=nonce,
            status="ISSUED",
            issued_at=now,
            expires_at=expires_at
        )
        db.add(challenge_record)
        db.commit()
        db.refresh(challenge_record)
        
        agent_uri = f"hbridge-agent://verify?challenge={challenge_id}"
        return challenge_id, nonce, agent_uri

    @staticmethod
    def validate_and_consume_challenge(
        db: Session,
        challenge_id: str,
        nonce: str,
        tx_digest: str
    ) -> Tuple[bool, str, Optional[TransactionChallenge]]:
        """
        Validates challenge token, checks expiry, matches nonce and digest,
        and atomically transitions status to CONSUMED.
        Returns: (is_valid, reason_code, challenge_record)
        """
        challenge = (
            db.query(TransactionChallenge)
            .filter(TransactionChallenge.challenge_id == challenge_id)
            .with_for_update()
            .first()
        )
        
        if not challenge:
            return False, "CHALLENGE_NOT_FOUND", None
            
        if challenge.status == "CONSUMED":
            return False, "CHALLENGE_ALREADY_USED", challenge
            
        now = datetime.now(timezone.utc)
        # Handle naive datetimes from SQLite by replacing tzinfo if needed
        exp_time = challenge.expires_at
        if exp_time.tzinfo is None:
            exp_time = exp_time.replace(tzinfo=timezone.utc)
            
        if now > exp_time:
            challenge.status = "EXPIRED"
            db.commit()
            return False, "CHALLENGE_EXPIRED", challenge
            
        if challenge.nonce != nonce:
            return False, "NONCE_MISMATCH", challenge
            
        if challenge.tx_digest.lower() != tx_digest.lower():
            return False, "DIGEST_MISMATCH", challenge
            
        # Atomically consume challenge
        challenge.status = "CONSUMED"
        challenge.consumed_at = now
        db.commit()
        db.refresh(challenge)
        
        return True, "SUCCESS", challenge

challenge_service = ChallengeService()

