from __future__ import annotations

from typing import Any, Dict, List


def check_eligibility(profile_data: Dict[str, Any], opp: Any) -> Dict[str, Any]:
    """Check published criteria honestly. Never guarantees eligibility."""
    checks: List[Dict[str, str]] = []
    status = "verify_official"  # eligible_likely | needs_attention | not_eligible | verify_official
    issues = 0
    unknowns = 0

    # 1. CGPA requirement
    if opp.min_cgpa is not None:
        cgpa = profile_data.get("cgpa")
        scale = profile_data.get("cgpa_scale") or 10.0
        if cgpa is None:
            unknowns += 1
            checks.append({
                "criterion": f"Minimum CGPA {opp.min_cgpa}",
                "result": "unknown",
                "detail": "Add your CGPA in Profile to evaluate this criterion.",
            })
        else:
            # Normalize to 10-pt if user entered 4-pt scale
            user_cgpa_10 = cgpa if scale >= 9.0 else (cgpa / scale) * 10.0
            req_cgpa_10 = opp.min_cgpa if opp.min_cgpa > 4.2 else (opp.min_cgpa / 4.0) * 10.0
            if user_cgpa_10 >= req_cgpa_10:
                checks.append({
                    "criterion": f"Minimum CGPA {opp.min_cgpa}",
                    "result": "pass",
                    "detail": f"Your CGPA ({cgpa}/{scale}) appears to meet the listed threshold.",
                })
            else:
                issues += 1
                checks.append({
                    "criterion": f"Minimum CGPA {opp.min_cgpa}",
                    "result": "fail",
                    "detail": f"Your CGPA ({cgpa}/{scale}) is below the listed threshold of {opp.min_cgpa}.",
                })

    # 2. Degree requirement
    if opp.eligible_degrees:
        user_degree = f"{profile_data.get('degree') or ''} {profile_data.get('department') or ''}".strip().lower()
        if not user_degree:
            unknowns += 1
            checks.append({
                "criterion": f"Degree ({', '.join(opp.eligible_degrees[:3])})",
                "result": "unknown",
                "detail": "Add your degree and department in Profile to check fit.",
            })
        else:
            matched_deg = any(d.lower() in user_degree or d.lower() == "any" for d in opp.eligible_degrees)
            if matched_deg:
                checks.append({
                    "criterion": "Degree requirement",
                    "result": "pass",
                    "detail": f"Your degree aligns with published criteria ({', '.join(opp.eligible_degrees[:4])}).",
                })
            else:
                issues += 1
                checks.append({
                    "criterion": "Degree requirement",
                    "result": "warn",
                    "detail": f"Published criteria list: {', '.join(opp.eligible_degrees[:4])}. Confirm exact equivalence on the official site.",
                })

    # 3. Academic year requirement
    if opp.eligible_years:
        user_year = profile_data.get("current_year")
        if user_year is None:
            unknowns += 1
            checks.append({
                "criterion": f"Academic year ({', '.join(str(y) for y in opp.eligible_years)})",
                "result": "unknown",
                "detail": "Add your current academic year in Profile to check this criterion.",
            })
        elif int(user_year) in [int(y) for y in opp.eligible_years]:
            checks.append({
                "criterion": "Academic year",
                "result": "pass",
                "detail": f"Year {user_year} matches the listed eligible years.",
            })
        else:
            issues += 1
            checks.append({
                "criterion": "Academic year",
                "result": "fail",
                "detail": f"Listed years are {', '.join(str(y) for y in opp.eligible_years)} (your profile shows Year {user_year}).",
            })

    if not checks:
        status = "verify_official"
        summary = "No structured cutoffs stored — verify full eligibility on the official program page."
    elif issues > 0 and any(c["result"] == "fail" for c in checks):
        status = "not_eligible"
        summary = "One or more published criteria do not currently match your profile."
    elif issues > 0:
        status = "needs_attention"
        summary = "Partial match — double-check specific degree/residency rules on the official page."
    elif unknowns > 0:
        status = "verify_official"
        summary = "Incomplete profile info to verify all criteria. Complete your profile or check officially."
    else:
        status = "eligible_likely"
        summary = "Matches listed structured criteria — always confirm final terms on the official page (never guaranteed)."

    return {
        "status": status,
        "summary": summary,
        "checks": checks,
        "disclaimer": "Automated check against stored metadata only. Always confirm official criteria before applying.",
    }
