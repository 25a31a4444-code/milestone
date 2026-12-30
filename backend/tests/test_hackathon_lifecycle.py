"""Tests for timezone-aware Hackathon Lifecycle Management."""
from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

TEST_DB = BACKEND_DIR / "data" / "test_hackathon_lifecycle.db"
if TEST_DB.exists():
    TEST_DB.unlink()

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["SCHEDULER_ENABLED"] = "false"
os.environ["ENABLE_LIVE_OPPORTUNITY_FEEDS"] = "false"
os.environ["LLM_PROVIDER"] = "none"

from app.core.config import get_settings  # noqa: E402
get_settings.cache_clear()

from app.agents.hackathon_agent import run_hackathon_agent  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db import learning_models  # noqa: E402,F401
from app.db.models import Hackathon, Opportunity  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.services.hackathon_lifecycle import (  # noqa: E402
    compute_hackathon_lifecycle,
    sync_all_hackathon_statuses,
)
from app.services.opportunities_sync import seed_curated_opportunities  # noqa: E402


def test_lifecycle_state_transitions_and_ongoing_invariant():
    now = datetime(2026, 6, 15, 12, 0, tzinfo=timezone.utc)

    # 1. UPCOMING (registration open, event not started)
    h_upcoming = SimpleNamespace(
        registration_start_at=now - timedelta(days=2),
        registration_deadline_at=now + timedelta(days=5),
        event_start_at=now + timedelta(days=10),
        event_end_at=now + timedelta(days=12),
        manual_status_override=None,
        status_note=None,
    )
    lc = compute_hackathon_lifecycle(h_upcoming, now=now)
    assert lc["event_status"] == "UPCOMING"
    assert lc["registration_status"] == "OPEN"

    # 2. REGISTRATION_CLOSED (reg closed, event NOT started yet)
    h_closed = SimpleNamespace(
        registration_start_at=now - timedelta(days=10),
        registration_deadline_at=now - timedelta(days=1),
        event_start_at=now + timedelta(days=3),
        event_end_at=now + timedelta(days=5),
        manual_status_override=None,
        status_note=None,
    )
    lc = compute_hackathon_lifecycle(h_closed, now=now)
    assert lc["event_status"] == "REGISTRATION_CLOSED"
    assert lc["registration_status"] == "CLOSED"

    # 3. CRITICAL INVARIANT: Reg closed WHILE event is already running -> MUST stay ONGOING!
    h_ongoing = SimpleNamespace(
        registration_start_at=now - timedelta(days=10),
        registration_deadline_at=now - timedelta(days=2),
        event_start_at=now - timedelta(hours=4),
        event_end_at=now + timedelta(hours=20),
        manual_status_override=None,
        status_note=None,
    )
    lc = compute_hackathon_lifecycle(h_ongoing, now=now)
    assert lc["event_status"] == "ONGOING"
    assert lc["registration_status"] == "CLOSED"
    assert lc["is_open_for_registration"] is False

    # 4. COMPLETED (event ended)
    h_done = SimpleNamespace(
        registration_start_at=now - timedelta(days=20),
        registration_deadline_at=now - timedelta(days=10),
        event_start_at=now - timedelta(days=5),
        event_end_at=now - timedelta(days=3),
        manual_status_override=None,
        status_note=None,
    )
    lc = compute_hackathon_lifecycle(h_done, now=now)
    assert lc["event_status"] == "COMPLETED"
    assert lc["registration_status"] == "CLOSED"

    # 5. CANCELLED override takes precedence over future dates
    h_cancel = SimpleNamespace(
        registration_start_at=now - timedelta(days=2),
        registration_deadline_at=now + timedelta(days=5),
        event_start_at=now + timedelta(days=10),
        event_end_at=now + timedelta(days=12),
        manual_status_override="CANCELLED",
        status_note="Venue unavailable.",
    )
    lc = compute_hackathon_lifecycle(h_cancel, now=now)
    assert lc["event_status"] == "CANCELLED"
    assert lc["registration_status"] == "CLOSED"

    # 6. POSTPONED override
    h_post = SimpleNamespace(
        registration_start_at=now - timedelta(days=2),
        registration_deadline_at=now + timedelta(days=5),
        event_start_at=now + timedelta(days=10),
        event_end_at=now + timedelta(days=12),
        manual_status_override="POSTPONED",
        status_note="Rescheduled to next quarter.",
    )
    lc = compute_hackathon_lifecycle(h_post, now=now)
    assert lc["event_status"] == "POSTPONED"
    assert lc["registration_status"] == "CHECK_OFFICIAL"

    # 7. Timezone offset handling (IST +05:30 compared accurately in UTC)
    ist = timezone(timedelta(hours=5, minutes=30))
    h_tz = SimpleNamespace(
        registration_start_at=None,
        registration_deadline_at=(now - timedelta(minutes=30)).astimezone(ist),
        event_start_at=(now - timedelta(minutes=10)).astimezone(ist),
        event_end_at=(now + timedelta(hours=5)).astimezone(ist),
        manual_status_override=None,
        status_note=None,
    )
    lc_tz = compute_hackathon_lifecycle(h_tz, now=now)
    assert lc_tz["event_status"] == "ONGOING"
    assert lc_tz["registration_status"] == "CLOSED"


def test_hackathon_api_filters_override_and_agent_exclusion():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    seed_curated_opportunities(db)
    sync_all_hackathon_statuses(db, trigger="manual")
    db.close()

    with TestClient(app) as client:
        reg = client.post(
            "/api/v1/auth/register",
            json={"full_name": "HC Tester", "email": "hc@milestone.edu", "password": "StrongPassword!2026"},
        )
        hdr = {"Authorization": f"Bearer {reg.json()['access_token']}"}

        # List all hackathons with counts
        all_h = client.get("/api/v1/hackathons", headers=hdr).json()
        assert all_h["total"] >= 10
        assert "status_counts" in all_h

        opp_id = all_h["items"][0]["id"]
        opp_title = all_h["items"][0]["title"]

        # Cancel via API and verify persistence across auto-sync
        upd = client.post(
            f"/api/v1/hackathons/{opp_id}/status",
            headers=hdr,
            json={"manual_status_override": "CANCELLED", "status_note": "Test cancellation"},
        )
        assert upd.status_code == 200
        assert upd.json()["lifecycle"]["event_status"] == "CANCELLED"

        sync_res = client.post("/api/v1/hackathons/lifecycle/sync", headers=hdr).json()
        assert sync_res["status_counts"]["CANCELLED"] >= 1

        # Filter by CANCELLED returns the cancelled hackathon
        cancelled = client.get("/api/v1/hackathons?event_status=CANCELLED", headers=hdr).json()
        assert any(it["id"] == opp_id for it in cancelled["items"])

        # AI Hackathon Agent MUST exclude CANCELLED event
        db = SessionLocal()
        agent_out = run_hackathon_agent({"skills": ["Python"], "interests": ["ai"]}, db, "hackathons")
        db.close()
        assert all(m["title"] != opp_title for m in agent_out["matches"])

        # Clear override back to AUTO -> restores UPCOMING
        reset = client.post(
            f"/api/v1/hackathons/{opp_id}/status",
            headers=hdr,
            json={"manual_status_override": "AUTO", "status_note": ""},
        )
        assert reset.status_code == 200
        assert reset.json()["lifecycle"]["event_status"] == "UPCOMING"

    if TEST_DB.exists():
        try:
            engine.dispose()
            TEST_DB.unlink()
        except OSError:
            pass
