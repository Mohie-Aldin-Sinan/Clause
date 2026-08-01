import logging
from typing import Any

from sqlalchemy.orm import Session

from app.models.audit import AuditLog

logger = logging.getLogger(__name__)


class AuditService:
    def log_event(
        self,
        db: Session,
        action: str,
        entity_type: str,
        *,
        entity_id: str | int | None = None,
        user_id: int | None = None,
        contract_id: int | None = None,
        status: str = "success",
        request_id: str | None = None,
        metadata: dict[str, Any] | None = None,
        commit: bool = True,
    ) -> AuditLog:
        audit_log = AuditLog(
            user_id=user_id,
            contract_id=contract_id,
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id) if entity_id is not None else None,
            status=status,
            request_id=request_id,
            event_metadata=metadata or {},
        )
        db.add(audit_log)
        if commit:
            db.commit()
            db.refresh(audit_log)
        return audit_log

    def list_recent_events(
        self,
        db: Session,
        *,
        user_id: int | None = None,
        contract_id: int | None = None,
        limit: int = 20,
    ) -> list[AuditLog]:
        query = db.query(AuditLog)
        if user_id is not None:
            query = query.filter(AuditLog.user_id == user_id)
        if contract_id is not None:
            query = query.filter(AuditLog.contract_id == contract_id)
        return query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(limit).all()


audit_service = AuditService()
