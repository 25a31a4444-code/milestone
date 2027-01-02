from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import assistant, auth, automation, intelligence, learning, opportunities, profile, progress
from app.db import learning_models  # noqa: F401 - ensure all tables registered
from app.services.learning_seed import seed_learning_catalog
from app.services.accuracy_engine import run_accuracy_evaluations
from app.automation.scheduler import get_scheduler_status, start_scheduler, stop_scheduler
from app.core.config import get_settings
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.ml.engine import load_ml_bundle
from app.services.email_service import get_email_status
from app.services.llm_client import get_llm_status
from app.db.models import User
from app.services.opportunities_sync import seed_curated_opportunities
from app.services.hackathon_lifecycle import sync_all_hackathon_statuses

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # 1. Ensure schema exists (migrations remain authoritative via Alembic)
    Base.metadata.create_all(bind=engine)

    # 2. Seed verified curated official opportunity catalog & learning catalog idempotently
    db = SessionLocal()
    try:
        added = seed_curated_opportunities(db)
        logger.info("Verified catalog ready (%d newly added).", added)
        hc_sync = sync_all_hackathon_statuses(db, trigger="event")
        logger.info("Hackathon lifecycle synced (%s).", hc_sync["status_counts"])
        l_counts = seed_learning_catalog(db)
        logger.info("Verified learning catalog ready (%s).", l_counts)
        if db.query(learning_models.ModelEvaluation).count() == 0:
            run_accuracy_evaluations(db)
            logger.info("Initial honest accuracy evaluation snapshot created.")
        if settings.ADMIN_EMAIL.strip():
            admin_email = settings.ADMIN_EMAIL.strip().lower()
            admin_user = db.query(User).filter(User.email == admin_email, User.is_demo.is_(False)).first()
            if admin_user and admin_user.role != "admin":
                admin_user.role = "admin"
                db.add(admin_user)
                db.commit()
                logger.info("Promoted configured ADMIN_EMAIL account to admin role.")
    finally:
        db.close()

    # 3. Warm/train ML TF-IDF artifacts
    _, meta = load_ml_bundle()
    logger.info("ML matcher loaded (vocab=%s, trained_at=%s).", meta.get("vocabulary_size"), meta.get("trained_at"))

    # 4. Start lightweight APScheduler automation
    start_scheduler()

    yield

    stop_scheduler()


app = FastAPI(
    title="MILESTONE API",
    description="AI-Powered Education-to-Employment Intelligence System",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_origin_regex=r"^https://milestone(-[a-z0-9-]+)?\.vercel\.app$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

API_PREFIX = "/api/v1"
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(profile.router, prefix=API_PREFIX)
app.include_router(intelligence.router, prefix=API_PREFIX)
app.include_router(opportunities.router, prefix=API_PREFIX)
app.include_router(assistant.router, prefix=API_PREFIX)
app.include_router(automation.router, prefix=API_PREFIX)
app.include_router(progress.router, prefix=API_PREFIX)
app.include_router(learning.router, prefix=API_PREFIX)


@app.get("/")
def root():
    return {
        "name": settings.APP_NAME,
        "tagline": settings.APP_TAGLINE,
        "version": settings.APP_VERSION,
        "docs": "/docs",
    }


@app.get(f"{API_PREFIX}/health")
def health():
    _, ml_meta = load_ml_bundle()
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "llm": get_llm_status(),
        "email": get_email_status(),
        "ml_ready": bool(ml_meta.get("vocabulary_size")),
        "scheduler": get_scheduler_status(),
    }
