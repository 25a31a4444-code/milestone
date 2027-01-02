from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Ensure backend/app is importable and use an isolated temp SQLite DB for tests
BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

TEST_DB = BACKEND_DIR / "data" / "test_milestone.db"
if TEST_DB.exists():
    TEST_DB.unlink()

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["SCHEDULER_ENABLED"] = "false"
os.environ["ENABLE_LIVE_OPPORTUNITY_FEEDS"] = "false"
os.environ["LLM_PROVIDER"] = "none"

from app.core.config import get_settings  # noqa: E402
get_settings.cache_clear()

from app.db.base import Base  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.ml.train import train_models  # noqa: E402
from app.services.opportunities_sync import seed_curated_opportunities  # noqa: E402
from app.automation.jobs import run_deadline_monitor, run_opportunity_alerts, run_weekly_progress_reports  # noqa: E402
from app.db.models import Notification, Opportunity, User  # noqa: E402
from datetime import date, timedelta  # noqa: E402


@pytest.fixture(scope="module")
def client():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    seed_curated_opportunities(db)
    db.close()
    train_models()
    with TestClient(app) as c:
        yield c
    if TEST_DB.exists():
        try:
            engine.dispose()
            TEST_DB.unlink()
        except OSError:
            pass


def _auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_health_and_honest_llm_status(client):
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert data["ml_ready"] is True
    assert data["llm"]["configured"] is False
    assert data["llm"]["mode"] == "local_structured"


def test_auth_flow_and_password_validation(client):
    from app.core.rate_limit import reset_rate_limits
    reset_rate_limits()
    # Weak password rejected
    bad = client.post("/api/v1/auth/register", json={
        "full_name": "Test Student",
        "email": "weak@milestone.edu",
        "password": "password",
    })
    assert bad.status_code == 400

    # Valid registration
    reg = client.post("/api/v1/auth/register", json={
        "full_name": "Aarav Sharma",
        "email": "aarav@milestone.edu",
        "password": "StrongPassword!2026",
        "college": "NIT Example",
        "degree": "B.Tech",
        "department": "Computer Science",
        "current_year": 3,
        "target_role": "Machine Learning Engineer",
    })
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    assert token

    # Duplicate email rejected
    dup = client.post("/api/v1/auth/register", json={
        "full_name": "Aarav Dup",
        "email": "aarav@milestone.edu",
        "password": "StrongPassword!2026",
    })
    assert dup.status_code == 409

    # Wrong password rejected
    wrong = client.post("/api/v1/auth/login", json={"email": "aarav@milestone.edu", "password": "wrong"})
    assert wrong.status_code == 401

    # Valid login + /me
    login = client.post("/api/v1/auth/login", json={"email": "aarav@milestone.edu", "password": "StrongPassword!2026"})
    assert login.status_code == 200
    me = client.get("/api/v1/auth/me", headers=_auth_header(login.json()["access_token"]))
    assert me.status_code == 200
    assert me.json()["full_name"] == "Aarav Sharma"

    # Password is never stored in plain text
    db = SessionLocal()
    u = db.query(User).filter(User.email == "aarav@milestone.edu").first()
    assert u is not None
    assert "StrongPassword!2026" not in u.password_hash
    assert u.password_hash.startswith("$argon2")
    db.close()


