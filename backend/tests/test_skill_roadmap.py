"""Tests for Skill Gap Matrix, Adaptive Roadmap, Multi-Goal, Custom Mode & Gamification."""
from __future__ import annotations

import os
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

TEST_DB = BACKEND_DIR / "data" / "test_skill_roadmap.db"
if TEST_DB.exists():
    TEST_DB.unlink()

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["SCHEDULER_ENABLED"] = "false"
os.environ["ENABLE_LIVE_OPPORTUNITY_FEEDS"] = "false"
os.environ["LLM_PROVIDER"] = "none"

from app.core.config import get_settings  # noqa: E402
get_settings.cache_clear()

from app.db.base import Base  # noqa: E402
from app.db import learning_models  # noqa: E402,F401
from app.db.session import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.services.learning_seed import seed_learning_catalog  # noqa: E402
from app.services.opportunities_sync import seed_curated_opportunities  # noqa: E402


@pytest.fixture(scope="module")
def client():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    seed_curated_opportunities(db)
    seed_learning_catalog(db)
    db.close()
    with TestClient(app) as c:
        yield c
    if TEST_DB.exists():
        try:
            engine.dispose()
            TEST_DB.unlink()
        except OSError:
            pass


def test_skill_gap_matrix_resume_capping_adaptive_and_custom_roadmap(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Roadmap User", "email": "rm@milestone.edu", "password": "StrongPassword!2026"},
    )
    hdr = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # Import Python from resume ONLY -> must NOT be marked Intermediate/Advanced/Possessed!
    client.post("/api/v1/profile/resume/import", headers=hdr, json={"skills": ["Python"]})

    gap = client.get("/api/v1/skills/gap?role=backend-engineer", headers=hdr).json()
    assert "skill_matrix" in gap
    assert "dependency_edges" in gap
    py_row = next(r for r in gap["skill_matrix"] if r["skill_name"] == "Python")
    assert py_row["current_level"] == 1  # Capped at Beginner!
    assert py_row["evidence_tier"] == "insufficient_evidence"
    assert "Python" in gap["summary_buckets"]["insufficient_evidence"]

    # Adaptive AI Roadmap orders prerequisites (Python before FastAPI)
    plan = client.post(
        "/api/v1/skills/roadmap/generate",
        headers=hdr,
        json={
            "role": "Python Backend Developer",
            "daily_hours": 2.0,
            "pace": "steady",
            "experience_level": "beginner",
            "target_date": (date.today() + timedelta(days=90)).isoformat(),
        },
    ).json()
    names = [p["skill_name"] for p in plan["phases"]]
    if "Python" in names and "FastAPI" in names:
        assert names.index("Python") < names.index("FastAPI")
    assert plan["total_estimated_hours"] > 0

    # Duplicate already-in-roadmap item returns 409 Conflict
    dup = client.post(
        "/api/v1/skills/roadmap/custom",
        headers=hdr,
        json={"target_role": "backend-engineer", "skill_name": "Redis", "priority": "medium", "estimated_hours": 8},
    )
    assert dup.status_code == 409

    # Custom roadmap add + delete
    added = client.post(
        "/api/v1/skills/roadmap/custom",
        headers=hdr,
        json={"target_role": "backend-engineer", "skill_name": "GraphQL", "priority": "medium", "estimated_hours": 8},
    )
    assert added.status_code == 201
    new_id = added.json()["id"]
    assert client.delete(f"/api/v1/skills/roadmap/{new_id}", headers=hdr).status_code == 200

    # Multi-goal save & fetch
    mg = client.post(
        "/api/v1/skills/multi-goal",
        headers=hdr,
        json={"target_role": "Backend Engineer", "secondary_roles": ["Data Analyst", "AI / Applied LLM Engineer"]},
    ).json()
    assert len(mg["secondary_roles"]) == 2

    # Meaningful gamification returns honest 0 streak for fresh user
    gam = client.get("/api/v1/skills/gamification", headers=hdr).json()
    assert gam["streak_days"] == 0
    assert gam["earned_badges_count"] == 0
