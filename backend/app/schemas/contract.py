from pydantic import BaseModel
from typing import Optional
from app.models.contract import ContractStatus
from datetime import datetime
from typing import Any

class ContractResponse(BaseModel):
    id: int
    title: str
    status: ContractStatus
    overall_risk_score: Optional[float]
    created_at: datetime

    class Config:
        from_attributes = True

class TaskStatusResponse(BaseModel):
    task_id: str
    status: str
    error: Optional[str] = None

class ShareLinkCreate(BaseModel):
    email: Optional[str] = None
    can_edit: bool = False
    expires_in_days: int = 7

class ShareLinkResponse(BaseModel):
    id: int
    email: Optional[str]
    can_edit: bool
    expires_at: Optional[datetime]
    share_url: str

class NegotiationRoundCreate(BaseModel):
    notes: Optional[str] = None
    ai_diff: Optional[dict[str, Any]] = None

class NegotiationRoundResponse(BaseModel):
    id: int
    round_number: int
    notes: Optional[str]
    ai_diff: Optional[dict[str, Any]]
    created_at: datetime

    class Config:
        from_attributes = True


class ClauseCommentCreate(BaseModel):
    content: str
    is_internal: bool = False
    author_name: Optional[str] = None


class ClauseCommentResponse(BaseModel):
    id: int
    clause_index: int
    content: str
    is_internal: bool
    author_type: str
    author_name: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class ClauseDecisionCreate(BaseModel):
    decision: str
    rationale: Optional[str] = None
    negotiation_round_id: Optional[int] = None


class ClauseDecisionResponse(BaseModel):
    id: int
    clause_index: int
    decision: str
    rationale: Optional[str]
    negotiation_round_id: Optional[int]
    created_at: datetime

    class Config:
        from_attributes = True


class ClauseDraftUpdate(BaseModel):
    revised_text: str
    notes: Optional[str] = None


class ClauseDraftResponse(BaseModel):
    clause_index: int
    clause_type: str
    original_text: str
    revised_text: str
    source: str
    notes: Optional[str] = None
    updated_at: Optional[str] = None


class ContractWorkspaceSummaryResponse(BaseModel):
    total_clauses: int
    edited_clause_count: int
    founder_edit_count: int
    counterparty_edit_count: int
    accepted_count: int
    counter_count: int
    escalate_count: int
    reject_count: int
    comment_count: int
    unresolved_clause_count: int
    edited_clause_indexes: list[int]
    accepted_clause_indexes: list[int]
    counter_clause_indexes: list[int]
