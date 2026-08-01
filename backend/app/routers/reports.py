from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.contract import Contract
from app.models.report import Report
from app.schemas.report import ReportResponse
from app.dependencies import get_current_user
from app.services.audit_service import audit_service

router = APIRouter(prefix="/api/reports", tags=["reports"])

@router.get("/{report_id}", response_model=ReportResponse)
def get_report(
    report_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    report = db.query(Report).join(Contract).filter(
        Report.id == report_id,
        Contract.user_id == user.id
    ).first()
    
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    audit_service.log_event(
        db,
        action="report.viewed",
        entity_type="report",
        entity_id=report.id,
        user_id=user.id,
        contract_id=report.contract_id,
        request_id=request.state.request_id,
    )
        
    return report

@router.get("/contract/{contract_id}", response_model=ReportResponse)
def get_report_by_contract(
    contract_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    report = db.query(Report).join(Contract).filter(
        Report.contract_id == contract_id,
        Contract.user_id == user.id
    ).first()
    
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    audit_service.log_event(
        db,
        action="report.viewed_by_contract",
        entity_type="report",
        entity_id=report.id,
        user_id=user.id,
        contract_id=report.contract_id,
        request_id=request.state.request_id,
    )
        
    return report
