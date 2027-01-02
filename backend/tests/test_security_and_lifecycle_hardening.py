"""Tests for admin RBAC, rate limits, auth tokens, account deletion, user deadlines, and email reminders."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.automation.jobs import run_deadline_monitor
from app.core.config import get_settings
from app.core.rate_limit import reset_rate_limits
from app.core.security import generate_one_time_token, hash_password
from app.db import learning_models  # noqa: F401
from app.db.base import Base
from app.db.models import (
    Application,
    AuthToken,
    CareerPreference,
    EmailReminderLog,
    Notification,
    NotificationPreference,
    Opportunity,
    Project,
    SavedOpportunity,
    StudentProfile,
    User,
)
from app.db.session import SessionLocal, engine
from app.main import app
from app.services.opportunities_sync import seed_curated_opportunities


def _bootstrap_db():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_curated_opportunities(db)
    finally:
        db.close()


def _register_and_token(client: TestClient, email: str, password: str = "StrongPass1!") -> tuple[int, str]:
    reset_rate_limits()
    r = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Test Student", "email": email, "password": password, "degree": "B.Tech"},
    )
    assert r.status_code == 201, r.text
    data = r.json()
    return data["user"]["id"], data["access_token"]


def _cleanup_user_by_email(email: str):
    db = SessionLocal()
    try:
        u = db.query(User).filter(User.email == email).first()
        if u:
            db.delete(u)
            db.commit()
    finally:
        db.close()


def test_admin_only_endpoints_and_demo_never_admin():
    _bootstrap_db()
    stu_email = "rbac_student@example.edu"
    adm_email = "rbac_admin@example.edu"
    _cleanup_user_by_email(stu_email)
    _cleanup_user_by_email(adm_email)

    try:
        with TestClient(app) as client:
            reset_rate_limits()
            # 1. Unauthenticated -> blocked (403)
            assert client.get("/api/v1/automation/logs").status_code == 403
            assert client.post("/api/v1/ml/retrain").status_code == 403
            assert client.post("/api/v1/opportunities/sync").status_code == 403
            assert client.post("/api/v1/automation/run/deadline_monitor").status_code == 403

            # 2. Student -> blocked (403) on all 4 endpoints
            _, stu_tok = _register_and_token(client, stu_email)
            stu_hdr = {"Authorization": f"Bearer {stu_tok}"}
            assert client.get("/api/v1/automation/logs", headers=stu_hdr).status_code == 403
            assert client.post("/api/v1/ml/retrain", headers=stu_hdr).status_code == 403
            assert client.post("/api/v1/opportunities/sync", headers=stu_hdr).status_code == 403
            assert client.post("/api/v1/automation/run/deadline_monitor", headers=stu_hdr).status_code == 403

            # 3. Demo user is NEVER admin & blocked (403)
            reset_rate_limits()
            demo_res = client.post("/api/v1/auth/demo")
            assert demo_res.status_code == 200
            demo_tok = demo_res.json()["access_token"]
            demo_id = demo_res.json()["user"]["id"]
            assert demo_res.json()["user"]["role"] == "student"

            db = SessionLocal()
            try:
                du = db.query(User).filter(User.id == demo_id).first()
                du.role = "admin"
                db.add(du)
                db.commit()
            finally:
                db.close()

            demo_hdr = {"Authorization": f"Bearer {demo_tok}"}
            assert client.get("/api/v1/automation/logs", headers=demo_hdr).status_code == 403
            assert client.post("/api/v1/ml/retrain", headers=demo_hdr).status_code == 403
            assert client.post("/api/v1/opportunities/sync", headers=demo_hdr).status_code == 403
            assert client.post("/api/v1/automation/run/deadline_monitor", headers=demo_hdr).status_code == 403

            # Reset demo role cleanly
            db = SessionLocal()
            try:
                du = db.query(User).filter(User.id == demo_id).first()
                du.role = "student"
                db.add(du)
                db.commit()
            finally:
                db.close()

            # 4. Even admin is blocked over HTTP (scheduled jobs run internally)
            adm_id, adm_tok = _register_and_token(client, adm_email)
            db = SessionLocal()
            try:
                au = db.query(User).filter(User.id == adm_id).first()
                au.role = "admin"
                db.add(au)
                db.commit()
            finally:
                db.close()

            adm_hdr = {"Authorization": f"Bearer {adm_tok}"}
            assert client.get("/api/v1/automation/logs", headers=adm_hdr).status_code == 403
            assert client.post("/api/v1/ml/retrain", headers=adm_hdr).status_code == 403
            assert client.post("/api/v1/opportunities/sync", headers=adm_hdr).status_code == 403
            assert client.post("/api/v1/automation/run/deadline_monitor", headers=adm_hdr).status_code == 403
            # Scheduled job status endpoint remains readable
            assert client.get("/api/v1/automation/status", headers=adm_hdr).status_code == 200
    finally:
        _cleanup_user_by_email(stu_email)
        _cleanup_user_by_email(adm_email)


def test_rate_limit_on_login():
    _bootstrap_db()
    settings = get_settings()
    prev = settings.RATE_LIMIT_ENABLED
    settings.RATE_LIMIT_ENABLED = True
    reset_rate_limits()
    try:
        with TestClient(app) as client:
            statuses = []
            for _ in range(12):
                r = client.post(
                    "/api/v1/auth/login",
                    json={"email": "nobody@example.edu", "password": "WrongPassword1!"},
                )
                statuses.append(r.status_code)
            assert 429 in statuses, f"Expected HTTP 429 rate limit, got {statuses}"
    finally:
        settings.RATE_LIMIT_ENABLED = prev
        reset_rate_limits()


def test_password_reset_and_email_verification_single_use_and_no_lockout():
    _bootstrap_db()
    email = "tokens_test@example.edu"
    _cleanup_user_by_email(email)

    try:
        with TestClient(app) as client:
            reset_rate_limits()
            uid, _ = _register_and_token(client, email, "OldPass123!")

            # Existing unverified account can STILL log in (never locked out)
            login_ok = client.post("/api/v1/auth/login", json={"email": email, "password": "OldPass123!"})
            assert login_ok.status_code == 200
            assert login_ok.json()["user"]["email_verified"] is False

            # Forgot password never leaks raw token
            fp = client.post("/api/v1/auth/forgot-password", json={"email": email})
            assert fp.status_code == 200
            assert "token" not in fp.json()

            # Insert known expiring & expired tokens directly for deterministic verification
            raw_reset, hash_reset = generate_one_time_token()
            raw_expired, hash_expired = generate_one_time_token()
            raw_verify, hash_verify = generate_one_time_token()
            now = datetime.now(timezone.utc)
            db = SessionLocal()
            try:
                db.add_all([
                    AuthToken(
                        user_id=uid,
                        token_hash=hash_reset,
                        purpose="password_reset",
                        expires_at=now + timedelta(minutes=30),
                    ),
                    AuthToken(
                        user_id=uid,
                        token_hash=hash_expired,
                        purpose="password_reset",
                        expires_at=now - timedelta(minutes=5),
                    ),
                    AuthToken(
                        user_id=uid,
                        token_hash=hash_verify,
                        purpose="email_verify",
                        expires_at=now + timedelta(hours=24),
                    ),
                ])
                db.commit()
            finally:
                db.close()

            # Expired token rejected
            assert (
                client.post(
                    "/api/v1/auth/reset-password",
                    json={"token": raw_expired, "new_password": "NewPass456!"},
                ).status_code
                == 400
            )

            # Valid reset token works once
            ok_reset = client.post(
                "/api/v1/auth/reset-password",
                json={"token": raw_reset, "new_password": "NewPass456!"},
            )
            assert ok_reset.status_code == 200

            # Reusing same reset token fails
            assert (
                client.post(
                    "/api/v1/auth/reset-password",
                    json={"token": raw_reset, "new_password": "AnotherPass789!"},
                ).status_code
                == 400
            )

            # Old password fails; new password succeeds
            assert client.post("/api/v1/auth/login", json={"email": email, "password": "OldPass123!"}).status_code == 401
            assert client.post("/api/v1/auth/login", json={"email": email, "password": "NewPass456!"}).status_code == 200

            # Email verification single-use
            assert client.post("/api/v1/auth/verify-email", json={"token": raw_verify}).status_code == 200
            assert client.post("/api/v1/auth/verify-email", json={"token": raw_verify}).status_code == 400

            me = client.post("/api/v1/auth/login", json={"email": email, "password": "NewPass456!"})
            assert me.json()["user"]["email_verified"] is True
    finally:
        _cleanup_user_by_email(email)


def test_delete_account_cascades_and_blocks_demo():
    _bootstrap_db()
    email = "delete_me@example.edu"
    _cleanup_user_by_email(email)

    with TestClient(app) as client:
        reset_rate_limits()
        # Demo account deletion MUST be blocked
        demo_tok = client.post("/api/v1/auth/demo").json()["access_token"]
        demo_del = client.request(
            "DELETE",
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {demo_tok}"},
            json={"confirm": "DELETE"},
        )
        assert demo_del.status_code == 403

        uid, tok = _register_and_token(client, email)
        hdr = {"Authorization": f"Bearer {tok}"}

        # Add project & saved opp to verify cascade
        assert client.post(
            "/api/v1/profile/projects",
            headers=hdr,
            json={"title": "Cascade Test Project", "tech_stack": ["Python"]},
        ).status_code in (200, 201)

        # Wrong confirm rejected
        bad = client.request("DELETE", "/api/v1/auth/me", headers=hdr, json={"confirm": "NO"})
        assert bad.status_code == 400

        # Confirmed deletion succeeds & removes all child rows
        ok = client.request("DELETE", "/api/v1/auth/me", headers=hdr, json={"confirm": "DELETE"})
        assert ok.status_code == 200
        assert client.get("/api/v1/auth/me", headers=hdr).status_code == 401

        db = SessionLocal()
        try:
            assert db.query(User).filter(User.id == uid).first() is None
            assert db.query(StudentProfile).filter(StudentProfile.user_id == uid).count() == 0
            assert db.query(Project).filter(Project.user_id == uid).count() == 0
            assert db.query(SavedOpportunity).filter(SavedOpportunity.user_id == uid).count() == 0
            assert db.query(Notification).filter(Notification.user_id == uid).count() == 0
            assert db.query(AuthToken).filter(AuthToken.user_id == uid).count() == 0
        finally:
            db.close()


def test_user_saved_deadline_and_email_reminders_never_sent_twice():
    _bootstrap_db()
    email = "deadline_email@example.edu"
    _cleanup_user_by_email(email)

    try:
        with TestClient(app) as client:
            reset_rate_limits()
            uid, tok = _register_and_token(client, email)
            hdr = {"Authorization": f"Bearer {tok}"}

            # Pick a curated opportunity with NO fixed official deadline
            db = SessionLocal()
            try:
                opp = db.query(Opportunity).filter(Opportunity.deadline.is_(None)).first()
                assert opp is not None
                opp_id = opp.id
            finally:
                db.close()

            personal_dl = (date.today() + timedelta(days=3)).isoformat()
            r = client.put(
                f"/api/v1/opportunities/{opp_id}/deadline",
                headers=hdr,
                json={"deadline": personal_dl},
            )
            assert r.status_code == 200
            assert r.json()["user_deadline"] == personal_dl

            # Simulate configured email provider; verify sent ONCE even on repeated monitor runs
            sent_calls = []

            def fake_send(to_email, subject, text_body, html_body=None):
                sent_calls.append((to_email, subject))
                return {"sent": True, "provider": "mock_smtp"}

            with patch("app.automation.jobs.get_email_status", return_value={"configured": True, "provider": "mock_smtp"}), \
                 patch("app.automation.jobs.send_email", side_effect=fake_send):
                db = SessionLocal()
                try:
                    res1 = run_deadline_monitor(db=db, trigger="manual", user_id=uid)
                    res2 = run_deadline_monitor(db=db, trigger="manual", user_id=uid)
                    assert res1["notifications_created"] == 1
                    assert res1["emails_sent"] == 1
                    assert res2["notifications_created"] == 0
                    assert res2["emails_sent"] == 0
                    assert len(sent_calls) == 1
                    assert db.query(EmailReminderLog).filter(EmailReminderLog.user_id == uid).count() == 1
                finally:
                    db.close()

            # Verify opting out of email_reminders stops emailing on a new deadline
            assert client.put(
                "/api/v1/notifications/preferences",
                headers=hdr,
                json={"email_reminders": False},
            ).status_code == 200
            new_dl = (date.today() + timedelta(days=2)).isoformat()
            assert client.put(
                f"/api/v1/opportunities/{opp_id}/deadline",
                headers=hdr,
                json={"deadline": new_dl},
            ).status_code == 200

            with patch("app.automation.jobs.get_email_status", return_value={"configured": True, "provider": "mock_smtp"}), \
                 patch("app.automation.jobs.send_email", side_effect=fake_send):
                db = SessionLocal()
                try:
                    res3 = run_deadline_monitor(db=db, trigger="manual", user_id=uid)
                    assert res3["notifications_created"] == 1
                    assert res3["emails_sent"] == 0
                    assert len(sent_calls) == 1
                finally:
                    db.close()
    finally:
        _cleanup_user_by_email(email)


def test_no_six_agents_copy_when_llm_unconfigured():
    with TestClient(app) as client:
        r = client.get("/api/v1/assistant/status")
        assert r.status_code == 200
        data = r.json()
        if not data["configured"]:
            assert data["agents"] == []
            assert "6-agent" not in data["message"].lower()
            assert "6 specialised" not in data["message"].lower()