def test_profile_skills_projects_ml_and_roadmap(client):
    login = client.post("/api/v1/auth/login", json={"email": "aarav@milestone.edu", "password": "StrongPassword!2026"})
    hdr = _auth_header(login.json()["access_token"])

    # Update profile
    upd = client.put("/api/v1/profile", headers=hdr, json={
        "cgpa": 8.6,
        "cgpa_scale": 10.0,
        "programming_languages": ["Python", "C++", "SQL"],
        "interests": ["machine learning", "artificial intelligence", "data science"],
        "academic_progress_pct": 68.0,
        "courses_completed": 14,
        "hackathons_participated": 2,
    })
    assert upd.status_code == 200
    assert upd.json()["cgpa"] == 8.6

    # Add skills
    for sk in ["Python", "Pandas", "NumPy", "Scikit-learn", "Git"]:
        rs = client.post("/api/v1/profile/skills", headers=hdr, json={"name": sk, "proficiency": "intermediate"})
        assert rs.status_code == 201

    # Add project & certificate
    rp = client.post("/api/v1/profile/projects", headers=hdr, json={
        "title": "Campus Placement Predictor",
        "description": "End-to-end scikit-learn pipeline with FastAPI",
        "tech_stack": ["Python", "Scikit-learn", "FastAPI"],
        "status": "completed",
    })
    assert rp.status_code == 201

    rc = client.post("/api/v1/profile/certificates", headers=hdr, json={
        "title": "Intro to Machine Learning",
        "issuer": "Kaggle",
        "skills_covered": ["Python", "Machine Learning"],
    })
    assert rc.status_code == 201

    # Edit project & certificate endpoints
    ep = client.put(f"/api/v1/profile/projects/{rp.json()['id']}", headers=hdr, json={
        "title": "Campus Placement Predictor v2",
        "description": "Upgraded pipeline with FastAPI and Docker",
        "tech_stack": ["Python", "Scikit-learn", "FastAPI", "Docker"],
        "status": "completed",
    })
    assert ep.status_code == 200
    assert ep.json()["title"] == "Campus Placement Predictor v2"

    ec = client.put(f"/api/v1/profile/certificates/{rc.json()['id']}", headers=hdr, json={
        "title": "Intro to Machine Learning (Verified)",
        "issuer": "Kaggle",
        "skills_covered": ["Python", "Machine Learning", "Pandas"],
    })
    assert ec.status_code == 200
    assert ec.json()["title"] == "Intro to Machine Learning (Verified)"

    # Resume skill extraction & import
    rext = client.post(
        "/api/v1/profile/resume/extract",
        headers=hdr,
        data={"text": "Built scalable services with Python, Docker, Kubernetes, FastAPI, React, and k8s CI/CD pipelines."},
    )
    assert rext.status_code == 200
    det = set(rext.json()["detected_skills"])
    assert {"Python", "Docker", "Kubernetes", "FastAPI", "React"}.issubset(det)

    rimp = client.post("/api/v1/profile/resume/import", headers=hdr, json={"skills": ["Kubernetes", "Docker"]})
    assert rimp.status_code == 200
    assert rimp.json()["added_count"] >= 1

    # ML status exposes honest evaluation metrics
    ml = client.get("/api/v1/ml/status")
    assert ml.status_code == 200
    assert ml.json()["evaluation"]["evaluation_type"] == "taxonomy_partial_profile_retrieval"
    assert 0.0 <= ml.json()["evaluation"]["recall_at_3"] <= 1.0

    # Career recommendations
    recs = client.get("/api/v1/careers/recommendations", headers=hdr)
    assert recs.status_code == 200
    top_roles = [r["title"] for r in recs.json()["recommendations"]]
    assert any("Machine Learning" in t or "Data" in t for t in top_roles[:3])
    assert "Recommended because" in recs.json()["recommendations"][0]["why_recommended"]

    # Skill gap + roadmap toggle
    gap = client.get("/api/v1/skills/gap", headers=hdr)
    assert gap.status_code == 200
    roadmap = gap.json()["roadmap"]
    assert len(roadmap) > 0
    first_id = roadmap[0]["id"]
    tog = client.post(f"/api/v1/skills/roadmap/{first_id}/toggle", headers=hdr)
    assert tog.status_code == 200
    assert tog.json()["completed"] is True

    # Readiness is explicitly labeled rule-based
    rd = client.get("/api/v1/readiness", headers=hdr)
    assert rd.status_code == 200
    assert rd.json()["score_type"] == "rule_based_explainable"
    assert rd.json()["overall_score"] > 30


