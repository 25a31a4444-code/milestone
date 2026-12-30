from __future__ import annotations

from typing import Any, Dict

from sqlalchemy.orm import Session

from app.db.models import User, Application, RoadmapItem
from app.ml.taxonomy import normalize_skill


def build_profile_dict(user: User, db: Session | None = None) -> Dict[str, Any]:
    prof = user.profile
    pref = user.career_preference

    skills = [ss.skill.name for ss in (user.skills or []) if ss.skill]
    projects = [
        {
            "id": p.id,
            "title": p.title,
            "description": p.description or "",
            "tech_stack": p.tech_stack or [],
            "status": p.status,
            "repo_url": p.repo_url,
            "live_url": p.live_url,
        }
        for p in (user.projects or [])
    ]
    certs = [
        {
            "id": c.id,
            "title": c.title,
            "issuer": c.issuer,
            "skills_covered": c.skills_covered or [],
            "issue_date": c.issue_date.isoformat() if c.issue_date else None,
        }
        for c in (user.certificates or [])
    ]

    app_count = 0
    completed_roadmap = 0
    if db is not None:
        app_count = db.query(Application).filter(Application.user_id == user.id).count()
        completed_roadmap = (
            db.query(RoadmapItem)
            .filter(RoadmapItem.user_id == user.id, RoadmapItem.completed.is_(True))
            .count()
        )
    else:
        app_count = len(user.applications or [])
        completed_roadmap = sum(1 for r in (user.roadmap_items or []) if r.completed)

    return {
        "user_id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "college": prof.college if prof else None,
        "university": prof.university if prof else None,
        "degree": prof.degree if prof else None,
        "department": prof.department if prof else None,
        "current_year": prof.current_year if prof else None,
        "graduation_year": prof.graduation_year if prof else None,
        "cgpa": prof.cgpa if prof else None,
        "cgpa_scale": prof.cgpa_scale if prof else 10.0,
        "skills": [normalize_skill(s) for s in skills],
        "programming_languages": list(prof.programming_languages or []) if prof else [],
        "interests": list(prof.interests or []) if prof else [],
        "career_goals": prof.career_goals if prof else "",
        "achievements": list(prof.achievements or []) if prof else [],
        "preferred_locations": list(prof.preferred_locations or []) if prof else [],
        "internship_preferences": list(prof.internship_preferences or []) if prof else [],
        "academic_progress_pct": prof.academic_progress_pct if prof else 0.0,
        "courses_completed": prof.courses_completed if prof else 0,
        "hackathons_participated": prof.hackathons_participated if prof else 0,
        "target_role": pref.target_role if pref else None,
        "preferred_modes": list(pref.preferred_modes or []) if pref else [],
        "preferred_domains": list(pref.preferred_domains or []) if pref else [],
        "projects": projects,
        "certificates": certs,
        "application_count": app_count,
        "completed_roadmap_count": completed_roadmap,
    }


