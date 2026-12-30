from __future__ import annotations

from app.services.hackathon_geo import (
    GEO_TIERS,
    classify_geo_priority,
    classify_organizer,
    is_online_eligible_for_country,
    rank_hackathons,
)


def _mock_hack(
    title: str,
    location: str,
    mode: str = "offline",
    organization: str = "Recognized Engineering College",
    is_verified: bool = True,
    eligibility_status: str = "eligible_likely",
    match_score: float = 50.0,
    deadline: str | None = "2027-01-15",
    event_status: str = "UPCOMING",
    eligibility_text: str = "Open to undergraduate students.",
):
    geo_tier, geo_label = classify_geo_priority(location, title, "")
    org_info = classify_organizer(organization, organization, is_verified)
    return {
        "title": title,
        "location": location,
        "mode": mode,
        "organization": organization,
        "is_verified": is_verified,
        "deadline": deadline,
        "eligibility_text": eligibility_text,
        "eligibility": {"status": eligibility_status},
        "match": {"match_score": match_score},
        "detail": {
            "geo_tier": geo_tier,
            "geo_label": geo_label,
            "event_status": event_status,
            **org_info,
        },
    }


def test_exact_geographic_priority_order():
    items = [
        _mock_hack("Intl Hack", "Boston, USA"),
        _mock_hack("Other India Hack", "Bengaluru, India"),
        _mock_hack("Telangana Hack", "Hyderabad, Telangana"),
        _mock_hack("Other AP Hack", "Kakinada, Andhra Pradesh"),
        _mock_hack("Krishna Hack", "Machilipatnam, Krishna District"),
        _mock_hack("Eluru Hack", "Eluru, Andhra Pradesh"),
        _mock_hack("Konaseema Hack", "Amalapuram, Konaseema District"),
    ]
    ranked = rank_hackathons(items, student_country="India")
    tiers = [x["detail"]["geo_tier"] for x in ranked["in_person_ranked"]]
    titles = [x["title"] for x in ranked["in_person_ranked"]]

    assert tiers == [1, 2, 3, 4, 5, 6, 7]
    assert titles == [
        "Konaseema Hack",
        "Eluru Hack",
        "Krishna Hack",
        "Other AP Hack",
        "Telangana Hack",
        "Other India Hack",
        "Intl Hack",
    ]
    assert GEO_TIERS[1] == "Konaseema District, AP"
    assert GEO_TIERS[2] == "Eluru District, AP"
    assert GEO_TIERS[3] == "Krishna District, AP"


def test_tie_breaking_within_same_geo_tier():
    items = [
        _mock_hack("Unverified College", "Amalapuram, Konaseema", organization="ABC Engineering College", is_verified=False, match_score=99),
        _mock_hack("Verified Low Match", "Amalapuram, Konaseema", organization="IIT Innovation Cell", is_verified=True, eligibility_status="verify_official", match_score=90),
        _mock_hack("Verified Eligible Low Score", "Amalapuram, Konaseema", organization="AICTE Innovation Cell", is_verified=True, eligibility_status="eligible_likely", match_score=30),
        _mock_hack("Verified Eligible High Score", "Amalapuram, Konaseema", organization="AICTE Innovation Cell", is_verified=True, eligibility_status="eligible_likely", match_score=85),
    ]
    ranked = rank_hackathons(items, student_country="India")["in_person_ranked"]
    assert [x["title"] for x in ranked] == [
        "Verified Eligible High Score",
        "Verified Eligible Low Score",
        "Verified Low Match",
        "Unverified College",
    ]
    # Unverified organizer score must be capped honestly at 40
    assert ranked[-1]["detail"]["organizer_relevance_score"] <= 40


def test_online_hackathons_separated_and_not_penalized_by_location():
    items = [
        _mock_hack("Local Physical", "Amalapuram, Konaseema", mode="offline", match_score=10),
        _mock_hack("US Online Top Org", "Global / Online (Hosted in USA)", mode="online", organization="Google", is_verified=True, match_score=90),
        _mock_hack("India Online Mid Org", "India / Online", mode="online", organization="Hackathon Platform Devpost", is_verified=True, match_score=95),
        _mock_hack("US Only Online", "United States Residents Only", mode="online", organization="Google", is_verified=True, eligibility_text="US citizens only."),
    ]
    ranked = rank_hackathons(items, student_country="India")

    assert [x["title"] for x in ranked["in_person_ranked"]] == ["Local Physical"]
    assert [x["title"] for x in ranked["online_hackathons"]] == [
        "US Online Top Org",
        "India Online Mid Org",
    ]
    assert not is_online_eligible_for_country(items[3], "India")


def test_api_hackathons_endpoint_returns_geo_sections():
    from fastapi.testclient import TestClient

    from app.db import learning_models  # noqa: F401
    from app.db.base import Base
    from app.db.session import SessionLocal, engine
    from app.main import app
    from app.services.opportunities_sync import seed_curated_opportunities

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_curated_opportunities(db)
    finally:
        db.close()

    with TestClient(app) as client:
        res = client.get("/api/v1/hackathons")
    assert res.status_code == 200
    data = res.json()

    assert "in_person_items" in data
    assert "online_items" in data
    assert "geo_tiers" in data
    assert "ranking_order" in data

    # Verify in_person_items are monotonically non-decreasing in geo_tier
    in_person = data["in_person_items"]
    assert len(in_person) > 0
    tiers = [item["detail"]["geo_tier"] for item in in_person]
    assert tiers == sorted(tiers)

    # Every hackathon must include organizer_type and organizer_verified
    for item in data["items"]:
        assert item["detail"].get("organizer_type")
        assert isinstance(item["detail"].get("organizer_verified"), bool)

    # Verify curated AP / Telangana official portals are present and properly tiered
    by_ext = {item["external_id"]: item for item in in_person}
    for ext_id, expected_tier in (
        ("curated-jntuk-events", 4),
        ("curated-au-events", 4),
        ("curated-thub-hyderabad", 5),
        ("curated-iiith-events", 5),
    ):
        assert ext_id in by_ext, f"Missing expected portal {ext_id}"
        assert by_ext[ext_id]["detail"]["geo_tier"] == expected_tier

    # Online items must all be mode == 'online'
    for item in data["online_items"]:
        assert item["mode"].lower() == "online"
