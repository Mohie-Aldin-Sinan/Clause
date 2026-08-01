from pydantic import BaseModel, Field


class PlaybookRuleBase(BaseModel):
    clause_type: str = Field(..., min_length=1, max_length=100)
    condition: str = Field(..., min_length=1, max_length=255)
    threshold: float | None = None
    action: str = Field(..., min_length=1, max_length=255)


class PlaybookRuleCreate(PlaybookRuleBase):
    pass


class PlaybookRuleUpdate(BaseModel):
    clause_type: str | None = Field(default=None, min_length=1, max_length=100)
    condition: str | None = Field(default=None, min_length=1, max_length=255)
    threshold: float | None = None
    action: str | None = Field(default=None, min_length=1, max_length=255)
    is_active: bool | None = None


class PlaybookRuleResponse(PlaybookRuleBase):
    id: int
    is_active: bool

    class Config:
        from_attributes = True


class LearnedSuggestionResponse(BaseModel):
    id: int
    clause_type: str
    rejection_count: int
    suggested_rule: str | None = None
    is_accepted: bool


class CommunityBenchmarkResponse(BaseModel):
    clause_type: str
    average_risk_score: float | None = None
    common_language: str | None = None
    benchmark_text: str | None = None
