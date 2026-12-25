from __future__ import annotations

import logging
from datetime import date, datetime, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import (
    Application,
    AutomationLog,
    Notification,
    NotificationPreference,
    Opportunity,
    Recommendation,
    SavedOpportunity,
    User,
)
from app.db.session import SessionLocal
from app.ml.engine import recommend_careers
from app.services.opportunities_sync import sync_live_public_feeds
from app.services.profile_helper import build_profile_dict, serialize_opportunity

logger = logging.getLogger(__name__)


def _create_notification_idempotent(
    db: Session,
    user_id: int,
    category: str,
    title: str,
    body: str,
    dedupe_key: str,
    action_url: str | None = None,
    severity: str = "info",
) -> bool:
    existing = (
        db.query(Notification.id)
        .filter(Notification.user_id == user_id, Notification.dedupe_key == dedupe_key)
        .first()
    )
    if existing:
        return False
    notif = Notification(
        user_id=user_id,
        category=category,
        title=title,
        body=body,
        action_url=action_url,
        severity=severity,
        dedupe_key=dedupe_key,
    )
    try:
        with db.begin_nested():
            db.add(notif)
            db.flush()
        return True
    except IntegrityError:
        return False


def _start_log(db: Session, job_name: str, trigger: str) -> AutomationLog:
    log = AutomationLog(job_name=job_name, trigger=trigger, status="success", started_at=datetime.now(timezone.utc))
    db.add(log)
    db.flush()
    return log


def _finish_log(db: Session, log: AutomationLog, status: str, processed: int, created: int, details: str) -> AutomationLog:
    log.status = status
    log.items_processed = processed
    log.notifications_created = created
    log.details = details
    log.finished_at = datetime.now(timezone.utc)
    db.add(log)
    db.commit()
    return log


def run_deadline_monitor(db: Session | None = None, trigger: str = "scheduled", user_id: int | None = None) -> dict:
    owns_session = db is None
    db = db or SessionLocal()
    log = _start_log(db, "deadline_monitor", trigger)
    processed = 0
    created = 0
    try:
        today = date.today()
        q = db.query(User).filter(User.is_active.is_(True))
        if user_id:
            q = q.filter(User.id == user_id)
        users = q.all()

        for user in users:
            pref = user.notification_preference or NotificationPreference(user_id=user.id)
            if not pref.deadline_alerts:
                continue
            window = pref.deadline_window_days or 14

            saved_ids = {s.opportunity_id for s in db.query(SavedOpportunity).filter(SavedOpportunity.user_id == user.id).all()}
            app_ids = {
                a.opportunity_id
                for a in db.query(Application)
                .filter(Application.user_id == user.id, Application.status.notin_(["rejected", "selected"]))
                .all()
            }
            tracked_ids = saved_ids | app_ids
            if not tracked_ids:
                continue

            opps = db.query(Opportunity).filter(Opportunity.id.in_(tracked_ids), Opportunity.deadline.is_not(None)).all()
            for opp in opps:
                processed += 1
                days_left = (opp.deadline - today).days
                if 0 <= days_left <= window:
                    bucket = "1d" if days_left <= 1 else "3d" if days_left <= 3 else "7d" if days_left <= 7 else "14d"
                    severity = "warning" if days_left <= 3 else "info"
                    if _create_notification_idempotent(
                        db,
                        user.id,
                        category="deadline",
                        title=f"Deadline in {days_left} day(s): {opp.title}",
                        body=f"{opp.organization} closes on {opp.deadline.isoformat()}. Review your application checklist.",
                        action_url="/tracker",
                        severity=severity,
                        dedupe_key=f"deadline:{opp.id}:{opp.deadline.isoformat()}:{bucket}",
                    ):
                        created += 1

        _finish_log(db, log, "success", processed, created, f"Checked {processed} tracked opportunity deadline(s).")
        return {"job": "deadline_monitor", "status": "success", "items_processed": processed, "notifications_created": created}
    except Exception as exc:
        logger.exception("deadline_monitor failed")
        _finish_log(db, log, "failed", processed, created, str(exc))
        return {"job": "deadline_monitor", "status": "failed", "error": str(exc)}
    finally:
        if owns_session:
            db.close()


