from app.agents.state import ContractState
import logging

logger = logging.getLogger(__name__)


def _build_priority_reason(clause_entry: dict) -> str:
    flags = clause_entry.get("playbook_flags", [])
    reasoning = clause_entry.get("reasoning", {})
    risk_level = clause_entry.get("risk_level", "LOW")

    if flags:
        return flags[0]
    if reasoning.get("worst_case_scenario"):
        return reasoning["worst_case_scenario"]
    if reasoning.get("explanation"):
        return reasoning["explanation"]
    if risk_level == "HIGH":
        return "High-risk wording with material downside if accepted as-is."
    if risk_level == "MEDIUM":
        return "Commercially meaningful clause that should be tightened before signature."
    return "Review this clause during negotiation to confirm it matches the commercial understanding."

def reporter_node(state: ContractState) -> ContractState:
    """
    Node 7: Reporter
    Structures the final report dict and calculates overall risk score.
    """
    logger.info("LangGraph Node 7: Reporter")
    
    risk_scores = state.get("risk_scores", {})
    if not risk_scores:
        overall_score = 0.0
    else:
        overall_score = sum(risk_scores.values()) / len(risk_scores)
        
    report = {
        "overall_risk_score": overall_score,
        "missing_clauses": state.get("missing_clauses", []),
        "playbook_violations": state.get("playbook_violations", {}),
        "validated": state.get("validated", False),
        "executive_summary": {},
        "clause_analysis": []
    }
    
    clauses = state.get("clauses", [])
    clause_pages = state.get("clause_pages", [])
    classified = state.get("classified_clauses", [])
    reasoning = state.get("reasoning", {})
    comparisons = state.get("comparisons", {})
    risk_details = state.get("risk_details", {})
    playbook_violations = state.get("playbook_violations", {})
    playbook_summary = state.get("playbook_summary", {})
    community_benchmarks = state.get("community_benchmarks", {})
    validation_issues = state.get("validation_issues", [])
    ai_system_summary = state.get("ai_system_summary", {})

    high_risk_count = 0
    medium_risk_count = 0
    top_clause_types = {}
    priority_candidates = []
    benchmark_hits = 0
    fallback_classifications = 0
    
    for c in classified:
        idx = c["clause_index"]
        detail = risk_details.get(idx, {})
        risk_level = detail.get("risk_level", "LOW")
        if risk_level == "HIGH":
            high_risk_count += 1
        elif risk_level == "MEDIUM":
            medium_risk_count += 1

        top_clause_types[c["clause_type"]] = top_clause_types.get(c["clause_type"], 0) + 1
        clause_record = {
            "index": idx,
            "page_number": clause_pages[idx] if idx < len(clause_pages) else None,
            "text": clauses[idx],
            "type": c["clause_type"],
            "classification_confidence": {
                "score": c.get("confidence_score", 0.0),
                "gap": c.get("confidence_gap", 0.0),
                "band": c.get("confidence_band", "LOW"),
                "source": c.get("inference_source", "unknown"),
                "detected_signals": c.get("detected_signals", []),
                "top_predictions": c.get("top_predictions", []),
            },
            "risk_score": risk_scores.get(idx, 0.0),
            "risk_level": risk_level,
            "risk_signals": detail.get("feature_summary", []),
            "risk_features": detail.get("features", {}),
            "risk_model_source": detail.get("model_source"),
            "playbook_flags": playbook_violations.get(idx, []),
            "community_benchmark": community_benchmarks.get(c["clause_type"]),
            "market_benchmark": comparisons.get(idx),
            "reasoning": reasoning.get(idx, {})
        }
        report["clause_analysis"].append(clause_record)

        if clause_record["market_benchmark"] and clause_record["market_benchmark"] != "No market benchmark available.":
            benchmark_hits += 1
        if clause_record["classification_confidence"]["source"] != "ml_model":
            fallback_classifications += 1
        priority_score = clause_record["risk_score"]
        if clause_record["playbook_flags"]:
            priority_score += 0.12
        if c["clause_type"] in {
            "Cap On Liability",
            "Limitation Of Liability",
            "Termination For Convenience",
            "Anti-Assignment",
            "Change Of Control",
            "Renewal Term",
            "Governing Law",
            "Confidentiality",
            "Fees / Payment",
        }:
            priority_score += 0.08

        priority_candidates.append(
            {
                "clause_index": idx,
                "clause_type": c["clause_type"],
                "risk_score": clause_record["risk_score"],
                "risk_level": risk_level,
                "priority_score": round(priority_score, 4),
                "reason": _build_priority_reason(clause_record),
                "founder_action": clause_record["reasoning"].get("founder_action")
                or "Review and negotiate the wording before signature.",
                "suggested_language": clause_record["reasoning"].get("suggested_language"),
            }
        )

    priority_candidates.sort(key=lambda item: item["priority_score"], reverse=True)
    top_priorities = priority_candidates[:5]
    review_posture = (
        "Escalate to legal counsel before signature."
        if overall_score >= 0.65 or high_risk_count >= 3
        else "Negotiate the highlighted clauses before signing."
        if overall_score >= 0.35 or medium_risk_count >= 2
        else "Commercially reasonable overall, but still review the highlighted clauses before signature."
    )
    trust_summary = {
        "validated_output": state.get("validated", False),
        "benchmark_hits": benchmark_hits,
        "fallback_classifications": fallback_classifications,
        "reasoning_mode": ai_system_summary.get("pipeline", {}).get("reasoning_provider", "offline"),
        "validation_issue_count": len(validation_issues),
    }

    report["executive_summary"] = {
        "total_clauses": len(classified),
        "high_risk_clauses": high_risk_count,
        "medium_risk_clauses": medium_risk_count,
        "review_posture": review_posture,
        "top_clause_types": sorted(
            [
                {"clause_type": clause_type, "count": count}
                for clause_type, count in top_clause_types.items()
            ],
            key=lambda item: item["count"],
            reverse=True,
        )[:5],
        "recommendation": (
            "Escalate to legal review before signing."
            if overall_score >= 0.65
            else "Negotiate highlighted clauses before signing."
            if overall_score >= 0.35
            else "Low overall risk, but review highlighted points before signature."
        ),
        "top_negotiation_priorities": top_priorities,
        "trust_summary": trust_summary,
        "playbook_summary": playbook_summary,
        "validation_issues": validation_issues,
        "ai_system_summary": ai_system_summary,
    }
        
    return {"report": report}
