from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import joblib
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

from app.ml.taxonomy import (
    CAREER_ROLES,
    LEARNING_RESOURCES,
    SKILL_ALIASES,
    find_career_role,
    get_resource_for_skill,
    normalize_skill,
)
from app.ml.train import ARTIFACTS_DIR, train_models

_CACHE: Dict[str, Any] = {}


def load_ml_bundle(force_reload: bool = False) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    model_path = ARTIFACTS_DIR / "tfidf_matcher.joblib"
    meta_path = ARTIFACTS_DIR / "metadata.json"

    if not force_reload and "bundle" in _CACHE and "metadata" in _CACHE:
        return _CACHE["bundle"], _CACHE["metadata"]

    if not model_path.exists() or not meta_path.exists():
        meta = train_models()
        bundle = joblib.load(model_path)
    else:
        bundle = joblib.load(model_path)
        meta = json.loads(meta_path.read_text(encoding="utf-8"))

    _CACHE["bundle"] = bundle
    _CACHE["metadata"] = meta
    return bundle, meta


def _student_text(profile_data: Dict[str, Any]) -> str:
    skills = profile_data.get("skills") or []
    langs = profile_data.get("programming_languages") or []
    interests = profile_data.get("interests") or []
    projects = profile_data.get("projects") or []
    certs = profile_data.get("certificates") or []
    degree = profile_data.get("degree") or ""
    dept = profile_data.get("department") or ""
    goals = profile_data.get("career_goals") or ""

    parts: List[str] = []
    parts.extend(skills * 2)
    parts.extend(langs * 2)
    parts.extend(interests)
    parts.extend([degree, dept, goals])
    for p in projects:
        if isinstance(p, dict):
            parts.append(p.get("title", ""))
            parts.append(p.get("description", "") or "")
            parts.extend(p.get("tech_stack") or [])
    for c in certs:
        if isinstance(c, dict):
            parts.append(c.get("title", ""))
            parts.extend(c.get("skills_covered") or [])
    return " ".join(str(x) for x in parts if x).strip()


def _student_skill_set(profile_data: Dict[str, Any]) -> set[str]:
    items: List[str] = []
    items.extend(profile_data.get("skills") or [])
    items.extend(profile_data.get("programming_languages") or [])
    for p in profile_data.get("projects") or []:
        if isinstance(p, dict):
            items.extend(p.get("tech_stack") or [])
    for c in profile_data.get("certificates") or []:
        if isinstance(c, dict):
            items.extend(c.get("skills_covered") or [])
    return {normalize_skill(x) for x in items if x and str(x).strip()}


def match_skills_to_text(
    profile_data: Dict[str, Any],
    required_skills: List[str],
    target_text: str,
) -> Dict[str, Any]:
    """Model 1: TF-IDF + Cosine Similarity paired with exact skill overlap."""
    bundle, _ = load_ml_bundle()
    vectorizer = bundle["vectorizer"]

    student_skills = _student_skill_set(profile_data)
    student_skills_lower = {s.lower() for s in student_skills}
    req_norm = []
    seen = set()
    for s in required_skills:
        ns = normalize_skill(s)
        if ns and ns.lower() not in seen:
            seen.add(ns.lower())
            req_norm.append(ns)

    matched = [s for s in req_norm if s.lower() in student_skills_lower]
    missing = [s for s in req_norm if s.lower() not in student_skills_lower]

    s_text = _student_text(profile_data)
    if s_text and target_text.strip():
        mat = vectorizer.transform([s_text, target_text])
        tfidf_sim = float(cosine_similarity(mat[0:1], mat[1:2])[0][0])
    else:
        tfidf_sim = 0.0

    skill_coverage = (len(matched) / len(req_norm)) if req_norm else 0.0
    # Transparent blend: 60% exact required skill coverage + 40% TF-IDF cosine similarity (rescaled gently)
    scaled_tfidf = min(1.0, tfidf_sim * 1.8)
    combined_score = round((0.60 * skill_coverage + 0.40 * scaled_tfidf) * 100.0, 1) if req_norm else round(scaled_tfidf * 100.0, 1)

    explanation_bits = []
    if req_norm:
        explanation_bits.append(f"{len(matched)}/{len(req_norm)} listed skills matched")
    explanation_bits.append(f"TF-IDF cosine similarity {round(tfidf_sim, 3)}")
    if missing:
        explanation_bits.append(f"key gaps: {', '.join(missing[:3])}")

    return {
        "match_score": min(100.0, max(0.0, combined_score)),
        "tfidf_similarity": round(tfidf_sim, 4),
        "skill_coverage_pct": round(skill_coverage * 100.0, 1),
        "matching_skills": matched,
        "missing_skills": missing,
        "explanation": "; ".join(explanation_bits) + ".",
        "score_source": "tfidf_cosine_plus_skill_overlap",
    }


