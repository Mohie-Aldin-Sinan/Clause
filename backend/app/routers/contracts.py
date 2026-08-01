from datetime import datetime, timedelta, timezone
import copy
import secrets
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from app.database import SessionLocal, get_db
from app.dependencies import check_upload_limits, get_current_user, require_founder_plan
from app.models.contract import Contract, ContractStatus
from app.models.contract import ContractVersion
from app.models.clause import Clause
from app.models.negotiation import ClauseComment, ClauseDecision, NegotiationRound, OtherPartyAccess
from app.models.report import Report
from app.models.user import User
from app.schemas.contract import (
    ContractResponse,
    ClauseCommentCreate,
    ClauseCommentResponse,
    ClauseDecisionCreate,
    ClauseDecisionResponse,
    ClauseDraftResponse,
    ClauseDraftUpdate,
    ContractWorkspaceSummaryResponse,
    NegotiationRoundCreate,
    NegotiationRoundResponse,
    ShareLinkCreate,
    ShareLinkResponse,
    TaskStatusResponse,
)
from app.config import settings
from app.services.storage_service import storage_service
from app.services.audit_service import audit_service
from app.tasks.analysis_tasks import process_contract_task
from app.utils.file_handler import generate_clean_revised_document, generate_redlined_document

router = APIRouter(prefix="/api/contracts", tags=["contracts"])


def _get_owned_contract(db: Session, contract_id: int, user_id: int) -> Contract:
    contract = (
        db.query(Contract)
        .filter(Contract.id == contract_id, Contract.user_id == user_id)
        .first()
    )
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found")
    return contract


def _get_share(db: Session, access_token: str) -> OtherPartyAccess:
    share = (
        db.query(OtherPartyAccess)
        .filter(OtherPartyAccess.access_token == access_token)
        .first()
    )
    if not share:
        raise HTTPException(status_code=404, detail="Shared access link not found")
    if share.expires_at:
        expires_at = share.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at < datetime.now(timezone.utc):
            raise HTTPException(status_code=410, detail="Shared access link has expired")
    return share


def _require_editable_share(db: Session, access_token: str) -> OtherPartyAccess:
    share = _get_share(db, access_token)
    if not share.can_edit:
        raise HTTPException(status_code=403, detail="This shared link is view-only")
    return share


def _get_clause_for_contract(db: Session, contract_id: int, clause_index: int) -> Clause | None:
    latest_version = (
        db.query(ContractVersion)
        .filter(ContractVersion.contract_id == contract_id)
        .order_by(ContractVersion.version_number.desc())
        .first()
    )
    if not latest_version:
        return None

    return (
        db.query(Clause)
        .filter(
            Clause.contract_version_id == latest_version.id,
            Clause.clause_index == clause_index,
        )
        .first()
    )


