"""Authenticated Learning Progress, Assessments, Roadmap & AI Accuracy API routes."""
from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.learning_models import (
    Assessment,
    AssessmentAttempt,
    LearningActivity,
    LearningCourse,
    LearningLesson,
    LearningMilestone,
    LearningResource,
    ModelEvaluation,
    RecommendationEvidence,
    StudentLessonProgress,
    StudentSkillProgress,
    VideoWatchProgress,
)
from app.db.models import User
from app.db.session import get_db
from app.services.accuracy_engine import (
    grade_coding_exercise,
    grade_interview_rubric,
    grade_quiz,
    persist_recommendation_evidence,
    run_accuracy_evaluations,
)
from app.services.profile_helper import build_profile_dict
from app.services.progress_engine import (
    _emit_notification,
    complete_lesson,
    get_learning_analytics,
    get_learning_overview,
    get_or_create_goal,
    recalculate_course_progress,
    record_video_progress,
    refresh_skill_progress,
    sync_milestones_for_user,
)

router = APIRouter(tags=["Learning Progress & AI Accuracy"])


class LessonCompleteRequest(BaseModel):
    time_spent_seconds: int = Field(default=600, ge=0, le=36000)


class VideoProgressRequest(BaseModel):
    position_seconds: int = Field(ge=0, le=86400)
    duration_seconds: Optional[int] = Field(default=None, ge=1, le=86400)
    watched_delta_seconds: int = Field(default=0, ge=0, le=86400)
    progress_source: str = "student_player_event"


class GoalUpdateRequest(BaseModel):
    weekly_hours_target: Optional[float] = Field(default=None, ge=0.5, le=80.0)
    target_completion_date: Optional[date] = None
    learning_language: Optional[str] = None
    is_paused: Optional[bool] = None
    notify_lessons: Optional[bool] = None
    notify_courses: Optional[bool] = None
    notify_milestones: Optional[bool] = None
    notify_weekly_goals: Optional[bool] = None
    notify_behind_target: Optional[bool] = None
    notify_assessments: Optional[bool] = None
    notify_resources: Optional[bool] = None


class MilestoneReorderRequest(BaseModel):
    ordered_ids: List[int]


class AssessmentSubmitRequest(BaseModel):
    answers: Optional[Dict[str, int]] = None
    code: Optional[str] = None
    answer_text: Optional[str] = None
    time_spent_seconds: int = Field(default=180, ge=0, le=18000)


class FeedbackRequest(BaseModel):
    target_id: str
    rec_type: str = "career"
    feedback: str  # helpful | needs_fix
    correction_note: Optional[str] = None


# ---------------------------------------------------------------------------
# Learning Dashboard & Courses
# ---------------------------------------------------------------------------

