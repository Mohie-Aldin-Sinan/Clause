from pydantic import BaseModel


class ContractStatusBreakdown(BaseModel):
    processing: int
    completed: int
    error: int


class AnalyticsOverviewResponse(BaseModel):
    contracts_total: int
    reports_total: int
    share_links_total: int
    negotiation_rounds_total: int
    clause_comments_total: int
    clause_decisions_total: int
    average_risk_score: float | None
    high_risk_contracts: int
    contracts_processed: int
    status_breakdown: ContractStatusBreakdown
    ai_metrics: dict
    recent_activity: list[dict]