def analyze_skill_gap(profile_data: Dict[str, Any], target_role_id_or_title: str) -> Dict[str, Any]:
    role = find_career_role(target_role_id_or_title) or CAREER_ROLES[0]
    target_text = f"{role['title']} {role['description']} {' '.join(role['required_skills'])} {' '.join(role['bonus_skills'])}"
    req_match = match_skills_to_text(profile_data, role["required_skills"], target_text)

    student_skills_lower = {s.lower() for s in _student_skill_set(profile_data)}
    bonus_matched = [s for s in role["bonus_skills"] if s.lower() in student_skills_lower]
    bonus_missing = [s for s in role["bonus_skills"] if s.lower() not in student_skills_lower]

    roadmap = []
    for idx, skill in enumerate(req_match["missing_skills"], start=1):
        res = get_resource_for_skill(skill)
        roadmap.append({
            "phase_order": idx,
            "skill_name": skill,
            "priority": "high" if idx <= 3 else "medium",
            "resource_title": res["title"],
            "resource_url": res["url"],
            "estimated_hours": res["hours"],
        })
    for b_idx, skill in enumerate(bonus_missing[:3], start=len(roadmap) + 1):
        res = get_resource_for_skill(skill)
        roadmap.append({
            "phase_order": b_idx,
            "skill_name": skill,
            "priority": "low",
            "resource_title": res["title"],
            "resource_url": res["url"],
            "estimated_hours": res["hours"],
        })

    return {
        "target_role_id": role["id"],
        "target_role_title": role["title"],
        "role_family": role["family"],
        "description": role["description"],
        "match_score": req_match["match_score"],
        "skill_coverage_pct": req_match["skill_coverage_pct"],
        "tfidf_similarity": req_match["tfidf_similarity"],
        "matching_skills": req_match["matching_skills"],
        "missing_skills": req_match["missing_skills"],
        "bonus_matched": bonus_matched,
        "bonus_missing": bonus_missing,
        "suggested_projects": role["suggested_projects"],
        "roadmap": roadmap,
        "explanation": req_match["explanation"],
        "score_source": req_match["score_source"],
    }


