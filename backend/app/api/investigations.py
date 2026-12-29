from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.fraud import Investigation, InvestigationHistory
from app.models.transaction import Transaction
from app.models.user import User
from app.api.deps import require_analyst_or_admin
from app.services.audit import log_audit_event

router = APIRouter(prefix="/api/investigations", tags=["Investigations"])

VALID_STATUSES = {"New", "Under Investigation", "Confirmed Fraud", "False Positive", "Resolved"}


class InvestigationUpdate(BaseModel):
    status: str = Field(..., description="New, Under Investigation, Confirmed Fraud, False Positive, Resolved")
    notes: Optional[str] = None


@router.get("")
def list_investigations(
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    q = db.query(Investigation).join(Transaction).filter(Transaction.owner_id == current_user.id)
    if status:
        q = q.filter(Investigation.status == status)
    items = q.order_by(Investigation.updated_at.desc()).all()
    return [
        {
            "id": inv.id,
            "transaction_id": inv.transaction_id,
            "transaction_code": inv.transaction.transaction_id if inv.transaction else None,
            "amount": inv.transaction.amount if inv.transaction else None,
            "risk_score": inv.transaction.risk_score if inv.transaction else None,
            "risk_classification": inv.transaction.risk_classification if inv.transaction else None,
            "status": inv.status,
            "notes": inv.notes,
            "assigned_to": inv.assigned_to,
            "updated_at": inv.updated_at,
        }
        for inv in items
    ]


@router.patch("/{investigation_id}")
def update_investigation(
    investigation_id: int,
    payload: InvestigationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    if payload.status not in VALID_STATUSES:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {', '.join(sorted(VALID_STATUSES))}")

    inv = (
        db.query(Investigation)
        .join(Transaction)
        .filter(Investigation.id == investigation_id, Transaction.owner_id == current_user.id)
        .first()
    )
    if not inv:
        raise HTTPException(status_code=404, detail="Investigation not found")

    old_status = inv.status
    inv.status = payload.status
    inv.assigned_to = current_user.id
    if payload.notes is not None:
        inv.notes = payload.notes

    if inv.transaction:
        inv.transaction.is_confirmed_fraud = 1 if payload.status == "Confirmed Fraud" else 0

    history = InvestigationHistory(
        investigation_id=inv.id,
        changed_by=current_user.id,
        old_status=old_status,
        new_status=payload.status,
        comment=payload.notes,
    )
    db.add(history)
    db.commit()
    db.refresh(inv)

    log_audit_event(
        db,
        action="INVESTIGATION_STATUS_UPDATE",
        user_id=current_user.id,
        resource_type="investigation",
        resource_id=inv.id,
        details=f"Status changed from '{old_status}' to '{payload.status}'",
    )
    return {"id": inv.id, "status": inv.status, "notes": inv.notes, "updated_at": inv.updated_at}


@router.get("/{investigation_id}/history")
def get_investigation_history(
    investigation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    inv = (
        db.query(Investigation)
        .join(Transaction)
        .filter(Investigation.id == investigation_id, Transaction.owner_id == current_user.id)
        .first()
    )
    if not inv:
        raise HTTPException(status_code=404, detail="Investigation not found")
    return (
        db.query(InvestigationHistory)
        .filter(InvestigationHistory.investigation_id == investigation_id)
        .order_by(InvestigationHistory.changed_at.desc())
        .all()
    )
