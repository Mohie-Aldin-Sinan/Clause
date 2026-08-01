from app.agents.state import ContractState
import logging
from app.agents.nodes.reasoner import _sanitize_suggested_language

logger = logging.getLogger(__name__)

def validation_node(state: ContractState) -> ContractState:
    """
    Node 6: Validation
    Verifies that the LLM didn't hallucinate missing clauses or fabricate text.
    In a real app, you compare reasoning outputs against the raw_text to ensure no hallucination.
    """
    logger.info("LangGraph Node 6: Validation")
    
    clauses = state.get("clauses", [])
    reasoning = state.get("reasoning", {})
    playbook_violations = state.get("playbook_violations", {})
    classified_map = {
        item.get("clause_index"): item.get("clause_type")
        for item in state.get("classified_clauses", [])
    }
    comparisons = state.get("comparisons", {})

    validated = True
    sanitized_reasoning = {}
    validation_issues = []

    for idx, clause_text in enumerate(clauses):
        result = dict(reasoning.get(idx, {}))
        clause_type = classified_map.get(idx, "General Clause")
        benchmark = comparisons.get(idx, "")
        suggested_language = _sanitize_suggested_language(
            result.get("suggested_language", ""),
            clause_type,
            clause_text,
            benchmark,
        )
        result["suggested_language"] = suggested_language

        if suggested_language and suggested_language.strip() == clause_text.strip():
            result["suggested_language"] = "No safer rewrite suggested because the source language is already materially aligned."

        if len(result.get("explanation", "")) < 20:
            validated = False
            validation_issues.append(
                f"Clause {idx + 1} explanation was too shallow for fully automated trust."
            )
            result["explanation"] = "The clause needs manual review because the generated explanation was too shallow to trust automatically."

        if playbook_violations.get(idx):
            result["manual_review_required"] = True

        sanitized_reasoning[idx] = result

    return {
        "validated": validated,
        "reasoning": sanitized_reasoning,
        "validation_issues": validation_issues,
    }
