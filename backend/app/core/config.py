"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    earthbound_env: str = "development"
    app_name: str = "EARTHBOUND"
    app_tagline: str = "THE WORLD IS YOUR PLAYGROUND."
    frontend_url: str = "http://localhost:5173"
    backend_url: str = "http://localhost:8000"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173"

    # Security & JWT
    jwt_secret_key: str = "dev-only-insecure-secret-change-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7
    rate_limit_auth_per_minute: int = 30

    # Database (SQLite dev fallback; PostgreSQL/PostGIS for Supabase prod)
    database_url: str = "sqlite:///./earthbound_dev.db"

    # Integration boundaries
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    google_oauth_client_id: str = ""
    ai_provider: str = "disabled"
    ai_api_key: str = ""
    ai_model: str = ""
    ai_timeout_seconds: float = 20.0
    payment_provider: str = "disabled"
    payment_mode: str = "sandbox"
    payment_key_id: str = ""
    payment_key_secret: str = ""
    payment_webhook_secret: str = ""
    smtp_host: str = ""

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_dev(self) -> bool:
        return self.earthbound_env.lower() in {"development", "dev", "test", "testing"}

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    def validate_runtime_security(self) -> None:
        if not self.is_dev:
            insecure = self.jwt_secret_key == "dev-only-insecure-secret-change-in-production"
            if insecure or len(self.jwt_secret_key) < 32:
                raise RuntimeError(
                    "Refusing to start in non-development mode with a default or weak JWT_SECRET_KEY "
                    "(minimum 32 characters required)."
                )


@lru_cache
def get_settings() -> Settings:
    return Settings()


BASE_DIR = Path(__file__).resolve().parents[2]