def _get_contract_report(db: Session, contract_id: int) -> Report:
    report = db.query(Report).filter(Report.contract_id == contract_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not generated yet")
    return report


def _get_report_clause(report: Report, clause_index: int) -> dict:
    analysis = report.full_analysis or {}
    clauses = analysis.get("clause_analysis") or []
    for clause in clauses:
        if clause.get("index") == clause_index:
            return clause
    raise HTTPException(status_code=404, detail="Clause not found in report")


def _replace_report_clause(report: Report, clause_index: int, updated_clause: dict) -> None:
    analysis = copy.deepcopy(report.full_analysis or {})
    clauses = analysis.get("clause_analysis") or []
    replaced = False
    for idx, clause in enumerate(clauses):
        if clause.get("index") == clause_index:
            clauses[idx] = updated_clause
            replaced = True
            break
    if not replaced:
        raise HTTPException(status_code=404, detail="Clause not found in report")
    analysis["clause_analysis"] = clauses
    report.full_analysis = analysis
    flag_modified(report, "full_analysis")


def _build_clause_draft_response(clause: dict, clause_index: int) -> ClauseDraftResponse:
    draft = clause.get("working_copy") or {}
    return ClauseDraftResponse(
        clause_index=clause_index,
        clause_type=clause.get("type", "Unknown"),
        original_text=clause.get("text", ""),
        revised_text=draft.get("revised_text") or clause.get("reasoning", {}).get("suggested_language") or clause.get("text", ""),
        source=draft.get("source", "original"),
        notes=draft.get("notes"),
        updated_at=draft.get("updated_at"),
    )


def _build_workspace_summary(db: Session, contract_id: int, report: Report) -> ContractWorkspaceSummaryResponse:
    clause_analysis = (report.full_analysis or {}).get("clause_analysis") or []
    edited_clause_indexes = []
    founder_edit_count = 0
    counterparty_edit_count = 0

    for clause in clause_analysis:
        working_copy = clause.get("working_copy") or {}
        if working_copy.get("revised_text"):
            edited_clause_indexes.append(clause.get("index"))
            if working_copy.get("source") == "counterparty_edit":
                counterparty_edit_count += 1
            else:
                founder_edit_count += 1

    decisions = (
        db.query(ClauseDecision)
        .filter(ClauseDecision.contract_id == contract_id)
        .order_by(ClauseDecision.created_at.desc(), ClauseDecision.id.desc())
        .all()
    )
    latest_decision_by_clause = {}
    for decision in decisions:
        latest_decision_by_clause.setdefault(decision.clause_index, decision.decision)

    comments_count = (
        db.query(ClauseComment)
        .filter(ClauseComment.contract_id == contract_id)
        .count()
    )

    accepted_clause_indexes = sorted(
        [idx for idx, decision in latest_decision_by_clause.items() if decision == "accept"]
    )
    counter_clause_indexes = sorted(
        [idx for idx, decision in latest_decision_by_clause.items() if decision == "counter"]
    )

    total_clauses = len(clause_analysis)
    edited_clause_set = {idx for idx in edited_clause_indexes if idx is not None}
    resolved_clause_set = set(latest_decision_by_clause.keys())
    unresolved_clause_count = max(total_clauses - len(edited_clause_set.union(resolved_clause_set)), 0)

    return ContractWorkspaceSummaryResponse(
        total_clauses=total_clauses,
        edited_clause_count=len(edited_clause_indexes),
        founder_edit_count=founder_edit_count,
        counterparty_edit_count=counterparty_edit_count,
        accepted_count=sum(1 for decision in latest_decision_by_clause.values() if decision == "accept"),
        counter_count=sum(1 for decision in latest_decision_by_clause.values() if decision == "counter"),
        escalate_count=sum(1 for decision in latest_decision_by_clause.values() if decision == "escalate"),
        reject_count=sum(1 for decision in latest_decision_by_clause.values() if decision == "reject"),
        comment_count=comments_count,
        unresolved_clause_count=unresolved_clause_count,
        edited_clause_indexes=sorted(edited_clause_set),
        accepted_clause_indexes=accepted_clause_indexes,
        counter_clause_indexes=counter_clause_indexes,
    )


@router.get("/", response_model=List[ContractResponse])
def list_contracts(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return (
        db.query(Contract)
        .filter(Contract.user_id == user.id)
        .order_by(Contract.created_at.desc())
        .all()
    )


@router.post("/upload", response_model=TaskStatusResponse)
async def upload_contract(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(check_upload_limits),
):
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Only PDF uploads are supported")

    file_bytes = await file.read()
    file_key = await storage_service.upload_file(
        file_bytes,
        file.filename,
        file.content_type,
    )

    contract = Contract(
        user_id=user.id,
        title=file.filename,
        file_key=file_key,
        status=ContractStatus.processing,
    )
    db.add(contract)
    user.contracts_processed += 1
    db.commit()
    db.refresh(contract)
    audit_service.log_event(
        db,
        action="contract.uploaded",
        entity_type="contract",
        entity_id=contract.id,
        user_id=user.id,
        contract_id=contract.id,
        request_id=request.state.request_id,
        metadata={
            "filename": file.filename,
            "content_type": file.content_type,
            "status": contract.status.value,
        },
    )

    if settings.LOCAL_SYNC_TASKS:
        task = process_contract_task.apply(args=[contract.id])
        result = task.result if isinstance(task.result, dict) else {}
        status = "completed" if result.get("status") == "completed" else "error"
        return TaskStatusResponse(
            task_id=f"local-{contract.id}",
            status=status,
            error=result.get("error"),
        )

    task = process_contract_task.delay(contract.id)
    return TaskStatusResponse(task_id=task.id, status="processing")


@router.get("/tasks/{task_id}/status", response_model=TaskStatusResponse)
def get_task_status(task_id: str):
    if task_id.startswith("local-"):
        try:
            contract_id = int(task_id.split("-", 1)[1])
        except (IndexError, ValueError):
            return TaskStatusResponse(task_id=task_id, status="error", error="Invalid local task ID")

        db = SessionLocal()
        try:
            contract = db.query(Contract).filter(Contract.id == contract_id).first()
            if not contract:
                return TaskStatusResponse(task_id=task_id, status="error", error="Contract not found")

            status_map = {
                ContractStatus.processing: "processing",
                ContractStatus.completed: "completed",
                ContractStatus.error: "error",
            }
            return TaskStatusResponse(
                task_id=task_id,
                status=status_map.get(contract.status, "processing"),
            )
        finally:
            db.close()

    task_result = process_contract_task.AsyncResult(task_id)

    if task_result.state == "PENDING":
        return TaskStatusResponse(task_id=task_id, status="pending")
    if task_result.state in {"STARTED", "RETRY"}:
        return TaskStatusResponse(task_id=task_id, status="processing")
    if task_result.state == "SUCCESS":
        result = task_result.info
        if isinstance(result, dict) and result.get("status") == "error":
            return TaskStatusResponse(
                task_id=task_id,
                status="error",
                error=result.get("error"),
            )
        return TaskStatusResponse(task_id=task_id, status="completed")

    return TaskStatusResponse(
        task_id=task_id,
        status="error",
        error=str(task_result.info),
    )


@router.get("/{contract_id}", response_model=ContractResponse)
def get_contract(
    contract_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return _get_owned_contract(db, contract_id, user.id)


@router.get("/{contract_id}/workspace-summary", response_model=ContractWorkspaceSummaryResponse)
def get_contract_workspace_summary(
    contract_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    _get_owned_contract(db, contract_id, user.id)
    report = _get_contract_report(db, contract_id)
    return _build_workspace_summary(db, contract_id, report)


@router.get("/{contract_id}/redline")
def download_redline(
    contract_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_founder_plan),
):
    contract = _get_owned_contract(db, contract_id, user.id)

    report = db.query(Report).filter(Report.contract_id == contract_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not generated yet")

    docx_bytes = generate_redlined_document(report.full_analysis)
    audit_service.log_event(
        db,
        action="contract.redline_downloaded",
        entity_type="contract",
        entity_id=contract.id,
        user_id=user.id,
        contract_id=contract.id,
        request_id=request.state.request_id,
        metadata={"report_id": report.id},
    )

    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={
            "Content-Disposition": f'attachment; filename="redlined_{contract.title}.docx"'
        },
    )


@router.get("/{contract_id}/revised-draft")
def download_revised_draft(
    contract_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_founder_plan),
):
    contract = _get_owned_contract(db, contract_id, user.id)
    report = _get_contract_report(db, contract_id)
    docx_bytes = generate_clean_revised_document(report.full_analysis)
    audit_service.log_event(
        db,
        action="contract.revised_draft_downloaded",
        entity_type="contract",
        entity_id=contract.id,
        user_id=user.id,
        contract_id=contract.id,
        request_id=request.state.request_id,
        metadata={"report_id": report.id},
    )
    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={
            "Content-Disposition": f'attachment; filename=\"revised_{contract.title}.docx\"'
        },
    )


@router.get("/{contract_id}/rounds", response_model=List[NegotiationRoundResponse])
def list_negotiation_rounds(
    contract_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    _get_owned_contract(db, contract_id, user.id)

    return (
        db.query(NegotiationRound)
        .filter(NegotiationRound.contract_id == contract_id)
        .order_by(NegotiationRound.round_number.desc())
        .all()
    )


@router.post("/{contract_id}/rounds", response_model=NegotiationRoundResponse)
def create_negotiation_round(
    contract_id: int,
    round_in: NegotiationRoundCreate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_founder_plan),
):
    contract = _get_owned_contract(db, contract_id, user.id)

    latest_round = (
        db.query(NegotiationRound)
        .filter(NegotiationRound.contract_id == contract_id)
        .order_by(NegotiationRound.round_number.desc())
        .first()
    )
    round_number = 1 if latest_round is None else latest_round.round_number + 1

    round_row = NegotiationRound(
        contract_id=contract_id,
        round_number=round_number,
        notes=round_in.notes,
        ai_diff=round_in.ai_diff,
    )
    db.add(round_row)
    db.commit()
    db.refresh(round_row)
    audit_service.log_event(
        db,
        action="negotiation.round_created",
        entity_type="negotiation_round",
        entity_id=round_row.id,
        user_id=user.id,
        contract_id=contract_id,
        request_id=request.state.request_id,
        metadata={"round_number": round_row.round_number},
    )
    return round_row


@router.get("/{contract_id}/shares", response_model=List[ShareLinkResponse])
def list_share_links(
    contract_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_founder_plan),
):
    _get_owned_contract(db, contract_id, user.id)

    shares = (
        db.query(OtherPartyAccess)
        .filter(OtherPartyAccess.contract_id == contract_id)
        .order_by(OtherPartyAccess.created_at.desc())
        .all()
    )
    return [
        ShareLinkResponse(
            id=share.id,
            email=share.email,
            can_edit=share.can_edit,
            expires_at=share.expires_at,
            share_url=f"{settings.FRONTEND_URL}/shared/{share.access_token}",
        )
        for share in shares
    ]


