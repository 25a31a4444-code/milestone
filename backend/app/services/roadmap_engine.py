"""Structured Skill Framework, Gap Priority Engine, Adaptive Roadmap & Meaningful Gamification.

Design invariants:
- Never assume a skill is mastered merely because it appears in a resume.
- Resume/self-reported mentions cap at evidence level `self_reported` (Beginner/Basic max without proof).
- Verified assessments, coding exercises, projects, and certificates raise proficiency levels honestly.
- Adaptive remediation pulls directly from failed `AssessmentAttempt` records in the DB.
- Gamification rewards only real learning/assessment/project milestones (never spam clicks).
"""
from __future__ import annotations

import math
from datetime import date, timedelta
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.db.learning_models import (
    Assessment,
    AssessmentAttempt,
    LearningActivity,
    StudentCourseProgress,
    StudentLessonProgress,
    StudentSkillProgress,
)
from app.db.models import User
from app.ml.taxonomy import (
    CAREER_ROLES,
    find_career_role,
    get_resource_for_skill,
    normalize_skill,
)

# 5-level proficiency scale
LEVEL_LABELS = {
    0: "Not Started",
    1: "Beginner",
    2: "Basic",
    3: "Intermediate",
    4: "Advanced",
}

# Real skill prerequisite graph (child -> required prerequisites)
PREREQUISITE_MAP: Dict[str, List[str]] = {
    "TypeScript": ["JavaScript"],
    "React": ["HTML", "CSS", "JavaScript"],
    "React Native": ["JavaScript", "React"],
    "Node.js": ["JavaScript"],
    "FastAPI": ["Python", "REST APIs"],
    "PostgreSQL": ["SQL"],
    "Pandas": ["Python", "NumPy"],
    "Scikit-learn": ["Python", "NumPy", "Pandas"],
    "Machine Learning": ["Python", "Statistics", "NumPy"],
    "Deep Learning": ["Python", "Machine Learning"],
    "PyTorch": ["Python", "Machine Learning"],
    "TensorFlow": ["Python", "Machine Learning"],
    "NLP": ["Python", "Machine Learning"],
    "LLMs": ["Python", "NLP"],
    "MLOps": ["Machine Learning", "Docker", "Git"],
    "Kubernetes": ["Docker", "Linux"],
    "CI/CD": ["Git", "Linux"],
    "Terraform": ["AWS", "Linux"],
    "OWASP": ["Networking", "Cybersecurity"],
    "System Design": ["REST APIs", "SQL"],
    "Algorithms": ["Data Structures"],
}

# Friendly career search aliases
ROLE_ALIASES: Dict[str, str] = {
    "python backend developer": "backend-engineer",
    "full stack developer": "fullstack-developer",
    "java developer": "software-engineer",
    "ai/ml engineer": "ml-engineer",
    "cloud engineer": "cloud-devops-engineer",
    "devops engineer": "cloud-devops-engineer",
    "cybersecurity engineer": "cybersecurity-analyst",
}


def resolve_role(identifier: str) -> Dict[str, Any]:
    low = (identifier or "").strip().lower()
    if low in ROLE_ALIASES:
        role = find_career_role(ROLE_ALIASES[low])
        if role:
            return role
    return find_career_role(identifier) or CAREER_ROLES[0]


