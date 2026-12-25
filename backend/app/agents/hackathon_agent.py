from __future__ import annotations

from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.db.models import Opportunity
from app.services.profile_helper import serialize_opportunity


def run_hackathon_agent(profile_data: Dict[str, Any], db: Session, query: str) -> Dict[str, Any]:
    opps = (
        db.query(Opportunity)
        .filter(Opportunity.category == "hackathon", Opportunity.is_active.is_(True))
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
        lines.append(f"- **{o['title']}** ({o['mode']}, {o['location']}) — {score}% skill fit · {o['deadline_note'] or o['deadline'] or 'Check official page'}")
        links.append({"title": o["title"], "url": o["official_url"], "type": "external"})

    return {
        "agent": "Hackathon Agent",
        "matches": top,
        "summary": (
            "Recommended hackathons & competitions:\n" + "\n".join(lines)
            if lines
            else "No active hackathons are currently listed."
        ),
        "links": links,
    }
