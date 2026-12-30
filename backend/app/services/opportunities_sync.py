from __future__ import annotations

import logging
import re
from datetime import date
from typing import Any, Dict, List, Tuple

import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import (
    Hackathon,
    Internship,
    Job,
    Opportunity,
    ResearchOpportunity,
    Scholarship,
)
from app.ml.taxonomy import LEARNING_RESOURCES, normalize_skill
from app.services.curated_catalog import CURATED_OPPORTUNITIES, VERIFIED_DATE

logger = logging.getLogger(__name__)


def _upsert_subtype(db: Session, opp: Opportunity, detail: Dict[str, Any]) -> None:
    if opp.category == "job":
        row = opp.job_detail or Job(opportunity_id=opp.id)
        row.employment_type = detail.get("employment_type", "Full-time")
        row.experience_level = detail.get("experience_level", "Entry / Graduate")
        row.salary_info = detail.get("salary_info")
        row.role_family = detail.get("role_family")
        db.add(row)
    elif opp.category == "internship":
        row = opp.internship_detail or Internship(opportunity_id=opp.id)
        row.duration = detail.get("duration")
        row.stipend_info = detail.get("stipend_info")
        row.season = detail.get("season")
        db.add(row)
    elif opp.category == "hackathon":
        row = opp.hackathon_detail or Hackathon(opportunity_id=opp.id)
        row.team_size = detail.get("team_size")
        row.prize_info = detail.get("prize_info")
        row.themes = detail.get("themes", [])
        row.event_window = detail.get("event_window")
        if detail.get("event_timezone") and not row.event_timezone:
            row.event_timezone = detail["event_timezone"]
        db.add(row)
    elif opp.category == "scholarship":
        row = opp.scholarship_detail or Scholarship(opportunity_id=opp.id)
        row.award_info = detail.get("award_info")
        row.required_documents = detail.get("required_documents", [])
        row.provider_region = detail.get("provider_region")
        row.renewable = detail.get("renewable")
        db.add(row)
    elif opp.category in ("research", "fellowship"):
        row = opp.research_detail or ResearchOpportunity(opportunity_id=opp.id)
        row.program_type = detail.get("program_type", opp.category)
        row.research_area = detail.get("research_area")
        row.funding_info = detail.get("funding_info")
        row.duration = detail.get("duration")
        db.add(row)


def seed_curated_opportunities(db: Session) -> int:
    """Idempotently insert/update the verified official program directory."""
    count = 0
    for item in CURATED_OPPORTUNITIES:
        ext_id = item["external_id"]
        opp = db.query(Opportunity).filter(Opportunity.external_id == ext_id).first()
        if not opp:
            opp = Opportunity(external_id=ext_id)
            count += 1
        opp.category = item["category"]
        opp.title = item["title"]
        opp.organization = item["organization"]
        opp.summary = item["summary"]
        opp.domain = item.get("domain")
        opp.mode = item.get("mode", "online")
        opp.location = item.get("location", "Global / Online")
        opp.required_skills = [normalize_skill(s) for s in item.get("required_skills", [])]
        opp.eligibility_text = item.get("eligibility_text", "Verify on official program page.")
        opp.min_cgpa = item.get("min_cgpa")
        opp.eligible_degrees = item.get("eligible_degrees", [])
        opp.eligible_years = item.get("eligible_years", [])
        opp.deadline = item.get("deadline")
        opp.deadline_note = item.get("deadline_note")
        opp.official_url = item["official_url"]
        opp.source_name = item["source_name"]
        opp.source_type = item.get("source_type", "curated_official")
        opp.last_verified_at = VERIFIED_DATE
        opp.is_active = True
        opp.is_verified = True
        opp.tags = item.get("tags", [])
        db.add(opp)
        db.flush()
        _upsert_subtype(db, opp, item.get("detail", {}))
    db.commit()
    return count


def _extract_skills(text: str) -> List[str]:
    low = text.lower()
    found: List[str] = []
    for skill in LEARNING_RESOURCES.keys():
        pattern = r"(?<![a-zA-Z0-9])" + re.escape(skill.lower()) + r"(?![a-zA-Z0-9])"
        if re.search(pattern, low):
            found.append(skill)
    return found[:8]


def _strip_html(raw: str) -> str:
    clean = re.sub(r"<[^>]+>", " ", raw or "")
    return re.sub(r"\s+", " ", clean).strip()[:500]


