from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.audit import AuditLogResponse
from app.services.audit_service import audit_service

router = APIRouter(prefix="/api/audit", tags=["audit"])


@router.get("/events", response_model=list[AuditLogResponse])
def list_recent_audit_events(
    contract_id: int | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return audit_service.list_recent_events(
        db,
        user_id=user.id,
        contract_id=contract_id,
        limit=limit,
    )
