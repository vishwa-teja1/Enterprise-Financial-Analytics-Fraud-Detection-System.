from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.system import AuditLog
from app.models.user import User
from app.api.deps import require_analyst_or_admin

router = APIRouter(prefix="/api/audit-logs", tags=["Audit Logs"])


@router.get("")
def list_audit_logs(
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    return db.query(AuditLog).filter(AuditLog.user_id == current_user.id).order_by(AuditLog.timestamp.desc()).limit(limit).all()


@router.delete("", status_code=200)
def clear_audit_logs(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    deleted = db.query(AuditLog).filter(AuditLog.user_id == current_user.id).delete()
    db.commit()
    return {"deleted_count": deleted, "message": f"Cleared {deleted} audit log entries"}
