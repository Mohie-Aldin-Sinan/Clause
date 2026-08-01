import logging

from sqlalchemy import text

from app.config import settings
from app.database import engine

logger = logging.getLogger(__name__)


class RuntimeService:
    def config_report(self) -> dict:
        warnings = []
        errors = []

        if settings.is_production and settings.SECRET_KEY in {
            "",
            "changeme_in_production",
            "replace-with-a-long-random-secret",
        }:
            errors.append("SECRET_KEY must be replaced in production.")

        if settings.FRONTEND_URL.startswith("http://localhost") and settings.is_production:
            warnings.append("FRONTEND_URL still points to localhost in production.")

        if not settings.OPENAI_API_KEY:
            warnings.append("OPENAI_API_KEY is not configured; reasoning quality will be reduced.")

        if settings.uses_local_storage:
            warnings.append("Object storage is using local fallback mode.")

        if not settings.RISK_SCORER_MODEL_PATH:
            warnings.append("RISK_SCORER_MODEL_PATH is not explicitly configured.")

        return {
            "environment": settings.ENVIRONMENT,
            "project_name": settings.PROJECT_NAME,
            "warnings": warnings,
            "errors": errors,
            "valid": not errors,
        }

    def _service_result(self, name: str, status: str, detail: str | None = None) -> dict:
        payload = {"service": name, "status": status}
        if detail:
            payload["detail"] = detail
        return payload

    def database_check(self) -> dict:
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            return self._service_result("database", "ok")
        except Exception as exc:
            logger.warning("Database readiness check failed: %s", exc)
            return self._service_result("database", "error", str(exc))

    def redis_check(self) -> dict:
        try:
            import redis

            client = redis.from_url(settings.REDIS_URL)
            client.ping()
            return self._service_result("redis", "ok")
        except Exception as exc:
            logger.warning("Redis readiness check failed: %s", exc)
            return self._service_result("redis", "error", str(exc))

    def qdrant_check(self) -> dict:
        try:
            from qdrant_client import QdrantClient

            client = QdrantClient(url=settings.QDRANT_URL, api_key=settings.QDRANT_API_KEY)
            client.get_collections()
            return self._service_result("qdrant", "ok")
        except Exception as exc:
            logger.warning("Qdrant readiness check failed: %s", exc)
            return self._service_result("qdrant", "error", str(exc))

    def readiness_report(self) -> dict:
        config = self.config_report()
        services = {
            "database": self.database_check(),
            "redis": self.redis_check(),
            "qdrant": self.qdrant_check(),
        }

        required_services = ["database"]
        if not settings.LOCAL_SYNC_TASKS:
            required_services.append("redis")

        required_ok = all(
            services[name]["status"] == "ok"
            for name in required_services
        ) and config["valid"]

        optional_failures = [
            service for name, service in services.items()
            if name not in {"database", "redis"} and service["status"] != "ok"
        ]

        overall_status = "ok"
        if not required_ok:
            overall_status = "error"
        elif optional_failures or config["warnings"]:
            overall_status = "degraded"

        return {
            "status": overall_status,
            "config": config,
            "services": services,
        }

    def startup_log(self):
        report = self.config_report()
        for warning in report["warnings"]:
            logger.warning("Runtime warning: %s", warning)
        for error in report["errors"]:
            logger.error("Runtime error: %s", error)


runtime_service = RuntimeService()
