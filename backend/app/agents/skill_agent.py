from __future__ import annotations

from typing import Any, Dict

from app.ml.engine import analyze_skill_gap, recommend_careers


def run_skill_agent(profile_data: Dict[str, Any], query: str) -> Dict[str, Any]:
    target = profile_data.get("target_role")
    if not target:
        top = recommend_careers(profile_data, top_k=1)
        target = top[0]["role_id"] if top else "software-engineer"

    gap = analyze_skill_gap(profile_data, target)
    links = [
        {"title": r["resource_title"], "url": r["resource_url"], "type": "learning_resource"}
        for r in gap["roadmap"][:4]
        if r.get("resource_url")
    ]
    return {
        "agent": "Skill Agent",
        "target_role": gap["target_role_title"],
        "match_score": gap["match_score"],
        "matching_skills": gap["matching_skills"],
        "missing_skills": gap["missing_skills"],
        "roadmap": gap["roadmap"][:5],
        "summary": (
            f"For **{gap['target_role_title']}**, you currently match **{len(gap['matching_skills'])}** core skills "
            f"({gap['skill_coverage_pct']}% coverage; TF-IDF blend **{gap['match_score']}%**). "
            + (
                f"Top skills to learn next: **{', '.join(gap['missing_skills'][:4])}**."
                if gap["missing_skills"]
                else "You already cover every core skill listed for this role — focus on bonus skills and production projects!"
            )
        ),
        "links": links,
    }
