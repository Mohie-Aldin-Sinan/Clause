from langgraph.graph import StateGraph, END
from sqlalchemy.orm import Session
from app.agents.state import ContractState
from app.agents.nodes.ingestion import ingestion_node
from app.agents.nodes.classifier import classification_node
from app.agents.nodes.risk_scorer import risk_scoring_node
from app.agents.nodes.playbook_review import playbook_review_node
from app.agents.nodes.market_comparison import market_comparison_node
from app.agents.nodes.reasoner import reasoning_node
from app.agents.nodes.validator import validation_node
from app.agents.nodes.reporter import reporter_node

from app.models.contract import Contract
from app.models.contract import ContractVersion
from app.models.report import Report
from app.models.clause import Clause
from app.services.storage_service import storage_service
from app.utils.pdf_parser import parse_pdf_text_with_pages
from app.services.ai_system_service import ai_system_service
from app.services.playbook_service import playbook_service
import logging

logger = logging.getLogger(__name__)

def build_graph() -> StateGraph:
    workflow = StateGraph(ContractState)
    
    # Add nodes
    workflow.add_node("ingestion", ingestion_node)
    workflow.add_node("classification", classification_node)
    workflow.add_node("risk_scoring", risk_scoring_node)
    workflow.add_node("playbook_review", playbook_review_node)
    workflow.add_node("market_comparison", market_comparison_node)
    workflow.add_node("reasoning_step", reasoning_node)
    workflow.add_node("validation", validation_node)
    workflow.add_node("reporter", reporter_node)
    
    # Define edges
    # The playbook node runs before ingestion realistically, but we pass it as a pre-step 
    # outside the graph to filter / flag things, or we can make it a node.
    # The prompt says: "Pre: Playbook check... Before the pipeline runs, the contract is checked against the founder's personal playbook rules."
    # So the graph is 7 nodes.
    
    workflow.set_entry_point("ingestion")
    workflow.add_edge("ingestion", "classification")
    workflow.add_edge("classification", "risk_scoring")
    workflow.add_edge("risk_scoring", "playbook_review")
    workflow.add_edge("playbook_review", "market_comparison")
    workflow.add_edge("market_comparison", "reasoning_step")
    workflow.add_edge("reasoning_step", "validation")
    workflow.add_edge("validation", "reporter")
    workflow.add_edge("reporter", END)
    
    return workflow.compile()

compiled_graph = build_graph()

def run_contract_pipeline(contract_id: int, db: Session) -> dict:
    """
    Entry point for the analysis task.
    """
    contract = db.query(Contract).filter(Contract.id == contract_id).first()
    if not contract:
        return {"error": "Contract not found"}
        
    try:
        # 1. Download file from R2
        file_bytes = storage_service.download_file(contract.file_key)
        
        # 2. Extract Text
        pages_data = parse_pdf_text_with_pages(file_bytes)
        raw_text = " ".join([p["text"] for p in pages_data])
        
        # 3. Pre-flight Playbook Context
        playbook_context = playbook_service.build_playbook_context(contract.user_id, db)
        
        # 4. Initialize State
        community_benchmarks = playbook_service.get_community_benchmarks_by_types([], db)
        initial_state = {
            "contract_id": contract_id,
            "user_id": contract.user_id,
            "raw_text": raw_text,
            "pages_data": pages_data,
            "playbook_violations": {},
            "playbook_summary": {},
            "validation_issues": [],
            "ai_system_summary": ai_system_service.overview(),
            "community_benchmarks": community_benchmarks,
            **playbook_context,
        }
        
        # 5. Run Graph
        result = compiled_graph.invoke(initial_state)

        classified_clauses = result.get("classified_clauses", [])
        risk_scores = result.get("risk_scores", {})
        clauses = result.get("clauses", [])
        clause_pages = result.get("clause_pages", [])
        clause_types = [item["clause_type"] for item in classified_clauses]
        result["community_benchmarks"] = playbook_service.get_community_benchmarks_by_types(
            clause_types,
            db,
        )
        result["playbook_violations"] = playbook_service.evaluate_rules(
            rules=result.get("personal_playbook_rules", []),
            classified_clauses=classified_clauses,
            clauses=clauses,
            risk_scores=risk_scores,
        )
        result["playbook_summary"] = playbook_service.build_playbook_summary(
            personal_rules=result.get("personal_playbook_rules", []),
            learned_suggestions=result.get("learned_suggestions", []),
            personal_violations=result.get("playbook_violations", {}),
            classified_clauses=classified_clauses,
            community_benchmarks=result.get("community_benchmarks", {}),
        )
        report_data = result.get("report", {})
        report_data["playbook_violations"] = result["playbook_violations"]
        report_data.setdefault("executive_summary", {})
        report_data["executive_summary"]["playbook_summary"] = result["playbook_summary"]

        for clause_entry in report_data.get("clause_analysis", []):
            clause_index = clause_entry.get("index")
            clause_type = clause_entry.get("type")
            clause_entry["playbook_flags"] = result["playbook_violations"].get(clause_index, [])
            clause_entry["community_benchmark"] = result["community_benchmarks"].get(clause_type)

        result["report"] = report_data

        # 6. Save Report and Clauses to DB
        report_data = result.get("report", {})
        latest_version = (
            db.query(ContractVersion)
            .filter(ContractVersion.contract_id == contract_id)
            .order_by(ContractVersion.version_number.desc())
            .first()
        )
        version_number = 1 if latest_version is None else latest_version.version_number + 1

        contract_version = ContractVersion(
            contract_id=contract_id,
            version_number=version_number,
            file_key=contract.file_key,
            notes="Initial automated analysis import",
        )
        db.add(contract_version)
        db.flush()

        for classified_clause in classified_clauses:
            idx = classified_clause["clause_index"]
            reasoning = result.get("reasoning", {}).get(idx, {})
            db.add(
                Clause(
                    contract_version_id=contract_version.id,
                    page_number=clause_pages[idx] if idx < len(clause_pages) else None,
                    clause_index=idx,
                    raw_text=clauses[idx],
                    clause_type=classified_clause["clause_type"],
                    risk_score=risk_scores.get(idx),
                    explanation=reasoning.get("explanation"),
                    worst_case_scenario=reasoning.get("worst_case_scenario"),
                    suggested_language=reasoning.get("suggested_language"),
                    is_hallucinated=0 if result.get("validated", False) else 1,
                )
            )

        db_report = Report(
            contract_id=contract_id,
            full_analysis=report_data,
            calculated_risk_score=report_data.get("overall_risk_score", 0.0),
            playbook_violations=result.get("playbook_violations", {})
        )
        db.add(db_report)
        
        # Note: In a real app we'd also hydrate the Clause table for granular feedback tracking.
        db.commit()
        
        return result
        
    except Exception as e:
        logger.exception(f"Pipeline error for contract {contract_id}: {e}")
        return {"error": str(e)}
