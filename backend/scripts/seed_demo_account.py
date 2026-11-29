import asyncio
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.agents.graph import run_contract_pipeline
from app.config import settings
from app.core.security import get_password_hash
from app.database import SessionLocal
from app.models.contract import Contract, ContractStatus
from app.models.report import Report
from app.models.user import PlanType, User
from app.services.storage_service import storage_service


def ensure_demo_user(db):
    user = db.query(User).filter(User.email == settings.DEMO_EMAIL).first()
    if user:
        user.full_name = settings.DEMO_FULL_NAME
        user.company_name = settings.DEMO_COMPANY_NAME
        user.plan = PlanType.founder
        user.is_active = True
        # Always sync the password from settings, so changing DEMO_PASSWORD
        # and re-running the seed actually updates the login.
        user.hashed_password = get_password_hash(settings.DEMO_PASSWORD)
        db.commit()
        db.refresh(user)
        return user

    user = User(
        email=settings.DEMO_EMAIL,
        hashed_password=get_password_hash(settings.DEMO_PASSWORD),
        full_name=settings.DEMO_FULL_NAME,
        company_name=settings.DEMO_COMPANY_NAME,
        plan=PlanType.founder,
        contracts_processed=0,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def ensure_demo_contract(db, user: User):
    existing_contract = (
        db.query(Contract)
        .filter(Contract.user_id == user.id, Contract.title == "Demo Indian SaaS Agreement.pdf")
        .first()
    )
    if existing_contract:
        return existing_contract

    sample_pdf_path = Path(__file__).resolve().parents[2] / "sample_service_agreement.pdf"
    file_bytes = sample_pdf_path.read_bytes()
    file_key = asyncio.run(
        storage_service.upload_file(
            file=file_bytes,
            filename="Demo Indian SaaS Agreement.pdf",
            content_type="application/pdf",
        )
    )

    contract = Contract(
        user_id=user.id,
        title="Demo Indian SaaS Agreement.pdf",
        status=ContractStatus.processing,
        file_key=file_key,
    )
    db.add(contract)
    db.commit()
    db.refresh(contract)
    return contract


def ensure_demo_report(db, contract: Contract):
    existing_report = db.query(Report).filter(Report.contract_id == contract.id).first()
    if existing_report:
        contract.status = ContractStatus.completed
        if contract.overall_risk_score is None:
            contract.overall_risk_score = existing_report.calculated_risk_score
        db.commit()
        return existing_report

    result = run_contract_pipeline(contract.id, db)
    if result.get("error"):
        contract.status = ContractStatus.error
        db.commit()
        raise RuntimeError(result["error"])

    report = db.query(Report).filter(Report.contract_id == contract.id).first()
    contract.status = ContractStatus.completed
    contract.overall_risk_score = result.get("report", {}).get("overall_risk_score", 0.0)
    db.commit()
    return report


def main():
    db = SessionLocal()
    try:
        user = ensure_demo_user(db)
        contract = ensure_demo_contract(db, user)
        report = ensure_demo_report(db, contract)
        print(
            {
                "demo_email": settings.DEMO_EMAIL,
                "demo_password": settings.DEMO_PASSWORD,
                "contract_id": contract.id,
                "report_id": report.id if report else None,
                "status": contract.status.value,
            }
        )
    finally:
        db.close()


if __name__ == "__main__":
    main()
