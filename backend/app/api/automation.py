from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.automation.jobs import (
    run_deadline_monitor,
    run_opportunity_alerts,
    run_opportunity_feed_sync,
    run_weekly_progress_reports,
)
from app.automation.scheduler import get_scheduler_status
from app.db.models import AutomationLog, Notification, NotificationPreference, User
from app.db.session import get_db

router = APIRouter(tags=["Notifications & Automation"])


class NotificationPrefRequest(BaseModel):
    deadline_alerts: Optional[bool] = None
    opportunity_alerts: Optional[bool] = None
    weekly_reports: Optional[bool] = None
    roadmap_reminders: Optional[bool] = None
    deadline_window_days: Optional[int] = Field(default=None, ge=1, le=60)
    min_match_score: Optional[int] = Field(default=None, ge=10, le=95)


@router.get("/notifications")
def list_notifications(
    unread_only: bool = False,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Notification).filter(Notification.user_id == user.id)
    if unread_only:
        q = q.filter(Notification.is_read.is_(False))
    items = q.order_by(Notification.created_at.desc()).limit(60).all()
    unread_count = db.query(Notification).filter(Notification.user_id == user.id, Notification.is_read.is_(False)).count()
    return {
        "unread_count": unread_count,
        "items": [
            {
                "id": n.id,
                "category": n.category,
                "title": n.title,
                "body": n.body,
                "action_url": n.action_url,
                "severity": n.severity,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat() if n.created_at else None,
            }
            for n in items
        ],
    }


@router.post("/notifications/{notif_id}/read")
def mark_read(notif_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.query(Notification).filter(Notification.id == notif_id, Notification.user_id == user.id).first()
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found.")
    n.is_read = True
    db.commit()
    return {"id": n.id, "is_read": True}


@router.post("/notifications/read-all")
def mark_all_read(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(Notification).filter(Notification.user_id == user.id, Notification.is_read.is_(False)).update({"is_read": True})
    db.commit()
    return {"status": "ok"}


@router.get("/notifications/preferences")
def get_preferences(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    pref = user.notification_preference
    if not pref:
        pref = NotificationPreference(user_id=user.id)
        db.add(pref)
        db.commit()
        db.refresh(pref)
    return {
        "deadline_alerts": pref.deadline_alerts,
        "opportunity_alerts": pref.opportunity_alerts,
        "weekly_reports": pref.weekly_reports,
        "roadmap_reminders": pref.roadmap_reminders,
        "deadline_window_days": pref.deadline_window_days,
        "min_match_score": pref.min_match_score,
    }


@router.put("/notifications/preferences")
def update_preferences(
    payload: NotificationPrefRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pref = user.notification_preference or NotificationPreference(user_id=user.id)
    for field in ("deadline_alerts", "opportunity_alerts", "weekly_reports", "roadmap_reminders", "deadline_window_days", "min_match_score"):
        val = getattr(payload, field)
        if val is not None:
            setattr(pref, field, val)
    db.add(pref)
    db.commit()
    db.refresh(pref)
    return get_preferences(user, db)


@router.get("/automation/status")
def automation_status(user: User = Depends(get_current_user)):
    return get_scheduler_status()


@router.get("/automation/logs")
def automation_logs(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    logs = db.query(AutomationLog).order_by(AutomationLog.started_at.desc()).limit(30).all()
    return [
        {
            "id": l.id,
            "job_name": l.job_name,
            "trigger": l.trigger,
            "status": l.status,
            "items_processed": l.items_processed,
            "notifications_created": l.notifications_created,
            "details": l.details,
            "started_at": l.started_at.isoformat() if l.started_at else None,
            "finished_at": l.finished_at.isoformat() if l.finished_at else None,
        }
        for l in logs
    ]


@router.post("/automation/run/{job_name}")
async def run_job_manually(
    job_name: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if job_name == "deadline_monitor":
        return run_deadline_monitor(db=db, trigger="manual", user_id=user.id)
    if job_name == "opportunity_alerts":
        return run_opportunity_alerts(db=db, trigger="manual", user_id=user.id)
    if job_name == "weekly_progress_report":
        return run_weekly_progress_reports(db=db, trigger="manual", user_id=user.id)
    if job_name == "opportunity_feed_sync":
        return await run_opportunity_feed_sync(trigger="manual")
    raise HTTPException(status_code=400, detail="Unknown automation job.")
