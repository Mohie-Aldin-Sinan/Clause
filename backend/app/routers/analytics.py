from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_founder_plan
from app.models.contract import Contract, ContractStatus
from app.models.negotiation import ClauseComment, ClauseDecision, NegotiationRound, OtherPartyAccess
from app.models.report import Report
from app.models.user import User
from app.schemas.analytics import AnalyticsOverviewResponse, ContractStatusBreakdown
from app.services.ai_system_service import ai_system_service
from app.services.audit_service import audit_service

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/overview", response_model=AnalyticsOverviewResponse)
def analytics_overview(
    db: Session = Depends(get_db),
    user: User = Depends(require_founder_plan),
):
    contracts_query = db.query(Contract).filter(Contract.user_id == user.id)
    contract_ids_subquery = contracts_query.with_entities(Contract.id).subquery()

    contracts = contracts_query.all()
    reports_total = (
        db.query(Report)
        .join(Contract, Report.contract_id == Contract.id)
        .filter(Contract.user_id == user.id)
        .count()
    )
    share_links_total = (
        db.query(OtherPartyAccess)
        .join(Contract, OtherPartyAccess.contract_id == Contract.id)
        .filter(Contract.user_id == user.id)
        .count()
    )
    negotiation_rounds_total = (
        db.query(NegotiationRound)
        .join(Contract, NegotiationRound.contract_id == Contract.id)
        .filter(Contract.user_id == user.id)
        .count()
    )
    clause_comments_total = (
        db.query(ClauseComment)
        .join(Contract, ClauseComment.contract_id == Contract.id)
        .filter(Contract.user_id == user.id)
        .count()
    )
    clause_decisions_total = (
        db.query(ClauseDecision)
        .join(Contract, ClauseDecision.contract_id == Contract.id)
        .filter(Contract.user_id == user.id)
        .count()
    )

    average_risk_score = (
        db.query(func.avg(Contract.overall_risk_score))
        .filter(Contract.user_id == user.id, Contract.overall_risk_score.isnot(None))
        .scalar()
    )

    status_breakdown = ContractStatusBreakdown(
        processing=sum(1 for contract in contracts if contract.status == ContractStatus.processing),
        completed=sum(1 for contract in contracts if contract.status == ContractStatus.completed),
        error=sum(1 for contract in contracts if contract.status == ContractStatus.error),
    )

    high_risk_contracts = sum(
        1
        for contract in contracts
        if contract.overall_risk_score is not None and contract.overall_risk_score >= 0.65
    )

    ai_metrics = {
        **ai_system_service.overview(),
        "contracts_analyzed": status_breakdown.completed,
        "average_risk_score": round(float(average_risk_score), 3) if average_risk_score is not None else None,
        "high_risk_contract_ratio": round(
            high_risk_contracts / status_breakdown.completed, 3
        ) if status_breakdown.completed else 0.0,
    }

    recent_activity = [
        {
            "id": event.id,
            "action": event.action,
            "entity_type": event.entity_type,
            "entity_id": event.entity_id,
            "contract_id": event.contract_id,
            "status": event.status,
            "created_at": event.created_at,
            "metadata": event.event_metadata,
        }
        for event in audit_service.list_recent_events(db, user_id=user.id, limit=10)
    ]

    return AnalyticsOverviewResponse(
        contracts_total=len(contracts),
        reports_total=reports_total,
        share_links_total=share_links_total,
        negotiation_rounds_total=negotiation_rounds_total,
        clause_comments_total=clause_comments_total,
        clause_decisions_total=clause_decisions_total,
        average_risk_score=round(float(average_risk_score), 3) if average_risk_score is not None else None,
        high_risk_contracts=high_risk_contracts,
        contracts_processed=user.contracts_processed,
        status_breakdown=status_breakdown,
        ai_metrics=ai_metrics,
        recent_activity=recent_activity,
    )
