"""
account.py
Pydantic v2 schemas for Bank Accounts, Beneficiaries, and Double-Entry Ledgers.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict

class AccountResponse(BaseModel):
    id: int
    user_id: int
    account_number: str
    account_type: str
    currency: str
    balance: float
    is_frozen: bool = False
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class AccountLedgerResponse(BaseModel):
    id: int
    transaction_id: int
    account_id: int
    entry_type: str  # "DEBIT" or "CREDIT"
    amount: float
    currency: str
    balance_after: float
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)

class BeneficiaryBase(BaseModel):
    name: str
    account_number: str
    bank_name: str
    routing_number: Optional[str] = None
    category: Optional[str] = "Personal"
    avatar_color: Optional[str] = "#3b82f6"

class BeneficiaryCreate(BeneficiaryBase):
    pass

class BeneficiaryResponse(BeneficiaryBase):
    id: int
    user_id: int
    is_trusted: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
