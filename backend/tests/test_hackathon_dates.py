"""Tests for Hackathon Important Dates, Event-Timezone Countdowns, and Deadline API."""
from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace

from app.services.hackathon_lifecycle import (
    compute_hackathon_countdowns,
    compute_hackathon_lifecycle,
)


def _hack(**kwargs):
    defaults = dict(
        announced_at=None,
        registration_start_at=None,
        registration_deadline_at=None,
        event_start_at=None,
        event_end_at=None,
        result_announced_at=None,
        event_timezone="UTC",
        manual_status_override=None,
        status_note=None,
    )
    defaults.update(kwargs)
    return SimpleNamespace(**defaults)


def test_missing_dates_show_not_announced_without_fake_countdown():
    now = datetime(2026, 6, 15, 12, 0, tzinfo=timezone.utc)
    lc = compute_hackathon_lifecycle(_hack(), now=now)

    assert lc["event_status"] == "UPCOMING"
    assert lc["registration_status"] == "CHECK_OFFICIAL"
    assert lc["registration_countdown"] is None
    assert lc["event_countdown"] is None
    assert lc["result_countdown"] is None
    assert lc["primary_countdown"] is None

    dates = lc["important_dates"]
    for key in (
        "announced_display",
        "registration_start_display",
        "registration_deadline_display",
        "event_start_display",
        "event_end_display",
        "result_announced_display",
    ):
        assert dates[key] == "Not announced"


def test_exact_countdown_messages():
    now = datetime(2026, 6, 15, 10, 0, tzinfo=timezone.utc)

    # Closes in 10 days
    cd = compute_hackathon_countdowns(
        _hack(registration_deadline_at=datetime(2026, 6, 25, 23, 59, tzinfo=timezone.utc)), now=now
    )
    assert cd["registration_countdown"]["label"] == "Registration closes in 10 days"

    # Closes tomorrow
    cd = compute_hackathon_countdowns(
        _hack(registration_deadline_at=datetime(2026, 6, 16, 18, 0, tzinfo=timezone.utc)), now=now
    )
    assert cd["registration_countdown"]["label"] == "Registration closes tomorrow"

    # Closes today
    cd = compute_hackathon_countdowns(
        _hack(registration_deadline_at=datetime(2026, 6, 15, 22, 0, tzinfo=timezone.utc)), now=now
    )
    assert cd["registration_countdown"]["label"] == "Registration closes today"
    assert cd["registration_countdown"]["urgency"] == "critical"

    # Deadline passed
    cd = compute_hackathon_countdowns(
        _hack(registration_deadline_at=datetime(2026, 6, 14, 22, 0, tzinfo=timezone.utc)), now=now
    )
    assert cd["registration_countdown"]["label"] == "Registration deadline passed"

    # Event starts in 5 days
    cd = compute_hackathon_countdowns(
        _hack(event_start_at=datetime(2026, 6, 20, 9, 0, tzinfo=timezone.utc)), now=now
    )
    assert cd["event_countdown"]["label"] == "Event starts in 5 days"

    # Event ongoing while registration is closed (MUST keep statuses separate!)
    lc = compute_hackathon_lifecycle(
        _hack(
            registration_deadline_at=datetime(2026, 6, 14, 23, 59, tzinfo=timezone.utc),
            event_start_at=datetime(2026, 6, 15, 8, 0, tzinfo=timezone.utc),
            event_end_at=datetime(2026, 6, 17, 18, 0, tzinfo=timezone.utc),
        ),
        now=now,
    )
    assert lc["event_status"] == "ONGOING"
    assert lc["registration_status"] == "CLOSED"
    assert lc["event_countdown"]["label"] == "Event is currently ongoing"
    assert lc["registration_countdown"]["label"] == "Registration deadline passed"

    # Event completed
    cd = compute_hackathon_countdowns(
        _hack(
            event_start_at=datetime(2026, 6, 10, 9, 0, tzinfo=timezone.utc),
            event_end_at=datetime(2026, 6, 12, 18, 0, tzinfo=timezone.utc),
        ),
        now=now,
    )
    assert cd["event_countdown"]["label"] == "Event completed"


