from __future__ import annotations

from typing import Any, Dict, List


def run_recommendation_agent(
    profile_data: Dict[str, Any],
    agent_outputs: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    actions: List[str] = []

    skill_out = agent_outputs.get("skill")
    if skill_out and skill_out.get("missing_skills"):
        top_missing = skill_out["missing_skills"][:2]
        actions.append(f"**Week 1–2 (Skills):** Focus on **{', '.join(top_missing)}** using the linked official docs to raise your {skill_out['target_role']} match score.")

    career_out = agent_outputs.get("career")
    if career_out and career_out.get("readiness", {}).get("actionable_tips"):
        actions.append(f"**Portfolio & Profile:** {career_out['readiness']['actionable_tips'][0]}")

    intern_out = agent_outputs.get("internship")
    if intern_out and intern_out.get("matches"):
        first = intern_out["matches"][0]
        actions.append(f"**Apply / Save:** Review **{first['title']}** ({first['organization']}) and update its status in your Tracker.")

    hack_out = agent_outputs.get("hackathon")
    if hack_out and hack_out.get("matches"):
        first_h = hack_out["matches"][0]
        actions.append(f"**Build & Compete:** Register for an upcoming track on **{first_h['title']}** to turn learning into a portfolio project.")

    schol_out = agent_outputs.get("scholarship")
    if schol_out and schol_out.get("matches"):
        first_s = schol_out["matches"][0]
        actions.append(f"**Funding Check:** Verify published criteria & document checklist for **{first_s['title']}**.")

    if not actions:
        actions.append("Complete your student profile (degree, CGPA, skills, target role, and projects) so MILESTONE can generate sharper personalised steps.")

    return {
        "agent": "Recommendation Agent",
        "action_plan": actions,
        "summary": "### Recommended Action Plan\n" + "\n".join(f"{i+1}. {a}" for i, a in enumerate(actions)),
        "links": [
            {"title": "Open Skill-Gap Roadmap", "url": "/skills", "type": "internal"},
            {"title": "Open Application Tracker", "url": "/tracker", "type": "internal"},
        ],
    }