def run_opportunity_alerts(db: Session | None = None, trigger: str = "scheduled", user_id: int | None = None) -> dict:
    owns_session = db is None
    db = db or SessionLocal()
    log = _start_log(db, "opportunity_alerts", trigger)
    processed = 0
    created = 0
    try:
        today_key = date.today().isoformat()
        q = db.query(User).filter(User.is_active.is_(True))
        if user_id:
            q = q.filter(User.id == user_id)
        users = q.all()
        opps = db.query(Opportunity).filter(Opportunity.is_active.is_(True)).all()

        for user in users:
            pref = user.notification_preference or NotificationPreference(user_id=user.id)
            if not pref.opportunity_alerts:
                continue
            profile = build_profile_dict(user, db)
            threshold = pref.min_match_score or 55
            scored = []
            for opp in opps:
                processed += 1
                s = serialize_opportunity(opp, profile)
                if not s["is_expired"] and s["match"] and s["match"]["match_score"] >= threshold:
                    scored.append(s)
            scored.sort(key=lambda x: x["match"]["match_score"], reverse=True)
            for match in scored[:2]:
                score = match["match"]["match_score"]
                if _create_notification_idempotent(
                    db,
                    user.id,
                    category="opportunity_alert",
                    title=f"Strong Match ({score}%): {match['title']}",
                    body=f"{match['organization']} ({match['category'].title()}) — {match['match']['explanation']}",
                    action_url=f"/opportunities?category={match['category']}",
                    severity="success",
                    dedupe_key=f"opp_alert:{match['id']}:{today_key[:7]}",
                ):
                    created += 1

        _finish_log(db, log, "success", processed, created, f"Evaluated {processed} user-opportunity pair(s).")
        return {"job": "opportunity_alerts", "status": "success", "items_processed": processed, "notifications_created": created}
    except Exception as exc:
        logger.exception("opportunity_alerts failed")
        _finish_log(db, log, "failed", processed, created, str(exc))
        return {"job": "opportunity_alerts", "status": "failed", "error": str(exc)}
    finally:
        if owns_session:
            db.close()


def run_weekly_progress_reports(db: Session | None = None, trigger: str = "scheduled", user_id: int | None = None) -> dict:
    owns_session = db is None
    db = db or SessionLocal()
    log = _start_log(db, "weekly_progress_report", trigger)
    processed = 0
    created = 0
    try:
        iso_year, iso_week, _ = date.today().isocalendar()
        week_tag = f"{iso_year}-W{iso_week:02d}"
        q = db.query(User).filter(User.is_active.is_(True))
        if user_id:
            q = q.filter(User.id == user_id)
        for user in q.all():
            pref = user.notification_preference or NotificationPreference(user_id=user.id)
            if not pref.weekly_reports:
                continue
            processed += 1
            profile = build_profile_dict(user, db)
            recs = recommend_careers(profile, top_k=1)
            next_skill = recs[0]["missing_skills"][0] if (recs and recs[0]["missing_skills"]) else "portfolio project refinement"
            body = (
                f"Week {week_tag} summary: {len(profile['skills'])} skills tracked, "
                f"{len(profile['projects'])} project(s), {len(profile['certificates'])} certificate(s), "
                f"{profile['application_count']} application(s). "
                f"Recommended next step: focus on {next_skill}."
            )
            if _create_notification_idempotent(
                db,
                user.id,
                category="weekly_report",
                title=f"Weekly Progress Report ({week_tag})",
                body=body,
                action_url="/progress",
                severity="info",
                dedupe_key=f"weekly_report:{week_tag}",
            ):
                created += 1

        _finish_log(db, log, "success", processed, created, f"Generated reports for {processed} student(s).")
        return {"job": "weekly_progress_report", "status": "success", "items_processed": processed, "notifications_created": created}
    except Exception as exc:
        logger.exception("weekly_progress_report failed")
        _finish_log(db, log, "failed", processed, created, str(exc))
        return {"job": "weekly_progress_report", "status": "failed", "error": str(exc)}
    finally:
        if owns_session:
            db.close()


def refresh_career_recommendations(db: Session, user: User, trigger: str = "event") -> int:
    log = _start_log(db, "roadmap_refresh", trigger)
    try:
        profile = build_profile_dict(user, db)
        recs = recommend_careers(profile, top_k=5)
        db.query(Recommendation).filter(Recommendation.user_id == user.id, Recommendation.rec_type == "career").delete()
        for r in recs:
            db.add(
                Recommendation(
                    user_id=user.id,
                    rec_type="career",
                    target_id=r["role_id"],
                    title=r["title"],
                    score=r["match_score"],
                    score_source=r["score_source"],
                    rationale=r["why_recommended"],
                    metadata_json={
                        "matching_skills": r["matching_skills"],
                        "missing_skills": r["missing_skills"],
                        "family": r["family"],
                    },
                )
            )
        _finish_log(db, log, "success", len(recs), 0, f"Refreshed {len(recs)} career recommendation(s) for user {user.id}.")
        return len(recs)
    except Exception as exc:
        logger.exception("roadmap_refresh failed")
        _finish_log(db, log, "failed", 0, 0, str(exc))
        return 0


async def run_opportunity_feed_sync(trigger: str = "scheduled") -> dict:
    db = SessionLocal()
    log = _start_log(db, "opportunity_feed_sync", trigger)
    try:
        inserted, notes = await sync_live_public_feeds(db)
        _finish_log(db, log, "success", inserted, 0, " | ".join(notes))
        return {"job": "opportunity_feed_sync", "status": "success", "inserted": inserted, "notes": notes}
    except Exception as exc:
        logger.exception("opportunity_feed_sync failed")
        _finish_log(db, log, "failed", 0, 0, str(exc))
        return {"job": "opportunity_feed_sync", "status": "failed", "error": str(exc)}
    finally:
        db.close()