def test_event_timezone_affects_calendar_day_countdown():
    # Reference: 2026-06-15 20:00 UTC == 2026-06-16 01:30 IST (next day in Asia/Kolkata!)
    # Deadline:  2026-06-16 17:00 UTC == 2026-06-16 22:30 IST (same day in IST, tomorrow in UTC!)
    now = datetime(2026, 6, 15, 20, 0, tzinfo=timezone.utc)
    deadline = datetime(2026, 6, 16, 17, 0, tzinfo=timezone.utc)

    cd_utc = compute_hackathon_countdowns(
        _hack(registration_deadline_at=deadline, event_timezone="UTC"), now=now
    )
    cd_ist = compute_hackathon_countdowns(
        _hack(registration_deadline_at=deadline, event_timezone="Asia/Kolkata"), now=now
    )

    assert cd_utc["registration_countdown"]["label"] == "Registration closes tomorrow"
    assert cd_ist["registration_countdown"]["label"] == "Registration closes today"
    assert "IST" in cd_ist["important_dates"]["registration_deadline_display"]


def test_api_update_all_six_important_dates_and_timezone_validation():
    from fastapi.testclient import TestClient

    from app.db import learning_models  # noqa: F401
    from app.db.base import Base
    from app.db.models import Opportunity
    from app.db.session import SessionLocal, engine
    from app.main import app
    from app.services.opportunities_sync import seed_curated_opportunities

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_curated_opportunities(db)
        hack = db.query(Opportunity).filter(Opportunity.category == "hackathon").first()
        assert hack is not None
        hack_id = hack.id
    finally:
        db.close()

    try:
        with TestClient(app) as client:
            # Register a quick test user or reuse demo login
            demo = client.post("/api/v1/auth/demo")
            assert demo.status_code == 200
            token = demo.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}

            # Invalid timezone rejected honestly
            bad = client.post(
                f"/api/v1/hackathons/{hack_id}/status",
                headers=headers,
                json={"event_timezone": "Mars/Olympus_Mons"},
            )
            assert bad.status_code == 400

            # Valid update with all 6 dates + Asia/Kolkata timezone
            ok = client.post(
                f"/api/v1/hackathons/{hack_id}/status",
                headers=headers,
                json={
                    "event_timezone": "Asia/Kolkata",
                    "announced_at": "2026-12-01T10:00:00",
                    "registration_start_at": "2026-12-10T09:00:00",
                    "registration_deadline_at": "2027-01-20T23:59:00",
                    "event_start_at": "2027-02-05T09:00:00",
                    "event_end_at": "2027-02-07T18:00:00",
                    "result_announced_at": "2027-02-12T17:00:00",
                },
            )
            assert ok.status_code == 200
            detail = ok.json()["hackathon"]["detail"]
            assert detail["event_timezone"] == "Asia/Kolkata"
            imp = detail["important_dates"]
            assert "IST" in imp["announced_display"]
            assert "IST" in imp["registration_deadline_display"]
            assert "IST" in imp["event_start_display"]
            assert "IST" in imp["event_end_display"]
            assert "IST" in imp["result_announced_display"]
            assert detail["countdowns"]["registration"] is not None
            assert detail["countdowns"]["event"] is not None
            assert detail["countdowns"]["result"] is not None
    finally:
        # Cleanly restore original empty dates so we never pollute a shared DB
        from app.db.models import Hackathon
        cleanup_db = SessionLocal()
        try:
            row = cleanup_db.query(Hackathon).filter(Hackathon.opportunity_id == hack_id).first()
            if row:
                row.announced_at = None
                row.registration_start_at = None
                row.registration_deadline_at = None
                row.event_start_at = None
                row.event_end_at = None
                row.result_announced_at = None
                row.event_timezone = "UTC"
                row.event_status = "UPCOMING"
                row.registration_status = "CHECK_OFFICIAL"
                cleanup_db.add(row)
                cleanup_db.commit()
        finally:
            cleanup_db.close()
