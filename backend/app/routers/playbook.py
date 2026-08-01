from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_founder_plan
from app.models.playbook import CommunityBenchmark, PlaybookRule
from app.models.user import User
from app.schemas.playbook import (
    CommunityBenchmarkResponse,
    LearnedSuggestionResponse,
    PlaybookRuleCreate,
    PlaybookRuleResponse,
    PlaybookRuleUpdate,
)
from app.services.audit_service import audit_service
from app.services.playbook_service import playbook_service

router = APIRouter(prefix="/api/playbook", tags=["playbook"])


@router.get("/", response_model=list[PlaybookRuleResponse])
def get_rules(
    db: Session = Depends(get_db),
    user: User = Depends(require_founder_plan),
):
    return (
        db.query(PlaybookRule)
        .filter(PlaybookRule.user_id == user.id)
        .order_by(PlaybookRule.is_active.desc(), PlaybookRule.id.desc())
        .all()
    )


@router.post("/", response_model=PlaybookRuleResponse)
def create_rule(
    rule_in: PlaybookRuleCreate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_founder_plan),
):
    rule = PlaybookRule(user_id=user.id, **rule_in.model_dump())
    db.add(rule)
    db.commit()
    db.refresh(rule)
    audit_service.log_event(
        db,
        action="playbook.rule_created",
        entity_type="playbook_rule",
        entity_id=rule.id,
        user_id=user.id,
        request_id=request.state.request_id,
        metadata=rule_in.model_dump(),
    )
    return rule


@router.put("/{rule_id}", response_model=PlaybookRuleResponse)
def update_rule(
    rule_id: int,
    rule_in: PlaybookRuleUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_founder_plan),
):
    rule = (
        db.query(PlaybookRule)
        .filter(PlaybookRule.id == rule_id, PlaybookRule.user_id == user.id)
        .first()
    )
    if not rule:
        raise HTTPException(status_code=404, detail="Playbook rule not found")

    for field, value in rule_in.model_dump(exclude_unset=True).items():
        setattr(rule, field, value)

    db.commit()
    db.refresh(rule)
    audit_service.log_event(
        db,
        action="playbook.rule_updated",
        entity_type="playbook_rule",
        entity_id=rule.id,
        user_id=user.id,
        request_id=request.state.request_id,
        metadata=rule_in.model_dump(exclude_unset=True),
    )
    return rule


@router.delete("/{rule_id}")
def delete_rule(
    rule_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_founder_plan),
):
    rule = (
        db.query(PlaybookRule)
        .filter(PlaybookRule.id == rule_id, PlaybookRule.user_id == user.id)
        .first()
    )
    if not rule:
        raise HTTPException(status_code=404, detail="Playbook rule not found")

    rule_snapshot = {
        "clause_type": rule.clause_type,
        "condition": rule.condition,
        "action": rule.action,
    }
    db.delete(rule)
    db.commit()
    audit_service.log_event(
        db,
        action="playbook.rule_deleted",
        entity_type="playbook_rule",
        entity_id=rule_id,
        user_id=user.id,
        request_id=request.state.request_id,
        metadata=rule_snapshot,
    )
    return {"status": "deleted", "rule_id": rule_id}


@router.get("/suggestions", response_model=list[LearnedSuggestionResponse])
def get_suggestions(
    db: Session = Depends(get_db),
    user: User = Depends(require_founder_plan),
):
    return playbook_service.get_learned_suggestions(user.id, db)


@router.get("/benchmarks/{clause_type}", response_model=CommunityBenchmarkResponse | None)
def get_benchmark(
    clause_type: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_founder_plan),
):
    benchmark = (
        db.query(CommunityBenchmark)
        .filter(CommunityBenchmark.clause_type == clause_type)
        .first()
    )
    if not benchmark:
        return None

    return CommunityBenchmarkResponse(
        clause_type=benchmark.clause_type,
        average_risk_score=benchmark.average_risk_score,
        common_language=benchmark.common_language,
        benchmark_text=benchmark.benchmark_text,
    )
