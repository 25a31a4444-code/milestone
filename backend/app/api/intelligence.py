from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models import Opportunity, RoadmapItem, Skill, StudentSkill, User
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
    return gap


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
