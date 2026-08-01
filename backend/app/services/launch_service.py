from app.config import settings
from app.services.ai_system_service import ai_system_service
from app.services.runtime_service import runtime_service


class LaunchService:
    def _status(self, name: str, passed: bool, detail: str, action: str | None = None) -> dict:
        payload = {
            "name": name,
            "status": "ready" if passed else "blocked",
            "detail": detail,
        }
        if action:
            payload["action"] = action
        return payload

    def checklist(self) -> dict:
        config = runtime_service.config_report()
        ai = ai_system_service.diagnostics()

        checks = [
            self._status(
                "environment",
                settings.is_production,
                f"ENVIRONMENT={settings.ENVIRONMENT}",
                "Set ENVIRONMENT=production before user launch" if not settings.is_production else None,
            ),
            self._status(
                "secret_key",
                settings.SECRET_KEY not in {
                    "",
                    "changeme_in_production",
                    "replace-with-a-long-random-secret",
                },
                "JWT secret configured",
                "Replace SECRET_KEY with a long random value" if settings.SECRET_KEY in {
                    "",
                    "changeme_in_production",
                    "replace-with-a-long-random-secret",
                } else None,
            ),
            self._status(
                "frontend_url",
                not settings.FRONTEND_URL.startswith("http://localhost"),
                settings.FRONTEND_URL,
                "Point FRONTEND_URL to the deployed frontend domain" if settings.FRONTEND_URL.startswith("http://localhost") else None,
            ),
            self._status(
                "openai_api",
                bool(settings.OPENAI_API_KEY),
                "OpenAI API key present" if settings.OPENAI_API_KEY else "OpenAI API key missing",
                "Set OPENAI_API_KEY for full reasoning quality" if not settings.OPENAI_API_KEY else None,
            ),
            self._status(
                "storage",
                not settings.uses_local_storage,
                "Cloud storage configured" if not settings.uses_local_storage else "Local storage fallback active",
                "Configure Cloudflare R2 credentials and endpoint" if settings.uses_local_storage else None,
            ),
            self._status(
                "stripe",
                bool(settings.STRIPE_API_KEY and settings.STRIPE_WEBHOOK_SECRET),
                "Stripe keys configured" if settings.STRIPE_API_KEY and settings.STRIPE_WEBHOOK_SECRET else "Stripe keys incomplete",
                "Set STRIPE_API_KEY and STRIPE_WEBHOOK_SECRET before enabling paid plans"
                if not (settings.STRIPE_API_KEY and settings.STRIPE_WEBHOOK_SECRET) else None,
            ),
            self._status(
                "stripe_prices",
                bool(settings.STRIPE_FOUNDER_PRICE_ID and settings.STRIPE_GROWTH_PRICE_ID),
                "Stripe price IDs configured"
                if settings.STRIPE_FOUNDER_PRICE_ID and settings.STRIPE_GROWTH_PRICE_ID
                else "Stripe plan price IDs are missing",
                "Set STRIPE_FOUNDER_PRICE_ID and STRIPE_GROWTH_PRICE_ID for checkout"
                if not (settings.STRIPE_FOUNDER_PRICE_ID and settings.STRIPE_GROWTH_PRICE_ID) else None,
            ),
            self._status(
                "classifier_artifact",
                ai["artifacts"]["classifier_ready"],
                "Classifier artifact detected" if ai["artifacts"]["classifier_ready"] else "Classifier artifact missing",
                "Mount best_clause_classifier.pt and clause_tokenizer in production"
                if not ai["artifacts"]["classifier_ready"] else None,
            ),
            self._status(
                "risk_model_artifact",
                ai["artifacts"]["risk_model_ready"],
                "Risk model artifact detected" if ai["artifacts"]["risk_model_ready"] else "Risk model artifact missing",
                "Mount xgboost_risk_model.json in production"
                if not ai["artifacts"]["risk_model_ready"] else None,
            ),
        ]

        runtime = runtime_service.readiness_report()
        runtime_checks = [
            self._status(
                name,
                details["status"] == "ok",
                details.get("detail", details["status"]),
            )
            for name, details in runtime["services"].items()
        ]

        all_checks = checks + runtime_checks
        blocked = [check for check in all_checks if check["status"] == "blocked"]

        return {
            "status": "ready" if not blocked else "blocked",
            "blocked_count": len(blocked),
            "checks": all_checks,
            "next_actions": [check["action"] for check in blocked if check.get("action")],
        }


launch_service = LaunchService()
