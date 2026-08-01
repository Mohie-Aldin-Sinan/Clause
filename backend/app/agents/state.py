from typing import TypedDict

class ContractState(TypedDict):
    contract_id: int
    user_id: int
    raw_text: str
    pages_data: list[dict]
    
    # List of clauses extracted
    clauses: list[str]
    clause_pages: list[int | None]
    
    # List of dicts with 'clause_index', 'clause_type', 'labels'
    classified_clauses: list[dict]
    
    # Dict mapping clause_index to risk score
    risk_scores: dict[int, float]
    risk_details: dict[int, dict]
    
    # List of expected clauses that were not found (e.g., missing Indemnification)
    missing_clauses: list[str]
    
    # Market comparison results: dict mapping clause_index to comparison snippet/benchmark
    comparisons: dict[int, str]
    
    # GPT Reasoning output dict mapping clause_index -> {explanation, worst_case, suggested}
    reasoning: dict[int, dict]
    
    # Playbook violations found mapping clause_index -> list of violation descriptions
    playbook_violations: dict[int, list[str]]
    personal_playbook_rules: list[dict]
    learned_suggestions: list[dict]
    community_benchmarks: dict[str, dict]
    playbook_summary: dict
    
    # Whether validation passed for hallucinatory text
    # True if passed, False if halted/failed
    validated: bool
    validation_issues: list[str]
    ai_system_summary: dict

    # Final output report
    report: dict
    
    # Any pipeline errors
    error: str | None