def _assess_single_skill(
    db: Session,
    user: User,
    skill_name: str,
) -> Dict[str, Any]:
    norm = normalize_skill(skill_name)
    low = norm.lower()

    evidence_sources: List[str] = []
    # 1. Profile / resume / roadmap self-report
    prof_entry = next(
        (ss for ss in (user.skills or []) if ss.skill and ss.skill.name.lower() == low),
        None,
    )
    is_resume = bool(prof_entry and prof_entry.source == "resume")
    if prof_entry:
        evidence_sources.append(
            "Resume mention (unverified)" if is_resume else f"Profile ({prof_entry.proficiency})"
        )

    # 2. Project evidence
    has_project = any(
        low in [normalize_skill(t).lower() for t in (p.tech_stack or [])]
        for p in (user.projects or [])
    )
    if has_project:
        evidence_sources.append("Project tech stack")

    # 3. Certificate evidence
    has_cert = any(
        low in [normalize_skill(s).lower() for s in (c.skills_covered or [])]
        for c in (user.certificates or [])
    )
    if has_cert:
        evidence_sources.append("Certificate listed")

    # 4. Learning activities / completed lessons
    lesson_done = (
        db.query(StudentLessonProgress)
        .filter(StudentLessonProgress.user_id == user.id, StudentLessonProgress.completed.is_(True))
        .count()
    )
    ssp = (
        db.query(StudentSkillProgress)
        .filter(StudentSkillProgress.user_id == user.id, StudentSkillProgress.skill_name.ilike(norm))
        .first()
    )
    if ssp and ssp.activities_completed > 0:
        evidence_sources.append(f"{ssp.activities_completed}/{ssp.activities_required} learning activities")

    # 5. Verified assessments (quiz / coding / interview)
    attempts = (
        db.query(AssessmentAttempt)
        .join(Assessment, Assessment.id == AssessmentAttempt.assessment_id)
        .filter(AssessmentAttempt.user_id == user.id, Assessment.skill_name.ilike(norm))
        .all()
    )
    best_score = max((a.score_pct for a in attempts), default=None)
    passed = any(a.passed for a in attempts)
    failed_recent = any(not a.passed for a in attempts[-2:]) if attempts else False
    if best_score is not None:
        evidence_sources.append(f"Assessment best: {best_score:.0f}%" + (" (passed)" if passed else " (needs retry)"))

    # Honest 0..4 proficiency calculation (RESUME ALONE NEVER GRANTS > 1!)
    if passed and best_score is not None and best_score >= 85 and (has_project or has_cert):
        level = 4  # Advanced
        evidence_tier = "independently_verified" if has_cert else "assessment_demonstrated"
    elif passed and (has_project or (best_score is not None and best_score >= 75)):
        level = 3  # Intermediate
        evidence_tier = "assessment_demonstrated"
    elif has_project or has_cert or (ssp and ssp.activities_completed >= 2):
        level = 2  # Basic
        evidence_tier = "project_evidence" if has_project else "learning_in_progress"
    elif prof_entry:
        # Resume or self-report alone caps at Beginner/Basic unless verified!
        level = 1 if is_resume else (2 if prof_entry.proficiency == "advanced" else 1)
        evidence_tier = "insufficient_evidence"
    else:
        level = 0  # Not Started
        evidence_tier = "not_entered"

    return {
        "skill_name": norm,
        "current_level": level,
        "current_label": LEVEL_LABELS[level],
        "evidence_tier": evidence_tier,
        "evidence_sources": evidence_sources,
        "best_assessment_score": round(best_score, 1) if best_score is not None else None,
        "failed_recent_assessment": failed_recent,
        "has_project": has_project,
        "has_certificate": has_cert,
        "has_lessons_started": bool(ssp and ssp.activities_completed > 0) or (lesson_done > 0 and False),
    }