def recommend_careers(profile_data: Dict[str, Any], top_k: int = 6) -> List[Dict[str, Any]]:
    """Model 2 (Careers): Hybrid TF-IDF + skill coverage + interest/degree affinity."""
    bundle, _ = load_ml_bundle()
    vectorizer = bundle["vectorizer"]
    role_matrix = bundle["role_matrix"]

    s_text = _student_text(profile_data)
    if s_text:
        q_vec = vectorizer.transform([s_text])
        sims = cosine_similarity(q_vec, role_matrix)[0]
    else:
        sims = np.zeros(len(CAREER_ROLES))

    student_skills_lower = {s.lower() for s in _student_skill_set(profile_data)}
    interests_lower = " ".join(str(x).lower() for x in (profile_data.get("interests") or []))
    degree_text = f"{profile_data.get('degree') or ''} {profile_data.get('department') or ''}".lower()
    target_pref = str(profile_data.get("target_role") or "").lower()

    results = []
    for idx, role in enumerate(CAREER_ROLES):
        req = role["required_skills"]
        matched = [s for s in req if s.lower() in student_skills_lower]
        missing = [s for s in req if s.lower() not in student_skills_lower]
        coverage = len(matched) / max(1, len(req))
        tfidf_sim = float(sims[idx])

        interest_hits = [it for it in role["interests"] if it.lower() in interests_lower]
        interest_score = min(1.0, len(interest_hits) / 2.0)

        degree_match = any(d.lower() in degree_text for d in role["degrees"]) or ("any" in [d.lower() for d in role["degrees"]])
        degree_score = 1.0 if degree_match else 0.35

        pref_bonus = 6.0 if (target_pref and (target_pref in role["title"].lower() or role["id"].lower() in target_pref)) else 0.0

        coverage_pts = round(0.40 * coverage * 100.0, 1)
        tfidf_pts = round(0.32 * min(1.0, tfidf_sim * 1.9) * 100.0, 1)
        interest_pts = round(0.16 * interest_score * 100.0, 1)
        degree_pts = round(0.12 * degree_score * 100.0, 1)
        per_skill_pts = round(40.0 / max(1, len(req)), 1)

        raw_score = coverage_pts + tfidf_pts + interest_pts + degree_pts + pref_bonus
        score = round(min(100.0, max(0.0, raw_score)), 1)

        score_breakdown = {
            "skill_coverage": {
                "earned": coverage_pts,
                "max": 40.0,
                "detail": f"{len(matched)}/{len(req)} core skills matched (+{per_skill_pts} pts each)",
            },
            "tfidf_similarity": {
                "earned": tfidf_pts,
                "max": 32.0,
                "detail": f"Text similarity {round(tfidf_sim, 3)} between your profile and role description",
            },
            "interest_alignment": {
                "earned": interest_pts,
                "max": 16.0,
                "detail": (
                    f"Matched interests: {', '.join(interest_hits[:3])}"
                    if interest_hits
                    else "No matching interest keywords added yet"
                ),
            },
            "degree_fit": {
                "earned": degree_pts,
                "max": 12.0,
                "detail": "Compatible with your degree/department" if degree_match else "Outside typical degrees listed",
            },
            "target_role_bonus": {
                "earned": round(pref_bonus, 1),
                "max": 6.0,
                "detail": "Saved as your target role preference" if pref_bonus > 0 else "Not set as target role",
            },
            "per_skill_impact_pts": per_skill_pts,
            "missing_potential_pts": round(min(40.0, len(missing) * per_skill_pts), 1),
            "score_label": "Match estimate — not a hiring chance.",
        }

        reasons = []
        if matched:
            reasons.append(f"matches {len(matched)}/{len(req)} core skills ({', '.join(matched[:4])})")
        if interest_hits:
            reasons.append(f"aligns with your interests in {', '.join(interest_hits[:2])}")
        if degree_match and degree_text.strip():
            reasons.append("compatible with your academic background")
        if tfidf_sim > 0.05:
            reasons.append(f"TF-IDF profile similarity {round(tfidf_sim, 3)}")
        if pref_bonus > 0:
            reasons.append("matches your saved target role preference")
        if not reasons:
            reasons.append("add skills, projects, and interests to sharpen this match")

        results.append({
            "role_id": role["id"],
            "title": role["title"],
            "family": role["family"],
            "description": role["description"],
            "match_score": score,
            "tfidf_similarity": round(tfidf_sim, 4),
            "skill_coverage_pct": round(coverage * 100.0, 1),
            "required_skills": req,
            "matching_skills": matched,
            "missing_skills": missing,
            "why_recommended": "Recommended because it " + "; ".join(reasons) + ".",
            "score_breakdown": score_breakdown,
            "score_label": "Match estimate — not a hiring chance.",
            "suggested_projects": role["suggested_projects"],
            "roadmap_preview": [
                {
                    "skill_name": sk,
                    "resource_title": get_resource_for_skill(sk)["title"],
                    "resource_url": get_resource_for_skill(sk)["url"],
                }
                for sk in missing[:4]
            ],
            "score_source": "hybrid_tfidf_and_rule_affinity",
        })

    results.sort(key=lambda x: x["match_score"], reverse=True)
    return results[:top_k]


