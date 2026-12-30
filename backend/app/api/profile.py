from __future__ import annotations

import io
import re
from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.automation.jobs import refresh_career_recommendations
from app.db.models import (
    CareerPreference,
    Certificate,
    Project,
    Skill,
    StudentProfile,
    StudentSkill,
    User,
)
from app.db.session import get_db
from app.ml.taxonomy import (
    SKILL_ALIASES,
    get_all_canonical_skills,
    normalize_skill,
)
from app.services.profile_helper import build_profile_dict

router = APIRouter(prefix="/profile", tags=["Student Profile"])


def _slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "skill"


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    college: Optional[str] = None
    university: Optional[str] = None
    degree: Optional[str] = None
    department: Optional[str] = None
    current_year: Optional[int] = Field(default=None, ge=1, le=6)
    graduation_year: Optional[int] = Field(default=None, ge=2020, le=2036)
    cgpa: Optional[float] = Field(default=None, ge=0.0, le=10.0)
    cgpa_scale: Optional[float] = Field(default=None, ge=4.0, le=10.0)
    programming_languages: Optional[List[str]] = None
    interests: Optional[List[str]] = None
    career_goals: Optional[str] = None
    achievements: Optional[List[str]] = None
    preferred_locations: Optional[List[str]] = None
    internship_preferences: Optional[List[str]] = None
    academic_progress_pct: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    courses_completed: Optional[int] = Field(default=None, ge=0, le=200)
    hackathons_participated: Optional[int] = Field(default=None, ge=0, le=200)
    target_role: Optional[str] = None
    preferred_modes: Optional[List[str]] = None
    preferred_domains: Optional[List[str]] = None
    bio: Optional[str] = None
    github_url: Optional[str] = None
    linkedin_url: Optional[str] = None
    portfolio_url: Optional[str] = None


class SkillAddRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    proficiency: str = "intermediate"
    status: str = "completed"
    category: str = "technical"


