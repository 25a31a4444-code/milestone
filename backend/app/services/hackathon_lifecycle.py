"""Timezone-aware automatic Hackathon Lifecycle Management & Countdown engine.

Invariants:
- Comparisons always occur in UTC with timezone-aware datetimes.
- Human-readable countdowns ("closes tomorrow", "closes today", "starts in 5 days")
  are calculated against calendar dates in the **event's timezone** (IANA tz name).
- Registration status and event status are calculated independently.
- If registration closes while an event is already running, `event_status` remains
  `ONGOING` while `registration_status` becomes `CLOSED` (never overwritten).
- Manual overrides (`CANCELLED`, `POSTPONED`) are respected across automated syncs
  until explicitly cleared back to automatic mode.
- Missing dates are NEVER invented; they serialize as `None` with display text
  `"Not announced"` and no misleading countdowns.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional, Tuple
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy.orm import Session

from app.db.models import AutomationLog, Hackathon

EVENT_STATUSES = (
    "UPCOMING",
    "REGISTRATION_CLOSED",
    "ONGOING",
    "COMPLETED",
    "CANCELLED",
    "POSTPONED",
)
MANUAL_OVERRIDES = ("CANCELLED", "POSTPONED")


def _as_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def resolve_event_timezone(tz_name: Optional[str]) -> Tuple[str, ZoneInfo]:
    """Return a valid (IANA timezone name, ZoneInfo object), defaulting safely to UTC."""
    candidate = (tz_name or "UTC").strip() or "UTC"
    try:
        return candidate, ZoneInfo(candidate)
    except (ZoneInfoNotFoundError, KeyError, ValueError):
        return "UTC", ZoneInfo("UTC")


def _fmt_local(dt: Optional[datetime], tz: ZoneInfo) -> Optional[str]:
    utc_dt = _as_utc(dt)
    if utc_dt is None:
        return None
    local_dt = utc_dt.astimezone(tz)
    return local_dt.strftime("%b %d, %Y · %I:%M %p %Z")


def compute_hackathon_countdowns(
    hack: Any,
    now: Optional[datetime] = None,
) -> Dict[str, Any]:
    """Compute honest, event-timezone-aware countdowns. Never invent missing dates."""
    ref_utc = _as_utc(now) or datetime.now(timezone.utc)
    tz_name, tz = resolve_event_timezone(getattr(hack, "event_timezone", None))
    ref_local_date = ref_utc.astimezone(tz).date()

    announced = _as_utc(getattr(hack, "announced_at", None))
    reg_start = _as_utc(getattr(hack, "registration_start_at", None))
    reg_end = _as_utc(getattr(hack, "registration_deadline_at", None))
    ev_start = _as_utc(getattr(hack, "event_start_at", None))
    ev_end = _as_utc(getattr(hack, "event_end_at", None))
    result_at = _as_utc(getattr(hack, "result_announced_at", None))

    override = getattr(hack, "manual_status_override", None)
    override_norm = override.upper().strip() if isinstance(override, str) and override.strip() else None

    reg_cd: Optional[Dict[str, Any]] = None
    event_cd: Optional[Dict[str, Any]] = None
    result_cd: Optional[Dict[str, Any]] = None

    if override_norm == "CANCELLED":
        reg_cd = {"key": "cancelled", "label": "Registration cancelled", "days_remaining": None, "urgency": "closed"}
        event_cd = {"key": "cancelled", "label": "Event cancelled", "days_remaining": None, "urgency": "closed"}
    elif override_norm == "POSTPONED":
        reg_cd = {"key": "postponed", "label": "New registration dates pending", "days_remaining": None, "urgency": "medium"}
        event_cd = {"key": "postponed", "label": "Event postponed", "days_remaining": None, "urgency": "medium"}
    else:
        # Registration countdown
        if reg_end is not None:
            if ref_utc > reg_end:
                reg_cd = {
                    "key": "reg_passed",
                    "label": "Registration deadline passed",
                    "days_remaining": 0,
                    "urgency": "closed",
                }
            else:
                days = (reg_end.astimezone(tz).date() - ref_local_date).days
                if days <= 0:
                    reg_cd = {
                        "key": "reg_today",
                        "label": "Registration closes today",
                        "days_remaining": 0,
                        "urgency": "critical",
                    }
                elif days == 1:
                    reg_cd = {
                        "key": "reg_tomorrow",
                        "label": "Registration closes tomorrow",
                        "days_remaining": 1,
                        "urgency": "high",
                    }
                else:
                    urgency = "high" if days <= 3 else ("medium" if days <= 7 else "normal")
                    reg_cd = {
                        "key": "reg_in_days",
                        "label": f"Registration closes in {days} days",
                        "days_remaining": days,
                        "urgency": urgency,
                    }
        elif reg_start is not None and ref_utc < reg_start:
            days = (reg_start.astimezone(tz).date() - ref_local_date).days
            if days <= 0:
                lbl = "Registration opens today"
            elif days == 1:
                lbl = "Registration opens tomorrow"
            else:
                lbl = f"Registration opens in {days} days"
            reg_cd = {"key": "reg_opens", "label": lbl, "days_remaining": max(days, 0), "urgency": "normal"}

        # Event countdown
        if ev_end is not None and ref_utc > ev_end:
            event_cd = {"key": "event_completed", "label": "Event completed", "days_remaining": 0, "urgency": "closed"}
        elif ev_start is not None and ref_utc >= ev_start:
            event_cd = {"key": "event_ongoing", "label": "Event is currently ongoing", "days_remaining": 0, "urgency": "live"}
        elif ev_start is not None:
            days = (ev_start.astimezone(tz).date() - ref_local_date).days
            if days <= 0:
                lbl = "Event starts today"
                urg = "critical"
            elif days == 1:
                lbl = "Event starts tomorrow"
                urg = "high"
            else:
                lbl = f"Event starts in {days} days"
                urg = "medium" if days <= 7 else "normal"
            event_cd = {"key": "event_starts", "label": lbl, "days_remaining": max(days, 0), "urgency": urg}

        # Optional result countdown
        if result_at is not None:
            if ref_utc >= result_at:
                result_cd = {"key": "results_announced", "label": "Results announced", "days_remaining": 0, "urgency": "normal"}
            else:
                days = (result_at.astimezone(tz).date() - ref_local_date).days
                if days <= 0:
                    lbl = "Results announced today"
                elif days == 1:
                    lbl = "Results announced tomorrow"
                else:
                    lbl = f"Results in {days} days"
                result_cd = {"key": "results_in_days", "label": lbl, "days_remaining": max(days, 0), "urgency": "normal"}

    # Primary actionable countdown (never fabricated when dates are absent)
    primary: Optional[Dict[str, Any]] = None
    if override_norm in ("CANCELLED", "POSTPONED"):
        primary = event_cd
    elif event_cd and event_cd["key"] == "event_ongoing":
        primary = event_cd
    elif reg_cd and reg_cd["key"] in ("reg_today", "reg_tomorrow", "reg_in_days"):
        primary = reg_cd
    elif reg_cd and reg_cd["key"] == "reg_opens":
        primary = reg_cd
    elif event_cd and event_cd["key"] == "event_starts":
        primary = event_cd
    elif reg_cd and reg_cd["key"] == "reg_passed":
        primary = reg_cd
    elif event_cd and event_cd["key"] == "event_completed":
        primary = event_cd

    important_dates = {
        "announced_at": announced.isoformat() if announced else None,
        "announced_display": _fmt_local(announced, tz) or "Not announced",
        "registration_start_at": reg_start.isoformat() if reg_start else None,
        "registration_start_display": _fmt_local(reg_start, tz) or "Not announced",
        "registration_deadline_at": reg_end.isoformat() if reg_end else None,
        "registration_deadline_display": _fmt_local(reg_end, tz) or "Not announced",
        "event_start_at": ev_start.isoformat() if ev_start else None,
        "event_start_display": _fmt_local(ev_start, tz) or "Not announced",
        "event_end_at": ev_end.isoformat() if ev_end else None,
        "event_end_display": _fmt_local(ev_end, tz) or "Not announced",
        "result_announced_at": result_at.isoformat() if result_at else None,
        "result_announced_display": _fmt_local(result_at, tz) or "Not announced",
        "event_timezone": tz_name,
    }

    return {
        "event_timezone": tz_name,
        "important_dates": important_dates,
        "registration_countdown": reg_cd,
        "event_countdown": event_cd,
        "result_countdown": result_cd,
        "primary_countdown": primary,
    }


def compute_hackathon_lifecycle(
    hack: Any,
    now: Optional[datetime] = None,
) -> Dict[str, Any]:
    ref = _as_utc(now) or datetime.now(timezone.utc)
    reg_start = _as_utc(getattr(hack, "registration_start_at", None))
    reg_end = _as_utc(getattr(hack, "registration_deadline_at", None))
    ev_start = _as_utc(getattr(hack, "event_start_at", None))
    ev_end = _as_utc(getattr(hack, "event_end_at", None))
    override = getattr(hack, "manual_status_override", None)
    override_norm = override.upper().strip() if isinstance(override, str) and override.strip() else None

    countdown_bundle = compute_hackathon_countdowns(hack, now=ref)

    # 1. Manual organizer/admin overrides take precedence
    if override_norm == "CANCELLED":
        return {
            "event_status": "CANCELLED",
            "registration_status": "CLOSED",
            "is_open_for_registration": False,
            "reason": getattr(hack, "status_note", None) or "Event cancelled by organizer/administrator.",
            "manual_override": True,
            **countdown_bundle,
        }
    if override_norm == "POSTPONED":
        return {
            "event_status": "POSTPONED",
            "registration_status": "CHECK_OFFICIAL",
            "is_open_for_registration": False,
            "reason": getattr(hack, "status_note", None) or "Event postponed; updated dates pending from organizer.",
            "manual_override": True,
            **countdown_bundle,
        }

    # 2. Independent Registration Status calculation
    if reg_end is not None and ref > reg_end:
        reg_status = "CLOSED"
    elif ev_end is not None and ref > ev_end:
        reg_status = "CLOSED"
    elif reg_start is not None and ref < reg_start:
        reg_status = "NOT_OPEN"
    elif reg_start is not None or reg_end is not None:
        reg_status = "OPEN"
    else:
        reg_status = "CHECK_OFFICIAL"

    # 3. Event Status calculation (event dates take precedence over reg deadline!)
    if ev_end is not None and ref > ev_end:
        ev_status = "COMPLETED"
        reason = f"Event ended on {ev_end.strftime('%Y-%m-%d %H:%M UTC')}."
    elif ev_start is not None and ref >= ev_start:
        ev_status = "ONGOING"
        reason = (
            "Event is currently ongoing (registration is closed)."
            if reg_status == "CLOSED"
            else "Event is currently ongoing."
        )
    elif reg_end is not None and ref > reg_end:
        ev_status = "REGISTRATION_CLOSED"
        reason = f"Registration closed on {reg_end.strftime('%Y-%m-%d %H:%M UTC')}; event has not started yet."
    else:
        ev_status = "UPCOMING"
        if reg_status == "OPEN":
            reason = "Registration is open and the event has not started yet."
        elif reg_status == "NOT_OPEN":
            reason = f"Registration opens on {reg_start.strftime('%Y-%m-%d %H:%M UTC')}." if reg_start else "Upcoming event."
        else:
            reason = "Rolling or annual cycle — verify exact registration window on the official portal."

    return {
        "event_status": ev_status,
        "registration_status": reg_status,
        "is_open_for_registration": reg_status == "OPEN" and ev_status in ("UPCOMING", "ONGOING"),
        "reason": reason,
        "manual_override": False,
        **countdown_bundle,
    }


def apply_lifecycle_to_hackathon(hack: Hackathon, now: Optional[datetime] = None) -> Tuple[bool, Dict[str, Any]]:
    info = compute_hackathon_lifecycle(hack, now=now)
    changed = (
        hack.event_status != info["event_status"]
        or hack.registration_status != info["registration_status"]
    )
    if changed or hack.status_updated_at is None:
        hack.event_status = info["event_status"]
        hack.registration_status = info["registration_status"]
        hack.status_updated_at = _as_utc(now) or datetime.now(timezone.utc)
    return changed, info


def sync_all_hackathon_statuses(
    db: Session,
    trigger: str = "scheduled",
    now: Optional[datetime] = None,
) -> Dict[str, Any]:
    ref = _as_utc(now) or datetime.now(timezone.utc)
    log = AutomationLog(
        job_name="hackathon_lifecycle_sync",
        trigger=trigger,
        status="success",
        started_at=ref,
    )
    db.add(log)
    db.flush()

    hacks = db.query(Hackathon).all()
    updated = 0
    counts: Dict[str, int] = {st: 0 for st in EVENT_STATUSES}
    for h in hacks:
        changed, info = apply_lifecycle_to_hackathon(h, now=ref)
        counts[info["event_status"]] = counts.get(info["event_status"], 0) + 1
        if changed:
            updated += 1
        db.add(h)

    log.items_processed = len(hacks)
    log.notifications_created = 0
    log.details = f"Synced {len(hacks)} hackathon(s); {updated} status transition(s)."
    log.finished_at = datetime.now(timezone.utc)
    db.add(log)
    db.commit()

    return {
        "job": "hackathon_lifecycle_sync",
        "status": "success",
        "items_processed": len(hacks),
        "updated_count": updated,
        "status_counts": counts,
    }
