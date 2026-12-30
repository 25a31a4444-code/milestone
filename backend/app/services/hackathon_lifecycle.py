"""Timezone-aware automatic Hackathon Lifecycle Management engine.

Invariants:
- Comparisons always occur in UTC with timezone-aware datetimes.
- Registration status and event status are calculated independently.
- If registration closes while an event is already running, `event_status` remains
  `ONGOING` while `registration_status` becomes `CLOSED` (never overwritten).
- Manual overrides (`CANCELLED`, `POSTPONED`) are respected across automated syncs
  until explicitly cleared back to automatic mode.
- Rolling/annual directories without fixed dates default to `UPCOMING` +
  `CHECK_OFFICIAL` rather than inventing fake dates.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional, Tuple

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

    # 1. Manual organizer/admin overrides take precedence
    if override_norm == "CANCELLED":
        return {
            "event_status": "CANCELLED",
            "registration_status": "CLOSED",
            "is_open_for_registration": False,
            "reason": getattr(hack, "status_note", None) or "Event cancelled by organizer/administrator.",
            "manual_override": True,
        }
    if override_norm == "POSTPONED":
        return {
            "event_status": "POSTPONED",
            "registration_status": "CHECK_OFFICIAL",
            "is_open_for_registration": False,
            "reason": getattr(hack, "status_note", None) or "Event postponed; updated dates pending from organizer.",
            "manual_override": True,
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
