"""Centralized weighted Learning Progress Calculation & Skill Evidence Engine.

Core invariants:
1. Overall Course Progress (%) = (sum of completed required weights / sum of required weights) * 100
2. Optional lessons NEVER skew the mandatory completion denominator.
3. Duplicate completion events are prevented via unique `ProgressEvent.event_key`.
4. Watching videos alone NEVER marks a skill as `mastered` or boosts career readiness.
5. All metrics come strictly from actual persisted database rows.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.learning_models import (
    Assessment,
    AssessmentAttempt,
    LearningActivity,
    LearningCourse,
    LearningLesson,
    LearningMilestone,
    ProgressEvent,
    StudentCourseProgress,
    StudentLessonProgress,
    StudentLearningGoal,
    StudentSkillProgress,
    VideoWatchProgress,
)
from app.db.models import Notification, User
from app.ml.taxonomy import normalize_skill


def _emit_notification(
    db: Session,
    user_id: int,
    category: str,
    title: str,
    body: str,
    dedupe_key: str,
    action_url: str = "/learning",
    severity: str = "info",
) -> None:
    if (
        db.query(Notification.id)
        .filter(Notification.user_id == user_id, Notification.dedupe_key == dedupe_key)
        .first()
    ):
        return
    try:
        with db.begin_nested():
            db.add(
                Notification(
                    user_id=user_id,
                    category=category,
                    title=title,
                    body=body,
                    action_url=action_url,
                    severity=severity,
                    dedupe_key=dedupe_key,
                )
            )
            db.flush()
    except IntegrityError:
        pass


def get_or_create_goal(db: Session, user_id: int) -> StudentLearningGoal:
    goal = db.query(StudentLearningGoal).filter(StudentLearningGoal.user_id == user_id).first()
    if not goal:
        goal = StudentLearningGoal(user_id=user_id, weekly_hours_target=8.0)
        db.add(goal)
        db.flush()
    return goal


def _record_event_once(
    db: Session,
    user_id: int,
    event_key: str,
    event_type: str,
    entity_type: str,
    entity_id: str,
    delta_weight: float = 0.0,
    duration_seconds: int = 0,
    snapshot: Optional[Dict[str, Any]] = None,
) -> bool:
    """Returns True if recorded for the first time, False if duplicate."""
    existing = (
        db.query(ProgressEvent.id)
        .filter(ProgressEvent.user_id == user_id, ProgressEvent.event_key == event_key)
        .first()
    )
    if existing:
        return False
    try:
        with db.begin_nested():
            db.add(
                ProgressEvent(
                    user_id=user_id,
                    event_key=event_key,
                    event_type=event_type,
                    entity_type=entity_type,
                    entity_id=entity_id,
                    delta_weight=delta_weight,
                    duration_seconds=duration_seconds,
                    snapshot_json=snapshot or {},
                )
            )
            db.flush()
        return True
    except IntegrityError:
        return False


def recalculate_course_progress(db: Session, user_id: int, course_id: int) -> StudentCourseProgress:
    """Recompute exact weighted course progress from actual completion records."""
    lessons = db.query(LearningLesson).filter(LearningLesson.course_id == course_id).all()
    required_lessons = [l for l in lessons if not l.is_optional]
    required_weight = sum(float(l.weight) for l in required_lessons) or 100.0

    lp_rows = (
        db.query(StudentLessonProgress)
        .filter(
            StudentLessonProgress.user_id == user_id,
            StudentLessonProgress.lesson_id.in_([l.id for l in lessons]),
        )
        .all()
    )
    lp_by_lesson = {r.lesson_id: r for r in lp_rows}

    completed_weight = 0.0
    completed_req_count = 0
    total_time = sum(r.time_spent_seconds for r in lp_rows)
    any_started = False

    for l in required_lessons:
        row = lp_by_lesson.get(l.id)
        if row:
            if row.status in ("in_progress", "completed") or row.time_spent_seconds > 0:
                any_started = True
            if row.completed:
                completed_weight += float(l.weight)
                completed_req_count += 1

    pct = round(min(100.0, (completed_weight / required_weight) * 100.0), 1) if required_lessons else 0.0

    scp = (
        db.query(StudentCourseProgress)
        .filter(StudentCourseProgress.user_id == user_id, StudentCourseProgress.course_id == course_id)
        .first()
    )
    was_completed = bool(scp and scp.status == "completed")
    if not scp:
        scp = StudentCourseProgress(user_id=user_id, course_id=course_id)

    scp.required_weight = round(required_weight, 2)
    scp.completed_weight = round(completed_weight, 2)
    scp.completion_pct = pct
    scp.completed_lessons = completed_req_count
    scp.total_required_lessons = len(required_lessons)
    scp.total_time_seconds = total_time

    if scp.is_paused and pct < 100.0:
        scp.status = "paused"
    elif len(required_lessons) > 0 and completed_req_count >= len(required_lessons):
        scp.status = "completed"
        if not scp.completed_at:
            scp.completed_at = datetime.now(timezone.utc)
    elif any_started or completed_req_count > 0:
        scp.status = "in_progress"
    else:
        scp.status = "not_started"

    db.add(scp)
    db.flush()

    if scp.status == "completed" and not was_completed:
        course = db.query(LearningCourse).filter(LearningCourse.id == course_id).first()
        goal = get_or_create_goal(db, user_id)
        if course and goal.notify_courses:
            _emit_notification(
                db,
                user_id,
                category="course_completed",
                title=f"Course Completed: {course.title}",
                body=f"You completed all {len(required_lessons)} required activities ({pct}%).",
                dedupe_key=f"course_done:{course_id}",
                severity="success",
            )
    return scp


def refresh_skill_progress(db: Session, user: User, skill_name: str) -> StudentSkillProgress:
    """Strictly distinguish video/lesson viewing from verified/demonstrated mastery."""
    norm = normalize_skill(skill_name)
    lessons = db.query(LearningLesson).filter(LearningLesson.skill_name.ilike(norm), LearningLesson.is_optional.is_(False)).all()
    lesson_ids = [l.id for l in lessons]

    completed_lessons = 0
    if lesson_ids:
        completed_lessons = (
            db.query(StudentLessonProgress)
            .filter(
                StudentLessonProgress.user_id == user.id,
                StudentLessonProgress.lesson_id.in_(lesson_ids),
                StudentLessonProgress.completed.is_(True),
            )
            .count()
        )

    # Check assessment attempts (quiz/coding/interview)
    attempts = (
        db.query(AssessmentAttempt)
        .join(Assessment, Assessment.id == AssessmentAttempt.assessment_id)
        .filter(AssessmentAttempt.user_id == user.id, Assessment.skill_name.ilike(norm))
        .all()
    )
    best_score = max((a.score_pct for a in attempts), default=None)
    passed_assessment = any(a.passed for a in attempts)
    practical_done = any(
        a.passed and db.query(Assessment.assessment_type).filter(Assessment.id == a.assessment_id).scalar() == "coding"
        for a in attempts
    )

    # Check project evidence & self-reported profile skills
    has_project = any(
        norm.lower() in [normalize_skill(t).lower() for t in (p.tech_stack or [])]
        for p in (user.projects or [])
    )
    has_cert = any(
        norm.lower() in [normalize_skill(s).lower() for s in (c.skills_covered or [])]
        for c in (user.certificates or [])
    )
    has_self_reported = any(
        ss.skill and ss.skill.name.lower() == norm.lower()
        for ss in (user.skills or [])
    )

    # Determine honest 5-tier evidence level
    if has_cert and passed_assessment:
        evidence = "independently_verified"
    elif passed_assessment:
        evidence = "assessment_demonstrated"
    elif has_project or practical_done:
        evidence = "project_evidence"
    elif has_self_reported:
        evidence = "self_reported"
    else:
        evidence = "not_entered"

    # STRICT RULE: Mastery requires assessment/practical evidence — NEVER videos alone!
    is_mastered = bool(passed_assessment and (has_project or practical_done or (best_score is not None and best_score >= 85.0)))
    if is_mastered:
        proficiency = "mastered"
        note = "Mastered via passing assessment evidence" + (" + project/coding proof." if (has_project or practical_done) else " (85%+ score).")
    elif passed_assessment or (len(lessons) > 0 and completed_lessons >= len(lessons)):
        proficiency = "completed" if passed_assessment else "in_progress"
        note = (
            "Activities completed — pass a quiz/coding assessment to verify mastery."
            if not passed_assessment
            else "Assessment passed; add a project or coding exercise to reach Mastered."
        )
    elif completed_lessons > 0 or has_self_reported or has_project:
        proficiency = "in_progress"
        note = "In progress — complete remaining lessons and verify with an assessment."
    else:
        proficiency = "not_started"
        note = "Not started yet."

    ssp = (
        db.query(StudentSkillProgress)
        .filter(StudentSkillProgress.user_id == user.id, StudentSkillProgress.skill_name == norm)
        .first()
    )
    if not ssp:
        ssp = StudentSkillProgress(user_id=user.id, skill_name=norm)

    ssp.evidence_level = evidence
    ssp.proficiency = proficiency
    ssp.activities_completed = completed_lessons
    ssp.activities_required = len(lessons)
    ssp.best_assessment_score = round(best_score, 1) if best_score is not None else None
    ssp.practical_completed = bool(practical_done or has_project)
    ssp.is_mastered = is_mastered
    ssp.mastery_note = note
    db.add(ssp)
    db.flush()
    return ssp


def complete_lesson(
    db: Session,
    user: User,
    lesson_id: int,
    time_spent_seconds: int = 0,
    source: str = "lesson_complete",
) -> Dict[str, Any]:
    lesson = db.query(LearningLesson).filter(LearningLesson.id == lesson_id).first()
    if not lesson:
        raise ValueError("Lesson not found.")

    slp = (
        db.query(StudentLessonProgress)
        .filter(StudentLessonProgress.user_id == user.id, StudentLessonProgress.lesson_id == lesson_id)
        .first()
    )
    if not slp:
        slp = StudentLessonProgress(user_id=user.id, lesson_id=lesson_id)

    already_completed = bool(slp.completed)
    slp.status = "completed"
    slp.completed = True
    slp.time_spent_seconds = (slp.time_spent_seconds or 0) + max(0, int(time_spent_seconds))
    if not slp.completed_at:
        slp.completed_at = datetime.now(timezone.utc)
    db.add(slp)
    db.flush()

    # Append-only idempotent event prevents duplicate completion double-counting
    recorded = _record_event_once(
        db,
        user.id,
        event_key=f"lesson_completed:{lesson_id}",
        event_type="lesson_completed",
        entity_type="lesson",
        entity_id=str(lesson_id),
        delta_weight=0.0 if lesson.is_optional else float(lesson.weight),
        duration_seconds=max(0, int(time_spent_seconds)),
        snapshot={"source": source, "title": lesson.title},
    )

    if recorded or time_spent_seconds > 0:
        db.add(
            LearningActivity(
                user_id=user.id,
                activity_type="video_watched" if lesson.lesson_type == "video" else "lesson_completed",
                skill_name=lesson.skill_name,
                reference_id=str(lesson_id),
                duration_seconds=max(0, int(time_spent_seconds)),
                occurred_on=date.today(),
            )
        )

    scp = recalculate_course_progress(db, user.id, lesson.course_id)
    ssp = refresh_skill_progress(db, user, lesson.skill_name)

    if recorded:
        goal = get_or_create_goal(db, user.id)
        if goal.notify_lessons:
            _emit_notification(
                db,
                user.id,
                category="lesson_completed",
                title=f"Lesson Completed: {lesson.title}",
                body=f"Course progress is now {scp.completion_pct}% ({scp.completed_lessons}/{scp.total_required_lessons} required).",
                dedupe_key=f"lesson_done:{lesson_id}",
                severity="success",
            )

    db.commit()
    return {
        "lesson_id": lesson_id,
        "completed": True,
        "duplicate_prevented": already_completed,
        "course_completion_pct": scp.completion_pct,
        "course_status": scp.status,
        "skill_proficiency": ssp.proficiency,
        "skill_evidence_level": ssp.evidence_level,
    }


def record_video_progress(
    db: Session,
    user: User,
    lesson_id: int,
    position_seconds: int,
    duration_seconds: Optional[int],
    watched_delta_seconds: int = 0,
    progress_source: str = "student_player_event",
) -> Dict[str, Any]:
    """Track actual playback position & watched time. Never marks complete just from opening."""
    lesson = db.query(LearningLesson).filter(LearningLesson.id == lesson_id).first()
    if not lesson:
        raise ValueError("Lesson not found.")

    vwp = (
        db.query(VideoWatchProgress)
        .filter(VideoWatchProgress.user_id == user.id, VideoWatchProgress.lesson_id == lesson_id)
        .first()
    )
    if not vwp:
        vwp = VideoWatchProgress(
            user_id=user.id,
            lesson_id=lesson_id,
            last_position_seconds=0,
            watched_seconds=0,
            replay_count=0,
            duration_seconds=max(1, duration_seconds or lesson.video_duration_seconds or lesson.duration_minutes * 60),
            threshold_pct=lesson.completion_threshold_pct or 80.0,
        )

    if duration_seconds and duration_seconds > 0:
        vwp.duration_seconds = duration_seconds

    pos = max(0, min(int(position_seconds), vwp.duration_seconds))
    # Count replay if user restarts a completed video
    if vwp.completed and pos < (vwp.last_position_seconds or 0):
        vwp.replay_count = (vwp.replay_count or 0) + 1
    vwp.last_position_seconds = pos
    vwp.watched_seconds = min(
        vwp.duration_seconds * 5,
        (vwp.watched_seconds or 0) + max(0, int(watched_delta_seconds)),
    )
    vwp.progress_source = progress_source

    effective_watched = min(vwp.duration_seconds, vwp.watched_seconds)
    vwp.completion_pct = round((effective_watched / max(1, vwp.duration_seconds)) * 100.0, 1)

    newly_completed = False
    if not vwp.completed and vwp.completion_pct >= vwp.threshold_pct:
        vwp.completed = True
        vwp.completed_at = datetime.now(timezone.utc)
        newly_completed = True

    db.add(vwp)

    # Also update in_progress lesson state without falsely marking complete
    slp = (
        db.query(StudentLessonProgress)
        .filter(StudentLessonProgress.user_id == user.id, StudentLessonProgress.lesson_id == lesson_id)
        .first()
    )
    if not slp:
        slp = StudentLessonProgress(user_id=user.id, lesson_id=lesson_id, status="in_progress", time_spent_seconds=0)
    if not slp.completed:
        slp.status = "in_progress"
    slp.time_spent_seconds = (slp.time_spent_seconds or 0) + max(0, int(watched_delta_seconds))
    db.add(slp)
    db.flush()

    if watched_delta_seconds > 0:
        db.add(
            LearningActivity(
                user_id=user.id,
                activity_type="video_watched",
                skill_name=lesson.skill_name,
                reference_id=str(lesson_id),
                duration_seconds=max(0, int(watched_delta_seconds)),
                occurred_on=date.today(),
            )
        )

    if newly_completed:
        complete_lesson(db, user, lesson_id, time_spent_seconds=0, source="video_threshold_reached")
    else:
        recalculate_course_progress(db, user.id, lesson.course_id)
        db.commit()

    return {
        "lesson_id": lesson_id,
        "last_position_seconds": vwp.last_position_seconds,
        "duration_seconds": vwp.duration_seconds,
        "watched_seconds": vwp.watched_seconds,
        "completion_pct": vwp.completion_pct,
        "threshold_pct": vwp.threshold_pct,
        "completed": vwp.completed,
        "replay_count": vwp.replay_count,
        "progress_source": vwp.progress_source,
        "honesty_note": "Tracks player-reported watch seconds only; opening an external link alone never marks a video complete.",
    }


def sync_milestones_for_user(db: Session, user: User) -> List[LearningMilestone]:
    target = (user.career_preference.target_role if user.career_preference else None) or "Software Engineer"
    from app.ml.taxonomy import find_career_role, CAREER_ROLES

    role = find_career_role(target) or CAREER_ROLES[0]
    existing = (
        db.query(LearningMilestone)
        .filter(LearningMilestone.user_id == user.id, LearningMilestone.target_role == role["title"])
        .order_by(LearningMilestone.phase_order)
        .all()
    )
    if not existing:
        prev: LearningMilestone | None = None
        for idx, sk in enumerate(role["required_skills"][:6], start=1):
            m = LearningMilestone(
                user_id=user.id,
                target_role=role["title"],
                title=f"Master {sk}",
                skill_name=sk,
                phase_order=idx,
                status="current" if idx == 1 else "upcoming",
                depends_on_id=prev.id if prev else None,
                is_optional=(idx > 4),
                estimated_hours=6.0 if idx <= 4 else 4.0,
            )
            db.add(m)
            db.flush()
            prev = m
            existing.append(m)
        db.commit()

    goal = get_or_create_goal(db, user.id)
    prev_done = True
    for m in existing:
        ssp = refresh_skill_progress(db, user, m.skill_name)
        secs = (
            db.query(LearningActivity.duration_seconds)
            .filter(LearningActivity.user_id == user.id, LearningActivity.skill_name.ilike(m.skill_name))
            .all()
        )
        m.actual_hours = round(sum(s[0] for s in secs) / 3600.0, 2)
        if ssp.is_mastered or ssp.proficiency == "completed":
            m.status = "completed"
            prev_done = True
        elif goal.is_paused:
            m.status = "paused"
            prev_done = False
        elif prev_done:
            m.status = "current"
            prev_done = False
        else:
            m.status = "blocked" if m.depends_on_id else "upcoming"
        db.add(m)
    db.commit()
    return existing


def get_learning_overview(db: Session, user: User) -> Dict[str, Any]:
    """Comprehensive real-DB learning dashboard summary."""
    courses = db.query(LearningCourse).filter(LearningCourse.is_active.is_(True)).all()
    all_lessons = db.query(LearningLesson).all()
    video_lessons = [l for l in all_lessons if l.lesson_type == "video"]

    completed_courses = 0
    in_progress_courses = 0
    pending_courses = 0
    total_time_seconds = 0
    total_required_lessons = 0
    completed_required_lessons = 0
    course_pcts: List[float] = []

    for c in courses:
        scp = recalculate_course_progress(db, user.id, c.id)
        total_time_seconds += scp.total_time_seconds
        total_required_lessons += scp.total_required_lessons
        completed_required_lessons += scp.completed_lessons
        course_pcts.append(scp.completion_pct)
        if scp.status == "completed":
            completed_courses += 1
        elif scp.status in ("in_progress", "paused"):
            in_progress_courses += 1
        else:
            pending_courses += 1

    videos_watched = (
        db.query(VideoWatchProgress)
        .filter(VideoWatchProgress.user_id == user.id, VideoWatchProgress.completed.is_(True))
        .count()
    )

    attempts = db.query(AssessmentAttempt).filter(AssessmentAttempt.user_id == user.id).all()
    quiz_scores = [
        a.score_pct
        for a in attempts
        if db.query(Assessment.assessment_type).filter(Assessment.id == a.assessment_id).scalar() == "quiz"
    ]
    coding_scores = [
        a.score_pct
        for a in attempts
        if db.query(Assessment.assessment_type).filter(Assessment.id == a.assessment_id).scalar() == "coding"
    ]

    # Ensure skill progress rows exist for core course skills
    tracked_skills = {l.skill_name for l in all_lessons}
    for ss in user.skills or []:
        if ss.skill:
            tracked_skills.add(ss.skill.name)
    skill_rows = [refresh_skill_progress(db, user, sk) for sk in sorted(tracked_skills)]

    skills_mastered = sum(1 for s in skill_rows if s.proficiency == "mastered")
    skills_in_progress = sum(1 for s in skill_rows if s.proficiency in ("in_progress", "completed"))
    skills_not_started = sum(1 for s in skill_rows if s.proficiency == "not_started")

    # Estimated remaining time calculation
    remaining_minutes = 0
    done_lesson_ids = {
        r.lesson_id
        for r in db.query(StudentLessonProgress)
        .filter(StudentLessonProgress.user_id == user.id, StudentLessonProgress.completed.is_(True))
        .all()
    }
    for l in all_lessons:
        if not l.is_optional and l.id not in done_lesson_ids:
            remaining_minutes += l.duration_minutes

    goal = get_or_create_goal(db, user.id)
    est_hours_remaining = round(remaining_minutes / 60.0, 1)
    daily_pace = max(0.25, goal.weekly_hours_target / 7.0)
    est_days_remaining = int(round(est_hours_remaining / daily_pace)) if est_hours_remaining > 0 else 0
    actual_hours = round(total_time_seconds / 3600.0, 2)
    est_total_hours = round(actual_hours + est_hours_remaining, 1)

    db.commit()
    return {
        "overall_roadmap_completion_pct": round(sum(course_pcts) / max(1, len(course_pcts)), 1),
        "courses": {
            "total": len(courses),
            "completed": completed_courses,
            "in_progress": in_progress_courses,
            "pending": pending_courses,
        },
        "lessons": {
            "total_required": total_required_lessons,
            "completed": completed_required_lessons,
            "remaining": max(0, total_required_lessons - completed_required_lessons),
        },
        "videos": {
            "total": len(video_lessons),
            "watched": videos_watched,
            "remaining": max(0, len(video_lessons) - videos_watched),
        },
        "total_learning_hours": actual_hours,
        "quiz_avg_pct": round(sum(quiz_scores) / len(quiz_scores), 1) if quiz_scores else None,
        "coding_avg_pct": round(sum(coding_scores) / len(coding_scores), 1) if coding_scores else None,
        "skills": {
            "mastered": skills_mastered,
            "in_progress": skills_in_progress,
            "not_started": skills_not_started,
        },
        "estimates": {
            "estimated_hours_remaining": est_hours_remaining,
            "estimated_days_remaining": est_days_remaining,
            "actual_hours_spent": actual_hours,
            "variance_hours": round(actual_hours - est_total_hours, 1),
            "target_completion_date": goal.target_completion_date.isoformat() if goal.target_completion_date else None,
            "weekly_hours_target": goal.weekly_hours_target,
            "disclaimer": "Estimates adjust automatically based on your remaining required activities and weekly study pace.",
        },
        "is_paused": goal.is_paused,
    }


def get_learning_analytics(db: Session, user: User) -> Dict[str, Any]:
    """Daily (7d), Weekly (4w), and Monthly (3m) aggregates from actual DB rows."""
    today = date.today()
    acts = db.query(LearningActivity).filter(LearningActivity.user_id == user.id).all()
    attempts = db.query(AssessmentAttempt).filter(AssessmentAttempt.user_id == user.id).all()

    daily = []
    for offset in range(6, -1, -1):
        d = today - timedelta(days=offset)
        day_acts = [a for a in acts if a.occurred_on == d]
        daily.append({
            "date": d.isoformat(),
            "label": d.strftime("%a"),
            "lessons": sum(1 for a in day_acts if a.activity_type == "lesson_completed"),
            "videos": sum(1 for a in day_acts if a.activity_type == "video_watched"),
            "exercises": sum(1 for a in day_acts if a.activity_type in ("quiz_submitted", "coding_submitted", "interview_submitted")),
            "minutes": round(sum(a.duration_seconds for a in day_acts) / 60.0, 1),
        })

    weekly = []
    goal = get_or_create_goal(db, user.id)
    for w_off in range(3, -1, -1):
        end_d = today - timedelta(days=w_off * 7)
        start_d = end_d - timedelta(days=6)
        w_acts = [a for a in acts if start_d <= a.occurred_on <= end_d]
        w_att = [att for att in attempts if start_d <= att.created_at.date() <= end_d]
        hours = round(sum(a.duration_seconds for a in w_acts) / 3600.0, 2)
        goal_pct = round(min(100.0, (hours / max(0.5, goal.weekly_hours_target)) * 100.0), 1)
        weekly.append({
            "week": f"{start_d.strftime('%b %d')}",
            "hours": hours,
            "skills_touched": len({a.skill_name for a in w_acts if a.skill_name}),
            "quiz_avg": round(sum(x.score_pct for x in w_att) / len(w_att), 1) if w_att else 0.0,
            "goal_pct": goal_pct,
        })

    # Trigger weekly goal notification if achieved this week
    if weekly and weekly[-1]["goal_pct"] >= 100.0 and goal.notify_weekly_goals:
        iso_y, iso_w, _ = today.isocalendar()
        _emit_notification(
            db,
            user.id,
            category="weekly_goal",
            title=f"Weekly Goal Achieved ({iso_y}-W{iso_w:02d})",
            body=f"You logged {weekly[-1]['hours']}h against your {goal.weekly_hours_target}h target!",
            dedupe_key=f"weekly_goal:{iso_y}-W{iso_w:02d}",
            severity="success",
        )
        db.commit()

    monthly = []
    for m_off in range(2, -1, -1):
        # Simple month buckets
        month_ref = (today.replace(day=1) - timedelta(days=m_off * 28)).replace(day=1)
        m_key = month_ref.strftime("%Y-%m")
        m_acts = [a for a in acts if a.occurred_on.strftime("%Y-%m") == m_key]
        monthly.append({
            "month": month_ref.strftime("%b %Y"),
            "active_days": len({a.occurred_on for a in m_acts}),
            "hours": round(sum(a.duration_seconds for a in m_acts) / 3600.0, 2),
            "skills_practiced": len({a.skill_name for a in m_acts if a.skill_name}),
        })

    return {"daily": daily, "weekly": weekly, "monthly": monthly, "weekly_target_hours": goal.weekly_hours_target}
