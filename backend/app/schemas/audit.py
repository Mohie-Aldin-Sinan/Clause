from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    user_id: int | None = None
    contract_id: int | None = None
    action: str
    entity_type: str
    entity_id: str | None = None
    status: str
    request_id: str | None = None
    metadata: dict | None = Field(default=None, alias="event_metadata")
    created_at: datetime | None = None
