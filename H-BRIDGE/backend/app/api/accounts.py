"""
accounts.py
Bank accounts and beneficiaries API router.
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.auth.jwt import get_current_user
from app.database.session import get_db
from app.models.account import Account, Beneficiary
from app.models.user import User
from app.schemas.account import AccountResponse, BeneficiaryCreate, BeneficiaryResponse

router = APIRouter(prefix="/api/accounts", tags=["Accounts"])

@router.get("/me", response_model=List[AccountResponse])
def get_my_accounts(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    accounts = db.query(Account).filter(Account.user_id == current_user.id).all()
    return accounts

@router.get("/{account_id}", response_model=AccountResponse)
def get_account_detail(account_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    account = db.query(Account).filter(Account.id == account_id, Account.user_id == current_user.id).first()
    if not account:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    return account

@router.get("/beneficiaries/list", response_model=List[BeneficiaryResponse])
def get_beneficiaries(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Beneficiary).filter(Beneficiary.user_id == current_user.id).all()

@router.post("/beneficiaries/add", response_model=BeneficiaryResponse)
def add_beneficiary(payload: BeneficiaryCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    b = Beneficiary(
        user_id=current_user.id,
        name=payload.name,
        account_number=payload.account_number,
        bank_name=payload.bank_name,
        routing_number=payload.routing_number,
        category=payload.category or "Personal",
        avatar_color=payload.avatar_color or "#3b82f6",
        # B1 (Step 5): trust is never granted by default. A new beneficiary
        # starts untrusted; the first transfer requires explicit confirmation.
        is_trusted=False
    )
    db.add(b)
    db.commit()
    db.refresh(b)
    return b
