"""
transfers.py
Transfers and transaction history API router.
Supports:
- POST /api/transfers/initiate: Zero-text initiation, mints 180s bound challenge & returns agent URI
- POST /api/transfers: Backward-compatible transfer initiation
- GET /api/transfers/{tx_ref}/status: Polling endpoint exposing all 8 transaction states
- GET /api/transfers: Paginated history
- POST /api/transfers/{transaction_id}/execute: Atomic double-entry execution
"""

from typing import List, Optional, Union
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.auth.jwt import get_current_user
from app.database.session import get_db
from app.models.account import Account
from app.models.transaction import Transaction, TransactionChallenge
from app.models.user import User
from app.schemas.transfer import (
    TransferCreate,
    TransferInitiateRequest,
    TransferInitiateResponse,
    TransferResponse,
)
from app.services.banking_service import banking_service
from app.services.audit_service import audit_service
from app.services.challenge_service import challenge_service

router = APIRouter(prefix="/api/transfers", tags=["Transfers"])

@router.post("/initiate", response_model=TransferInitiateResponse)
def initiate_transfer_with_challenge(
    payload: TransferInitiateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Initiates transfer with single-use challenge token (180s TTL) and agent invocation URI.
    """
    # Account lifecycle rule (v2.5): a cardholder may only initiate wire
    # transfers once a BHS behavioral baseline exists. BDS is enforced
    # per-transaction at Gate 1 (UNREGISTERED_DEVICE hard-reject).
    if not current_user.bhs_enrolled:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="ACCOUNT_NOT_ACTIVATED: complete BHS behavioral calibration (enrollment) before initiating transfers."
        )
    tx = banking_service.create_pending_transfer(
        db=db,
        user_id=current_user.id,
        account_id=payload.account_id,
        recipient_name=payload.recipient_name,
        recipient_account=payload.recipient_account_number,
        recipient_bank=payload.recipient_bank,
        amount=payload.amount,
        description=payload.description or "Online Wire Transfer",
        idempotency_key=payload.idempotency_key,
        device_fingerprint=payload.device_fingerprint
    )

    challenge_meta = getattr(tx, "_challenge_meta", None)
    ch = (
        db.query(TransactionChallenge)
        .filter(TransactionChallenge.transaction_id == tx.id)
        .order_by(TransactionChallenge.id.desc())
        .first()
    )
    if not challenge_meta:
        if ch:
            challenge_meta = {
                "challenge_id": ch.challenge_id,
                "nonce": ch.nonce,
                "tx_digest": ch.tx_digest,
                "agent_uri": f"hbridge-agent://verify?challenge={ch.challenge_id}"
            }
        else:
            challenge_id, nonce, agent_uri = challenge_service.generate_challenge(
                db=db,
                transaction_id=tx.id,
                user_id=current_user.id,
                account_id=tx.account_id,
                device_id=None,
                tx_digest=tx.material_hash
            )
            ch = (
                db.query(TransactionChallenge)
                .filter(TransactionChallenge.transaction_id == tx.id)
                .order_by(TransactionChallenge.id.desc())
                .first()
            )
            challenge_meta = {
                "challenge_id": challenge_id,
                "nonce": nonce,
                "tx_digest": tx.material_hash,
                "agent_uri": agent_uri
            }

    # Capture and extract in-form typing biometrics directly on the transaction challenge
    if ch and payload.key_events and len(payload.key_events) >= 10:
        try:
            import json
            from app.verification.bhs_service import bhs_service
            bhs_feats = bhs_service.extract_rich_features(payload.key_events, payload.mouse_events or [])
            ch.bhs_features_json = json.dumps(bhs_feats)
            db.commit()
        except Exception as bhs_err:
            print(f"[Transfers] Could not extract in-form BHS features: {bhs_err}")

    audit_service.log(
        db=db,
        event_type="TRANSFER_INITIATED",
        severity="INFO",
        user_id=current_user.id,
        description=f"Transfer #{tx.transaction_ref} initiated for ${tx.amount:,.2f} to {tx.recipient_name} with challenge {challenge_meta['challenge_id']}"
    )

    return TransferInitiateResponse(
        transaction_id=tx.id,
        transaction_ref=tx.transaction_ref,
        challenge_id=challenge_meta["challenge_id"],
        nonce=challenge_meta["nonce"],
        tx_digest=challenge_meta["tx_digest"],
        agent_uri=challenge_meta["agent_uri"],
        status=tx.status,
        expires_in_seconds=180
    )

@router.post("", response_model=TransferResponse)
def initiate_transfer(
    payload: TransferCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Standard transfer initiation endpoint (backward-compatible).
    """
    tx = banking_service.create_pending_transfer(
        db=db,
        user_id=current_user.id,
        account_id=payload.account_id,
        recipient_name=payload.recipient_name,
        recipient_account=payload.recipient_account_number,
        recipient_bank=payload.recipient_bank,
        amount=payload.amount,
        description=payload.description or "Online Wire Transfer",
        idempotency_key=payload.idempotency_key,
        device_fingerprint=payload.device_fingerprint
    )

    audit_service.log(
        db=db,
        event_type="TRANSFER_INITIATED",
        severity="INFO",
        user_id=current_user.id,
        description=f"Transfer #{tx.transaction_ref} initiated for ${tx.amount:,.2f} to {tx.recipient_name}"
    )

    return tx

@router.get("", response_model=List[TransferResponse])
def get_transaction_history(
    status_filter: Optional[str] = Query(None, alias="status"),
    search: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    account_ids = [a.id for a in db.query(Account.id).filter(Account.user_id == current_user.id).all()]
    query = db.query(Transaction).filter(Transaction.account_id.in_(account_ids))

    if status_filter:
        query = query.filter(Transaction.status == status_filter.upper())

    if search:
        search_fmt = f"%{search.strip()}%"
        query = query.filter(
            (Transaction.recipient_name.ilike(search_fmt)) |
            (Transaction.transaction_ref.ilike(search_fmt)) |
            (Transaction.description.ilike(search_fmt))
        )

    return query.order_by(Transaction.created_at.desc()).limit(limit).all()

@router.get("/{tx_ref}/status")
def get_transfer_status_by_ref(
    tx_ref: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Polling endpoint querying verification and settlement state for a transaction.
    Exposes all 8 states:
      PENDING_VERIFICATION, APPROVED, STEP_UP_REQUIRED, HOLD_FOR_REVIEW,
      EXECUTED, REJECTED, FAILED, TECHNICAL_FAILURE
    """
    account_ids = [a.id for a in db.query(Account.id).filter(Account.user_id == current_user.id).all()]
    is_num = tx_ref.isdigit()
    tx = db.query(Transaction).filter(
        ((Transaction.transaction_ref == tx_ref) | (Transaction.id == int(tx_ref) if is_num else False)),
        Transaction.account_id.in_(account_ids)
    ).first()

    if not tx:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")

    data = {
        "transaction_id": tx.id,
        "transaction_ref": tx.transaction_ref,
        "status": tx.status,
        "decision_reason": tx.decision_reason,
        "amount": tx.amount,
        "currency": tx.currency,
        "recipient_name": tx.recipient_name,
        "recipient_account_number": tx.recipient_account_number,
        "created_at": tx.created_at,
        "executed_at": tx.executed_at,
    }

    # Attach the latest dual-gate verification attempt details if present
    from app.models.verification import VerificationAttempt
    attempt = (
        db.query(VerificationAttempt)
        .filter(VerificationAttempt.transaction_id == tx.id)
        .order_by(VerificationAttempt.id.desc())
        .first()
    )
    if attempt:
        import json
        deviations = []
        if attempt.top_deviations_json:
            try:
                deviations = json.loads(attempt.top_deviations_json)
            except Exception:
                deviations = []
        data.update({
            "gate1_outcome": attempt.gate1_outcome,
            "bhs_score": attempt.bhs_score,
            "bds_score": attempt.bds_score,
            "hybrid_score": attempt.hybrid_score,
            "risk_level": attempt.risk_level,
            "latency_ms": attempt.latency_ms,
            "top_deviations": deviations,
        })

    return data

@router.get("/{transaction_id}", response_model=TransferResponse)
def get_transfer_status(
    transaction_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    account_ids = [a.id for a in db.query(Account.id).filter(Account.user_id == current_user.id).all()]
    tx = db.query(Transaction).filter(
        Transaction.id == transaction_id,
        Transaction.account_id.in_(account_ids)
    ).first()

    if not tx:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transfer not found")

    return tx

@router.post("/{transaction_id}/execute", response_model=TransferResponse)
def execute_transfer(
    transaction_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    existing = db.query(Transaction).filter(Transaction.id == transaction_id).first()
    if existing and existing.status == "EXECUTED":
        return existing

    tx = banking_service.execute_approved_transfer(
        db=db,
        transaction_id=transaction_id,
        user_id=current_user.id
    )

    audit_service.log(
        db=db,
        event_type="TRANSFER_EXECUTED",
        severity="INFO",
        user_id=current_user.id,
        description=f"Transfer #{tx.transaction_ref} executed successfully for ${tx.amount:,.2f}"
    )

    return tx
