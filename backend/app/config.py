from pathlib import Path
from typing import Optional

from pydantic import AliasChoices, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "AI Contract Negotiator"
    API_V1_PREFIX: str = "/api"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False
    FRONTEND_URL: str = "http://localhost:5173"
    ENABLE_STARTUP_VALIDATION: bool = True
    AUTO_CREATE_TABLES: bool = False
    LOCAL_SYNC_TASKS: bool = False
    DEMO_EMAIL: str = "demo@contractai.in"
    DEMO_PASSWORD: str = "demo1234"
    DEMO_FULL_NAME: str = "Clause Demo Founder"
    DEMO_COMPANY_NAME: str = "Demo Startup India Pvt Ltd"

    # DB
    DATABASE_URL: str = "postgresql://contract_user:contract_password@localhost:5432/contract_review"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Celery
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"

    # JWT Auth
    SECRET_KEY: str = Field(
        default="changeme_in_production",
        validation_alias=AliasChoices("SECRET_KEY", "JWT_SECRET"),
    )
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7

    # Stripe
    STRIPE_API_KEY: str = ""
    STRIPE_WEBHOOK_SECRET: str = ""
    STRIPE_FOUNDER_PRICE_ID: str = ""
    STRIPE_GROWTH_PRICE_ID: str = ""

    # OpenAI
    OPENAI_API_KEY: str = ""
    REASONING_PROVIDER: str = "offline"
    OLLAMA_BASE_URL: str = "http://127.0.0.1:11434"
    OLLAMA_MODEL: str = "llama3.1:8b"

    # Local ML artifacts
    CLAUSE_CLASSIFIER_CHECKPOINT_PATH: Optional[str] = None
    CLAUSE_CLASSIFIER_TOKENIZER_PATH: Optional[str] = None
    RISK_SCORER_MODEL_PATH: Optional[str] = None

    # Qdrant
    QDRANT_URL: str = "http://localhost:6333"
    QDRANT_API_KEY: Optional[str] = None
    QDRANT_COLLECTION_NAME: str = "market_clauses"

    # S3 / Cloudflare R2
    R2_ACCOUNT_ID: str = ""
    AWS_ACCESS_KEY_ID: str = Field(
        default="",
        validation_alias=AliasChoices("AWS_ACCESS_KEY_ID", "R2_ACCESS_KEY_ID"),
    )
    AWS_SECRET_ACCESS_KEY: str = Field(
        default="",
        validation_alias=AliasChoices("AWS_SECRET_ACCESS_KEY", "R2_SECRET_ACCESS_KEY"),
    )
    AWS_REGION_NAME: str = "auto"
    AWS_ENDPOINT_URL: str = ""
    S3_BUCKET_NAME: str = Field(
        default="contract-uploads",
        validation_alias=AliasChoices("S3_BUCKET_NAME", "R2_BUCKET_NAME"),
    )
    LOCAL_STORAGE_PATH: str = "local_storage"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @model_validator(mode="after")
    def normalize_settings(self):
        if self.DATABASE_URL.startswith("postgres://"):
            self.DATABASE_URL = self.DATABASE_URL.replace("postgres://", "postgresql://", 1)

        if self.R2_ACCOUNT_ID and not self.AWS_ENDPOINT_URL:
            self.AWS_ENDPOINT_URL = f"https://{self.R2_ACCOUNT_ID}.r2.cloudflarestorage.com"

        if self.CELERY_BROKER_URL == "redis://localhost:6379/1" and self.REDIS_URL != "redis://localhost:6379/0":
            self.CELERY_BROKER_URL = self.REDIS_URL

        if self.CELERY_RESULT_BACKEND == "redis://localhost:6379/1" and self.REDIS_URL != "redis://localhost:6379/0":
            self.CELERY_RESULT_BACKEND = self.REDIS_URL

        if self.CLAUSE_CLASSIFIER_CHECKPOINT_PATH is None:
            self.CLAUSE_CLASSIFIER_CHECKPOINT_PATH = str(
                Path(__file__).resolve().parents[1] / "ml" / "models" / "best_clause_classifier_v2.pt"
            )

        if self.CLAUSE_CLASSIFIER_TOKENIZER_PATH is None:
            self.CLAUSE_CLASSIFIER_TOKENIZER_PATH = str(
                Path(__file__).resolve().parents[1] / "ml" / "models" / "clause_tokenizer_v2"
            )

        if self.RISK_SCORER_MODEL_PATH is None:
            self.RISK_SCORER_MODEL_PATH = str(
                Path(__file__).resolve().parents[1] / "ml" / "models" / "xgboost_risk_model.json"
            )

        if self.is_production:
            if self.SECRET_KEY == "changeme_in_production":
                raise ValueError("SECRET_KEY/JWT_SECRET must be set to a secure value in production.")
            if self.FRONTEND_URL.startswith("http://localhost") or self.FRONTEND_URL.startswith("http://127.0.0.1"):
                raise ValueError("FRONTEND_URL must point to the deployed frontend in production.")

        return self

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.lower() == "production"

    @property
    def uses_sqlite(self) -> bool:
        return self.DATABASE_URL.startswith("sqlite")

    @property
    def uses_local_storage(self) -> bool:
        return not self.AWS_ENDPOINT_URL or not self.AWS_ACCESS_KEY_ID or not self.AWS_SECRET_ACCESS_KEY


settings = Settings()