@router.post("/{contract_id}/shares", response_model=ShareLinkResponse)
def create_share_link(
    contract_id: int,
    share_in: ShareLinkCreate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_founder_plan),
):
    _get_owned_contract(db, contract_id, user.id)

    expires_at = datetime.now(timezone.utc) + timedelta(days=max(1, min(share_in.expires_in_days, 30)))
    share = OtherPartyAccess(
        contract_id=contract_id,
        access_token=secrets.token_urlsafe(24),
        email=share_in.email,
        can_edit=share_in.can_edit,
        expires_at=expires_at,
    )
    db.add(share)
    db.commit()
    db.refresh(share)
    audit_service.log_event(
        db,
        action="contract.share_link_created",
        entity_type="share_link",
        entity_id=share.id,
        user_id=user.id,
        contract_id=contract_id,
        request_id=request.state.request_id,
        metadata={
            "email": share.email,
            "can_edit": share.can_edit,
            "expires_at": share.expires_at.isoformat() if share.expires_at else None,
        },
    )

    return ShareLinkResponse(
        id=share.id,
        email=share.email,
        can_edit=share.can_edit,
        expires_at=share.expires_at,
        share_url=f"{settings.FRONTEND_URL}/shared/{share.access_token}",
    )


@router.get("/shared/{access_token}")
def get_shared_contract_report(access_token: str, request: Request, db: Session = Depends(get_db)):
    share = _get_share(db, access_token)

    contract = db.query(Contract).filter(Contract.id == share.contract_id).first()
    report = db.query(Report).filter(Report.contract_id == share.contract_id).first()
    if not contract or not report:
        raise HTTPException(status_code=404, detail="Shared contract report not available")

    audit_service.log_event(
        db,
        action="contract.shared_report_viewed",
        entity_type="shared_report",
        entity_id=share.id,
        contract_id=share.contract_id,
        request_id=request.state.request_id,
        metadata={"can_edit": share.can_edit, "email": share.email},
    )

    return {
        "contract": {
            "id": contract.id,
            "title": contract.title,
            "status": contract.status,
            "overall_risk_score": contract.overall_risk_score,
        },
        "share": {
            "email": share.email,
            "can_edit": share.can_edit,
            "expires_at": share.expires_at,
        },
        "report": {
            "id": report.id,
            "contract_id": report.contract_id,
            "full_analysis": report.full_analysis,
            "calculated_risk_score": report.calculated_risk_score,
            "playbook_violations": report.playbook_violations,
        },
    }


