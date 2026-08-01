from app.tasks.celery_app import celery_app
from app.database import SessionLocal
from app.models.contract import Contract, ContractStatus
from app.services.audit_service import audit_service
import logging
# We will import the graph runner from agents.graph in Phase 3
# from app.agents.graph import run_contract_pipeline

logger = logging.getLogger(__name__)

@celery_app.task(bind=True)
def process_contract_task(self, contract_id: int):
    """
    Celery task that runs the 7-node LangGraph pipeline for a contract.
    """
    logger.info(f"Starting analysis for contract_id={contract_id}")
    
    db = SessionLocal()
    contract = db.query(Contract).filter(Contract.id == contract_id).first()
    
    if not contract:
        logger.error(f"Contract {contract_id} not found in DB.")
        db.close()
        return {"status": "error", "message": "Contract not found"}

    try:
        audit_service.log_event(
            db,
            action="analysis.started",
            entity_type="contract",
            entity_id=contract.id,
            user_id=contract.user_id,
            contract_id=contract.id,
            metadata={"celery_task_id": self.request.id},
        )
        # In a real run, this is where the pipeline executes.
        # We will fully implement this via the graph runner in Phase 3.
        from app.agents.graph import run_contract_pipeline
        
        result_state = run_contract_pipeline(contract_id, db)
        
        # After pipeline finishes:
        if result_state.get("error"):
            contract.status = ContractStatus.error
            db.commit()
            audit_service.log_event(
                db,
                action="analysis.failed",
                entity_type="contract",
                entity_id=contract.id,
                user_id=contract.user_id,
                contract_id=contract.id,
                status="error",
                metadata={"error": result_state["error"], "celery_task_id": self.request.id},
            )
            return {"status": "error", "error": result_state["error"]}
        
        contract.status = ContractStatus.completed
        contract.overall_risk_score = result_state.get("report", {}).get("overall_risk_score", 0.0)
        db.commit()
        audit_service.log_event(
            db,
            action="analysis.completed",
            entity_type="contract",
            entity_id=contract.id,
            user_id=contract.user_id,
            contract_id=contract.id,
            metadata={
                "celery_task_id": self.request.id,
                "overall_risk_score": contract.overall_risk_score,
            },
        )
        
        logger.info(f"Successfully processed contract_id={contract_id}")
        return {"status": "completed", "contract_id": contract_id}
        
    except Exception as e:
        logger.exception(f"Exception during contract processing: {e}")
        contract.status = ContractStatus.error
        db.commit()
        audit_service.log_event(
            db,
            action="analysis.failed",
            entity_type="contract",
            entity_id=contract.id,
            user_id=contract.user_id,
            contract_id=contract.id,
            status="error",
            metadata={"error": str(e), "celery_task_id": self.request.id},
        )
        return {"status": "error", "error": str(e)}
    finally:
        db.close()