class ProjectRequest(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    description: Optional[str] = None
    tech_stack: List[str] = Field(default_factory=list)
    repo_url: Optional[str] = None
    live_url: Optional[str] = None
    status: str = "completed"
    completed_at: Optional[date] = None


class CertificateRequest(BaseModel):
    title: str = Field(min_length=2, max_length=220)
    issuer: str = Field(min_length=2, max_length=180)
    issue_date: Optional[date] = None
    credential_url: Optional[str] = None
    skills_covered: List[str] = Field(default_factory=list)


class ResumeImportRequest(BaseModel):
    skills: List[str] = Field(default_factory=list)


def _extract_skills_from_text(raw_text: str) -> List[str]:
    low = f" {raw_text.lower()} "
    found: set[str] = set()
    # Canonical taxonomy skills
    for skill in get_all_canonical_skills():
        pattern = r"(?<![a-zA-Z0-9])" + re.escape(skill.lower()) + r"(?![a-zA-Z0-9])"
        if re.search(pattern, low):
            found.add(skill)
    # Common aliases (e.g., js, dsa, sklearn, k8s, genai)
    for alias, canonical in SKILL_ALIASES.items():
        if len(alias) <= 2 and alias not in {"ai", "ml", "dl", "js", "ts", "py", "pm", "rn", "r"}:
            continue
        pattern = r"(?<![a-zA-Z0-9])" + re.escape(alias.lower()) + r"(?![a-zA-Z0-9])"
        if re.search(pattern, low):
            found.add(canonical)
    return sorted(found)


@router.get("")
def get_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    data = build_profile_dict(user, db)
    prof = user.profile
    data["bio"] = prof.bio if prof else ""
    data["github_url"] = prof.github_url if prof else ""
    data["linkedin_url"] = prof.linkedin_url if prof else ""
    data["portfolio_url"] = prof.portfolio_url if prof else ""
    data["skill_items"] = [
        {
            "id": ss.id,
            "name": ss.skill.name,
            "category": ss.skill.category,
            "proficiency": ss.proficiency,
            "status": ss.status,
        }
        for ss in user.skills
        if ss.skill
    ]
    return data


@router.put("")
def update_profile(
    payload: ProfileUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()

    prof = user.profile or StudentProfile(user_id=user.id)
    for field in (
        "college",
        "university",
        "degree",
        "department",
        "current_year",
        "graduation_year",
        "cgpa",
        "cgpa_scale",
        "programming_languages",
        "interests",
        "career_goals",
        "achievements",
        "preferred_locations",
        "internship_preferences",
        "academic_progress_pct",
        "courses_completed",
        "hackathons_participated",
        "bio",
        "github_url",
        "linkedin_url",
        "portfolio_url",
    ):
        val = getattr(payload, field)
        if val is not None:
            setattr(prof, field, val)
    db.add(prof)

    pref = user.career_preference or CareerPreference(user_id=user.id)
    if payload.target_role is not None:
        pref.target_role = payload.target_role
    if payload.preferred_modes is not None:
        pref.preferred_modes = payload.preferred_modes
    if payload.preferred_domains is not None:
        pref.preferred_domains = payload.preferred_domains
    db.add(pref)

    db.commit()
    db.refresh(user)
    refresh_career_recommendations(db, user, trigger="event")
    return get_profile(user, db)


@router.post("/skills", status_code=status.HTTP_201_CREATED)
def add_skill(
    payload: SkillAddRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    norm_name = normalize_skill(payload.name)
    slug = _slugify(norm_name)
    skill = db.query(Skill).filter((Skill.slug == slug) | (Skill.name.ilike(norm_name))).first()
    if not skill:
        skill = Skill(name=norm_name, slug=slug, category=payload.category)
        db.add(skill)
        db.flush()

    existing = db.query(StudentSkill).filter(StudentSkill.user_id == user.id, StudentSkill.skill_id == skill.id).first()
    if existing:
        existing.proficiency = payload.proficiency
        existing.status = payload.status
        db.add(existing)
    else:
        existing = StudentSkill(
            user_id=user.id,
            skill_id=skill.id,
            proficiency=payload.proficiency,
            status=payload.status,
            source="profile",
        )
        db.add(existing)

    db.commit()
    db.refresh(user)
    refresh_career_recommendations(db, user, trigger="event")
    return {"id": existing.id, "name": skill.name, "proficiency": existing.proficiency, "status": existing.status}


@router.delete("/skills/{student_skill_id}")
def remove_skill(
    student_skill_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ss = db.query(StudentSkill).filter(StudentSkill.id == student_skill_id, StudentSkill.user_id == user.id).first()
    if not ss:
        raise HTTPException(status_code=404, detail="Skill not found.")
    db.delete(ss)
    db.commit()
    db.refresh(user)
    refresh_career_recommendations(db, user, trigger="event")
    return {"status": "deleted", "id": student_skill_id}


@router.post("/projects", status_code=status.HTTP_201_CREATED)
def add_project(
    payload: ProjectRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    proj = Project(
        user_id=user.id,
        title=payload.title.strip(),
        description=payload.description,
        tech_stack=[normalize_skill(t) for t in payload.tech_stack if t.strip()],
        repo_url=payload.repo_url,
        live_url=payload.live_url,
        status=payload.status,
        completed_at=payload.completed_at,
    )
    db.add(proj)
    db.commit()
    db.refresh(proj)
    refresh_career_recommendations(db, user, trigger="event")
    return {
        "id": proj.id,
        "title": proj.title,
        "description": proj.description,
        "tech_stack": proj.tech_stack,
        "repo_url": proj.repo_url,
        "live_url": proj.live_url,
        "status": proj.status,
    }


@router.put("/projects/{project_id}")
def update_project(
    project_id: int,
    payload: ProjectRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    proj = db.query(Project).filter(Project.id == project_id, Project.user_id == user.id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found.")
    proj.title = payload.title.strip()
    proj.description = payload.description
    proj.tech_stack = [normalize_skill(t) for t in payload.tech_stack if t.strip()]
    proj.repo_url = payload.repo_url
    proj.live_url = payload.live_url
    proj.status = payload.status
    proj.completed_at = payload.completed_at
    db.add(proj)
    db.commit()
    db.refresh(proj)
    refresh_career_recommendations(db, user, trigger="event")
    return {
        "id": proj.id,
        "title": proj.title,
        "description": proj.description,
        "tech_stack": proj.tech_stack,
        "repo_url": proj.repo_url,
        "live_url": proj.live_url,
        "status": proj.status,
    }


@router.delete("/projects/{project_id}")
def delete_project(
    project_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    proj = db.query(Project).filter(Project.id == project_id, Project.user_id == user.id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found.")
    db.delete(proj)
    db.commit()
    return {"status": "deleted", "id": project_id}


@router.post("/certificates", status_code=status.HTTP_201_CREATED)
def add_certificate(
    payload: CertificateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cert = Certificate(
        user_id=user.id,
        title=payload.title.strip(),
        issuer=payload.issuer.strip(),
        issue_date=payload.issue_date,
        credential_url=payload.credential_url,
        skills_covered=[normalize_skill(s) for s in payload.skills_covered if s.strip()],
    )
    db.add(cert)
    db.commit()
    db.refresh(cert)
    refresh_career_recommendations(db, user, trigger="event")
    return {
        "id": cert.id,
        "title": cert.title,
        "issuer": cert.issuer,
        "issue_date": cert.issue_date.isoformat() if cert.issue_date else None,
        "credential_url": cert.credential_url,
        "skills_covered": cert.skills_covered,
    }


@router.put("/certificates/{cert_id}")
def update_certificate(
    cert_id: int,
    payload: CertificateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cert = db.query(Certificate).filter(Certificate.id == cert_id, Certificate.user_id == user.id).first()
    if not cert:
        raise HTTPException(status_code=404, detail="Certificate not found.")
    cert.title = payload.title.strip()
    cert.issuer = payload.issuer.strip()
    cert.issue_date = payload.issue_date
    cert.credential_url = payload.credential_url
    cert.skills_covered = [normalize_skill(s) for s in payload.skills_covered if s.strip()]
    db.add(cert)
    db.commit()
    db.refresh(cert)
    refresh_career_recommendations(db, user, trigger="event")
    return {
        "id": cert.id,
        "title": cert.title,
        "issuer": cert.issuer,
        "issue_date": cert.issue_date.isoformat() if cert.issue_date else None,
        "credential_url": cert.credential_url,
        "skills_covered": cert.skills_covered,
    }


@router.delete("/certificates/{cert_id}")
def delete_certificate(
    cert_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cert = db.query(Certificate).filter(Certificate.id == cert_id, Certificate.user_id == user.id).first()
    if not cert:
        raise HTTPException(status_code=404, detail="Certificate not found.")
    db.delete(cert)
    db.commit()
    return {"status": "deleted", "id": cert_id}


@router.post("/resume/extract")
async def extract_resume_skills(
    file: Optional[UploadFile] = File(default=None),
    text: Optional[str] = Form(default=None),
    user: User = Depends(get_current_user),
):
    raw_text = (text or "").strip()
    source_label = "pasted_text"

    if file is not None and file.filename:
        data = await file.read()
        if len(data) > 5 * 1024 * 1024:
            raise HTTPException(status_code=400, detail="File size exceeds 5 MB limit.")
        fname = file.filename.lower()
        if fname.endswith(".pdf"):
            try:
                from pypdf import PdfReader

                reader = PdfReader(io.BytesIO(data))
                raw_text = "\n".join((page.extract_text() or "") for page in reader.pages).strip()
                source_label = file.filename
            except Exception as exc:
                raise HTTPException(status_code=400, detail=f"Could not read PDF text: {exc}")
        elif fname.endswith((".txt", ".md")):
            raw_text = data.decode("utf-8", errors="ignore").strip()
            source_label = file.filename
        else:
            raise HTTPException(status_code=400, detail="Unsupported file type. Upload a .pdf, .txt, or .md file, or paste text.")

    if len(raw_text) < 10:
        raise HTTPException(status_code=400, detail="Please upload a readable resume or paste at least 10 characters of text.")

    detected = _extract_skills_from_text(raw_text)
    existing_lower = {ss.skill.name.lower() for ss in user.skills if ss.skill}
    new_skills = [s for s in detected if s.lower() not in existing_lower]
    existing_skills = [s for s in detected if s.lower() in existing_lower]

    # Resume validation: detect sections, duplicates, explicit vs inferred alias matches, uncertain short tokens
    low = raw_text.lower()
    expected_sections = {
        "education": any(k in low for k in ["education", "b.tech", "b.e", "b.sc", "bca", "mca", "university", "college", "cgpa", "gpa"]),
        "skills": any(k in low for k in ["skills", "technologies", "tech stack", "languages", "tools"]),
        "projects": any(k in low for k in ["projects", "built", "developed", "github"]),
        "experience": any(k in low for k in ["experience", "intern", "internship", "worked"]),
        "certifications": any(k in low for k in ["certif", "coursera", "udemy", "kaggle", "aws certified"]),
    }
    missing_sections = [k.title() for k, present in expected_sections.items() if not present]

    explicit_matches = []
    inferred_matches = []
    uncertain_matches = []
    duplicate_mentions = []

    for sk in detected:
        hits = len(re.findall(r"(?<![a-zA-Z0-9])" + re.escape(sk.lower()) + r"(?![a-zA-Z0-9])", low))
        if hits > 0:
            explicit_matches.append(sk)
            if hits >= 2:
                duplicate_mentions.append({"skill": sk, "count": hits})
        else:
            inferred_matches.append(sk)
            uncertain_matches.append({"skill": sk, "reason": "Matched via alias/abbreviation — please verify."})

    return {
        "source": source_label,
        "characters_analyzed": len(raw_text),
        "detected_skills": detected,
        "new_skills": new_skills,
        "existing_skills": existing_skills,
        "validation": {
            "missing_sections": missing_sections,
            "explicit_matches": explicit_matches,
            "inferred_alias_matches": inferred_matches,
            "uncertain_extractions": uncertain_matches,
            "duplicate_mentions": duplicate_mentions,
            "note": "Never assume proficiency solely from a resume mention — verify with projects or assessments.",
        },
        "method": "canonical_skill_taxonomy_and_alias_matching",
    }


@router.post("/resume/import")
def import_resume_skills(
    payload: ResumeImportRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    added: List[str] = []
    for raw in payload.skills:
        norm = normalize_skill(raw)
        if not norm:
            continue
        slug = _slugify(norm)
        skill = db.query(Skill).filter((Skill.slug == slug) | (Skill.name.ilike(norm))).first()
        if not skill:
            skill = Skill(name=norm, slug=slug, category="technical")
            db.add(skill)
            db.flush()
        exists = (
            db.query(StudentSkill)
            .filter(StudentSkill.user_id == user.id, StudentSkill.skill_id == skill.id)
            .first()
        )
        if not exists:
            db.add(
                StudentSkill(
                    user_id=user.id,
                    skill_id=skill.id,
                    proficiency="intermediate",
                    status="completed",
                    source="resume",
                )
            )
            added.append(skill.name)

    db.commit()
    db.refresh(user)
    refresh_career_recommendations(db, user, trigger="event")
    return {"added_count": len(added), "added_skills": added}
