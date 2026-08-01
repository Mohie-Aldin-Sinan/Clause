from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.config import settings
from app.services.runtime_service import runtime_service

router = APIRouter(tags=["health"])


@router.get("/health")
def basic_health():
    report = runtime_service.config_report()
    return {
        "status": "ok" if report["valid"] else "degraded",
        "project": settings.PROJECT_NAME,
        "environment": settings.ENVIRONMENT,
    }


@router.get("/health/live")
def liveness_check():
    return {"status": "alive", "project": settings.PROJECT_NAME}


@router.get("/health/runtime")
def runtime_check():
    return runtime_service.config_report()


@router.get("/health/ready")
def readiness_check():
    report = runtime_service.readiness_report()
    status_code = 200 if report["status"] != "error" else 503
    return JSONResponse(status_code=status_code, content=report)