def serialize_opportunity(
    opp: Any,
    profile_data: Dict[str, Any] | None = None,
    saved_ids: set[int] | None = None,
    application_map: Dict[int, str] | None = None,
) -> Dict[str, Any]:
    from app.ml.engine import match_skills_to_text
    from app.services.eligibility import check_eligibility

    detail: Dict[str, Any] = {}
    if opp.category == "job" and opp.job_detail:
        detail = {
            "employment_type": opp.job_detail.employment_type,
            "experience_level": opp.job_detail.experience_level,
            "salary_info": opp.job_detail.salary_info,
            "role_family": opp.job_detail.role_family,
        }
    elif opp.category == "internship" and opp.internship_detail:
        detail = {
            "duration": opp.internship_detail.duration,
            "stipend_info": opp.internship_detail.stipend_info,
            "season": opp.internship_detail.season,
        }
    elif opp.category == "hackathon" and opp.hackathon_detail:
        from app.services.hackathon_geo import classify_geo_priority, classify_organizer
        from app.services.hackathon_lifecycle import compute_hackathon_lifecycle

        h = opp.hackathon_detail
        lc = compute_hackathon_lifecycle(h)
        geo_tier, geo_label = classify_geo_priority(opp.location or "", opp.title or "", opp.summary or "")
        org_info = classify_organizer(opp.organization or "", opp.source_name or "", bool(opp.is_verified))
        detail = {
            "team_size": h.team_size,
            "prize_info": h.prize_info,
            "themes": h.themes or [],
            "event_window": h.event_window,
            "announced_at": h.announced_at.isoformat() if h.announced_at else None,
            "registration_start_at": h.registration_start_at.isoformat() if h.registration_start_at else None,
            "registration_deadline_at": h.registration_deadline_at.isoformat() if h.registration_deadline_at else None,
            "event_start_at": h.event_start_at.isoformat() if h.event_start_at else None,
            "event_end_at": h.event_end_at.isoformat() if h.event_end_at else None,
            "result_announced_at": h.result_announced_at.isoformat() if h.result_announced_at else None,
            "event_timezone": lc["event_timezone"],
            "important_dates": lc["important_dates"],
            "countdowns": {
                "registration": lc["registration_countdown"],
                "event": lc["event_countdown"],
                "result": lc["result_countdown"],
                "primary": lc["primary_countdown"],
            },
            "event_status": lc["event_status"],
            "registration_status": lc["registration_status"],
            "is_open_for_registration": lc["is_open_for_registration"],
            "manual_status_override": h.manual_status_override,
            "status_note": h.status_note,
            "status_reason": lc["reason"],
            "status_updated_at": h.status_updated_at.isoformat() if h.status_updated_at else None,
            "geo_tier": geo_tier,
            "geo_label": geo_label,
            **org_info,
        }
    elif opp.category == "scholarship" and opp.scholarship_detail:
        detail = {
            "award_info": opp.scholarship_detail.award_info,
            "required_documents": opp.scholarship_detail.required_documents or [],
            "provider_region": opp.scholarship_detail.provider_region,
            "renewable": opp.scholarship_detail.renewable,
        }
    elif opp.category in ("research", "fellowship") and opp.research_detail:
        detail = {
            "program_type": opp.research_detail.program_type,
            "research_area": opp.research_detail.research_area,
            "funding_info": opp.research_detail.funding_info,
            "duration": opp.research_detail.duration,
        }

    match = None
    eligibility = None
    if profile_data is not None:
        target_text = f"{opp.title} {opp.organization} {opp.summary} {opp.domain or ''} {' '.join(opp.required_skills or [])} {' '.join(opp.tags or [])}"
        match = match_skills_to_text(profile_data, opp.required_skills or [], target_text)
        eligibility = check_eligibility(profile_data, opp)

    from datetime import date as _date
    is_expired = bool((opp.expires_at and opp.expires_at < _date.today()) or (opp.deadline and opp.deadline < _date.today()))

    return {
        "id": opp.id,
        "external_id": opp.external_id,
        "category": opp.category,
        "title": opp.title,
        "organization": opp.organization,
        "summary": opp.summary,
        "domain": opp.domain,
        "mode": opp.mode,
        "location": opp.location,
        "required_skills": opp.required_skills or [],
        "eligibility_text": opp.eligibility_text,
        "min_cgpa": opp.min_cgpa,
        "eligible_degrees": opp.eligible_degrees or [],
        "eligible_years": opp.eligible_years or [],
        "deadline": opp.deadline.isoformat() if opp.deadline else None,
        "deadline_note": opp.deadline_note,
        "official_url": opp.official_url,
        "source_name": opp.source_name,
        "source_type": opp.source_type,
        "last_verified_at": opp.last_verified_at.isoformat() if opp.last_verified_at else None,
        "is_expired": is_expired,
        "is_verified": opp.is_verified,
        "tags": opp.tags or [],
        "detail": detail,
        "match": match,
        "eligibility": eligibility,
        "is_saved": (opp.id in saved_ids) if saved_ids is not None else False,
        "application_status": application_map.get(opp.id) if application_map is not None else None,
    }
