from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_optional_user
from app.automation.jobs import run_opportunity_feed_sync
from app.db.models import Application, Hackathon, Opportunity, SavedOpportunity, User
from app.db.session import get_db
from app.services.hackathon_geo import GEO_TIERS, rank_hackathons
from app.services.hackathon_lifecycle import (
    EVENT_STATUSES,
    apply_lifecycle_to_hackathon,
    resolve_event_timezone,
    sync_all_hackathon_statuses,
)
from app.services.profile_helper import build_profile_dict, serialize_opportunity

router = APIRouter(tags=["Opportunities & Tracking"])

VALID_STATUSES = {"interested", "saved", "applied", "interview", "selected", "rejected"}


class ApplicationUpdateRequest(BaseModel):
    status: str
    notes: Optional[str] = None
    next_step: Optional[str] = None


class UserDeadlineRequest(BaseModel):
    deadline: Optional[date] = None


class HackathonStatusUpdateRequest(BaseModel):
    manual_status_override: Optional[str] = None  # None / AUTO | CANCELLED | POSTPONED
    status_note: Optional[str] = None
    announced_at: Optional[datetime] = None
    registration_start_at: Optional[datetime] = None
    registration_deadline_at: Optional[datetime] = None
    event_start_at: Optional[datetime] = None
    event_end_at: Optional[datetime] = None
    result_announced_at: Optional[datetime] = None
    event_timezone: Optional[str] = None


def _user_maps(user: Optional[User], db: Session):
    if not user:
        return None, set(), {}
    profile = build_profile_dict(user, db)
    saved_ids = {s.opportunity_id for s in db.query(SavedOpportunity).filter(SavedOpportunity.user_id == user.id).all()}
    app_map = {a.opportunity_id: a.status for a in db.query(Application).filter(Application.user_id == user.id).all()}
    return profile, saved_ids, app_map


