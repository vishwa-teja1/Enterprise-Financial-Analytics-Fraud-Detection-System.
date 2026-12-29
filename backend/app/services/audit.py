from typing import Optional
from sqlalchemy.orm import Session
from app.models.system import AuditLog


def log_audit_event(
    db: Session,
    action: str,
    user_id: Optional[int] = None,
    resource_type: Optional[str] = None,
    resource_id: Optional[str] = None,
    result: str = "Success",
    details: Optional[str] = None,
) -> AuditLog:
    entry = AuditLog(
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id) if resource_id is not None else None,
        result=result,
        details=details,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry
