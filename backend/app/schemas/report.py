from pydantic import BaseModel
from typing import Dict, Any, List, Optional

class ReportResponse(BaseModel):
    id: int
    contract_id: int
    full_analysis: Dict[str, Any]
    calculated_risk_score: Optional[float]
    playbook_violations: Optional[Dict[str, Any]]

    class Config:
        from_attributes = True