@router.get("/opportunities")
def list_opportunities(
    category: Optional[str] = Query(default=None),
    mode: Optional[str] = Query(default=None),
    event_status: Optional[str] = Query(default=None),
    registration_status: Optional[str] = Query(default=None),
    location: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
    skill: Optional[str] = Query(default=None),
    source_type: Optional[str] = Query(default=None),
    include_expired: bool = Query(default=False),
    sort: str = Query(default="match"),  # match | deadline | recent | title
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    profile, saved_ids, app_map = _user_maps(user, db)

    query = db.query(Opportunity).filter(Opportunity.is_active.is_(True))
    if category and category.lower() != "all":
        query = query.filter(Opportunity.category == category.lower())
    if mode and mode.lower() != "all":
        query = query.filter(Opportunity.mode == mode.lower())
    if source_type and source_type.lower() != "all":
        query = query.filter(Opportunity.source_type == source_type.lower())

    opps = query.all()
    results = [serialize_opportunity(o, profile, saved_ids, app_map) for o in opps]

    if not include_expired and not event_status:
        results = [r for r in results if not r["is_expired"]]

    if event_status and event_status.upper() != "ALL":
        target_ev = event_status.upper().strip()
        results = [r for r in results if (r.get("detail", {}).get("event_status") or "").upper() == target_ev]

    if registration_status and registration_status.upper() != "ALL":
        target_reg = registration_status.upper().strip()
        results = [
            r for r in results if (r.get("detail", {}).get("registration_status") or "").upper() == target_reg
        ]

    if location and location.strip():
        loc_low = location.strip().lower()
        results = [r for r in results if loc_low in r["location"].lower() or loc_low in r["mode"].lower()]

    if skill and skill.strip():
        sk_low = skill.strip().lower()
        results = [
            r for r in results
            if any(sk_low in s.lower() for s in r["required_skills"]) or sk_low in r["summary"].lower()
        ]

    if q and q.strip():
        needle = q.strip().lower()
        results = [
            r for r in results
            if (
                needle in r["title"].lower()
                or needle in r["organization"].lower()
                or needle in r["summary"].lower()
                or needle in (r["domain"] or "").lower()
                or any(needle in s.lower() for s in r["required_skills"])
                or any(needle in t.lower() for t in r["tags"])
            )
        ]

    if sort == "deadline":
        results.sort(key=lambda x: (x["deadline"] is None, x["deadline"] or "9999-12-31"))
    elif sort == "title":
        results.sort(key=lambda x: x["title"].lower())
    elif sort == "recent":
        results.sort(key=lambda x: (x["last_verified_at"] or "", x["id"]), reverse=True)
    elif category and category.lower() == "hackathon":
        ranked = rank_hackathons(results, student_country="India")
        return {
            "items": ranked["in_person_ranked"] + ranked["online_hackathons"],
            "in_person_items": ranked["in_person_ranked"],
            "online_items": ranked["online_hackathons"],
            "geo_tiers": GEO_TIERS,
            "ranking_order": [
                "geographic_priority",
                "organizer_relevance_and_verification",
                "student_eligibility",
                "career_tech_relevance",
                "deadline_and_status",
            ],
            "total": len(ranked["in_person_ranked"]) + len(ranked["online_hackathons"]),
        }
    elif sort == "match" and profile is not None:
        results.sort(key=lambda x: (x["match"]["match_score"] if x["match"] else 0), reverse=True)
    else:
        results.sort(key=lambda x: (x["last_verified_at"] or "", x["id"]), reverse=True)

    if category and category.lower() == "hackathon":
        in_person = [r for r in results if (r.get("mode") or "").lower() != "online"]
        online = [r for r in results if (r.get("mode") or "").lower() == "online"]
        return {
            "items": results,
            "in_person_items": in_person,
            "online_items": online,
            "geo_tiers": GEO_TIERS,
            "ranking_order": [
                "geographic_priority",
                "organizer_relevance_and_verification",
                "student_eligibility",
                "career_tech_relevance",
                "deadline_and_status",
            ],
            "total": len(results),
        }

    return {"items": results, "total": len(results)}


@router.get("/search")
def global_search(
    q: str = Query(default=""),
    category: Optional[str] = Query(default=None),
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    return list_opportunities(category=category, q=q, user=user, db=db)


@router.get("/hackathons")
def list_hackathons_with_lifecycle(
    mode: Optional[str] = Query(default=None),
    event_status: Optional[str] = Query(default=None),
    registration_status: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
    country: str = Query(default="India"),
    sort: str = Query(default="geo"),
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    all_hacks = list_opportunities(
        category="hackathon",
        mode=mode,
        event_status=None,
        registration_status=None,
        location=None,
        q=None,
        skill=None,
        source_type=None,
        include_expired=True,
        sort="geo",
        user=user,
        db=db,
    )["items"]
    counts = {st: 0 for st in EVENT_STATUSES}
    for h in all_hacks:
        st = (h.get("detail", {}).get("event_status") or "UPCOMING").upper()
        if st in counts:
            counts[st] += 1

    filtered = list_opportunities(
        category="hackathon",
        mode=mode,
        event_status=event_status,
        registration_status=registration_status,
        location=None,
        q=q,
        skill=None,
        source_type=None,
        include_expired=True,
        sort=sort,
        user=user,
        db=db,
    )["items"]

    if sort in ("geo", "match"):
        ranked = rank_hackathons(filtered, student_country=country or "India")
        in_person_items = ranked["in_person_ranked"]
        online_items = ranked["online_hackathons"]
    else:
        in_person_items = [r for r in filtered if (r.get("mode") or "").lower() != "online"]
        online_items = [r for r in filtered if (r.get("mode") or "").lower() == "online"]

    combined = in_person_items + online_items
    return {
        "items": combined,
        "in_person_items": in_person_items,
        "online_items": online_items,
        "total": len(combined),
        "status_counts": counts,
        "geo_tiers": GEO_TIERS,
        "student_country": country or "India",
        "ranking_order": [
            "geographic_priority",
            "organizer_relevance_and_verification",
            "student_eligibility",
            "career_tech_relevance",
            "deadline_and_status",
        ],
    }


@router.post("/hackathons/{opp_id}/status")
def update_hackathon_lifecycle(
    opp_id: int,
    payload: HackathonStatusUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    opp = db.query(Opportunity).filter(Opportunity.id == opp_id, Opportunity.category == "hackathon").first()
    if not opp or not opp.hackathon_detail:
        raise HTTPException(status_code=404, detail="Hackathon not found.")

    h = opp.hackathon_detail
    if payload.manual_status_override is not None:
        raw = payload.manual_status_override.strip().upper()
        if raw in ("", "AUTO", "NONE"):
            h.manual_status_override = None
        elif raw in ("CANCELLED", "POSTPONED"):
            h.manual_status_override = raw
        else:
            raise HTTPException(status_code=400, detail="manual_status_override must be AUTO, CANCELLED, or POSTPONED.")

    if payload.status_note is not None:
        h.status_note = payload.status_note
    if payload.event_timezone is not None:
        resolved_name, _ = resolve_event_timezone(payload.event_timezone)
        if payload.event_timezone.strip() and resolved_name == "UTC" and payload.event_timezone.strip().upper() != "UTC":
            raise HTTPException(status_code=400, detail=f"Invalid IANA timezone: '{payload.event_timezone}'.")
        h.event_timezone = resolved_name

    _, active_tz = resolve_event_timezone(h.event_timezone)
    for dt_field in (
        "announced_at",
        "registration_start_at",
        "registration_deadline_at",
        "event_start_at",
        "event_end_at",
        "result_announced_at",
    ):
        val = getattr(payload, dt_field)
        if val is not None:
            if val.tzinfo is None:
                val = val.replace(tzinfo=active_tz)
            setattr(h, dt_field, val.astimezone(timezone.utc))

    _, info = apply_lifecycle_to_hackathon(h)
    db.add(h)
    db.commit()
    db.refresh(opp)
    profile, saved_ids, app_map = _user_maps(user, db)
    return {
        "status": "updated",
        "lifecycle": info,
        "hackathon": serialize_opportunity(opp, profile, saved_ids, app_map),
    }


@router.post("/hackathons/lifecycle/sync")
def trigger_hackathon_lifecycle_sync(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return sync_all_hackathon_statuses(db, trigger="manual")


@router.get("/opportunities/{opp_id}")
def get_opportunity(
    opp_id: int,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    opp = db.query(Opportunity).filter(Opportunity.id == opp_id).first()
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found.")
    profile, saved_ids, app_map = _user_maps(user, db)
    return serialize_opportunity(opp, profile, saved_ids, app_map)


@router.post("/opportunities/sync")
async def sync_opportunities():
    raise HTTPException(
        status_code=403,
        detail="Web access to opportunity feed sync is disabled. Scheduled background jobs continue running automatically.",
    )


@router.post("/opportunities/{opp_id}/save")
def save_opportunity(
    opp_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    opp = db.query(Opportunity).filter(Opportunity.id == opp_id).first()
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found.")
    existing = (
        db.query(SavedOpportunity)
        .filter(SavedOpportunity.user_id == user.id, SavedOpportunity.opportunity_id == opp_id)
        .first()
    )
    if not existing:
        db.add(SavedOpportunity(user_id=user.id, opportunity_id=opp_id))
    # Ensure tracker entry exists if not already tracked
    app = db.query(Application).filter(Application.user_id == user.id, Application.opportunity_id == opp_id).first()
    if not app:
        db.add(Application(user_id=user.id, opportunity_id=opp_id, status="saved"))
    db.commit()
    return {"status": "saved", "opportunity_id": opp_id}


@router.delete("/opportunities/{opp_id}/save")
def unsave_opportunity(
    opp_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = (
        db.query(SavedOpportunity)
        .filter(SavedOpportunity.user_id == user.id, SavedOpportunity.opportunity_id == opp_id)
        .first()
    )
    if existing:
        db.delete(existing)
        db.commit()
    return {"status": "removed", "opportunity_id": opp_id}


@router.put("/opportunities/{opp_id}/deadline")
def set_saved_opportunity_deadline(
    opp_id: int,
    payload: UserDeadlineRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    opp = db.query(Opportunity).filter(Opportunity.id == opp_id).first()
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found.")
    saved = (
        db.query(SavedOpportunity)
        .filter(SavedOpportunity.user_id == user.id, SavedOpportunity.opportunity_id == opp_id)
        .first()
    )
    if not saved:
        saved = SavedOpportunity(user_id=user.id, opportunity_id=opp_id, user_deadline=payload.deadline)
    else:
        saved.user_deadline = payload.deadline
    db.add(saved)
    db.commit()
    return {
        "status": "updated",
        "opportunity_id": opp_id,
        "user_deadline": saved.user_deadline.isoformat() if saved.user_deadline else None,
    }


@router.get("/tracker")
def get_tracker(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile, saved_ids, app_map = _user_maps(user, db)
    saved_deadline_map = {
        s.opportunity_id: (s.user_deadline.isoformat() if s.user_deadline else None)
        for s in db.query(SavedOpportunity).filter(SavedOpportunity.user_id == user.id).all()
    }
    q = db.query(Application).filter(Application.user_id == user.id)
    if status_filter and status_filter in VALID_STATUSES:
        q = q.filter(Application.status == status_filter)
    apps = q.order_by(Application.updated_at.desc()).all()

    items = []
    for a in apps:
        if not a.opportunity:
            continue
        opp_data = serialize_opportunity(a.opportunity, profile, saved_ids, app_map)
        items.append({
            "id": a.id,
            "opportunity_id": a.opportunity_id,
            "status": a.status,
            "notes": a.notes,
            "next_step": a.next_step,
            "user_deadline": saved_deadline_map.get(a.opportunity_id),
            "applied_at": a.applied_at.isoformat() if a.applied_at else None,
            "updated_at": a.updated_at.isoformat() if a.updated_at else None,
            "opportunity": opp_data,
        })

    counts = {s: 0 for s in sorted(VALID_STATUSES)}
    all_apps = db.query(Application).filter(Application.user_id == user.id).all()
    for a in all_apps:
        if a.status in counts:
            counts[a.status] += 1

    return {"items": items, "counts": counts, "saved_count": len(saved_ids)}


@router.put("/applications/{opp_id}")
def upsert_application(
    opp_id: int,
    payload: ApplicationUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    st = payload.status.strip().lower()
    if st not in VALID_STATUSES:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {', '.join(sorted(VALID_STATUSES))}.")

    opp = db.query(Opportunity).filter(Opportunity.id == opp_id).first()
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found.")

    app = db.query(Application).filter(Application.user_id == user.id, Application.opportunity_id == opp_id).first()
    if not app:
        app = Application(user_id=user.id, opportunity_id=opp_id, status=st)
    else:
        app.status = st
    if payload.notes is not None:
        app.notes = payload.notes
    if payload.next_step is not None:
        app.next_step = payload.next_step
    if st == "applied" and not app.applied_at:
        app.applied_at = datetime.now(timezone.utc)

    db.add(app)
    db.commit()
    db.refresh(app)
    return {
        "id": app.id,
        "opportunity_id": app.opportunity_id,
        "status": app.status,
        "notes": app.notes,
        "next_step": app.next_step,
        "applied_at": app.applied_at.isoformat() if app.applied_at else None,
    }


@router.delete("/applications/{opp_id}")
def delete_application(
    opp_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app = db.query(Application).filter(Application.user_id == user.id, Application.opportunity_id == opp_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Tracked application not found.")
    db.delete(app)
    db.commit()
    return {"status": "deleted", "opportunity_id": opp_id}