@router.get("/learning/overview")
def learning_overview(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return get_learning_overview(db, user)


@router.get("/learning/courses")
def list_courses(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    courses = db.query(LearningCourse).filter(LearningCourse.is_active.is_(True)).all()
    items = []
    for c in courses:
        scp = recalculate_course_progress(db, user.id, c.id)
        all_lessons = db.query(LearningLesson).filter(LearningLesson.course_id == c.id).all()
        req = [l for l in all_lessons if not l.is_optional]
        videos = [l for l in all_lessons if l.lesson_type == "video"]
        quizzes = [l for l in all_lessons if l.lesson_type == "quiz"]
        coding = [l for l in all_lessons if l.lesson_type == "coding"]
        v_done = (
            db.query(VideoWatchProgress)
            .filter(
                VideoWatchProgress.user_id == user.id,
                VideoWatchProgress.lesson_id.in_([v.id for v in videos] or [-1]),
                VideoWatchProgress.completed.is_(True),
            )
            .count()
        )
        items.append({
            "id": c.id,
            "slug": c.slug,
            "title": c.title,
            "description": c.description,
            "target_role": c.target_role,
            "primary_skill": c.primary_skill,
            "difficulty_level": c.difficulty_level,
            "estimated_hours": c.estimated_hours,
            "language": c.language,
            "status": scp.status,
            "completion_pct": scp.completion_pct,
            "completed_weight": scp.completed_weight,
            "required_weight": scp.required_weight,
            "completed_lessons": scp.completed_lessons,
            "total_required_lessons": scp.total_required_lessons,
            "remaining_lessons": max(0, scp.total_required_lessons - scp.completed_lessons),
            "videos_total": len(videos),
            "videos_watched": v_done,
            "quizzes_total": len(quizzes),
            "coding_total": len(coding),
            "total_time_minutes": round(scp.total_time_seconds / 60.0, 1),
        })
    db.commit()
    return {"items": items}


@router.get("/learning/courses/{course_id}")
def get_course_detail(course_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    course = db.query(LearningCourse).filter(LearningCourse.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found.")
    scp = recalculate_course_progress(db, user.id, course.id)
    db.commit()

    lp_map = {
        r.lesson_id: r
        for r in db.query(StudentLessonProgress).filter(StudentLessonProgress.user_id == user.id).all()
    }
    vp_map = {
        r.lesson_id: r
        for r in db.query(VideoWatchProgress).filter(VideoWatchProgress.user_id == user.id).all()
    }
    assess_by_lesson = {
        a.lesson_id: a.id
        for a in db.query(Assessment).filter(Assessment.lesson_id.is_not(None)).all()
    }

    modules_out = []
    for mod in course.modules:
        lessons_out = []
        mod_done = 0
        mod_req = 0
        for l in mod.lessons:
            lp = lp_map.get(l.id)
            vp = vp_map.get(l.id)
            completed = bool(lp and lp.completed)
            if not l.is_optional:
                mod_req += 1
                if completed:
                    mod_done += 1
            lessons_out.append({
                "id": l.id,
                "slug": l.slug,
                "title": l.title,
                "topic": l.topic,
                "skill_name": l.skill_name,
                "lesson_type": l.lesson_type,
                "weight": l.weight,
                "is_optional": l.is_optional,
                "duration_minutes": l.duration_minutes,
                "video_duration_seconds": l.video_duration_seconds,
                "completion_threshold_pct": l.completion_threshold_pct,
                "resource_url": l.resource_url,
                "resource_source": l.resource_source,
                "content_summary": l.content_summary,
                "status": lp.status if lp else "not_started",
                "completed": completed,
                "time_spent_seconds": lp.time_spent_seconds if lp else 0,
                "assessment_id": assess_by_lesson.get(l.id),
                "video_progress": {
                    "last_position_seconds": vp.last_position_seconds,
                    "duration_seconds": vp.duration_seconds,
                    "watched_seconds": vp.watched_seconds,
                    "completion_pct": vp.completion_pct,
                    "threshold_pct": vp.threshold_pct,
                    "completed": vp.completed,
                    "replay_count": vp.replay_count,
                } if vp else None,
            })
        modules_out.append({
            "id": mod.id,
            "title": mod.title,
            "description": mod.description,
            "completed_required": mod_done,
            "total_required": mod_req,
            "lessons": lessons_out,
        })

    return {
        "id": course.id,
        "title": course.title,
        "description": course.description,
        "primary_skill": course.primary_skill,
        "difficulty_level": course.difficulty_level,
        "estimated_hours": course.estimated_hours,
        "status": scp.status,
        "completion_pct": scp.completion_pct,
        "completed_weight": scp.completed_weight,
        "required_weight": scp.required_weight,
        "completed_lessons": scp.completed_lessons,
        "total_required_lessons": scp.total_required_lessons,
        "formula": "Overall Progress (%) = (Sum of completed required weights / Sum of required weights) × 100",
        "modules": modules_out,
    }


@router.post("/learning/lessons/{lesson_id}/complete")
def mark_lesson_complete(
    lesson_id: int,
    payload: LessonCompleteRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return complete_lesson(db, user, lesson_id, time_spent_seconds=payload.time_spent_seconds)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/learning/videos/{lesson_id}/progress")
def update_video_progress(
    lesson_id: int,
    payload: VideoProgressRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return record_video_progress(
            db,
            user,
            lesson_id,
            position_seconds=payload.position_seconds,
            duration_seconds=payload.duration_seconds,
            watched_delta_seconds=payload.watched_delta_seconds,
            progress_source=payload.progress_source,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


# ---------------------------------------------------------------------------
# Skill Progress, Roadmap, Analytics & Verified Resources
# ---------------------------------------------------------------------------

@router.get("/learning/skills")
def list_skill_progress(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    lesson_skills = {l.skill_name for l in db.query(LearningLesson).all()}
    profile_skills = {ss.skill.name for ss in (user.skills or []) if ss.skill}
    all_names = sorted(lesson_skills | profile_skills)

    items = []
    for name in all_names:
        ssp = refresh_skill_progress(db, user, name)
        next_lesson = (
            db.query(LearningLesson)
            .filter(LearningLesson.skill_name.ilike(name), LearningLesson.is_optional.is_(False))
            .all()
        )
        done_ids = {
            r.lesson_id
            for r in db.query(StudentLessonProgress)
            .filter(StudentLessonProgress.user_id == user.id, StudentLessonProgress.completed.is_(True))
            .all()
        }
        upcoming = next((l.title for l in next_lesson if l.id not in done_ids), None)
        items.append({
            "skill_name": ssp.skill_name,
            "evidence_level": ssp.evidence_level,
            "proficiency": ssp.proficiency,
            "activities_completed": ssp.activities_completed,
            "activities_required": ssp.activities_required,
            "best_assessment_score": ssp.best_assessment_score,
            "practical_completed": ssp.practical_completed,
            "is_mastered": ssp.is_mastered,
            "mastery_note": ssp.mastery_note,
            "recommended_next_lesson": upcoming,
        })
    db.commit()
    return {"items": items}


@router.get("/learning/roadmap")
def get_learning_roadmap(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    goal = get_or_create_goal(db, user.id)
    milestones = sync_milestones_for_user(db, user)
    return {
        "goal": {
            "weekly_hours_target": goal.weekly_hours_target,
            "target_completion_date": goal.target_completion_date.isoformat() if goal.target_completion_date else None,
            "learning_language": goal.learning_language,
            "is_paused": goal.is_paused,
            "notify_lessons": goal.notify_lessons,
            "notify_courses": goal.notify_courses,
            "notify_milestones": goal.notify_milestones,
            "notify_weekly_goals": goal.notify_weekly_goals,
            "notify_behind_target": goal.notify_behind_target,
            "notify_assessments": goal.notify_assessments,
            "notify_resources": goal.notify_resources,
        },
        "milestones": [
            {
                "id": m.id,
                "title": m.title,
                "skill_name": m.skill_name,
                "target_role": m.target_role,
                "phase_order": m.phase_order,
                "status": m.status,
                "depends_on_id": m.depends_on_id,
                "is_optional": m.is_optional,
                "estimated_hours": m.estimated_hours,
                "actual_hours": m.actual_hours,
                "target_date": m.target_date.isoformat() if m.target_date else None,
            }
            for m in milestones
        ],
    }


@router.post("/learning/roadmap/goal")
def update_learning_goal(
    payload: GoalUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    goal = get_or_create_goal(db, user.id)
    for field in (
        "weekly_hours_target",
        "target_completion_date",
        "learning_language",
        "is_paused",
        "notify_lessons",
        "notify_courses",
        "notify_milestones",
        "notify_weekly_goals",
        "notify_behind_target",
        "notify_assessments",
        "notify_resources",
    ):
        val = getattr(payload, field)
        if val is not None:
            setattr(goal, field, val)
    db.add(goal)
    db.commit()
    return get_learning_roadmap(user, db)


@router.put("/learning/roadmap/reorder")
def reorder_milestones(
    payload: MilestoneReorderRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    milestones = db.query(LearningMilestone).filter(LearningMilestone.user_id == user.id).all()
    by_id = {m.id: m for m in milestones}
    for idx, mid in enumerate(payload.ordered_ids, start=1):
        if mid in by_id:
            by_id[mid].phase_order = idx
            db.add(by_id[mid])
    db.commit()
    return {"status": "reordered"}


@router.get("/learning/analytics")
def learning_analytics(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return get_learning_analytics(db, user)


@router.get("/learning/resources")
def list_learning_resources(
    skill: Optional[str] = Query(default=None),
    difficulty: Optional[str] = Query(default=None),
    language: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    q = db.query(LearningResource)
    if skill and skill != "all":
        q = q.filter(LearningResource.skill_name.ilike(f"%{skill}%"))
    if difficulty and difficulty != "all":
        q = q.filter(LearningResource.difficulty_level == difficulty)
    if language and language != "all":
        q = q.filter(LearningResource.language == language)
    rows = q.all()
    return {
        "items": [
            {
                "id": r.id,
                "title": r.title,
                "skill_name": r.skill_name,
                "topic": r.topic,
                "resource_type": r.resource_type,
                "difficulty_level": r.difficulty_level,
                "language": r.language,
                "target_role": r.target_role,
                "source_name": r.source_name,
                "original_url": r.original_url,
                "estimated_hours": r.estimated_hours,
                "last_verified_at": r.last_verified_at.isoformat(),
                "is_available": r.is_available,
                "relevance_note": r.relevance_note,
            }
            for r in rows
        ]
    }


# ---------------------------------------------------------------------------
# Assessments (Quiz / Coding Sandbox / Rubric Interview)
# ---------------------------------------------------------------------------

@router.get("/learning/assessments")
def list_assessments(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    assessments = db.query(Assessment).all()
    attempts = db.query(AssessmentAttempt).filter(AssessmentAttempt.user_id == user.id).all()
    best_map: Dict[int, float] = {}
    passed_map: Dict[int, bool] = {}
    count_map: Dict[int, int] = {}
    for a in attempts:
        best_map[a.assessment_id] = max(best_map.get(a.assessment_id, 0.0), a.score_pct)
        passed_map[a.assessment_id] = passed_map.get(a.assessment_id, False) or a.passed
        count_map[a.assessment_id] = count_map.get(a.assessment_id, 0) + 1

    return {
        "items": [
            {
                "id": asmt.id,
                "slug": asmt.slug,
                "title": asmt.title,
                "description": asmt.description,
                "assessment_type": asmt.assessment_type,
                "skill_name": asmt.skill_name,
                "difficulty_level": asmt.difficulty_level,
                "passing_score_pct": asmt.passing_score_pct,
                "lesson_id": asmt.lesson_id,
                # Do NOT expose correct_index to the frontend before submission!
                "questions": [
                    {"id": q["id"], "prompt": q["prompt"], "options": q["options"]}
                    for q in (asmt.questions_json or [])
                ],
                "starter_code": asmt.starter_code,
                "function_name": asmt.function_name,
                "rubric_criteria": [
                    {"criterion": r["criterion"], "max_points": r["max_points"], "description": r.get("description", "")}
                    for r in (asmt.rubric_json or [])
                ],
                "best_score_pct": best_map.get(asmt.id),
                "passed": passed_map.get(asmt.id, False),
                "attempt_count": count_map.get(asmt.id, 0),
            }
            for asmt in assessments
        ]
    }


@router.post("/learning/assessments/{assessment_id}/submit")
def submit_assessment(
    assessment_id: int,
    payload: AssessmentSubmitRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    asmt = db.query(Assessment).filter(Assessment.id == assessment_id).first()
    if not asmt:
        raise HTTPException(status_code=404, detail="Assessment not found.")

    if asmt.assessment_type == "quiz":
        result = grade_quiz(asmt, payload.answers or {})
        act_type = "quiz_submitted"
    elif asmt.assessment_type == "coding":
        result = grade_coding_exercise(asmt, payload.code or "")
        act_type = "coding_submitted"
    elif asmt.assessment_type == "interview":
        result = grade_interview_rubric(asmt, payload.answer_text or "")
        act_type = "interview_submitted"
    else:
        raise HTTPException(status_code=400, detail="Unsupported assessment type.")

    attempt = AssessmentAttempt(
        user_id=user.id,
        assessment_id=asmt.id,
        submitted_payload=payload.model_dump(),
        score_pct=result["score_pct"],
        passed=result["passed"],
        evaluation_method=result["evaluation_method"],
        feedback_json=result["feedback"],
        time_spent_seconds=payload.time_spent_seconds,
    )
    db.add(attempt)
    db.add(
        LearningActivity(
            user_id=user.id,
            activity_type=act_type,
            skill_name=asmt.skill_name,
            reference_id=str(asmt.id),
            duration_seconds=payload.time_spent_seconds,
            score_pct=result["score_pct"],
            occurred_on=date.today(),
        )
    )
    db.flush()

    # If linked lesson passed, complete it idempotently
    if result["passed"] and asmt.lesson_id:
        complete_lesson(db, user, asmt.lesson_id, time_spent_seconds=payload.time_spent_seconds, source=act_type)
    else:
        refresh_skill_progress(db, user, asmt.skill_name)
        goal = get_or_create_goal(db, user.id)
        if not result["passed"] and goal.notify_assessments:
            _emit_notification(
                db,
                user.id,
                category="assessment_feedback",
                title=f"Needs Improvement: {asmt.title}",
                body=f"Scored {result['score_pct']}% (passing: {asmt.passing_score_pct}%). Review explanations and retry.",
                dedupe_key=f"assess_retry:{asmt.id}:{date.today().isoformat()}",
                severity="warning",
            )
        db.commit()

    return {
        "attempt_id": attempt.id,
        "assessment_id": asmt.id,
        "title": asmt.title,
        "score_pct": result["score_pct"],
        "passed": result["passed"],
        "passing_score_pct": asmt.passing_score_pct,
        "evaluation_method": result["evaluation_method"],
        "feedback": result["feedback"],
    }


@router.get("/learning/assessments/attempts")
def list_attempts(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(AssessmentAttempt)
        .filter(AssessmentAttempt.user_id == user.id)
        .order_by(AssessmentAttempt.created_at.desc())
        .limit(40)
        .all()
    )
    return {
        "items": [
            {
                "id": a.id,
                "assessment_id": a.assessment_id,
                "score_pct": a.score_pct,
                "passed": a.passed,
                "evaluation_method": a.evaluation_method,
                "created_at": a.created_at.isoformat(),
            }
            for a in rows
        ]
    }


# ---------------------------------------------------------------------------
# AI Accuracy, Evidence & Evaluation Dashboard
# ---------------------------------------------------------------------------

@router.get("/accuracy/evidence")
def get_recommendation_evidence(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = build_profile_dict(user, db)
    rows = persist_recommendation_evidence(db, user.id, profile)
    return {
        "items": [
            {
                "id": r.id,
                "rec_type": r.rec_type,
                "target_id": r.target_id,
                "result_title": r.result_title,
                "score": r.score,
                "confidence_status": r.confidence_status,
                "confidence_message": r.confidence_message,
                "evidence": r.evidence_json,
                "missing_info": r.missing_info_json,
                "model_version": r.model_version,
                "user_feedback": r.user_feedback,
                "correction_note": r.correction_note,
                "updated_at": r.updated_at.isoformat() if r.updated_at else None,
            }
            for r in rows
        ]
    }


@router.post("/accuracy/feedback")
def submit_recommendation_feedback(
    payload: FeedbackRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.feedback not in ("helpful", "needs_fix"):
        raise HTTPException(status_code=400, detail="feedback must be 'helpful' or 'needs_fix'.")
    row = (
        db.query(RecommendationEvidence)
        .filter(
            RecommendationEvidence.user_id == user.id,
            RecommendationEvidence.rec_type == payload.rec_type,
            RecommendationEvidence.target_id == payload.target_id,
        )
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Recommendation evidence record not found.")
    row.user_feedback = payload.feedback
    row.correction_note = payload.correction_note
    db.add(row)
    db.commit()
    return {"status": "saved", "target_id": payload.target_id, "user_feedback": row.user_feedback}


@router.get("/accuracy/dashboard")
def accuracy_dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    latest_by_group: Dict[str, ModelEvaluation] = {}
    all_evals = db.query(ModelEvaluation).order_by(ModelEvaluation.evaluated_at.desc()).all()
    if not all_evals:
        all_evals = run_accuracy_evaluations(db)
        all_evals.sort(key=lambda x: x.evaluated_at, reverse=True)

    for ev in all_evals:
        if ev.metric_group not in latest_by_group:
            latest_by_group[ev.metric_group] = ev

    return {
        "latest": [
            {
                "id": ev.id,
                "model_name": ev.model_name,
                "model_version": ev.model_version,
                "metric_group": ev.metric_group,
                "dataset_size": ev.dataset_size,
                "sufficient_data": ev.sufficient_data,
                "metrics": ev.metrics_json,
                "methodology": ev.methodology,
                "evaluated_at": ev.evaluated_at.isoformat(),
            }
            for ev in latest_by_group.values()
        ],
        "history_count": len(all_evals),
        "honesty_policy": (
            "All metrics are computed from real labeled datasets, deterministic validators, or database counts. "
            "Groups without sufficient human-reviewed samples explicitly report 'Insufficient data'."
        ),
    }


@router.post("/accuracy/evaluate")
def trigger_accuracy_evaluation(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    run_accuracy_evaluations(db)
    return accuracy_dashboard(user, db)
