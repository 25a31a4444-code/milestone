"""Explicitly labelled demo student profile seeder for hackathon/live presentations.

Note:
- Account is clearly flagged `is_demo=True` in the database and badged in the UI.
- Only links to real verified opportunities already in `opportunities` (no fake listings).
"""
from __future__ import annotations

import secrets
from datetime import date, datetime, timezone

from sqlalchemy.orm import Session

from app.automation.jobs import (
    refresh_career_recommendations,
    run_opportunity_alerts,
    run_weekly_progress_reports,
)
from app.core.security import hash_password
from app.db.models import (
    Application,
    CareerPreference,
    Certificate,
    NotificationPreference,
    Opportunity,
    Project,
    RoadmapItem,
    SavedOpportunity,
    Skill,
    StudentProfile,
    StudentSkill,
    User,
)
from app.ml.taxonomy import normalize_skill

DEMO_EMAIL = "demo@milestone.edu"


def _ensure_skill(db: Session, name: str, category: str = "technical") -> Skill:
    norm = normalize_skill(name)
    slug = norm.lower().replace(" ", "-").replace("/", "-")
    sk = db.query(Skill).filter((Skill.name.ilike(norm)) | (Skill.slug == slug)).first()
    if not sk:
        sk = Skill(name=norm, slug=slug, category=category)
        db.add(sk)
        db.flush()
    return sk


def ensure_demo_user(db: Session) -> User:
    user = db.query(User).filter(User.email == DEMO_EMAIL).first()
    if user:
        if user.role != "student":
            user.role = "student"
            db.add(user)
            db.commit()
        return user

    user = User(
        email=DEMO_EMAIL,
        full_name="Ananya Rao",
        password_hash=hash_password(secrets.token_urlsafe(24)),
        is_active=True,
        is_demo=True,
        role="student",
        last_login_at=datetime.now(timezone.utc),
    )
    db.add(user)
    db.flush()

    db.add(
        StudentProfile(
            user_id=user.id,
            college="National Institute of Technology",
            university="NIT Autonomous",
            degree="B.Tech",
            department="Computer Science & Engineering",
            current_year=3,
            graduation_year=2027,
            cgpa=8.82,
            cgpa_scale=10.0,
            programming_languages=["Python", "TypeScript", "SQL", "C++"],
            interests=["machine learning", "artificial intelligence", "full-stack", "open source", "llms"],
            career_goals="Build production AI and full-stack software systems that improve education and developer productivity.",
            achievements=["Smart India Hackathon Finalist", "Open Source Contributor", "Dean's Merit List"],
            preferred_locations=["Bengaluru", "Remote", "Hyderabad"],
            internship_preferences=["Remote", "Hybrid", "Research & Engineering"],
            bio="Demo student profile pre-loaded for hackathon walkthroughs and presentations.",
            academic_progress_pct=74.0,
            courses_completed=18,
            hackathons_participated=3,
        )
    )
    db.add(
        CareerPreference(
            user_id=user.id,
            target_role="AI / Applied LLM Engineer",
            secondary_roles=["Machine Learning Engineer", "Full-Stack Developer"],
            preferred_domains=["AI / ML", "Software Engineering", "Open Source"],
            preferred_modes=["remote", "hybrid", "online"],
            preferred_locations=["Bengaluru", "Remote"],
        )
    )
    db.add(NotificationPreference(user_id=user.id))

    # Rich skill inventory (deliberately leaves a couple realistic gaps for the Skill Gap page!)
    demo_skills = [
        ("Python", "advanced", "language"),
        ("TypeScript", "intermediate", "language"),
        ("SQL", "intermediate", "data"),
        ("React", "intermediate", "frontend"),
        ("FastAPI", "intermediate", "backend"),
        ("REST APIs", "intermediate", "backend"),
        ("Git", "advanced", "tooling"),
        ("Machine Learning", "intermediate", "ai"),
        ("Pandas", "intermediate", "data"),
        ("Scikit-learn", "intermediate", "ai"),
        ("Data Visualization", "intermediate", "data"),
    ]
    for sk_name, level, cat in demo_skills:
        sk = _ensure_skill(db, sk_name, category=cat)
        db.add(StudentSkill(user_id=user.id, skill_id=sk.id, proficiency=level, status="completed", source="demo"))

    # 3 realistic demo projects
    db.add_all([
        Project(
            user_id=user.id,
            title="EduSense Study Copilot",
            description="Semantic note search and flashcard generator using TF-IDF ranking and FastAPI.",
            tech_stack=["Python", "FastAPI", "React", "Scikit-learn"],
            status="completed",
            completed_at=date(2026, 9, 12),
        ),
        Project(
            user_id=user.id,
            title="Campus Transit Tracker",
            description="Real-time shuttle ETA dashboard with responsive mobile UI and route analytics.",
            tech_stack=["TypeScript", "React", "REST APIs", "SQL"],
            status="completed",
            completed_at=date(2026, 6, 20),
        ),
        Project(
            user_id=user.id,
            title="ML Resume Skill Extractor",
            description="Extracts technical competencies from student resumes to detect target-role skill gaps.",
            tech_stack=["Python", "Pandas", "NLP"],
            status="in_progress",
        ),
    ])

    # 2 certificates
    db.add_all([
        Certificate(
            user_id=user.id,
            title="Intro to Machine Learning",
            issuer="Kaggle Learn",
            issue_date=date(2026, 5, 10),
            skills_covered=["Python", "Scikit-learn", "Machine Learning"],
        ),
        Certificate(
            user_id=user.id,
            title="Responsive Web Design & React",
            issuer="freeCodeCamp",
            issue_date=date(2026, 2, 18),
            skills_covered=["HTML", "CSS", "JavaScript", "React"],
        ),
    ])

    # Seed roadmap progress items so Progress rings look alive
    db.add_all([
        RoadmapItem(
            user_id=user.id,
            target_role="ai-engineer",
            skill_name="Prompt Engineering",
            phase_order=1,
            priority="high",
            resource_title="Google AI for Developers — Prompting Guide",
            resource_url="https://ai.google.dev/gemini-api/docs/prompting-strategies",
            estimated_hours=6,
            completed=True,
            completed_at=datetime.now(timezone.utc),
        ),
    ])
    db.flush()

    # Save & track real curated opportunities across multiple pipeline stages
    stage_map = [
        ("curated-gsoc", "applied", "Reviewing open-source org ideas list."),
        ("curated-outreachy", "saved", "Preparing initial contribution window."),
        ("curated-kaggle", "interview", "Active team competition submission."),
        ("curated-mlh", "interested", "Checking upcoming weekend online tracks."),
        ("curated-sih", "selected", "Campus internal shortlist — demo sample status."),
        ("curated-google-research", "saved", "Checking undergraduate research tracks."),
    ]
    for ext_id, status_val, note in stage_map:
        opp = db.query(Opportunity).filter(Opportunity.external_id == ext_id).first()
        if opp:
            db.add(SavedOpportunity(user_id=user.id, opportunity_id=opp.id))
            db.add(
                Application(
                    user_id=user.id,
                    opportunity_id=opp.id,
                    status=status_val,
                    notes=note,
                    applied_at=datetime.now(timezone.utc) if status_val in ("applied", "interview", "selected") else None,
                )
            )

    db.commit()
    db.refresh(user)

    # Populate real ML recommendations & deduplicated alerts
    refresh_career_recommendations(db, user, trigger="event")
    run_opportunity_alerts(db=db, trigger="event", user_id=user.id)
    run_weekly_progress_reports(db=db, trigger="event", user_id=user.id)
    db.refresh(user)
    return user
