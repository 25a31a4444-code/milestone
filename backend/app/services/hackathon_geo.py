"""Custom Geographic Priority & Organizer Relevance ranking for MILESTONE Hackathons.

Exact Geographic Hierarchy (NOT nearest-distance sorting!):
  1. Konaseema District, Andhra Pradesh
  2. Eluru District, Andhra Pradesh
  3. Krishna District, Andhra Pradesh
  4. All remaining districts in Andhra Pradesh
  5. Telangana
  6. Other states in India
  7. International opportunities

Ranking sequence within physical (offline/hybrid) hackathons:
  1st: Geographic priority tier (1..7)
  2nd: Organizer relevance & verification score
  3rd: Student eligibility status
  4th: Career & technology relevance (TF-IDF match score)
  5th: Registration deadline / event date (earlier active first)

Online hackathons are placed in a separate section and are NEVER penalized
by the physical location of their organizers.
"""
from __future__ import annotations

from typing import Any, Dict, List, Tuple

GEO_TIERS: Dict[int, str] = {
    1: "Konaseema District, AP",
    2: "Eluru District, AP",
    3: "Krishna District, AP",
    4: "Andhra Pradesh (Other Districts)",
    5: "Telangana",
    6: "India (Other States)",
    7: "International",
}

_KONASEEMA_TERMS = (
    "konaseema",
    "amalapuram",
    "ravulapalem",
    "ramachandrapuram",
    "mandapeta",
    "kothapeta",
    "mummidivaram",
    "razole",
    "ambajipeta",
)
_ELURU_TERMS = (
    "eluru",
    "jangareddygudem",
    "nuzvid",
    "kaikaluru",
    "chintalapudi",
    "polavaram",
    "denduluru",
    "pedavegi",
)
_KRISHNA_TERMS = (
    "krishna district",
    "krishna,",
    "machilipatnam",
    "gudivada",
    "pamarru",
    "avanigadda",
    "challapalli",
    "pedana",
    "penamaluru",
    "gannavaram",
)
_OTHER_AP_TERMS = (
    "andhra pradesh",
    "kakinada",
    "rajahmundry",
    "rajamahendravaram",
    "visakhapatnam",
    "vizag",
    "vijayawada",
    "ntr district",
    "guntur",
    "tirupati",
    "nellore",
    "kurnool",
    "anantapur",
    "kadapa",
    "bhimavaram",
    "west godavari",
    "east godavari",
    "srikakulam",
    "vizianagaram",
    "ongole",
    "prakasam",
)
_TELANGANA_TERMS = (
    "telangana",
    "hyderabad",
    "warangal",
    "secunderabad",
    "nizamabad",
    "karimnagar",
    "khammam",
    "nalgonda",
    "mahbubnagar",
    "gachibowli",
    "hitec city",
)
_INDIA_TERMS = (
    "india",
    "bengaluru",
    "bangalore",
    "chennai",
    "mumbai",
    "pune",
    "delhi",
    "noida",
    "gurugram",
    "gurgaon",
    "kolkata",
    "ahmedabad",
    "kochi",
    "jaipur",
    "coimbatore",
    "chandigarh",
)


def classify_geo_priority(location: str, title: str = "", summary: str = "") -> Tuple[int, str]:
    """Return exact (tier 1..7, human label) for a hackathon."""
    blob = f"{location} {title} {summary}".lower()

    if any(t in blob for t in _KONASEEMA_TERMS):
        return 1, GEO_TIERS[1]
    if any(t in blob for t in _ELURU_TERMS):
        return 2, GEO_TIERS[2]
    if any(t in blob for t in _KRISHNA_TERMS):
        return 3, GEO_TIERS[3]
    if any(t in blob for t in _OTHER_AP_TERMS):
        return 4, GEO_TIERS[4]
    if any(t in blob for t in _TELANGANA_TERMS):
        return 5, GEO_TIERS[5]
    if any(t in blob for t in _INDIA_TERMS):
        return 6, GEO_TIERS[6]
    return 7, GEO_TIERS[7]