def test_opportunities_tracker_and_eligibility(client):
    login = client.post("/api/v1/auth/login", json={"email": "aarav@milestone.edu", "password": "StrongPassword!2026"})
    hdr = _auth_header(login.json()["access_token"])

    # List & filter
    all_opps = client.get("/api/v1/opportunities", headers=hdr)
    assert all_opps.status_code == 200
    items = all_opps.json()["items"]
    assert len(items) >= 15
    assert all(it["source_type"] == "curated_official" for it in items)
    assert all(it["official_url"].startswith("https://") for it in items)

    interns = client.get("/api/v1/opportunities?category=internship&mode=remote", headers=hdr)
    assert interns.status_code == 200
    assert len(interns.json()["items"]) >= 2

    # Save & track through statuses
    opp_id = items[0]["id"]
    assert client.post(f"/api/v1/opportunities/{opp_id}/save", headers=hdr).status_code == 200
    for st in ["interested", "applied", "interview", "selected"]:
        res = client.put(f"/api/v1/applications/{opp_id}", headers=hdr, json={"status": st, "notes": f"Status {st}"})
        assert res.status_code == 200
        assert res.json()["status"] == st

    bad_st = client.put(f"/api/v1/applications/{opp_id}", headers=hdr, json={"status": "ghosted"})
    assert bad_st.status_code == 400

    tracker = client.get("/api/v1/tracker", headers=hdr)
    assert tracker.status_code == 200
    assert tracker.json()["counts"]["selected"] == 1


def test_ai_orchestrator_six_agents_and_fallback(client):
    login = client.post("/api/v1/auth/login", json={"email": "aarav@milestone.edu", "password": "StrongPassword!2026"})
    hdr = _auth_header(login.json()["access_token"])

    chat = client.post("/api/v1/assistant/chat", headers=hdr, json={
        "message": "Which career is suitable for me, what skills should I learn, which internships can I apply for, am I eligible for scholarships, and what hackathons should I try this month?",
    })
    assert chat.status_code == 200
    msg = chat.json()["message"]
    assert msg["mode"] == "local_structured"
    assert "Local Structured Mode" in msg["content"]
    agents = set(msg["agents_invoked"])
    assert {"Skill Agent", "Career Agent", "Internship Agent", "Hackathon Agent", "Scholarship Agent", "Recommendation Agent"}.issubset(agents)


def test_automation_dedupe_and_notifications(client):
    login = client.post("/api/v1/auth/login", json={"email": "aarav@milestone.edu", "password": "StrongPassword!2026"})
    hdr = _auth_header(login.json()["access_token"])

    # Attach a near-term deadline to one tracked opportunity to test deadline monitor
    db = SessionLocal()
    u = db.query(User).filter(User.email == "aarav@milestone.edu").first()
    opp = db.query(Opportunity).first()
    opp.deadline = date.today() + timedelta(days=2)
    db.add(opp)
    db.commit()

    r1 = run_deadline_monitor(db=db, trigger="manual", user_id=u.id)
    r2 = run_deadline_monitor(db=db, trigger="manual", user_id=u.id)
    assert r1["status"] == "success"
    assert r2["notifications_created"] == 0  # Dedupe prevented duplicate!

    run_opportunity_alerts(db=db, trigger="manual", user_id=u.id)
    run_weekly_progress_reports(db=db, trigger="manual", user_id=u.id)
    db.close()

    notifs = client.get("/api/v1/notifications", headers=hdr)
    assert notifs.status_code == 200
    assert notifs.json()["unread_count"] >= 1

    assert client.post("/api/v1/notifications/read-all", headers=hdr).status_code == 200
    assert client.get("/api/v1/notifications", headers=hdr).json()["unread_count"] == 0

    # Web access to automation logs & manual runs is blocked even for admins;
    # scheduled background jobs continue logging internally.
    assert client.get("/api/v1/automation/logs", headers=hdr).status_code == 403
    assert client.post("/api/v1/automation/run/deadline_monitor", headers=hdr).status_code == 403

    db = SessionLocal()
    u = db.query(User).filter(User.email == "aarav@milestone.edu").first()
    u.role = "admin"
    db.add(u)
    db.commit()
    from app.db.models import AutomationLog
    assert db.query(AutomationLog).count() >= 3
    db.close()

    assert client.get("/api/v1/automation/logs", headers=hdr).status_code == 403