def compute_readiness(
    profile_data: Dict[str, Any],
    target_role_id_or_title: Optional[str] = None,
    application_count: int = 0,
    completed_roadmap_count: int = 0,
) -> Dict[str, Any]:
    """Model 3: Transparent, explainable RULE-BASED career readiness score (0–100)."""
    target_ref = target_role_id_or_title or profile_data.get("target_role") or "software-engineer"
    gap = analyze_skill_gap(profile_data, target_ref)

    skill_pts = round((gap["skill_coverage_pct"] / 100.0) * 35.0, 1)

    num_projects = len(profile_data.get("projects") or [])
    project_pts = round(min(1.0, num_projects / 3.0) * 25.0, 1)

    num_certs = len(profile_data.get("certificates") or [])
    cert_pts = round(min(1.0, (num_certs + completed_roadmap_count * 0.5) / 3.0) * 15.0, 1)

    cgpa = profile_data.get("cgpa")
    scale = profile_data.get("cgpa_scale") or 10.0
    if cgpa is not None and scale > 0:
        norm_cgpa = min(1.0, max(0.0, float(cgpa) / float(scale)))
        academic_pts = round(norm_cgpa * 15.0, 1)
    else:
        academic_pts = 0.0

    momentum_pts = round(min(1.0, application_count / 4.0) * 10.0, 1)

    total = round(min(100.0, skill_pts + project_pts + cert_pts + academic_pts + momentum_pts), 1)

    if total >= 80:
        tier = "Interview Ready"
    elif total >= 60:
        tier = "Strong Progress"
    elif total >= 35:
        tier = "Building Momentum"
    else:
        tier = "Getting Started"

    tips = []
    if gap["missing_skills"]:
        tips.append(f"Close core gaps for {gap['target_role_title']}: {', '.join(gap['missing_skills'][:3])}.")
    if num_projects < 3:
        tips.append(f"Add {3 - num_projects} more portfolio project(s) demonstrating your target stack.")
    if num_certs < 2:
        tips.append("Earn verified certificates or complete roadmap modules to strengthen credibility.")
    if cgpa is None:
        tips.append("Add your CGPA in your profile to unlock accurate scholarship eligibility checks.")
    if application_count < 3:
        tips.append("Track at least 3 targeted opportunity applications to build momentum.")

    return {
        "overall_score": total,
        "tier": tier,
        "target_role": gap["target_role_title"],
        "score_type": "rule_based_explainable",
        "score_disclaimer": "Transparent rule-based weighted rubric — not a trained ML hiring prediction.",
        "breakdown": [
            {"dimension": "Skill Coverage", "earned": skill_pts, "max": 35.0, "detail": f"{gap['skill_coverage_pct']}% of {gap['target_role_title']} core skills"},
            {"dimension": "Portfolio Projects", "earned": project_pts, "max": 25.0, "detail": f"{num_projects} project(s) (target: 3+)"},
            {"dimension": "Certifications & Roadmap", "earned": cert_pts, "max": 15.0, "detail": f"{num_certs} cert(s), {completed_roadmap_count} roadmap item(s) done"},
            {"dimension": "Academic Record (CGPA)", "earned": academic_pts, "max": 15.0, "detail": f"CGPA {cgpa}/{scale}" if cgpa is not None else "Not added yet"},
            {"dimension": "Application Momentum", "earned": momentum_pts, "max": 10.0, "detail": f"{application_count} tracked application(s)"},
        ],
        "actionable_tips": tips,
    }


