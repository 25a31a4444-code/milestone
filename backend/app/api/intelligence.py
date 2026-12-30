from __future__ import annotations

from datetime import date, datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models import CareerPreference, Opportunity, RoadmapItem, Skill, StudentSkill, User
from app.db.session import get_db
from app.ml.engine import (
    analyze_skill_gap,
    compute_readiness,
    load_ml_bundle,
    recommend_careers,
)
from app.ml.taxonomy import CAREER_ROLES, get_all_canonical_skills, normalize_skill
from app.ml.train import train_models
from app.services.profile_helper import build_profile_dict
from app.services.roadmap_engine import (
    build_detailed_skill_gap,
    compute_meaningful_gamification,
    generate_personalized_roadmap,
)

router = APIRouter(tags=["ML, Skills & Careers"])


@router.get("/ml/status")
def ml_status():
    _, metadata = load_ml_bundle()
    return metadata


@router.post("/ml/retrain")
def retrain_ml(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    opps = db.query(Opportunity).filter(Opportunity.is_active.is_(True)).all()
    docs = [f"{o.title} {o.summary} {' '.join(o.required_skills or [])}" for o in opps]
    meta = train_models(extra_documents=docs)
    load_ml_bundle(force_reload=True)
    return meta


@router.get("/skills/catalog")
def skills_catalog():
    return {
        "skills": get_all_canonical_skills(),
        "roles": [{"id": r["id"], "title": r["title"], "family": r["family"]} for r in CAREER_ROLES],
    }


@router.get("/careers/recommendations")
def get_career_recommendations(
    top_k: int = Query(default=6, ge=1, le=12),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = build_profile_dict(user, db)
    recs = recommend_careers(profile, top_k=top_k)
    _, meta = load_ml_bundle()
    return {
        "recommendations": recs,
        "model": meta["model_name"],
        "score_note": "Hybrid score blending TF-IDF cosine similarity, core skill coverage, interest alignment, and degree compatibility.",
    }


@router.get("/skills/gap")
def get_skill_gap(
    role: Optional[str] = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = build_profile_dict(user, db)
    target = role or profile.get("target_role")
    if not target:
        top = recommend_careers(profile, top_k=1)
        target = top[0]["role_id"] if top else "software-engineer"

    gap = analyze_skill_gap(profile, target)

    # Sync roadmap items into DB so completion state persists
    existing_items = (
        db.query(RoadmapItem)
        .filter(RoadmapItem.user_id == user.id, RoadmapItem.target_role == gap["target_role_id"])
        .all()
    )
    by_skill = {it.skill_name.lower(): it for it in existing_items}

    persisted_roadmap = []
    for step in gap["roadmap"]:
        sk = step["skill_name"]
        row = by_skill.get(sk.lower())
        if not row:
            row = RoadmapItem(
                user_id=user.id,
                target_role=gap["target_role_id"],
                skill_name=sk,
                phase_order=step["phase_order"],
                priority=step["priority"],
                resource_title=step["resource_title"],
                resource_url=step["resource_url"],
                estimated_hours=step["estimated_hours"],
                completed=False,
            )
            db.add(row)
            db.flush()
        persisted_roadmap.append({
            "id": row.id,
            "phase_order": row.phase_order,
            "skill_name": row.skill_name,
            "priority": row.priority,
            "resource_title": row.resource_title,
            "resource_url": row.resource_url,
            "estimated_hours": row.estimated_hours,
            "completed": row.completed,
        })
    db.commit()

    gap["roadmap"] = persisted_roadmap
    # Enrich with structured 5-level skill matrix, prerequisites, priorities & adaptive alerts
    detailed = build_detailed_skill_gap(db, user, gap["target_role_id"])
    gap["skill_matrix"] = detailed["skill_matrix"]
    gap["dependency_edges"] = detailed["dependency_edges"]
    gap["summary_buckets"] = detailed["summary_buckets"]
    gap["priority_counts"] = detailed["priority_counts"]
    gap["adaptive_alerts"] = detailed["adaptive_alerts"]
    return gap


class RoadmapGenerateRequest(BaseModel):
    role: Optional[str] = None
    daily_hours: float = Field(default=1.5, ge=0.5, le=12.0)
    pace: str = "steady"  # relaxed | steady | intensive
    experience_level: str = "beginner"  # beginner | intermediate | advanced
    target_date: Optional[date] = None


class CustomRoadmapAddRequest(BaseModel):
    target_role: str
    skill_name: str = Field(min_length=1, max_length=120)
    priority: str = "medium"
    estimated_hours: int = Field(default=6, ge=1, le=200)
    resource_title: Optional[str] = None
    resource_url: Optional[str] = None


class CustomRoadmapReorderRequest(BaseModel):
    ordered_ids: List[int]


class MultiGoalRequest(BaseModel):
    target_role: str
    secondary_roles: List[str] = Field(default_factory=list)


@router.post("/skills/roadmap/generate")
def generate_ai_roadmap(
    payload: RoadmapGenerateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = build_profile_dict(user, db)
    role_ref = payload.role or profile.get("target_role") or "software-engineer"
    return generate_personalized_roadmap(
        db,
        user,
        role_ref,
        daily_hours=payload.daily_hours,
        pace=payload.pace,
        experience_level=payload.experience_level,
        target_date=payload.target_date,
    )


@router.post("/skills/roadmap/custom", status_code=201)
def add_custom_roadmap_item(
    payload: CustomRoadmapAddRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    norm = normalize_skill(payload.skill_name)
    existing = (
        db.query(RoadmapItem)
        .filter(
            RoadmapItem.user_id == user.id,
            RoadmapItem.target_role == payload.target_role,
            RoadmapItem.skill_name.ilike(norm),
        )
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="This skill is already in your roadmap for this role.")

    max_order = (
        db.query(RoadmapItem)
        .filter(RoadmapItem.user_id == user.id, RoadmapItem.target_role == payload.target_role)
        .count()
    )
    item = RoadmapItem(
        user_id=user.id,
        target_role=payload.target_role,
        skill_name=norm,
        phase_order=max_order + 1,
        priority=payload.priority.lower() if payload.priority.lower() in ("high", "medium", "low") else "medium",
        estimated_hours=payload.estimated_hours,
        resource_title=payload.resource_title or f"Custom study goal: {norm}",
        resource_url=payload.resource_url or "https://roadmap.sh/",
        completed=False,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return {
        "id": item.id,
        "phase_order": item.phase_order,
        "skill_name": item.skill_name,
        "priority": item.priority,
        "estimated_hours": item.estimated_hours,
        "resource_title": item.resource_title,
        "resource_url": item.resource_url,
        "completed": item.completed,
    }


@router.delete("/skills/roadmap/{item_id}")
def delete_custom_roadmap_item(
    item_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = db.query(RoadmapItem).filter(RoadmapItem.id == item_id, RoadmapItem.user_id == user.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Roadmap item not found.")
    db.delete(item)
    db.commit()
    return {"status": "deleted", "id": item_id}


@router.put("/skills/roadmap/reorder")
def reorder_roadmap_items(
    payload: CustomRoadmapReorderRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.query(RoadmapItem).filter(RoadmapItem.user_id == user.id).all()
    by_id = {r.id: r for r in rows}
    for idx, rid in enumerate(payload.ordered_ids, start=1):
        if rid in by_id:
            by_id[rid].phase_order = idx
            db.add(by_id[rid])
    db.commit()
    return {"status": "reordered"}


@router.get("/skills/multi-goal")
def get_multi_goals(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    pref = user.career_preference
    return {
        "target_role": pref.target_role if pref else None,
        "secondary_roles": list(pref.secondary_roles or []) if pref else [],
    }


@router.post("/skills/multi-goal")
def save_multi_goals(
    payload: MultiGoalRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pref = user.career_preference or CareerPreference(user_id=user.id)
    pref.target_role = payload.target_role
    pref.secondary_roles = [r for r in payload.secondary_roles if r != payload.target_role][:4]
    db.add(pref)
    db.commit()
    return {"target_role": pref.target_role, "secondary_roles": pref.secondary_roles}


@router.get("/skills/gamification")
def get_gamification(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return compute_meaningful_gamification(db, user)


@router.post("/skills/roadmap/{item_id}/toggle")
def toggle_roadmap_item(
    item_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = db.query(RoadmapItem).filter(RoadmapItem.id == item_id, RoadmapItem.user_id == user.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Roadmap item not found.")

    item.completed = not item.completed
    item.completed_at = datetime.now(timezone.utc) if item.completed else None
    db.add(item)

    # When marked complete, add skill to student's profile automatically
    if item.completed:
        norm = normalize_skill(item.skill_name)
        slug = norm.lower().replace(" ", "-").replace("/", "-")
        skill = db.query(Skill).filter((Skill.name.ilike(norm)) | (Skill.slug == slug)).first()
        if not skill:
            skill = Skill(name=norm, slug=slug, category="technical")
            db.add(skill)
            db.flush()
        existing = db.query(StudentSkill).filter(StudentSkill.user_id == user.id, StudentSkill.skill_id == skill.id).first()
        if not existing:
            db.add(StudentSkill(user_id=user.id, skill_id=skill.id, proficiency="intermediate", status="completed", source="roadmap"))

    db.commit()
    return {"id": item.id, "skill_name": item.skill_name, "completed": item.completed}


@router.get("/readiness")
def get_readiness(
    role: Optional[str] = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = build_profile_dict(user, db)
    return compute_readiness(
        profile,
        target_role_id_or_title=role or profile.get("target_role"),
        application_count=profile["application_count"],
        completed_roadmap_count=profile["completed_roadmap_count"],
    )
