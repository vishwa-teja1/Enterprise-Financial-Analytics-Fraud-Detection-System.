from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class TransactionCreate(BaseModel):
    transaction_id: Optional[str] = None
    customer_code: str = Field(..., min_length=1, max_length=64)
    amount: float = Field(..., gt=0)
    transaction_type: str = Field(..., min_length=1, max_length=50)
    timestamp: datetime
    sender_account: str = Field(..., min_length=1, max_length=64)
    receiver_account: str = Field(..., min_length=1, max_length=64)
    location: str = Field(..., min_length=1, max_length=120)
    merchant_category: str = Field(..., min_length=1, max_length=100)
    payment_method: str = Field(..., min_length=1, max_length=50)
    device_info: Optional[str] = None
    status: str = "Completed"


class TransactionOut(BaseModel):
    id: int
    transaction_id: str
    customer_id: int
    amount: float
    transaction_type: str
    timestamp: datetime
    sender_account: str
    receiver_account: str
    location: str
    merchant_category: str
    payment_method: str
    device_info: Optional[str]
    status: str
    fraud_probability: Optional[float]
    risk_score: Optional[int]
    risk_classification: Optional[str]
    is_confirmed_fraud: int
    created_at: datetime

    class Config:
        from_attributes = True


class PaginatedTransactions(BaseModel):
    items: List[TransactionOut]
    total: int
    page: int
    page_size: int
    total_pages: int
