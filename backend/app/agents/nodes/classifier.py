from app.agents.state import ContractState
from app.ml.clause_classifier import classifier
import logging

logger = logging.getLogger(__name__)

def classification_node(state: ContractState) -> ContractState:
    """
    Node 2: Classification
    Iterate over clauses and classify them using fine-tuned DistilBERT (41 CUAD categories).
    """
    logger.info("LangGraph Node 2: Classification")
    
    clauses = state.get("clauses", [])
    classified_clauses = []
    
    for i, clause_text in enumerate(clauses):
        res = classifier.classify(clause_text)
        classified_clauses.append({
            "clause_index": i,
            "clause_type": res["primary_category"],
            "labels": res["probabilities"],
            "confidence_score": res.get("top_score", 0.0),
            "confidence_gap": res.get("confidence_gap", 0.0),
            "confidence_band": res.get("confidence_band", "LOW"),
            "inference_source": res.get("inference_source", "unknown"),
            "detected_signals": res.get("detected_signals", []),
            "top_predictions": res.get("top_predictions", []),
        })

    found_types = set()
    for clause in classified_clauses:
        found_types.add(clause["clause_type"])
        found_types.update(clause.get("detected_signals", []))

    missing = []
    crucial_clauses = [
        "Governing Law",
        "Limitation Of Liability",
        "Cap On Liability",
        "Termination For Convenience",
    ]
    for clause_type in crucial_clauses:
        if clause_type not in found_types:
            missing.append(clause_type)
        
    return {
        "classified_clauses": classified_clauses,
        "missing_clauses": missing
    }