def extract_skills_from_text(text: str) -> List[str]:
    """Extract canonical skills from free text using the shared taxonomy and aliases."""
    if not text or not text.strip():
        return []
    found: List[str] = []
    seen_lower: set[str] = set()

    # Check both canonical skills and aliases (longest first to prefer specific matches)
    terms: List[Tuple[str, str]] = []
    for canonical in LEARNING_RESOURCES.keys():
        terms.append((canonical, canonical))
    for alias, canonical in SKILL_ALIASES.items():
        terms.append((alias, canonical))
    terms.sort(key=lambda pair: len(pair[0]), reverse=True)

    for term, canonical in terms:
        if canonical.lower() in seen_lower:
            continue
        # Special strict rule for 1-letter skills like "R" to prevent false matches
        if len(term) == 1:
            pattern = r"(?<![A-Za-z0-9_])" + re.escape(term) + r"(?![A-Za-z0-9_])"
            if term.lower() == "r":
                # Match uppercase standalone "R" only when accompanied by programming/data cue or punctuation list
                if re.search(r"(?:^|[\s,/(])R(?:[\s,/):]|$)", text) and re.search(
                    r"\b(data|stat|studio|python|sql|language|programming|analytics|shiny|tidyverse)\b",
                    text,
                    flags=re.IGNORECASE,
                ):
                    found.append(canonical)
                    seen_lower.add(canonical.lower())
            elif re.search(pattern, text):
                found.append(canonical)
                seen_lower.add(canonical.lower())
            continue

        pattern = r"(?<![A-Za-z0-9])" + re.escape(term) + r"(?![A-Za-z0-9])"
        if re.search(pattern, text, flags=re.IGNORECASE):
            found.append(canonical)
            seen_lower.add(canonical.lower())

    return found


def check_job_description(profile_data: Dict[str, Any], raw_text: str) -> Dict[str, Any]:
    """Compare pasted job description against student profile using existing TF-IDF + taxonomy."""
    text = (raw_text or "").strip()
    if not text:
        return {
            "status": "empty",
            "message": "Paste a job description above to check how your skills match.",
            "match_score": None,
            "score_label": "Match estimate — not a hiring chance",
            "tfidf_similarity": None,
            "skill_coverage_pct": None,
            "extracted_skills": [],
            "matching_skills": [],
            "missing_skills": [],
            "learning_plan": [],
        }

    words = [w for w in re.split(r"\s+", text) if w]
    if len(text) < 30 or len(words) < 5:
        return {
            "status": "too_short",
            "message": "That text is too short to analyze reliably. Paste the role overview and required skills (at least a few sentences).",
            "match_score": None,
            "score_label": "Match estimate — not a hiring chance",
            "tfidf_similarity": None,
            "skill_coverage_pct": None,
            "extracted_skills": extract_skills_from_text(text),
            "matching_skills": [],
            "missing_skills": [],
            "learning_plan": [],
        }

    extracted = extract_skills_from_text(text)
    # Prevent generic English words like "monitoring vital signs" from matching DevOps "Monitoring"
    if extracted == ["Monitoring"] and not re.search(
        r"\b(prometheus|grafana|devops|cloud|kubernetes|docker|server|api|software|linux|metrics|logs|alerting|observability|infrastructure|sre)\b",
        text,
        flags=re.IGNORECASE,
    ):
        extracted = []
    bundle, _ = load_ml_bundle()
    vectorizer = bundle["vectorizer"]
    role_matrix = bundle["role_matrix"]

    # Check if text bears any genuine relevance to the career/tech corpus
    jd_vec = vectorizer.transform([text])
    max_role_sim = float(np.max(cosine_similarity(jd_vec, role_matrix)[0])) if role_matrix.shape[0] else 0.0

    has_job_cue = bool(
        re.search(
            r"\b(hiring|role|engineer|developer|analyst|scientist|responsibilities|qualifications|"
            r"experience|requirements|intern|internship|candidate|position|job|team|software|data|cloud)\b",
            text,
            flags=re.IGNORECASE,
        )
    )

    if not extracted and (not has_job_cue or max_role_sim < 0.08):
        return {
            "status": "unrelated",
            "message": "No recognized technical or career skills were found in this text, and it does not closely resemble a job description in our skill taxonomy. Try pasting the requirements section of a real job post.",
            "match_score": None,
            "score_label": "Match estimate — not a hiring chance",
            "tfidf_similarity": round(max_role_sim, 4),
            "skill_coverage_pct": None,
            "extracted_skills": [],
            "matching_skills": [],
            "missing_skills": [],
            "learning_plan": [],
        }

    if not extracted:
        return {
            "status": "no_skills_detected",
            "message": "This text looks loosely related to a role, but no specific skills from our taxonomy were detected. Include the exact tools, languages, or frameworks listed in the posting for a grounded match estimate.",
            "match_score": None,
            "score_label": "Match estimate — not a hiring chance",
            "tfidf_similarity": round(max_role_sim, 4),
            "skill_coverage_pct": None,
            "extracted_skills": [],
            "matching_skills": [],
            "missing_skills": [],
            "learning_plan": [],
        }

    match = match_skills_to_text(profile_data, extracted, text)

    learning_plan = []
    for idx, sk in enumerate(match["missing_skills"][:5], start=1):
        res = get_resource_for_skill(sk)
        learning_plan.append({
            "step": idx,
            "skill_name": sk,
            "priority": "high" if idx <= 2 else "medium",
            "resource_title": res["title"],
            "resource_url": res["url"],
            "estimated_hours": res["hours"],
        })

    return {
        "status": "ok",
        "message": match["explanation"],
        "match_score": match["match_score"],
        "score_label": "Match estimate based on TF-IDF & listed skills — not a hiring chance.",
        "tfidf_similarity": match["tfidf_similarity"],
        "skill_coverage_pct": match["skill_coverage_pct"],
        "extracted_skills": extracted,
        "matching_skills": match["matching_skills"],
        "missing_skills": match["missing_skills"],
        "learning_plan": learning_plan,
        "score_source": match["score_source"],
    }