@router.get("/{contract_id}/clauses/{clause_index}/comments", response_model=List[ClauseCommentResponse])
def list_clause_comments(
    contract_id: int,
    clause_index: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    _get_owned_contract(db, contract_id, user.id)
    return (
        db.query(ClauseComment)
        .filter(
            ClauseComment.contract_id == contract_id,
            ClauseComment.clause_index == clause_index,
        )
        .order_by(ClauseComment.created_at.asc(), ClauseComment.id.asc())
        .all()
    )


@router.post("/{contract_id}/clauses/{clause_index}/comments", response_model=ClauseCommentResponse)
def create_clause_comment(
    contract_id: int,
    clause_index: int,
    comment_in: ClauseCommentCreate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    _get_owned_contract(db, contract_id, user.id)
    clause = _get_clause_for_contract(db, contract_id, clause_index)
    comment = ClauseComment(
        contract_id=contract_id,
        clause_id=clause.id if clause else None,
        clause_index=clause_index,
        user_id=user.id,
        author_type="founder",
        author_name=user.full_name or user.email,
        content=comment_in.content,
        is_internal=comment_in.is_internal,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    audit_service.log_event(
        db,
        action="clause.comment_created",
        entity_type="clause_comment",
        entity_id=comment.id,
        user_id=user.id,
        contract_id=contract_id,
        request_id=request.state.request_id,
        metadata={"clause_index": clause_index, "is_internal": comment.is_internal},
    )
    return comment


@router.get("/{contract_id}/clauses/{clause_index}/decisions", response_model=List[ClauseDecisionResponse])
def list_clause_decisions(
    contract_id: int,
    clause_index: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    _get_owned_contract(db, contract_id, user.id)
    return (
        db.query(ClauseDecision)
        .filter(
            ClauseDecision.contract_id == contract_id,
            ClauseDecision.clause_index == clause_index,
        )
        .order_by(ClauseDecision.created_at.desc(), ClauseDecision.id.desc())
        .all()
    )


@router.post("/{contract_id}/clauses/{clause_index}/decisions", response_model=ClauseDecisionResponse)
def create_clause_decision(
    contract_id: int,
    clause_index: int,
    decision_in: ClauseDecisionCreate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_founder_plan),
):
    _get_owned_contract(db, contract_id, user.id)
    clause = _get_clause_for_contract(db, contract_id, clause_index)
    decision = ClauseDecision(
        contract_id=contract_id,
        clause_id=clause.id if clause else None,
        clause_index=clause_index,
        negotiation_round_id=decision_in.negotiation_round_id,
        created_by_user_id=user.id,
        decision=decision_in.decision,
        rationale=decision_in.rationale,
    )
    db.add(decision)
    db.commit()
    db.refresh(decision)
    audit_service.log_event(
        db,
        action="clause.decision_created",
        entity_type="clause_decision",
        entity_id=decision.id,
        user_id=user.id,
        contract_id=contract_id,
        request_id=request.state.request_id,
        metadata={"clause_index": clause_index, "decision": decision.decision},
    )
    return decision


@router.get("/{contract_id}/clauses/{clause_index}/draft", response_model=ClauseDraftResponse)
def get_clause_draft(
    contract_id: int,
    clause_index: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    _get_owned_contract(db, contract_id, user.id)
    report = _get_contract_report(db, contract_id)
    clause = _get_report_clause(report, clause_index)
    return _build_clause_draft_response(clause, clause_index)


@router.put("/{contract_id}/clauses/{clause_index}/draft", response_model=ClauseDraftResponse)
def save_clause_draft(
    contract_id: int,
    clause_index: int,
    draft_in: ClauseDraftUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_founder_plan),
):
    _get_owned_contract(db, contract_id, user.id)
    report = _get_contract_report(db, contract_id)
    clause = copy.deepcopy(_get_report_clause(report, clause_index))

    revised_text = draft_in.revised_text.strip()
    if not revised_text:
        raise HTTPException(status_code=400, detail="Revised clause text cannot be empty")

    clause["working_copy"] = {
        "revised_text": revised_text,
        "source": "founder_edit",
        "notes": draft_in.notes,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    _replace_report_clause(report, clause_index, clause)
    db.add(report)
    db.commit()
    db.refresh(report)

    audit_service.log_event(
        db,
        action="clause.draft_saved",
        entity_type="clause_draft",
        entity_id=report.id,
        user_id=user.id,
        contract_id=contract_id,
        request_id=request.state.request_id,
        metadata={"clause_index": clause_index},
    )

    return _build_clause_draft_response(_get_report_clause(report, clause_index), clause_index)


@router.delete("/{contract_id}/clauses/{clause_index}/draft", response_model=ClauseDraftResponse)
def reset_clause_draft(
    contract_id: int,
    clause_index: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_founder_plan),
):
    _get_owned_contract(db, contract_id, user.id)
    report = _get_contract_report(db, contract_id)
    clause = copy.deepcopy(_get_report_clause(report, clause_index))
    clause.pop("working_copy", None)
    _replace_report_clause(report, clause_index, clause)
    db.add(report)
    db.commit()
    db.refresh(report)

    audit_service.log_event(
        db,
        action="clause.draft_reset",
        entity_type="clause_draft",
        entity_id=report.id,
        user_id=user.id,
        contract_id=contract_id,
        request_id=request.state.request_id,
        metadata={"clause_index": clause_index},
    )

    return _build_clause_draft_response(_get_report_clause(report, clause_index), clause_index)


@router.get("/shared/{access_token}/clauses/{clause_index}/comments", response_model=List[ClauseCommentResponse])
def list_shared_clause_comments(
    access_token: str,
    clause_index: int,
    db: Session = Depends(get_db),
):
    share = _get_share(db, access_token)
    return (
        db.query(ClauseComment)
        .filter(
            ClauseComment.contract_id == share.contract_id,
            ClauseComment.clause_index == clause_index,
            ClauseComment.is_internal.is_(False),
        )
        .order_by(ClauseComment.created_at.asc(), ClauseComment.id.asc())
        .all()
    )


@router.post("/shared/{access_token}/clauses/{clause_index}/comments", response_model=ClauseCommentResponse)
def create_shared_clause_comment(
    access_token: str,
    clause_index: int,
    comment_in: ClauseCommentCreate,
    request: Request,
    db: Session = Depends(get_db),
):
    share = _get_share(db, access_token)
    clause = _get_clause_for_contract(db, share.contract_id, clause_index)
    comment = ClauseComment(
        contract_id=share.contract_id,
        clause_id=clause.id if clause else None,
        clause_index=clause_index,
        other_party_access_id=share.id,
        author_type="counterparty",
        author_name=comment_in.author_name or share.email or "Counterparty reviewer",
        content=comment_in.content,
        is_internal=False,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    audit_service.log_event(
        db,
        action="clause.shared_comment_created",
        entity_type="clause_comment",
        entity_id=comment.id,
        contract_id=share.contract_id,
        request_id=request.state.request_id,
        metadata={"clause_index": clause_index, "share_id": share.id},
    )
    return comment


@router.get("/shared/{access_token}/clauses/{clause_index}/draft", response_model=ClauseDraftResponse)
def get_shared_clause_draft(
    access_token: str,
    clause_index: int,
    db: Session = Depends(get_db),
):
    share = _get_share(db, access_token)
    report = _get_contract_report(db, share.contract_id)
    clause = _get_report_clause(report, clause_index)
    return _build_clause_draft_response(clause, clause_index)


@router.put("/shared/{access_token}/clauses/{clause_index}/draft", response_model=ClauseDraftResponse)
def save_shared_clause_draft(
    access_token: str,
    clause_index: int,
    draft_in: ClauseDraftUpdate,
    request: Request,
    db: Session = Depends(get_db),
):
    share = _require_editable_share(db, access_token)
    report = _get_contract_report(db, share.contract_id)
    clause = copy.deepcopy(_get_report_clause(report, clause_index))

    revised_text = draft_in.revised_text.strip()
    if not revised_text:
        raise HTTPException(status_code=400, detail="Revised clause text cannot be empty")

    clause["working_copy"] = {
        "revised_text": revised_text,
        "source": "counterparty_edit",
        "notes": draft_in.notes,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    _replace_report_clause(report, clause_index, clause)
    db.add(report)
    db.commit()
    db.refresh(report)

    audit_service.log_event(
        db,
        action="clause.shared_draft_saved",
        entity_type="clause_draft",
        entity_id=report.id,
        contract_id=share.contract_id,
        request_id=request.state.request_id,
        metadata={"clause_index": clause_index, "share_id": share.id},
    )
    return _build_clause_draft_response(_get_report_clause(report, clause_index), clause_index)
