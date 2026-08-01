from app.agents.state import ContractState
from app.ml.risk_scorer import risk_scorer as xgb_scorer
import logging

logger = logging.getLogger(__name__)

def risk_scoring_node(state: ContractState) -> ContractState:
    """
    Node 3: Risk Scoring
    Uses XGBoost on 10 engineered features per clause.
    """
    logger.info("LangGraph Node 3: Risk Scoring")
    
    clauses = state.get("clauses", [])
    classified = state.get("classified_clauses", [])
    
    risk_scores = {}
    risk_details = {}
    
    for c in classified:
        idx = c["clause_index"]
        c_type = c["clause_type"]
        text = clauses[idx]
        
        detail = xgb_scorer.score_with_details(text, c_type)
        risk_scores[idx] = detail["risk_score"]
        risk_details[idx] = detail
        
    return {
        "risk_scores": risk_scores,
        "risk_details": risk_details,
    }
