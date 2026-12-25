from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models import Application, Notification, Opportunity, RoadmapItem, SavedOpportunity, User
from app.db.session import get_db
from app.ml.engine import analyze_skill_gap, compute_readiness, recommend_careers
from app.services.llm_client import get_llm_status
from app.services.profile_helper import build_profile_dict, serialize_opportunity

router = APIRouter(tags=["Dashboard & Progress"])


@router.get("/dashboard")
def get_dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = build_profile_dict(user, db)
    recs = recommend_careers(profile, top_k=3)
    target_role = profile.get("target_role") or (recs[0]["role_id"] if recs else "software-engineer")
    readiness = compute_readiness(
        profile,
        target_role_id_or_title=target_role,
        application_count=profile["application_count"],
        completed_roadmap_count=profile["completed_roadmap_count"],
    )

    saved_ids = {s.opportunity_id for s in db.query(SavedOpportunity).filter(SavedOpportunity.user_id == user.id).all()}
    app_map = {a.opportunity_id: a.status for a in db.query(Application).filter(Application.user_id == user.id).all()}

    opps = db.query(Opportunity).filter(Opportunity.is_active.is_(True)).all()
    all_serialized = [serialize_opportunity(o, profile, saved_ids, app_map) for o in opps]
    active = [o for o in all_serialized if not o["is_expired"]]

    def top_for(categories: list[str], limit: int = 3):
        subset = [o for o in active if o["category"] in categories]
        subset.sort(key=lambda x: (x["match"]["match_score"] if x["match"] else 0), reverse=True)
        return subset[:limit]

    notifs = (
        db.query(Notification)
        .filter(Notification.user_id == user.id)
        .order_by(Notification.created_at.desc())
        .limit(5)
        .all()
    )
    unread_count = db.query(Notification).filter(Notification.user_id == user.id, Notification.is_read.is_(False)).count()

    # Upcoming deadlines: saved/tracked items with dates first, otherwise active opportunities with deadline notes
    tracked_deadlines = [
        {
            "id": o["id"],
            "title": o["title"],
            "organization": o["organization"],
            "category": o["category"],
            "deadline": o["deadline"],
            "deadline_note": o["deadline_note"],
        }
        for o in active
        if (o["id"] in saved_ids or o["id"] in app_map) and (o["deadline"] or o["deadline_note"])
    ][:4]
    if not tracked_deadlines:
        tracked_deadlines = [
            {
                "id": o["id"],
                "title": o["title"],
                "organization": o["organization"],
                "category": o["category"],
                "deadline": o["deadline"],
                "deadline_note": o["deadline_note"],
            }
            for o in active
            if o["deadline"] or o["deadline_note"]
        ][:4]

    return {
        "student": {
            "full_name": user.full_name,
            "degree": profile["degree"],
            "department": profile["department"],
            "college": profile["college"],
            "current_year": profile["current_year"],
            "cgpa": profile["cgpa"],
            "cgpa_scale": profile["cgpa_scale"],
            "academic_progress_pct": profile["academic_progress_pct"],
            "target_role": readiness["target_role"],
        },
        "ai_status": get_llm_status(),
        "readiness": readiness,
        "top_careers": recs,
        "highlights": {
            "internships": top_for(["internship"], 3),
            "hackathons": top_for(["hackathon"], 3),
            "scholarships": top_for(["scholarship"], 3),
            "jobs": top_for(["job"], 3),
            "research": top_for(["research", "fellowship"], 3),
        },
        "counts": {
            "skills": len(profile["skills"]),
            "projects": len(profile["projects"]),
            "certificates": len(profile["certificates"]),
            "applications": profile["application_count"],
            "saved": len(saved_ids),
            "unread_notifications": unread_count,
        },
        "upcoming_deadlines": tracked_deadlines,
        "recent_notifications": [
            {
                "id": n.id,
                "category": n.category,
                "title": n.title,
                "severity": n.severity,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat() if n.created_at else None,
            }
            for n in notifs
        ],
    }


@router.get("/progress/summary")
def progress_summary(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = build_profile_dict(user, db)
    recs = recommend_careers(profile, top_k=4)
    target = profile.get("target_role") or (recs[0]["role_id"] if recs else "software-engineer")
    gap = analyze_skill_gap(profile, target)
    readiness = compute_readiness(
        profile,
        target_role_id_or_title=target,
        application_count=profile["application_count"],
        completed_roadmap_count=profile["completed_roadmap_count"],
    )

    roadmap_total = db.query(RoadmapItem).filter(RoadmapItem.user_id == user.id).count()
    roadmap_done = db.query(RoadmapItem).filter(RoadmapItem.user_id == user.id, RoadmapItem.completed.is_(True)).count()

    apps = db.query(Application).filter(Application.user_id == user.id).all()
    status_breakdown = {s: 0 for s in ["interested", "saved", "applied", "interview", "selected", "rejected"]}
    for a in apps:
        if a.status in status_breakdown:
            status_breakdown[a.status] += 1

    skill_categories: dict[str, int] = {}
    for ss in user.skills:
        cat = ss.skill.category if ss.skill else "technical"
        skill_categories[cat] = skill_categories.get(cat, 0) + 1

    return {
        "metrics": {
            "skills_completed": len(profile["skills"]),
            "courses_completed": profile["courses_completed"],
            "certificates_earned": len(profile["certificates"]),
            "projects_completed": len([p for p in profile["projects"] if p["status"] == "completed"]),
            "projects_total": len(profile["projects"]),
            "internship_applications": sum(1 for a in apps if a.opportunity and a.opportunity.category == "internship"),
            "total_applications": len(apps),
            "hackathons_participated": profile["hackathons_participated"],
            "roadmap_completed": roadmap_done,
            "roadmap_total": max(roadmap_total, len(gap["roadmap"])),
            "roadmap_pct": round((roadmap_done / roadmap_total) * 100.0, 1) if roadmap_total > 0 else 0.0,
        },
        "readiness": readiness,
        "status_breakdown": [{"status": k.title(), "count": v} for k, v in status_breakdown.items()],
        "career_fit_chart": [
            {"role": r["title"], "match": r["match_score"], "coverage": r["skill_coverage_pct"]}
            for r in recs
        ],
        "skill_categories": [{"category": k.title(), "count": v} for k, v in skill_categories.items()],
        "readiness_chart": [
            {"dimension": b["dimension"], "earned": b["earned"], "max": b["max"]}
            for b in readiness["breakdown"]
        ],
    }
