"""Comprehensive test suite for MILESTONE Learning Progress & AI Accuracy Systems."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

TEST_DB = BACKEND_DIR / "data" / "test_learning_accuracy.db"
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


def _register_and_headers(client: TestClient, email: str, name: str) -> dict:
    r = client.post(
        "/api/v1/auth/register",
        json={"full_name": name, "email": email, "password": "StrongPassword!2026"},
    )
    assert r.status_code == 201
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_weighted_progress_video_resume_and_dedupe(client):
    hdr = _register_and_headers(client, "learner1@milestone.edu", "Learner One")

    courses = client.get("/api/v1/learning/courses", headers=hdr).json()["items"]
    py_course = next(c for c in courses if c["slug"] == "python-programming")
    detail = client.get(f"/api/v1/learning/courses/{py_course['id']}", headers=hdr).json()

    all_lessons = [l for m in detail["modules"] for l in m["lessons"]]
    first_lesson = all_lessons[0]
    video_lesson = next(l for l in all_lessons if l["lesson_type"] == "video")
    optional_lesson = next(l for l in all_lessons if l["is_optional"])

    # 1. Completing optional lesson must NOT increase required course %
    opt_res = client.post(
        f"/api/v1/learning/lessons/{optional_lesson['id']}/complete",
        headers=hdr,
        json={"time_spent_seconds": 300},
    ).json()
    assert opt_res["course_completion_pct"] == 0.0

    # 2. Completing a required 15% lesson raises progress to exactly 15.0%
    r1 = client.post(
        f"/api/v1/learning/lessons/{first_lesson['id']}/complete",
        headers=hdr,
        json={"time_spent_seconds": 600},
    ).json()
    assert r1["course_completion_pct"] == 15.0
    assert r1["duplicate_prevented"] is False

    # 3. Duplicate completion must be prevented and NOT double-count
    r2 = client.post(
        f"/api/v1/learning/lessons/{first_lesson['id']}/complete",
        headers=hdr,
        json={"time_spent_seconds": 0},
    ).json()
    assert r2["duplicate_prevented"] is True
    assert r2["course_completion_pct"] == 15.0

    # 4. Video resume: partial watch (40%) saves position & does NOT mark complete
    vp1 = client.post(
        f"/api/v1/learning/videos/{video_lesson['id']}/progress",
        headers=hdr,
        json={"position_seconds": 240, "duration_seconds": 600, "watched_delta_seconds": 240},
    ).json()
    assert vp1["last_position_seconds"] == 240
    assert vp1["completed"] is False
    assert vp1["completion_pct"] == 40.0

    # 5. Watching past 80% threshold marks video completed & updates course (15 + 15 = 30%)
    vp2 = client.post(
        f"/api/v1/learning/videos/{video_lesson['id']}/progress",
        headers=hdr,
        json={"position_seconds": 540, "duration_seconds": 600, "watched_delta_seconds": 300},
    ).json()
    assert vp2["completed"] is True

    # 6. Replaying completed video increments replay_count WITHOUT duplicating progress
    vp3 = client.post(
        f"/api/v1/learning/videos/{video_lesson['id']}/progress",
        headers=hdr,
        json={"position_seconds": 60, "duration_seconds": 600, "watched_delta_seconds": 60},
    ).json()
    assert vp3["replay_count"] == 1

    updated = client.get(f"/api/v1/learning/courses/{py_course['id']}", headers=hdr).json()
    assert updated["completion_pct"] == 30.0

    # 7. Skill mastery rule: watching videos alone MUST NOT mark Python as mastered!
    skills = client.get("/api/v1/learning/skills", headers=hdr).json()["items"]
    py_skill = next(s for s in skills if s["skill_name"] == "Python")
    assert py_skill["is_mastered"] is False
    assert py_skill["proficiency"] != "mastered"


def test_assessments_sandbox_mastery_and_course_completion(client):
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "learner1@milestone.edu", "password": "StrongPassword!2026"},
    )
    hdr = {"Authorization": f"Bearer {login.json()['access_token']}"}
    assessments = client.get("/api/v1/learning/assessments", headers=hdr).json()["items"]

    # Quiz grading: ensure correct_index is NOT leaked to frontend
    py_quiz = next(a for a in assessments if a["slug"] == "quiz-python-core")
    assert all("correct_index" not in q for q in py_quiz["questions"])

    q_res = client.post(
        f"/api/v1/learning/assessments/{py_quiz['id']}/submit",
        headers=hdr,
        json={"answers": {"q1": 2, "q2": 2, "q3": 0, "q4": 1}, "time_spent_seconds": 180},
    ).json()
    assert q_res["score_pct"] == 100.0
    assert q_res["passed"] is True

    # Coding sandbox MUST block forbidden imports (security)
    py_code = next(a for a in assessments if a["slug"] == "coding-python-helpers")
    bad = client.post(
        f"/api/v1/learning/assessments/{py_code['id']}/submit",
        headers=hdr,
        json={"code": "import os\ndef is_palindrome(t): return True"},
    ).json()
    assert bad["passed"] is False
    assert "Disallowed syntax" in bad["feedback"]["error"]

    # Valid solution passes all edge-case test cases
    good = client.post(
        f"/api/v1/learning/assessments/{py_code['id']}/submit",
        headers=hdr,
        json={"code": py_code["starter_code"], "time_spent_seconds": 300},
    ).json()
    assert good["score_pct"] == 100.0
    assert good["passed"] is True

    # Now Python HAS passing quiz + coding proof -> MUST be mastered!
    skills = client.get("/api/v1/learning/skills", headers=hdr).json()["items"]
    py_skill = next(s for s in skills if s["skill_name"] == "Python")
    assert py_skill["is_mastered"] is True
    assert py_skill["evidence_level"] == "assessment_demonstrated"

    # Interview rubric check
    iv = next(a for a in assessments if a["slug"] == "interview-backend-ml")
    iv_res = client.post(
        f"/api/v1/learning/assessments/{iv['id']}/submit",
        headers=hdr,
        json={
            "answer_text": (
                "First I build a FastAPI validation pipeline using TF-IDF and cosine similarity with joblib persistence "
                "and automated evaluation tests. Because external APIs can fail with timeouts or missing keys, I add "
                "explicit fallback handling, logging, authentication, and database caching. Therefore we measure metrics honestly."
            )
        },
    ).json()
    assert iv_res["evaluation_method"] == "predefined_rubric"
    assert iv_res["passed"] is True

    # Complete remaining required Python lessons -> verify 100% completion
    courses = client.get("/api/v1/learning/courses", headers=hdr).json()["items"]
    py_course = next(c for c in courses if c["slug"] == "python-programming")
    detail = client.get(f"/api/v1/learning/courses/{py_course['id']}", headers=hdr).json()
    for m in detail["modules"]:
        for l in m["lessons"]:
            if not l["is_optional"] and not l["completed"]:
                client.post(f"/api/v1/learning/lessons/{l['id']}/complete", headers=hdr, json={"time_spent_seconds": 300})
    done_course = client.get(f"/api/v1/learning/courses/{py_course['id']}", headers=hdr).json()
    assert done_course["status"] == "completed"
    assert done_course["completion_pct"] == 100.0

    # Analytics & overview reflect real learning time
    ov = client.get("/api/v1/learning/overview", headers=hdr).json()
    assert ov["total_learning_hours"] > 0
    assert ov["courses"]["completed"] == 1
    an = client.get("/api/v1/learning/analytics", headers=hdr).json()
    assert len(an["daily"]) == 7
    assert len(an["weekly"]) == 4


def test_accuracy_honesty_resume_validation_and_privacy(client):
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "learner1@milestone.edu", "password": "StrongPassword!2026"},
    )
    hdr1 = {"Authorization": f"Bearer {login.json()['access_token']}"}
    hdr2 = _register_and_headers(client, "learner2@milestone.edu", "Learner Two")

    # Privacy: Learner 2 must start with 0 completed lessons & 0 courses done
    ov2 = client.get("/api/v1/learning/overview", headers=hdr2).json()
    assert ov2["lessons"]["completed"] == 0
    assert ov2["courses"]["completed"] == 0

    # Unauthenticated request denied
    assert client.get("/api/v1/learning/overview").status_code == 401

    # Resume validation flags missing sections & explicit vs inferred alias matches
    rext = client.post(
        "/api/v1/profile/resume/extract",
        headers=hdr1,
        data={"text": "Used k8s and js and Python Python to build microservices."},
    ).json()
    assert "validation" in rext
    assert "Education" in rext["validation"]["missing_sections"]
    assert "Kubernetes" in rext["validation"]["inferred_alias_matches"]
    assert any(d["skill"] == "Python" for d in rext["validation"]["duplicate_mentions"])

    # Accuracy dashboard reports honest Insufficient data for low feedback & unreviewed resumes
    acc = client.get("/api/v1/accuracy/dashboard", headers=hdr1).json()
    by_group = {e["metric_group"]: e for e in acc["latest"]}
    assert by_group["career_recommendation"]["sufficient_data"] is True
    assert by_group["skill_extraction"]["metrics"]["f1_score"] > 0.8
    assert by_group["user_feedback"]["sufficient_data"] is False
    assert by_group["user_feedback"]["metrics"]["status"] == "Insufficient data"
    assert by_group["resume_parsing"]["sufficient_data"] is False

    # Recommendation evidence exposes uncalibrated confidence disclaimer
    ev = client.get("/api/v1/accuracy/evidence", headers=hdr1).json()["items"]
    assert len(ev) > 0
    assert ev[0]["confidence_status"] == "uncalibrated_hybrid_score"
    assert "NOT a hiring probability" in ev[0]["confidence_message"]