def simulate_what_if(
    profile_data: Dict[str, Any],
    hypothetical_skills: List[str],
    target_role_id_or_title: Optional[str] = None,
    application_count: int = 0,
    completed_roadmap_count: int = 0,
) -> Dict[str, Any]:
    """Read-only what-if simulator. Never mutates the saved profile."""
    existing_lower = {s.lower() for s in _student_skill_set(profile_data)}
    added: List[str] = []
    seen_add: set[str] = set()
    for raw in hypothetical_skills:
        norm = normalize_skill(str(raw or ""))
        if not norm:
            continue
        low = norm.lower()
        if low in existing_lower or low in seen_add:
            continue
        seen_add.add(low)
        added.append(norm)

    sim_profile = dict(profile_data)
    sim_profile["skills"] = list(profile_data.get("skills") or []) + added

    base_rd = compute_readiness(
        profile_data,
        target_role_id_or_title=target_role_id_or_title,
        application_count=application_count,
        completed_roadmap_count=completed_roadmap_count,
    )
    sim_rd = compute_readiness(
        sim_profile,
        target_role_id_or_title=target_role_id_or_title,
        application_count=application_count,
        completed_roadmap_count=completed_roadmap_count,
    )

    base_recs = recommend_careers(profile_data, top_k=len(CAREER_ROLES))
    sim_recs = recommend_careers(sim_profile, top_k=len(CAREER_ROLES))

    base_by_id = {
        r["role_id"]: {"score": r["match_score"], "rank": i + 1}
        for i, r in enumerate(base_recs)
    }

    careers_diff = []
    for sim_rank, rec in enumerate(sim_recs[:8], start=1):
        base_info = base_by_id.get(rec["role_id"], {"score": rec["match_score"], "rank": sim_rank})
        careers_diff.append({
            "role_id": rec["role_id"],
            "title": rec["title"],
            "family": rec["family"],
            "baseline_score": base_info["score"],
            "simulated_score": rec["match_score"],
            "delta": round(rec["match_score"] - base_info["score"], 1),
            "baseline_rank": base_info["rank"],
            "simulated_rank": sim_rank,
            "rank_change": base_info["rank"] - sim_rank,  # positive = moved UP in rank
            "matching_skills": rec["matching_skills"],
            "missing_skills": rec["missing_skills"],
        })

    return {
        "saved_to_profile": False,
        "score_label": "Match estimate — not a hiring chance. Simulated only; nothing is saved to your profile.",
        "simulated_skills_added": added,
        "baseline_readiness": base_rd["overall_score"],
        "simulated_readiness": sim_rd["overall_score"],
        "readiness_delta": round(sim_rd["overall_score"] - base_rd["overall_score"], 1),
        "baseline_tier": base_rd["tier"],
        "simulated_tier": sim_rd["tier"],
        "target_role": sim_rd["target_role"],
        "careers": careers_diff,
    }
