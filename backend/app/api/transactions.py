import csv
import io
import math
import uuid
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import or_, desc, asc
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.transaction import Transaction, Customer
from app.models.user import User
from app.schemas.transaction import TransactionCreate, TransactionOut, PaginatedTransactions
from app.api.deps import require_analyst_or_admin

router = APIRouter(prefix="/api/transactions", tags=["Transactions"])


def _apply_filters(
    query,
    search: Optional[str],
    start_date: Optional[datetime],
    end_date: Optional[datetime],
    min_amount: Optional[float],
    max_amount: Optional[float],
    transaction_type: Optional[str],
    risk_level: Optional[str],
):
    if search:
        pattern = f"%{search}%"
        query = query.filter(
            or_(
                Transaction.transaction_id.ilike(pattern),
                Transaction.sender_account.ilike(pattern),
                Transaction.receiver_account.ilike(pattern),
                Transaction.location.ilike(pattern),
                Transaction.merchant_category.ilike(pattern),
            )
        )
    if start_date:
        query = query.filter(Transaction.timestamp >= start_date)
    if end_date:
        query = query.filter(Transaction.timestamp <= end_date)
    if min_amount is not None:
        query = query.filter(Transaction.amount >= min_amount)
    if max_amount is not None:
        query = query.filter(Transaction.amount <= max_amount)
    if transaction_type:
        query = query.filter(Transaction.transaction_type == transaction_type)
    if risk_level:
        query = query.filter(Transaction.risk_classification == risk_level)
    return query


@router.get("", response_model=PaginatedTransactions)
def list_transactions(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    min_amount: Optional[float] = None,
    max_amount: Optional[float] = None,
    transaction_type: Optional[str] = None,
    risk_level: Optional[str] = None,
    sort_by: str = Query("timestamp", pattern="^(timestamp|amount|risk_score|created_at)$"),
    sort_order: str = Query("desc", pattern="^(asc|desc)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    query = _apply_filters(
        db.query(Transaction).filter(Transaction.owner_id == current_user.id),
        search,
        start_date,
        end_date,
        min_amount,
        max_amount,
        transaction_type,
        risk_level,
    )
    total = query.count()
    sort_col = getattr(Transaction, sort_by)
    query = query.order_by(desc(sort_col) if sort_order == "desc" else asc(sort_col))
    items = query.offset((page - 1) * page_size).limit(page_size).all()

    return PaginatedTransactions(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, math.ceil(total / page_size)),
    )


def _sanitize_csv_cell(val) -> str:
    s = str(val) if val is not None else ""
    if s and s[0] in ("=", "+", "-", "@"):
        return f"'{s}"
    return s


@router.get("/export")
def export_transactions_csv(
    search: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    min_amount: Optional[float] = None,
    max_amount: Optional[float] = None,
    transaction_type: Optional[str] = None,
    risk_level: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    query = _apply_filters(
        db.query(Transaction).filter(Transaction.owner_id == current_user.id),
        search,
        start_date,
        end_date,
        min_amount,
        max_amount,
        transaction_type,
        risk_level,
    ).order_by(desc(Transaction.timestamp))

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "transaction_id", "customer_id", "amount", "transaction_type",
        "timestamp", "sender_account", "receiver_account", "location",
        "merchant_category", "payment_method", "device_info", "status",
        "fraud_probability", "risk_score", "risk_classification",
    ])
    for t in query.yield_per(500):
        writer.writerow([
            _sanitize_csv_cell(t.transaction_id), t.customer_id, t.amount, _sanitize_csv_cell(t.transaction_type),
            t.timestamp.isoformat(), _sanitize_csv_cell(t.sender_account), _sanitize_csv_cell(t.receiver_account), _sanitize_csv_cell(t.location),
            _sanitize_csv_cell(t.merchant_category), _sanitize_csv_cell(t.payment_method), _sanitize_csv_cell(t.device_info or ""), _sanitize_csv_cell(t.status),
            t.fraud_probability if t.fraud_probability is not None else "",
            t.risk_score if t.risk_score is not None else "",
            _sanitize_csv_cell(t.risk_classification or ""),
        ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=transactions_export.csv"},
    )


@router.get("/{transaction_id}", response_model=TransactionOut)
def get_transaction(
    transaction_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    txn = db.query(Transaction).filter(
        Transaction.id == transaction_id,
        Transaction.owner_id == current_user.id,
    ).first()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return txn


@router.post("", response_model=TransactionOut, status_code=201)
def create_transaction(
    payload: TransactionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    customer = db.query(Customer).filter(Customer.customer_code == payload.customer_code).first()
    if not customer:
        customer = Customer(customer_code=payload.customer_code, name=f"Customer {payload.customer_code}")
        db.add(customer)
        db.commit()
        db.refresh(customer)

    txn_code = payload.transaction_id or f"TXN-{uuid.uuid4().hex[:10].upper()}"
    txn = Transaction(
        owner_id=current_user.id,
        transaction_id=txn_code,
        customer_id=customer.id,
        amount=payload.amount,
        transaction_type=payload.transaction_type,
        timestamp=payload.timestamp,
        sender_account=payload.sender_account,
        receiver_account=payload.receiver_account,
        location=payload.location,
        merchant_category=payload.merchant_category,
        payment_method=payload.payment_method,
        device_info=payload.device_info,
        status=payload.status,
    )
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return txn


@router.delete("/{transaction_id}", status_code=204)
def delete_transaction(
    transaction_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    txn = db.query(Transaction).filter(
        Transaction.id == transaction_id,
        Transaction.owner_id == current_user.id,
    ).first()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")
    db.delete(txn)
    db.commit()
    return None


@router.delete("", status_code=200)
def delete_all_my_transactions(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    txns = db.query(Transaction).filter(
        or_(Transaction.owner_id == current_user.id, Transaction.owner_id.is_(None))
    ).all()
    deleted = len(txns)
    for t in txns:
        db.delete(t)
    db.commit()
    return {"deleted_count": deleted, "message": f"Deleted {deleted} transactions"}