async def sync_live_public_feeds(db: Session) -> Tuple[int, List[str]]:
    """Fetch optional real listings from keyless public APIs (Remotive & Arbeitnow).

    Gracefully returns 0 items + diagnostic notes if offline or blocked.
    """
    settings = get_settings()
    if not settings.ENABLE_LIVE_OPPORTUNITY_FEEDS:
        return 0, ["Live feeds disabled via ENABLE_LIVE_OPPORTUNITY_FEEDS=false."]

    inserted = 0
    notes: List[str] = []
    today = date.today()

    async with httpx.AsyncClient(timeout=8.0, follow_redirects=True) as client:
        # 1. Remotive public remote jobs API
        try:
            resp = await client.get("https://remotive.com/api/remote-jobs", params={"category": "software-dev", "limit": 12})
            if resp.status_code == 200:
                jobs = (resp.json().get("jobs") or [])[:10]
                for j in jobs:
                    ext_id = f"remotive-{j.get('id')}"
                    if not j.get("url") or not j.get("title"):
                        continue
                    summary = _strip_html(j.get("description", ""))
                    skills = _extract_skills(f"{j.get('title', '')} {' '.join(j.get('tags') or [])} {summary}")
                    is_intern = "intern" in str(j.get("title", "")).lower() or "intern" in str(j.get("job_type", "")).lower()
                    opp = db.query(Opportunity).filter(Opportunity.external_id == ext_id).first()
                    if not opp:
                        opp = Opportunity(external_id=ext_id)
                        inserted += 1
                    opp.category = "internship" if is_intern else "job"
                    opp.title = str(j.get("title"))[:250]
                    opp.organization = str(j.get("company_name") or "Employer")[:190]
                    opp.summary = summary or "Live remote opening retrieved from Remotive public API."
                    opp.domain = str(j.get("category") or "Software Development")[:110]
                    opp.mode = "remote"
                    opp.location = str(j.get("candidate_required_location") or "Remote")[:170]
                    opp.required_skills = skills
                    opp.eligibility_text = "Check live posting for full role requirements and work authorization."
                    opp.deadline = None
                    opp.deadline_note = "Live listing — verify closing status on employer page."
                    opp.official_url = str(j.get("url"))[:490]
                    opp.source_name = "Remotive Public API"
                    opp.source_type = "live_api"
                    opp.last_verified_at = today
                    opp.is_active = True
                    opp.is_verified = True
                    opp.tags = [str(t) for t in (j.get("tags") or [])[:6]]
                    db.add(opp)
                    db.flush()
                    salary = str(j.get("salary")).strip() if j.get("salary") else None
                    if opp.category == "internship":
                        _upsert_subtype(db, opp, {"stipend_info": salary or "Not listed", "season": "Live Opening"})
                    else:
                        _upsert_subtype(db, opp, {
                            "employment_type": str(j.get("job_type") or "Full-time"),
                            "experience_level": "Verify on posting",
                            "salary_info": salary,
                            "role_family": "Software Engineering",
                        })
                notes.append(f"Remotive: processed {len(jobs)} live listings.")
            else:
                notes.append(f"Remotive returned HTTP {resp.status_code}.")
        except Exception as exc:
            logger.info("Remotive sync skipped: %s", exc)
            notes.append(f"Remotive unavailable ({type(exc).__name__}).")

        # 2. Arbeitnow public jobs API
        try:
            resp = await client.get("https://www.arbeitnow.com/api/job-board-api")
            if resp.status_code == 200:
                data = (resp.json().get("data") or [])[:10]
                for item in data:
                    slug = item.get("slug")
                    if not slug or not item.get("url") or not item.get("title"):
                        continue
                    ext_id = f"arbeitnow-{slug}"
                    summary = _strip_html(item.get("description", ""))
                    skills = _extract_skills(f"{item.get('title', '')} {' '.join(item.get('tags') or [])} {summary}")
                    is_intern = "intern" in str(item.get("title", "")).lower() or "werkstudent" in str(item.get("title", "")).lower()
                    opp = db.query(Opportunity).filter(Opportunity.external_id == ext_id).first()
                    if not opp:
                        opp = Opportunity(external_id=ext_id)
                        inserted += 1
                    opp.category = "internship" if is_intern else "job"
                    opp.title = str(item.get("title"))[:250]
                    opp.organization = str(item.get("company_name") or "Employer")[:190]
                    opp.summary = summary or "Live listing retrieved from Arbeitnow public job API."
                    opp.domain = "Technology / Engineering"
                    opp.mode = "remote" if item.get("remote") else "offline"
                    opp.location = str(item.get("location") or "Europe / Remote")[:170]
                    opp.required_skills = skills
                    opp.eligibility_text = "Confirm degree, language, and visa sponsorship rules on the official posting."
                    opp.deadline = None
                    opp.deadline_note = "Live listing — verify status on employer site."
                    opp.official_url = str(item.get("url"))[:490]
                    opp.source_name = "Arbeitnow Public API"
                    opp.source_type = "live_api"
                    opp.last_verified_at = today
                    opp.is_active = True
                    opp.is_verified = True
                    opp.tags = [str(t) for t in (item.get("tags") or [])[:6]]
                    db.add(opp)
                    db.flush()
                    if opp.category == "internship":
                        _upsert_subtype(db, opp, {"stipend_info": "Verify on posting", "season": "Live Opening"})
                    else:
                        _upsert_subtype(db, opp, {
                            "employment_type": "Full-time",
                            "experience_level": "Verify on posting",
                            "salary_info": None,
                            "role_family": "Technology",
                        })
                notes.append(f"Arbeitnow: processed {len(data)} live listings.")
            else:
                notes.append(f"Arbeitnow returned HTTP {resp.status_code}.")
        except Exception as exc:
            logger.info("Arbeitnow sync skipped: %s", exc)
            notes.append(f"Arbeitnow unavailable ({type(exc).__name__}).")

    db.commit()
    return inserted, notes
