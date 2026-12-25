from __future__ import annotations

from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.db.models import Opportunity
from app.services.profile_helper import serialize_opportunity


def run_internship_agent(profile_data: Dict[str, Any], db: Session, query: str) -> Dict[str, Any]:
    opps = (
        db.query(Opportunity)
        .filter(Opportunity.category.in_(["internship", "job"]), Opportunity.is_active.is_(True))
        .all()
    )
    ranked: List[Dict[str, Any]] = [serialize_opportunity(o, profile_data) for o in opps]
    ranked = [r for r in ranked if not r["is_expired"]]
    ranked.sort(key=lambda x: (x["match"]["match_score"] if x["match"] else 0), reverse=True)
    top = ranked[:4]

    lines = []
    links = []
    for o in top:
        score = o["match"]["match_score"] if o["match"] else 0
        lines.append(
            f"- **{o['title']}** ({o['organization']}, {o['mode']}) — {score}% match · "
            f"{o['match']['explanation'] if o['match'] else ''}"
        )
        links.append({"title": f"{o['title']} ({o['source_name']})", "url": o["official_url"], "type": "external"})

    return {
        "agent": "Internship Agent",
        "matches": top,
        "summary": (
            "Top matched internships & early-career roles:\n" + "\n".join(lines)
            if lines
            else "No active internships found yet. Run live feed sync or check the Internships module."
        ),
        "links": links,
    }
