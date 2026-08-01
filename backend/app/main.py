import logging
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import init_db
from app.routers import ai, analytics, audit, auth, contracts, launch, reports, playbook, feedback, health
from app.services.runtime_service import runtime_service

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    description="Backend for AI Contract Negotiation Platform"
)


@app.on_event("startup")
def startup_checks():
    if settings.AUTO_CREATE_TABLES:
        init_db()
    if settings.ENABLE_STARTUP_VALIDATION:
        runtime_service.startup_log()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if not settings.is_production else [settings.FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def attach_request_id(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response

# Include all routers
app.include_router(health.router)
app.include_router(ai.router)
app.include_router(analytics.router)
app.include_router(launch.router)
app.include_router(audit.router)
app.include_router(auth.router)
app.include_router(contracts.router)
app.include_router(reports.router)
app.include_router(playbook.router)
app.include_router(feedback.router)
