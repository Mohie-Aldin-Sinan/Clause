from fastapi import APIRouter, Depends

from app.dependencies import require_founder_plan
from app.models.user import User
from app.services.launch_service import launch_service

router = APIRouter(prefix="/api/launch", tags=["launch"])


@router.get("/readiness")
def launch_readiness(user: User = Depends(require_founder_plan)):
    return launch_service.checklist()
