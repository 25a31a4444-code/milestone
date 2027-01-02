"""Tests for Job Description Checker, Why This Match breakdown, What-If Simulator, and Readiness Report."""
from __future__ import annotations

from app.ml.engine import check_job_description, recommend_careers, simulate_what_if

SAMPLE_PROFILE = {
    "full_name": "Test Student",
    "degree": "B.Tech",
    "department": "Computer Science",
    "cgpa": 8.5,
    "cgpa_scale": 10.0,
    "skills": ["Python", "SQL", "Git", "FastAPI"],
    "programming_languages": ["Python", "SQL"],
    "interests": ["backend", "apis"],
    "projects": [{"title": "API Service", "description": "FastAPI backend", "tech_stack": ["Python", "FastAPI", "SQL"]}],
    "certificates": [{"title": "SQL Basics", "issuer": "Kaggle", "skills_covered": ["SQL"]}],
    "target_role": "Backend Engineer",
}


def test_jd_checker_empty_short_unrelated_and_valid():
    # Empty
    empty = check_job_description(SAMPLE_PROFILE, "   ")
    assert empty["status"] == "empty"
    assert empty["match_score"] is None

    # Very short
    short = check_job_description(SAMPLE_PROFILE, "Need python dev")
    assert short["status"] == "too_short"
    assert short["match_score"] is None

    # Unrelated text
    unrelated = check_job_description(
        SAMPLE_PROFILE,
        "Today I walked to the bakery and bought two warm loaves of sourdough bread and a cup of fresh coffee while watching the rain.",
    )
    assert unrelated["status"] == "unrelated"
    assert unrelated["match_score"] is None
    assert unrelated["extracted_skills"] == []

    # Non-tech nursing post mentioning "monitoring vital signs" must NOT match DevOps "Monitoring"
    nurse = check_job_description(
        SAMPLE_PROFILE,
        "We are hiring a Registered Nurse for our hospital ward. Responsibilities include patient care, "
        "administering medication, monitoring vital signs, and updating medical charts.",
    )
    assert nurse["status"] in ("unrelated", "no_skills_detected")
    assert nurse["match_score"] is None
    assert nurse["extracted_skills"] == []

    # Valid job description
    jd = (
        "We are hiring a Backend Engineer to build REST APIs using Python, FastAPI, PostgreSQL, "
        "Docker, and Git. Experience with automated Testing and Kubernetes is a strong plus."
    )
    ok = check_job_description(SAMPLE_PROFILE, jd)
    assert ok["status"] == "ok"
    assert 0.0 <= ok["match_score"] <= 100.0
    assert "not a hiring chance" in ok["score_label"].lower()
    assert "Python" in ok["matching_skills"]
    assert "FastAPI" in ok["matching_skills"]
    assert "Git" in ok["matching_skills"]
    assert "Docker" in ok["missing_skills"]
    assert "PostgreSQL" in ok["missing_skills"]
    assert len(ok["learning_plan"]) > 0
    assert all(step["resource_url"].startswith("https://") for step in ok["learning_plan"])


def test_why_this_match_score_breakdown_sums_honestly():
    recs = recommend_careers(SAMPLE_PROFILE, top_k=5)
    assert len(recs) == 5
    for r in recs:
        sb = r["score_breakdown"]
        assert "not a hiring chance" in sb["score_label"].lower()
        assert sb["skill_coverage"]["max"] == 40.0
        assert sb["tfidf_similarity"]["max"] == 32.0
        assert sb["interest_alignment"]["max"] == 16.0
        assert sb["degree_fit"]["max"] == 12.0
        total_parts = (
            sb["skill_coverage"]["earned"]
            + sb["tfidf_similarity"]["earned"]
            + sb["interest_alignment"]["earned"]
            + sb["degree_fit"]["earned"]
            + sb["target_role_bonus"]["earned"]
        )
        assert abs(min(100.0, total_parts) - r["match_score"]) <= 0.2
        assert sb["per_skill_impact_pts"] > 0
        if r["missing_skills"]:
            assert sb["missing_potential_pts"] > 0


def test_what_if_simulator_does_not_mutate_profile():
    original_skills = list(SAMPLE_PROFILE["skills"])
    res = simulate_what_if(SAMPLE_PROFILE, ["Docker", "PostgreSQL", "Testing", "Python"])
    assert res["saved_to_profile"] is False
    # Python was already owned, so only the 3 new skills should be added
    assert res["simulated_skills_added"] == ["Docker", "PostgreSQL", "Testing"]
    assert res["simulated_readiness"] > res["baseline_readiness"]
    assert res["readiness_delta"] > 0
    assert SAMPLE_PROFILE["skills"] == original_skills
    assert any(c["role_id"] == "backend-engineer" and c["delta"] > 0 for c in res["careers"])


def test_readiness_report_and_jd_endpoints_are_private():
    from fastapi.testclient import TestClient

    from app.core.rate_limit import reset_rate_limits
    from app.db import learning_models  # noqa: F401
    from app.db.base import Base
    from app.db.session import engine
    from app.main import app

    Base.metadata.create_all(bind=engine)
    reset_rate_limits()
    with TestClient(app) as client:
        # Unauthenticated MUST be rejected (private!)
        assert client.get("/api/v1/readiness/report").status_code == 401
        assert client.post("/api/v1/careers/check-jd", json={"text": "Python FastAPI engineer"}).status_code == 401
        assert client.post("/api/v1/careers/simulate", json={"skills": ["Docker"]}).status_code == 401

        demo = client.post("/api/v1/auth/demo")
        assert demo.status_code == 200
        tok = demo.json()["access_token"]
        demo_id = demo.json()["user"]["id"]
        hdr = {"Authorization": f"Bearer {tok}"}

        rep = client.get("/api/v1/readiness/report", headers=hdr)
        assert rep.status_code == 200
        data = rep.json()
        assert data["private_to_user_id"] == demo_id
        assert "not hiring chances" in data["disclaimer"].lower()
        assert len(data["top_careers"]) == 3

        # Verify simulator does not mutate real demo profile skills
        before_skills = set(client.get("/api/v1/profile", headers=hdr).json()["skills"])
        sim = client.post("/api/v1/careers/simulate", headers=hdr, json={"skills": ["Kubernetes", "Terraform"]})
        assert sim.status_code == 200
        assert sim.json()["saved_to_profile"] is False
        after_skills = set(client.get("/api/v1/profile", headers=hdr).json()["skills"])
        assert before_skills == after_skills

        # Verify JD check endpoint returns ok for real JD
        jd_res = client.post(
            "/api/v1/careers/check-jd",
            headers=hdr,
            json={
                "text": "Hiring Software Engineer skilled in Python, FastAPI, SQL, Docker, Kubernetes, and Git for backend APIs."
            },
        )
        assert jd_res.status_code == 200
        assert jd_res.json()["status"] == "ok"
