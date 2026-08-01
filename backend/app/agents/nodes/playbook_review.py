import logging

from app.agents.state import ContractState
from app.services.playbook_service import playbook_service

logger = logging.getLogger(__name__)


def playbook_review_node(state: ContractState) -> ContractState:
    """
    Founder-specific playbook review between risk scoring and market comparison.
    """
    logger.info("LangGraph Playbook Review")

    clauses = state.get("clauses", [])
    classified_clauses = state.get("classified_clauses", [])
    risk_scores = state.get("risk_scores", {})
    personal_rules = state.get("personal_playbook_rules", [])
    learned_suggestions = state.get("learned_suggestions", [])
    community_benchmarks = state.get("community_benchmarks", {})

    playbook_violations = playbook_service.evaluate_rules(
        rules=personal_rules,
        classified_clauses=classified_clauses,
        clauses=clauses,
        risk_scores=risk_scores,
    )

    playbook_summary = playbook_service.build_playbook_summary(
        personal_rules=personal_rules,
        learned_suggestions=learned_suggestions,
        personal_violations=playbook_violations,
        classified_clauses=classified_clauses,
        community_benchmarks=community_benchmarks,
    )

    return {
        "playbook_violations": playbook_violations,
        "playbook_summary": playbook_summary,
    }
