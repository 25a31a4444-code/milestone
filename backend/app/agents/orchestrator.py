"""Central AI Orchestrator routing student requests across 6 modular Python agents."""
from __future__ import annotations

from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.agents.career_agent import run_career_agent
from app.agents.hackathon_agent import run_hackathon_agent
from app.agents.internship_agent import run_internship_agent
from app.agents.recommendation_agent import run_recommendation_agent
from app.agents.scholarship_agent import run_scholarship_agent
from app.agents.skill_agent import run_skill_agent
from app.services.llm_client import generate_with_llm


def classify_intents(query: str) -> List[str]:
    q = query.lower()
    selected: List[str] = []

    if any(k in q for k in ["skill", "learn", "roadmap", "language", "course", "gap", "python", "java", "react", "improve"]):
        selected.append("skill")
    if any(k in q for k in ["career", "suitable", "role", "path", "readiness", "job", "become", "fit", "should i do"]):
        selected.append("career")
    if any(k in q for k in ["intern", "internship", "apply", "stipend", "opening", "work"]):
        selected.append("internship")
    if any(k in q for k in ["hackathon", "compete", "competition", "kaggle", "mlh", "sih", "team"]):
        selected.append("hackathon")
    if any(k in q for k in ["scholarship", "fellowship", "research", "grant", "funding", "eligible", "cgpa", "daad", "fulbright", "chevening"]):
        selected.append("scholarship")
    if any(k in q for k in ["month", "plan", "next", "roadmap", "focus", "action", "week", "overall", "recommend"]):
        selected.append("plan")

    # Default broad analysis if question is general
    if not selected:
        selected = ["skill", "career", "internship", "plan"]
    elif "plan" not in selected and len(selected) >= 2:
        selected.append("plan")

    return selected


async def orchestrate(
    query: str,
    profile_data: Dict[str, Any],
    db: Session,
    history: List[Dict[str, str]] | None = None,
) -> Dict[str, Any]:
    intents = classify_intents(query)
    agent_outputs: Dict[str, Dict[str, Any]] = {}
    agents_invoked: List[str] = []
    links: List[Dict[str, Any]] = []

    if "skill" in intents:
        out = run_skill_agent(profile_data, query)
        agent_outputs["skill"] = out
        agents_invoked.append(out["agent"])
        links.extend(out.get("links", []))

    if "career" in intents:
        out = run_career_agent(profile_data, query)
        agent_outputs["career"] = out
        agents_invoked.append(out["agent"])
        links.extend(out.get("links", []))

    if "internship" in intents:
        out = run_internship_agent(profile_data, db, query)
        agent_outputs["internship"] = out
        agents_invoked.append(out["agent"])
        links.extend(out.get("links", []))

    if "hackathon" in intents:
        out = run_hackathon_agent(profile_data, db, query)
        agent_outputs["hackathon"] = out
        agents_invoked.append(out["agent"])
        links.extend(out.get("links", []))

    if "scholarship" in intents:
        out = run_scholarship_agent(profile_data, db, query)
        agent_outputs["scholarship"] = out
        agents_invoked.append(out["agent"])
        links.extend(out.get("links", []))

    # Always combine with Recommendation Agent for actionable synthesis
    rec_out = run_recommendation_agent(profile_data, agent_outputs)
    agent_outputs["recommendation"] = rec_out
    agents_invoked.append(rec_out["agent"])
    links.extend(rec_out.get("links", []))

    # Deduplicate links
    unique_links: List[Dict[str, Any]] = []
    seen_urls = set()
    for lk in links:
        u = lk.get("url")
        if u and u not in seen_urls:
            seen_urls.add(u)
            unique_links.append(lk)

    structured_context = "\n\n".join(out["summary"] for out in agent_outputs.values())

    system_prompt = (
        "You are MILESTONE, an honest, encouraging, practical AI education-to-employment navigator for university students. "
        "Use ONLY the provided student profile and structured agent outputs. Never invent salaries, deadlines, or guarantee eligibility. "
        "Always explain WHY something is recommended and end with clear, concrete next steps."
    )
    user_prompt = (
        f"Student Profile Summary:\n"
        f"- Name: {profile_data.get('full_name')}\n"
        f"- Degree: {profile_data.get('degree') or 'Not set'} / {profile_data.get('department') or 'Not set'}\n"
        f"- Year: {profile_data.get('current_year') or 'Not set'}, CGPA: {profile_data.get('cgpa')}/{profile_data.get('cgpa_scale')}\n"
        f"- Target role: {profile_data.get('target_role') or 'Not set'}\n"
        f"- Skills: {', '.join(profile_data.get('skills') or []) or 'None added yet'}\n"
        f"- Programming languages: {', '.join(profile_data.get('programming_languages') or []) or 'None added yet'}\n"
        f"- Interests: {', '.join(profile_data.get('interests') or []) or 'None added yet'}\n"
        f"- Projects count: {len(profile_data.get('projects') or [])}\n\n"
        f"Structured Agent Findings:\n{structured_context}\n\n"
        f"Student Question: {query}"
    )

    llm_result = await generate_with_llm(system_prompt, user_prompt, history=history)
    if llm_result:
        answer = llm_result["text"]
        mode = llm_result["mode"]
    else:
        greeting = f"Based on your saved profile, **{profile_data.get('full_name', 'Student')}**"
        if profile_data.get("target_role"):
            greeting += f" (target: **{profile_data['target_role']}**)"
        answer = (
            f"{greeting}, here is what MILESTONE's specialised agents found:\n\n"
            + structured_context
            + "\n\n> *Local Structured Mode: No LLM API key is currently configured, so this response was assembled directly from your saved profile, scikit-learn matching outputs, and verified catalog data.*"
        )
        mode = "local_structured"

    return {
        "answer": answer,
        "mode": mode,
        "agents_invoked": agents_invoked,
        "links": unique_links[:8],
    }
