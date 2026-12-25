from __future__ import annotations

from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.db.models import Opportunity
from app.services.profile_helper import serialize_opportunity


def run_scholarship_agent(profile_data: Dict[str, Any], db: Session, query: str) -> Dict[str, Any]:
    opps = (
        db.query(Opportunity)
        .filter(Opportunity.category.in_(["scholarship", "research", "fellowship"]), Opportunity.is_active.is_(True))
        .all()
    )
    serialized: List[Dict[str, Any]] = [serialize_opportunity(o, profile_data) for o in opps]
    serialized = [r for r in serialized if not r["is_expired"]]
    # Prefer scholarships first if user explicitly asks about scholarship
    if "scholarship" in query.lower():
        serialized.sort(key=lambda x: (0 if x["category"] == "scholarship" else 1, -(x["match"]["match_score"] if x["match"] else 0)))
    else:
        serialized.sort(key=lambda x: -(x["match"]["match_score"] if x["match"] else 0))

    top = serialized[:4]
    lines = []
    links = []
    for o in top:
        elig = o["eligibility"]["status"].replace("_", " ").title() if o["eligibility"] else "Verify Official"
        lines.append(f"- **{o['title']}** ({o['category'].title()}, {o['location']}) — Eligibility check: **{elig}**")
        links.append({"title": o["title"], "url": o["official_url"], "type": "external"})

    return {
        "agent": "Scholarship Agent",
        "matches": top,
        "summary": (
            "Relevant scholarships, research programs & fellowships (always verify final eligibility officially):\n"
            + "\n".join(lines)
            if lines
            else "No scholarships or fellowships currently available."
        ),
        "links": links,
    }