def build_detailed_skill_gap(
    db: Session,
    user: User,
    role_identifier: str,
) -> Dict[str, Any]:
    role = resolve_role(role_identifier)
    req_skills = list(role["required_skills"])
    pref_skills = list(role["bonus_skills"])
    all_skills = req_skills + pref_skills

    # Build prerequisite unlock count to prioritize foundational blockers
    unlock_counts: Dict[str, int] = {}
    for child, prereqs in PREREQUISITE_MAP.items():
        if child in all_skills:
            for pr in prereqs:
                unlock_counts[pr] = unlock_counts.get(pr, 0) + 1

    skill_matrix: List[Dict[str, Any]] = []
    possessed: List[str] = []
    needs_improvement: List[str] = []
    missing: List[str] = []
    insufficient_evidence: List[str] = []
    immediate_attention: List[str] = []
    adaptive_alerts: List[Dict[str, str]] = []

    for idx, sk in enumerate(all_skills):
        is_required = sk in req_skills
        importance = "critical" if (is_required and idx < 4) else "important" if is_required else "preferred"
        required_level = 3 if is_required else 2
        assessed = _assess_single_skill(db, user, sk)
        cur_level = assessed["current_level"]
        gap_delta = max(0, required_level - cur_level)
        res = get_resource_for_skill(sk)
        est_hours = int(res.get("hours", 10))
        prereqs = [p for p in PREREQUISITE_MAP.get(sk, []) if p in all_skills]

        # Priority score combining importance + gap + unlocks + low-effort quick-win weight
        imp_pts = 40 if importance == "critical" else 25 if importance == "important" else 10
        priority_score = imp_pts + gap_delta * 14 + unlock_counts.get(sk, 0) * 10
        if gap_delta == 0:
            priority = "Low"
        elif priority_score >= 60 or (importance == "critical" and gap_delta >= 2):
            priority = "High"
        elif priority_score >= 38:
            priority = "Medium"
        else:
            priority = "Low"

        if cur_level >= required_level:
            bucket = "possessed"
            possessed.append(sk)
        elif cur_level == 0:
            bucket = "missing"
            missing.append(sk)
        else:
            bucket = "needs_improvement"
            needs_improvement.append(sk)

        if assessed["evidence_tier"] == "insufficient_evidence":
            insufficient_evidence.append(sk)

        if priority == "High" and gap_delta > 0 and is_required:
            immediate_attention.append(sk)

        if assessed["failed_recent_assessment"]:
            adaptive_alerts.append({
                "skill_name": sk,
                "reason": f"Recent assessment scored below passing threshold ({assessed['best_assessment_score']}%).",
                "action": f"Review {res['title']} and retry the {sk} assessment before advancing.",
                "resource_url": res["url"],
            })

        skill_matrix.append({
            **assessed,
            "importance": importance,
            "is_required": is_required,
            "required_level": required_level,
            "required_label": LEVEL_LABELS[required_level],
            "gap_levels": gap_delta,
            "priority": priority,
            "priority_score": priority_score,
            "bucket": bucket,
            "prerequisites": prereqs,
            "estimated_hours": est_hours if gap_delta > 0 else 0,
            "resource_title": res["title"],
            "resource_url": res["url"],
        })

    # Dependency edges for graph rendering
    dependency_edges = []
    for item in skill_matrix:
        for pr in item["prerequisites"]:
            dependency_edges.append({"from": pr, "to": item["skill_name"]})

    # Topological-friendly sort: High priority & fewer missing prereqs first
    skill_matrix.sort(key=lambda x: (-x["priority_score"] if x["gap_levels"] > 0 else 999, len(x["prerequisites"])))

    return {
        "role_id": role["id"],
        "role_title": role["title"],
        "role_family": role["family"],
        "skill_matrix": skill_matrix,
        "dependency_edges": dependency_edges,
        "summary_buckets": {
            "possessed": possessed,
            "needs_improvement": needs_improvement,
            "missing": missing,
            "insufficient_evidence": insufficient_evidence,
            "immediate_attention": immediate_attention,
        },
        "priority_counts": {
            "High": sum(1 for x in skill_matrix if x["priority"] == "High" and x["gap_levels"] > 0),
            "Medium": sum(1 for x in skill_matrix if x["priority"] == "Medium" and x["gap_levels"] > 0),
            "Low": sum(1 for x in skill_matrix if x["priority"] == "Low" and x["gap_levels"] > 0),
        },
        "adaptive_alerts": adaptive_alerts,
    }