def classify_organizer(organization: str, source_name: str, is_verified: bool) -> Dict[str, Any]:
    """Classify organizer type and relevance score honestly (never trust unverified claims)."""
    org_low = f"{organization} {source_name}".lower()

    if any(k in org_low for k in ("ministry", "government", "innovation cell", "aicte", "t-hub", "incubation")):
        org_type = "Innovation / Govt Centre"
        base_score = 95
    elif any(k in org_low for k in ("university", "mit", "stanford", "harvard", "iiit", "iit", "nit", "jntuk", "andhra university")):
        org_type = "Recognized University"
        base_score = 92
    elif any(k in org_low for k in ("college", "institute of technology", "polytechnic", "engineering")):
        org_type = "Engineering College"
        base_score = 88
    elif any(k in org_low for k in ("google", "microsoft", "amazon", "nvidia", "meta", "kaggle", "infosys")):
        org_type = "Technology Company"
        base_score = 90
    elif any(k in org_low for k in ("major league hacking", "mlh", "ethglobal")):
        org_type = "Verified Tech Community"
        base_score = 84
    elif any(k in org_low for k in ("unstop", "devpost", "hackathon.com")):
        org_type = "Hackathon Platform"
        base_score = 78
    else:
        org_type = "Independent Organizer"
        base_score = 55

    # Honest verification cap: unverified events never score as highly trustworthy!
    final_score = base_score if is_verified else min(base_score, 40)
    return {
        "organizer_type": org_type,
        "organizer_relevance_score": final_score,
        "organizer_verified": bool(is_verified),
    }


def _eligibility_rank(item: Dict[str, Any]) -> int:
    st = (item.get("eligibility") or {}).get("status") or "verify_official"
    order = {
        "eligible_likely": 0,
        "verify_official": 1,
        "needs_attention": 2,
        "not_eligible": 3,
    }
    return order.get(st, 1)


def _deadline_sort_key(item: Dict[str, Any]) -> Tuple[int, str]:
    detail = item.get("detail") or {}
    dt = detail.get("registration_deadline_at") or item.get("deadline") or detail.get("event_start_at")
    return (0, str(dt)) if dt else (1, "9999-12-31")


def _status_active_rank(item: Dict[str, Any]) -> int:
    st = (item.get("detail") or {}).get("event_status") or "UPCOMING"
    order = {
        "UPCOMING": 0,
        "ONGOING": 1,
        "REGISTRATION_CLOSED": 2,
        "POSTPONED": 3,
        "COMPLETED": 4,
        "CANCELLED": 5,
    }
    return order.get(st, 2)


def is_online_eligible_for_country(item: Dict[str, Any], country: str = "India") -> bool:
    loc = (item.get("location") or "").lower()
    elig = (item.get("eligibility_text") or "").lower()
    if any(k in loc for k in ("global", "worldwide", "international", "online", "remote")):
        return True
    if country.lower() in loc or country.lower() in elig:
        return True
    return False


def rank_hackathons(items: List[Dict[str, Any]], student_country: str = "India") -> Dict[str, List[Dict[str, Any]]]:
    """Split and rank hackathons using exact geographic hierarchy + separate online section."""
    physical: List[Dict[str, Any]] = []
    online: List[Dict[str, Any]] = []

    for it in items:
        mode = (it.get("mode") or "").lower()
        if mode == "online":
            if is_online_eligible_for_country(it, student_country):
                online.append(it)
        else:
            physical.append(it)

    # Physical / Hybrid exact 5-level priority sort:
    # 1. Geographic tier (1 Konaseema -> 7 International)
    # 2. Organizer relevance & verification (higher first)
    # 3. Student eligibility (eligible_likely first)
    # 4. Career & technology relevance (match score higher first)
    # 5. Registration deadline / event date (earlier active first) + active status
    physical.sort(
        key=lambda x: (
            int((x.get("detail") or {}).get("geo_tier", 7)),
            -int((x.get("detail") or {}).get("organizer_relevance_score", 0)),
            _eligibility_rank(x),
            -(float((x.get("match") or {}).get("match_score", 0.0))),
            _status_active_rank(x),
            _deadline_sort_key(x),
        )
    )

    # Online sort: NEVER penalized by physical location!
    online.sort(
        key=lambda x: (
            -int((x.get("detail") or {}).get("organizer_relevance_score", 0)),
            _eligibility_rank(x),
            -(float((x.get("match") or {}).get("match_score", 0.0))),
            _status_active_rank(x),
            _deadline_sort_key(x),
        )
    )

    return {
        "in_person_ranked": physical,
        "online_hackathons": online,
    }
