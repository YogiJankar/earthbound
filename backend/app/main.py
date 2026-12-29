"""EARTHBOUND FastAPI Application Entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from sqlalchemy import text

from app.core.config import get_settings
from app.db.database import Base, SessionLocal, engine
from app.db.seed import seed_database
from app.db.seed_phase2 import seed_phase2_data
from app.db.seed_phase3 import seed_phase3_data
from app.routers import admin_ops, auth, business, control, health, missions, multiplayer, players, social, world

settings = get_settings()


def _ensure_sqlite_migrations() -> None:
    if not settings.is_sqlite:
        return
    with engine.begin() as conn:
        ma_cols = {row[1] for row in conn.execute(text("PRAGMA table_info(mission_attempts)")).fetchall()}
        if "submitted_at" not in ma_cols:
            conn.execute(text("ALTER TABLE mission_attempts ADD COLUMN submitted_at DATETIME"))
        if "safety_acknowledged" not in ma_cols:
            conn.execute(text("ALTER TABLE mission_attempts ADD COLUMN safety_acknowledged BOOLEAN NOT NULL DEFAULT 0"))
        if "risk_flags" not in ma_cols:
            conn.execute(text("ALTER TABLE mission_attempts ADD COLUMN risk_flags JSON NOT NULL DEFAULT '[]'"))
        tr_cols = {row[1] for row in conn.execute(text("PRAGMA table_info(treasures)")).fetchall()}
        if "qr_token_hash" not in tr_cols:
            conn.execute(text("ALTER TABLE treasures ADD COLUMN qr_token_hash VARCHAR(64)"))
        if "dev_qr_demo" not in tr_cols:
            conn.execute(text("ALTER TABLE treasures ADD COLUMN dev_qr_demo VARCHAR(64)"))


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings.validate_runtime_security()
    Base.metadata.create_all(bind=engine)
    _ensure_sqlite_migrations()
    db = SessionLocal()
    try:
        seed_database(db)
        seed_phase2_data(db)
        seed_phase3_data(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="EARTHBOUND Platform API",
    description="Real-world multiplayer exploration, discovery, mission engine, advertiser ecosystem, and control API. Phase 1 Foundation.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.exception_handler(Exception)
async def safe_exception_handler(_request: Request, _exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected server error occurred. Please try again."},
    )


API_PREFIX = "/api/v1"
app.include_router(health.router, prefix=API_PREFIX)
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(players.router, prefix=API_PREFIX)
app.include_router(world.router, prefix=API_PREFIX)
app.include_router(missions.router, prefix=API_PREFIX)
app.include_router(multiplayer.router, prefix=API_PREFIX)
app.include_router(social.router, prefix=API_PREFIX)
app.include_router(business.router, prefix=API_PREFIX)
app.include_router(control.router, prefix=API_PREFIX)
app.include_router(admin_ops.router, prefix=API_PREFIX)


@app.get("/")
def root():
    return {
        "name": settings.app_name,
        "tagline": settings.app_tagline,
        "docs": "/docs",
        "health": f"{API_PREFIX}/health",
    }
