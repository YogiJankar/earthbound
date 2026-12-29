"""Health check and runtime boundary status router."""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.database import get_db

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    settings = get_settings()
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False

    return {
        "status": "ok" if db_ok else "degraded",
        "app": settings.app_name,
        "tagline": settings.app_tagline,
        "environment": settings.earthbound_env,
        "phase": "6-release-prep",
        "database": {
            "connected": db_ok,
            "engine": "sqlite-dev" if settings.is_sqlite else "postgresql-postgis",
        },
        "integrations": {
            "supabase": "configured" if settings.supabase_url and settings.supabase_anon_key else "dev_fallback",
            "google_oauth": "configured" if settings.google_oauth_client_id else "not_configured",
            "ai_mission_engine": "configured" if settings.ai_provider != "disabled" and settings.ai_api_key else "phase5_disabled",
            "payments": f"{settings.payment_provider}:{settings.payment_mode}" if settings.payment_provider != "disabled" else "phase4_sandbox_not_configured",
            "email_smtp": "configured" if settings.smtp_host else "dev_console_mode",
        },
    }
