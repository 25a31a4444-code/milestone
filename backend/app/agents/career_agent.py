from __future__ import annotations

from typing import Any, Dict

from app.ml.engine import compute_readiness, recommend_careers


def run_career_agent(profile_data: Dict[str, Any], query: str) -> Dict[str, Any]:
    recs = recommend_careers(profile_data, top_k=4)
    readiness = compute_readiness(
        profile_data,
        target_role_id_or_title=profile_data.get("target_role") or (recs[0]["role_id"] if recs else None),
        application_count=profile_data.get("application_count", 0),
        completed_roadmap_count=profile_data.get("completed_roadmap_count", 0),
    )
    lines = []
    for r in recs[:3]:
        lines.append(f"- **{r['title']}** ({r['match_score']}% fit) — {r['why_recommended']}")
    return {
        "agent": "Career Agent",
        "recommendations": recs,
        "readiness": readiness,
        "summary": (
            f"Your rule-based Career Readiness Score for **{readiness['target_role']}** is "
            f"**{readiness['overall_score']}/100 ({readiness['tier']})**.\n"
            f"Top recommended career paths:\n" + "\n".join(lines)
        ),
        "links": [{"title": "Explore Career Recommendations", "url": "/careers", "type": "internal"}],
    }