def generate_personalized_roadmap(
    db: Session,
    user: User,
    role_identifier: str,
    daily_hours: float = 1.5,
    pace: str = "steady",
    experience_level: str = "beginner",
    target_date: Optional[date] = None,
) -> Dict[str, Any]:
    detailed = build_detailed_skill_gap(db, user, role_identifier)
    pace_factor = 0.8 if pace == "relaxed" else 1.25 if pace == "intensive" else 1.0
    effective_daily = max(0.5, daily_hours * pace_factor)

    # Filter to skills with remaining gap, placing prerequisites first (simple topological order)
    gaps = [s for s in detailed["skill_matrix"] if s["gap_levels"] > 0]
    ordered: List[Dict[str, Any]] = []
    remaining = list(gaps)
    added_names = {s["skill_name"] for s in detailed["skill_matrix"] if s["gap_levels"] == 0}

    for _ in range(len(remaining) + 2):
        progressed = False
        for item in list(remaining):
            if all(p in added_names for p in item["prerequisites"]):
                ordered.append(item)
                added_names.add(item["skill_name"])
                remaining.remove(item)
                progressed = True
        if not progressed:
            ordered.extend(remaining)
            break

    phases = []
    total_hours = 0.0
    current_day = 1
    for idx, item in enumerate(ordered, start=1):
        hrs = float(item["estimated_hours"])
        if experience_level == "intermediate":
            hrs = round(hrs * 0.8, 1)
        elif experience_level == "advanced":
            hrs = round(hrs * 0.65, 1)
        days_needed = max(1, int(math.ceil(hrs / effective_daily)))
        total_hours += hrs

        week_num = ((current_day - 1) // 7) + 1
        phases.append({
            "phase_number": idx,
            "week": f"Week {week_num}",
            "day_range": f"Day {current_day}–{current_day + days_needed - 1}",
            "skill_name": item["skill_name"],
            "priority": item["priority"],
            "current_label": item["current_label"],
            "target_label": item["required_label"],
            "estimated_hours": hrs,
            "learning_objectives": [
                f"Understand core {item['skill_name']} fundamentals and standard patterns.",
                f"Apply {item['skill_name']} in one small practical task.",
                f"Demonstrate competency via a quiz or project check (no mastery from videos alone).",
            ],
            "practice_task": f"Build a focused mini-exercise using {item['skill_name']} and document edge cases.",
            "assessment_hint": "Complete the matching quiz/coding assessment in Learning Hub.",
            "completion_criteria": f"Reach {item['required_label']} via assessment or verified project evidence.",
            "resource_title": item["resource_title"],
            "resource_url": item["resource_url"],
            "prerequisites": item["prerequisites"],
            "needs_remediation": item["failed_recent_assessment"],
        })
        current_day += days_needed

    est_days = max(0, current_day - 1)
    est_completion_date = (date.today() + timedelta(days=est_days)).isoformat() if est_days else date.today().isoformat()

    return {
        "role_id": detailed["role_id"],
        "role_title": detailed["role_title"],
        "daily_hours": daily_hours,
        "pace": pace,
        "experience_level": experience_level,
        "total_estimated_hours": round(total_hours, 1),
        "estimated_days": est_days,
        "estimated_completion_date": est_completion_date,
        "target_date": target_date.isoformat() if target_date else None,
        "on_track": (
            (date.today() + timedelta(days=est_days) <= target_date) if target_date else True
        ),
        "adaptive_alerts": detailed["adaptive_alerts"],
        "phases": phases,
    }


def compute_meaningful_gamification(db: Session, user: User) -> Dict[str, Any]:
    """Optional, meaningful gamification rewarding real verified effort only."""
    acts = db.query(LearningActivity).filter(LearningActivity.user_id == user.id).all()
    active_dates = sorted({a.occurred_on for a in acts}, reverse=True)

    # Compute consecutive day streak ending today or yesterday
    streak = 0
    if active_dates:
        check = date.today()
        if active_dates[0] == check or active_dates[0] == check - timedelta(days=1):
            check = active_dates[0]
            date_set = set(active_dates)
            while check in date_set:
                streak += 1
                check -= timedelta(days=1)

    passed_assessments = (
        db.query(AssessmentAttempt)
        .filter(AssessmentAttempt.user_id == user.id, AssessmentAttempt.passed.is_(True))
        .count()
    )
    mastered_skills = (
        db.query(StudentSkillProgress)
        .filter(StudentSkillProgress.user_id == user.id, StudentSkillProgress.is_mastered.is_(True))
        .count()
    )
    completed_courses = (
        db.query(StudentCourseProgress)
        .filter(StudentCourseProgress.user_id == user.id, StudentCourseProgress.status == "completed")
        .count()
    )
    project_count = len(user.projects or [])

    # Weekly challenge progress (real effort only)
    week_start = date.today() - timedelta(days=6)
    weekly_acts = [a for a in acts if a.occurred_on >= week_start]
    weekly_passed = (
        db.query(AssessmentAttempt)
        .filter(
            AssessmentAttempt.user_id == user.id,
            AssessmentAttempt.passed.is_(True),
        )
        .all()
    )
    weekly_passed_count = sum(1 for a in weekly_passed if a.created_at.date() >= week_start)
    weekly_lessons = sum(1 for a in weekly_acts if a.activity_type in ("lesson_completed", "video_watched"))

    badges = [
        {"id": "first_assessment", "title": "Verified Learner", "earned": passed_assessments >= 1, "criteria": "Pass 1 real quiz or coding assessment"},
        {"id": "skill_master", "title": "Skill Master", "earned": mastered_skills >= 1, "criteria": "Reach Mastered with assessment + practical proof"},
        {"id": "project_builder", "title": "Project Builder", "earned": project_count >= 2, "criteria": "Publish 2+ portfolio projects"},
        {"id": "streak_3", "title": "3-Day Momentum", "earned": streak >= 3, "criteria": "Log real study activity 3 consecutive days"},
        {"id": "course_finisher", "title": "Course Finisher", "earned": completed_courses >= 1, "criteria": "Complete 100% of required activities in a course"},
    ]

    return {
        "streak_days": streak,
        "earned_badges_count": sum(1 for b in badges if b["earned"]),
        "badges": badges,
        "weekly_challenge": {
            "title": "Pass 1 assessment & complete 2 activities this week",
            "assessments_passed": weekly_passed_count,
            "assessments_target": 1,
            "activities_done": weekly_lessons,
            "activities_target": 2,
            "completed": weekly_passed_count >= 1 and weekly_lessons >= 2,
        },
        "note": "Optional motivation tracker. Only verified assessments, lessons, and projects count — never spam clicks.",
    }
