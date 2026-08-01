from fastapi import APIRouter

from app.services.ai_system_service import ai_system_service

router = APIRouter(prefix="/api/ai", tags=["ai"])


@router.get("/overview")
def ai_overview():
    return ai_system_service.overview()


@router.get("/diagnostics")
def ai_diagnostics():
    return ai_system_service.diagnostics()
