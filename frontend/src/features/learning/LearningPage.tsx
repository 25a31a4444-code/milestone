import { useEffect, useState } from "react";
import {
  BookOpen,
  CheckCircle2,
  Circle,
  Clock,
  Code2,
  ExternalLink,
  Pause,
  Play,
  ShieldCheck,
  Sparkles,
  Video,
  Award,
  MessageSquare,
} from "lucide-react";
import { apiRequest } from "../../lib/api";
import { Badge, GlassCard, ProgressRing } from "../../components/ui/Shared";

type Tab = "courses" | "skills" | "roadmap" | "assessments" | "resources";

const EVIDENCE_META: Record<string, { label: string; tone: "slate" | "amber" | "violet" | "cyan" | "green" }> = {
  not_entered: { label: "Not Entered", tone: "slate" },
  self_reported: { label: "Self-Reported", tone: "amber" },
  project_evidence: { label: "Project Evidence", tone: "violet" },
  assessment_demonstrated: { label: "Assessment Demonstrated", tone: "cyan" },
  independently_verified: { label: "Independently Verified", tone: "green" },
};

export function LearningPage() {
  const [tab, setTab] = useState<Tab>("courses");
  const [overview, setOverview] = useState<any>(null);
  const [courses, setCourses] = useState<any[]>([]);
  const [activeCourse, setActiveCourse] = useState<any>(null);
  const [skills, setSkills] = useState<any[]>([]);
  const [roadmap, setRoadmap] = useState<any>(null);
  const [assessments, setAssessments] = useState<any[]>([]);
  const [activeAssessment, setActiveAssessment] = useState<any>(null);
  const [quizAnswers, setQuizAnswers] = useState<Record<string, number>>({});
  const [codeDraft, setCodeDraft] = useState("");
  const [interviewDraft, setInterviewDraft] = useState("");
  const [assessResult, setAssessResult] = useState<any>(null);
  const [resources, setResources] = useState<any[]>([]);
  const [resFilter, setResFilter] = useState({ skill: "all", difficulty: "all" });
  const [notice, setNotice] = useState<string | null>(null);
  const [weeklyHoursInput, setWeeklyHoursInput] = useState("8");

  const flash = (msg: string) => {
    setNotice(msg);
    setTimeout(() => setNotice(null), 4000);
  };

  const loadAll = async () => {
    const [ov, cs, sk, rm, asmt, res] = await Promise.all([
      apiRequest<any>("/learning/overview"),
      apiRequest<{ items: any[] }>("/learning/courses"),
      apiRequest<{ items: any[] }>("/learning/skills"),
      apiRequest<any>("/learning/roadmap"),
      apiRequest<{ items: any[] }>("/learning/assessments"),
      apiRequest<{ items: any[] }>("/learning/resources"),
    ]);
    setOverview(ov);
    setCourses(cs.items);
    setSkills(sk.items);
    setRoadmap(rm);
    setWeeklyHoursInput(String(rm.goal.weekly_hours_target));
    setAssessments(asmt.items);
    setResources(res.items);
  };

  useEffect(() => {
    loadAll().catch(() => {});
  }, []);

  const openCourse = async (courseId: number) => {
    const detail = await apiRequest<any>(`/learning/courses/${courseId}`);
    setActiveCourse(detail);
  };

  const handleCompleteLesson = async (lessonId: number) => {
    const res = await apiRequest<any>(`/learning/lessons/${lessonId}/complete`, {
      method: "POST",
      body: JSON.stringify({ time_spent_seconds: 900 }),
    });
    flash(
      res.duplicate_prevented
        ? "Already completed — duplicate progress prevented."
        : `Lesson completed! Course is now ${res.course_completion_pct}%.`
    );
    if (activeCourse) await openCourse(activeCourse.id);
    await loadAll();
  };

  const handleVideoProgress = async (lesson: any, deltaSec: number) => {
    const prev = lesson.video_progress?.last_position_seconds || 0;
    const dur = lesson.video_duration_seconds || 600;
    const nextPos = prev + deltaSec > dur ? deltaSec : prev + deltaSec;
    const res = await apiRequest<any>(`/learning/videos/${lesson.id}/progress`, {
      method: "POST",
      body: JSON.stringify({
        position_seconds: nextPos,
        duration_seconds: dur,
        watched_delta_seconds: deltaSec,
      }),
    });
    flash(
      res.completed
        ? `Video completed (${res.completion_pct}% watched; replays: ${res.replay_count}).`
        : `Saved resume position at ${res.last_position_seconds}s (${res.completion_pct}% of ${res.threshold_pct}% threshold).`
    );
    if (activeCourse) await openCourse(activeCourse.id);
    await loadAll();
  };

  const submitAssessment = async () => {
    if (!activeAssessment) return;
    const body =
      activeAssessment.assessment_type === "quiz"
        ? { answers: quizAnswers, time_spent_seconds: 240 }
        : activeAssessment.assessment_type === "coding"
          ? { code: codeDraft, time_spent_seconds: 420 }
          : { answer_text: interviewDraft, time_spent_seconds: 360 };
    const res = await apiRequest<any>(`/learning/assessments/${activeAssessment.id}/submit`, {
      method: "POST",
      body: JSON.stringify(body),
    });
    setAssessResult(res);
    await loadAll();
  };

  const saveGoal = async (patch: Record<string, any>) => {
    const rm = await apiRequest<any>("/learning/roadmap/goal", {
      method: "POST",
      body: JSON.stringify(patch),
    });
    setRoadmap(rm);
    await loadAll();
    flash("Learning goal updated.");
  };

  const filteredResources = resources.filter(
    (r) =>
      (resFilter.skill === "all" || r.skill_name.toLowerCase().includes(resFilter.skill.toLowerCase())) &&
      (resFilter.difficulty === "all" || r.difficulty_level === resFilter.difficulty)
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-[#F5F7FF]">Learning Progress & Assessments</h1>
          <p className="text-sm text-[#A7B0C5]">
            Weighted course tracking, video resume progress, 5-tier skill evidence, verified assessments & curated official resources.
          </p>
        </div>
        {overview && (
          <Badge tone={overview.is_paused ? "amber" : "cyan"}>
            {overview.is_paused ? "Roadmap Paused" : `Pace: ${overview.estimates.weekly_hours_target}h/week`}
          </Badge>
        )}
      </div>

      {notice && (
        <div className="rounded-xl border border-[#55D9ED]/35 bg-[#55D9ED]/12 px-4 py-2.5 text-xs font-medium text-[#E8FBFF]">
          {notice}
        </div>
      )}

      {/* Overall KPI Dashboard Strip */}
      {overview && (
        <div className="grid gap-3 grid-cols-2 sm:grid-cols-3 lg:grid-cols-6">
          <GlassCard className="p-3.5 text-center">
            <div className="font-mono text-2xl font-extrabold text-[#55D9ED]">
              {overview.overall_roadmap_completion_pct}%
            </div>
            <div className="text-[11px] text-[#A7B0C5]">Roadmap Done</div>
          </GlassCard>
          <GlassCard className="p-3.5 text-center">
            <div className="font-mono text-2xl font-extrabold text-[#F5F7FF]">
              {overview.courses.completed}/{overview.courses.total}
            </div>
            <div className="text-[11px] text-[#A7B0C5]">Courses Done</div>
          </GlassCard>
          <GlassCard className="p-3.5 text-center">
            <div className="font-mono text-2xl font-extrabold text-[#B9A0FF]">
              {overview.lessons.completed}/{overview.lessons.total_required}
            </div>
            <div className="text-[11px] text-[#A7B0C5]">Lessons Done</div>
          </GlassCard>
          <GlassCard className="p-3.5 text-center">
            <div className="font-mono text-2xl font-extrabold text-[#55D9ED]">
              {overview.videos.watched}/{overview.videos.total}
            </div>
            <div className="text-[11px] text-[#A7B0C5]">Videos Watched</div>
          </GlassCard>
          <GlassCard className="p-3.5 text-center">
            <div className="font-mono text-2xl font-extrabold text-emerald-300">
              {overview.skills.mastered}
            </div>
            <div className="text-[11px] text-[#A7B0C5]">Skills Mastered</div>
          </GlassCard>
          <GlassCard className="p-3.5 text-center">
            <div className="font-mono text-2xl font-extrabold text-[#F5F7FF]">
              {overview.estimates.estimated_hours_remaining}h
            </div>
            <div className="text-[11px] text-[#A7B0C5]">Est. Remaining</div>
          </GlassCard>
        </div>
      )}

      {/* Navigation Tabs */}
      <div className="flex flex-wrap gap-2">
        {(
          [
            ["courses", "Courses & Videos", BookOpen],
            ["skills", "Skill Evidence", ShieldCheck],
            ["roadmap", "Roadmap & Goals", Sparkles],
            ["assessments", "Quizzes, Code & Interviews", Code2],
            ["resources", "Verified Resources", Award],
          ] as const
        ).map(([key, label, Icon]) => (
          <button
            key={key}
            onClick={() => setTab(key)}
            className={`inline-flex items-center gap-1.5 rounded-full px-4 py-2 text-xs font-semibold transition ${
              tab === key
                ? "bg-gradient-to-r from-[#956BFF] to-[#55D9ED] text-white shadow-glow"
                : "border border-white/12 bg-white/5 text-[#A7B0C5] hover:text-white"
            }`}
          >
            <Icon className="h-3.5 w-3.5" /> {label}
          </button>
        ))}
      </div>

      {/* TAB 1: COURSES & VIDEO PROGRESS */}
      {tab === "courses" && (
        <div className="space-y-5">
          <div className="grid gap-4 md:grid-cols-2">
            {courses.map((c) => (
              <GlassCard key={c.id} hover className="space-y-3">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap gap-1.5 mb-1">
                      <Badge tone={c.status === "completed" ? "green" : c.status === "in_progress" ? "cyan" : "slate"}>
                        {c.status.replace("_", " ")}
                      </Badge>
                      <Badge tone="violet">{c.difficulty_level}</Badge>
                    </div>
                    <h3 className="text-base font-bold text-[#F5F7FF]">{c.title}</h3>
                    <p className="text-xs text-[#A7B0C5] mt-1">{c.description}</p>
                  </div>
                  <ProgressRing value={c.completion_pct} size={68} stroke={6} color="#55D9ED" />
                </div>
                <div className="grid grid-cols-3 gap-2 rounded-xl border border-white/8 bg-[#0B1222]/60 p-2.5 text-center text-[11px]">
                  <div>
                    <div className="font-mono font-bold text-[#F5F7FF]">
                      {c.completed_lessons}/{c.total_required_lessons}
                    </div>
                    <div className="text-[#A7B0C5]">Required</div>
                  </div>
                  <div>
                    <div className="font-mono font-bold text-[#55D9ED]">
                      {c.videos_watched}/{c.videos_total}
                    </div>
                    <div className="text-[#A7B0C5]">Videos</div>
                  </div>
                  <div>
                    <div className="font-mono font-bold text-[#B9A0FF]">{c.total_time_minutes}m</div>
                    <div className="text-[#A7B0C5]">Logged</div>
                  </div>
                </div>
                <button onClick={() => openCourse(c.id)} className="btn-secondary w-full text-xs">
                  Open Modules & Track Progress
                </button>
              </GlassCard>
            ))}
          </div>

          {activeCourse && (
            <GlassCard className="border-[#55D9ED]/30 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="text-lg font-bold text-[#F5F7FF]">{activeCourse.title}</h2>
                  <p className="text-[11px] text-[#55D9ED]">{activeCourse.formula}</p>
                </div>
                <Badge tone="cyan" className="font-mono">
                  Weight: {activeCourse.completed_weight}/{activeCourse.required_weight} ({activeCourse.completion_pct}%)
                </Badge>
              </div>

              {activeCourse.modules.map((mod: any) => (
                <div key={mod.id} className="space-y-2">
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-semibold text-[#F5F7FF]">{mod.title}</h3>
                    <span className="text-xs text-[#A7B0C5]">
                      {mod.completed_required}/{mod.total_required} required done
                    </span>
                  </div>
                  <div className="space-y-2">
                    {mod.lessons.map((l: any) => (
                      <div
                        key={l.id}
                        className={`rounded-xl border p-3.5 flex flex-wrap items-center justify-between gap-3 ${
                          l.completed ? "border-emerald-400/25 bg-emerald-500/8" : "border-white/10 bg-[#0B1222]/65"
                        }`}
                      >
                        <div className="min-w-0 flex-1 space-y-1">
                          <div className="flex flex-wrap items-center gap-2">
                            {l.completed ? (
                              <CheckCircle2 className="h-4 w-4 text-emerald-300" />
                            ) : (
                              <Circle className="h-4 w-4 text-[#7B88A6]" />
                            )}
                            <span className="text-sm font-semibold text-[#F5F7FF]">{l.title}</span>
                            <Badge tone={l.lesson_type === "video" ? "cyan" : l.lesson_type === "quiz" ? "violet" : "slate"}>
                              {l.lesson_type}
                            </Badge>
                            {l.is_optional ? (
                              <Badge tone="amber">Optional (excluded from %)</Badge>
                            ) : (
                              <Badge tone="slate">Weight {l.weight}%</Badge>
                            )}
                          </div>
                          <p className="text-xs text-[#A7B0C5]">{l.content_summary}</p>
                          {l.video_progress && (
                            <div className="text-[11px] text-[#7BE4F4]">
                              Resume: {l.video_progress.last_position_seconds}s / {l.video_progress.duration_seconds}s ·{" "}
                              {l.video_progress.completion_pct}% watched (threshold {l.video_progress.threshold_pct}%)
                              {l.video_progress.replay_count > 0 && ` · Replays: ${l.video_progress.replay_count}`}
                            </div>
                          )}
                        </div>

                        <div className="flex flex-wrap items-center gap-2">
                          {l.resource_url && (
                            <a href={l.resource_url} target="_blank" rel="noreferrer" className="btn-secondary px-2.5 py-1.5 text-[11px]">
                              {l.resource_source || "Source"} <ExternalLink className="h-3 w-3" />
                            </a>
                          )}
                          {l.lesson_type === "video" && (
                            <button
                              onClick={() => handleVideoProgress(l, Math.round((l.video_duration_seconds || 600) * 0.4))}
                              className="btn-secondary px-2.5 py-1.5 text-[11px] border-[#55D9ED]/35 text-[#7BE4F4]"
                            >
                              <Video className="h-3.5 w-3.5" /> +40% Watch Log
                            </button>
                          )}
                          {l.assessment_id ? (
                            <button
                              onClick={() => {
                                const found = assessments.find((a) => a.id === l.assessment_id);
                                if (found) {
                                  setActiveAssessment(found);
                                  setCodeDraft(found.starter_code || "");
                                  setAssessResult(null);
                                  setTab("assessments");
                                }
                              }}
                              className="btn-primary px-3 py-1.5 text-[11px]"
                            >
                              Take Assessment
                            </button>
                          ) : (
                            <button
                              onClick={() => handleCompleteLesson(l.id)}
                              className="btn-primary px-3 py-1.5 text-[11px]"
                            >
                              {l.completed ? "Completed" : "Mark Complete"}
                            </button>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </GlassCard>
          )}
        </div>
      )}

      {/* TAB 2: SKILL-LEVEL EVIDENCE TRACKER */}
      {tab === "skills" && (
        <div className="space-y-4">
          <div className="rounded-xl border border-[#55D9ED]/25 bg-[#55D9ED]/8 px-4 py-3 text-xs text-[#BCEEF7]">
            <strong>Honesty Rule:</strong> Watching videos alone <em>never</em> marks a skill as Mastered or boosts career readiness. Mastery requires passing a quiz/coding assessment or providing project evidence.
          </div>
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {skills.map((s) => {
              const ev = EVIDENCE_META[s.evidence_level] || EVIDENCE_META.not_entered;
              return (
                <GlassCard key={s.skill_name} className="space-y-2.5">
                  <div className="flex items-start justify-between gap-2">
                    <h3 className="text-sm font-bold text-[#F5F7FF]">{s.skill_name}</h3>
                    <Badge tone={s.is_mastered ? "green" : s.proficiency === "completed" ? "cyan" : "slate"} className="capitalize">
                      {s.proficiency.replace("_", " ")}
                    </Badge>
                  </div>
                  <Badge tone={ev.tone}>{ev.label}</Badge>
                  <div className="text-[11px] text-[#A7B0C5] space-y-1 pt-1">
                    <div>Activities: {s.activities_completed}/{s.activities_required}</div>
                    <div>Best Assessment: {s.best_assessment_score !== null ? `${s.best_assessment_score}%` : "Not taken"}</div>
                    <div>Practical / Project: {s.practical_completed ? "Demonstrated" : "Pending"}</div>
                  </div>
                  <p className="text-[11px] text-[#CBB8FF]">{s.mastery_note}</p>
                  {s.recommended_next_lesson && (
                    <div className="text-[10px] text-[#55D9ED]">Next: {s.recommended_next_lesson}</div>
                  )}
                </GlassCard>
              );
            })}
          </div>
        </div>
      )}

      {/* TAB 3: ROADMAP & GOALS */}
      {tab === "roadmap" && roadmap && (
        <div className="grid gap-6 lg:grid-cols-12">
          <div className="lg:col-span-8 space-y-3">
            {roadmap.milestones.map((m: any) => (
              <GlassCard key={m.id} className="flex flex-wrap items-center justify-between gap-3">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <Badge tone={m.status === "completed" ? "green" : m.status === "current" ? "cyan" : m.status === "paused" ? "amber" : "slate"} className="capitalize">
                      {m.status}
                    </Badge>
                    {m.is_optional && <Badge tone="lavender">Optional</Badge>}
                    <span className="text-sm font-bold text-[#F5F7FF]">
                      Phase {m.phase_order}: {m.title}
                    </span>
                  </div>
                  <div className="flex items-center gap-4 text-xs text-[#A7B0C5]">
                    <span className="inline-flex items-center gap-1"><Clock className="h-3 w-3" /> Est: {m.estimated_hours}h</span>
                    <span>Actual: {m.actual_hours}h</span>
                  </div>
                </div>
              </GlassCard>
            ))}
          </div>

          <GlassCard className="lg:col-span-4 space-y-4">
            <h3 className="text-sm font-bold text-[#F5F7FF]">Learning Goal & Pace</h3>
            <div>
              <label className="mb-1 block text-xs text-[#A7B0C5]">Weekly Study Hours Target</label>
              <div className="flex gap-2">
                <input
                  type="number"
                  min={0.5}
                  max={60}
                  step={0.5}
                  className="input-dark"
                  value={weeklyHoursInput}
                  onChange={(e) => setWeeklyHoursInput(e.target.value)}
                />
                <button onClick={() => saveGoal({ weekly_hours_target: Number(weeklyHoursInput) })} className="btn-primary text-xs">
                  Save
                </button>
              </div>
            </div>
            <button
              onClick={() => saveGoal({ is_paused: !roadmap.goal.is_paused })}
              className="btn-secondary w-full text-xs"
            >
              {roadmap.goal.is_paused ? <Play className="h-3.5 w-3.5" /> : <Pause className="h-3.5 w-3.5" />}
              {roadmap.goal.is_paused ? "Resume Roadmap" : "Pause Roadmap"}
            </button>
            {overview && (
              <div className="rounded-xl border border-white/10 bg-[#0B1222]/60 p-3 text-xs text-[#A7B0C5] space-y-1">
                <div>Est. hours remaining: <strong className="text-[#F5F7FF]">{overview.estimates.estimated_hours_remaining}h</strong></div>
                <div>Est. days at current pace: <strong className="text-[#55D9ED]">{overview.estimates.estimated_days_remaining} days</strong></div>
                <p className="text-[10px] text-[#7B88A6] pt-1">{overview.estimates.disclaimer}</p>
              </div>
            )}
          </GlassCard>
        </div>
      )}

      {/* TAB 4: ASSESSMENTS (QUIZ, CODING SANDBOX, INTERVIEW RUBRIC) */}
      {tab === "assessments" && (
        <div className="grid gap-6 lg:grid-cols-12">
          <div className="lg:col-span-4 space-y-2.5">
            {assessments.map((a) => (
              <button
                key={a.id}
                onClick={() => {
                  setActiveAssessment(a);
                  setQuizAnswers({});
                  setCodeDraft(a.starter_code || "");
                  setInterviewDraft("");
                  setAssessResult(null);
                }}
                className={`glass-card w-full rounded-2xl p-4 text-left transition ${
                  activeAssessment?.id === a.id ? "border-[#55D9ED]/55 bg-[#55D9ED]/10" : "hover:border-white/25"
                }`}
              >
                <div className="flex items-center justify-between gap-2 mb-1">
                  <Badge tone={a.assessment_type === "coding" ? "cyan" : a.assessment_type === "interview" ? "lavender" : "violet"} className="capitalize">
                    {a.assessment_type}
                  </Badge>
                  {a.passed && <Badge tone="green">Passed ({a.best_score_pct}%)</Badge>}
                </div>
                <div className="text-sm font-bold text-[#F5F7FF]">{a.title}</div>
                <div className="text-[11px] text-[#A7B0C5] mt-0.5">{a.skill_name} · Pass: {a.passing_score_pct}%</div>
              </button>
            ))}
          </div>

          <div className="lg:col-span-8">
            {!activeAssessment ? (
              <GlassCard className="py-16 text-center text-sm text-[#A7B0C5]">
                Select a quiz, coding exercise, or mock interview rubric on the left to begin.
              </GlassCard>
            ) : (
              <GlassCard className="space-y-4">
                <div>
                  <h2 className="text-lg font-bold text-[#F5F7FF]">{activeAssessment.title}</h2>
                  <p className="text-xs text-[#A7B0C5] mt-1">{activeAssessment.description}</p>
                </div>

                {activeAssessment.assessment_type === "quiz" && (
                  <div className="space-y-4">
                    {activeAssessment.questions.map((q: any, qi: number) => (
                      <div key={q.id} className="rounded-xl border border-white/10 bg-[#0B1222]/60 p-4 space-y-2">
                        <p className="text-sm font-semibold text-[#F5F7FF]">
                          {qi + 1}. {q.prompt}
                        </p>
                        <div className="grid gap-2">
                          {q.options.map((opt: string, oi: number) => (
                            <label key={oi} className="flex items-center gap-2.5 text-xs text-[#D8DFEE] cursor-pointer">
                              <input
                                type="radio"
                                name={q.id}
                                checked={quizAnswers[q.id] === oi}
                                onChange={() => setQuizAnswers({ ...quizAnswers, [q.id]: oi })}
                                className="accent-[#956BFF]"
                              />
                              <span>{opt}</span>
                            </label>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                )}

                {activeAssessment.assessment_type === "coding" && (
                  <div className="space-y-2">
                    <div className="text-xs text-[#55D9ED]">
                      Implement <code>{activeAssessment.function_name}</code> (imports & dunders disabled in sandbox):
                    </div>
                    <textarea
                      rows={9}
                      value={codeDraft}
                      onChange={(e) => setCodeDraft(e.target.value)}
                      className="input-dark font-mono text-xs"
                    />
                  </div>
                )}

                {activeAssessment.assessment_type === "interview" && (
                  <div className="space-y-3">
                    <div className="grid gap-2 sm:grid-cols-3">
                      {activeAssessment.rubric_criteria.map((rc: any) => (
                        <div key={rc.criterion} className="rounded-xl border border-white/10 bg-[#0B1222]/60 p-2.5 text-[11px]">
                          <div className="font-semibold text-[#F5F7FF] flex items-center gap-1">
                            <MessageSquare className="h-3 w-3 text-[#B9A0FF]" /> {rc.criterion} ({rc.max_points} pts)
                          </div>
                          <p className="text-[#A7B0C5] mt-1">{rc.description}</p>
                        </div>
                      ))}
                    </div>
                    <textarea
                      rows={6}
                      value={interviewDraft}
                      onChange={(e) => setInterviewDraft(e.target.value)}
                      placeholder="Write your structured engineering answer here…"
                      className="input-dark text-xs"
                    />
                  </div>
                )}

                <button onClick={submitAssessment} className="btn-primary text-xs">
                  Submit & Evaluate
                </button>

                {assessResult && (
                  <div className="rounded-2xl border border-white/15 bg-[#0B1222]/80 p-4 space-y-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="font-mono text-lg font-extrabold text-[#F5F7FF]">
                        Score: {assessResult.score_pct}%
                      </div>
                      <Badge tone={assessResult.passed ? "green" : "amber"}>
                        {assessResult.passed ? "Passed" : "Needs Improvement"} · {assessResult.evaluation_method}
                      </Badge>
                    </div>
                    {assessResult.feedback?.error && (
                      <div className="text-xs text-rose-300">{assessResult.feedback.error}</div>
                    )}
                    {Array.isArray(assessResult.feedback?.questions) && (
                      <div className="space-y-2">
                        {assessResult.feedback.questions.map((fq: any) => (
                          <div key={fq.question_id} className="rounded-lg border border-white/8 p-2.5 text-xs">
                            <span className={fq.correct ? "text-emerald-300 font-semibold" : "text-amber-200 font-semibold"}>
                              {fq.correct ? "✓ Correct: " : "✗ Incorrect: "}
                            </span>
                            <span className="text-[#D8DFEE]">{fq.explanation}</span>
                          </div>
                        ))}
                      </div>
                    )}
                    {Array.isArray(assessResult.feedback?.tests) && (
                      <div className="space-y-1.5 text-xs">
                        {assessResult.feedback.tests.map((t: any) => (
                          <div key={t.name} className="flex items-center justify-between rounded-lg border border-white/8 px-3 py-1.5">
                            <span className={t.passed ? "text-emerald-300" : "text-rose-300"}>
                              {t.passed ? "✓" : "✗"} {t.name}
                            </span>
                            <span className="font-mono text-[11px] text-[#A7B0C5]">
                              got {JSON.stringify(t.actual)} / exp {JSON.stringify(t.expected)}
                            </span>
                          </div>
                        ))}
                      </div>
                    )}
                    {Array.isArray(assessResult.feedback?.criteria) && (
                      <div className="space-y-1.5 text-xs">
                        {assessResult.feedback.criteria.map((c: any) => (
                          <div key={c.criterion} className="rounded-lg border border-white/8 p-2.5">
                            <div className="flex justify-between font-semibold text-[#F5F7FF]">
                              <span>{c.criterion}</span>
                              <span className="font-mono text-[#55D9ED]">{c.earned}/{c.max}</span>
                            </div>
                            <div className="text-[11px] text-[#A7B0C5]">Matched concepts: {(c.matched_concepts || []).join(", ") || "None"}</div>
                          </div>
                        ))}
                      </div>
                    )}
                    {assessResult.feedback?.disclaimer && (
                      <p className="text-[10px] text-[#7B88A6]">{assessResult.feedback.disclaimer}</p>
                    )}
                  </div>
                )}
              </GlassCard>
            )}
          </div>
        </div>
      )}

      {/* TAB 5: VERIFIED RESOURCES */}
      {tab === "resources" && (
        <div className="space-y-4">
          <div className="flex flex-wrap gap-2">
            <select
              className="input-dark w-44 text-xs"
              value={resFilter.skill}
              onChange={(e) => setResFilter({ ...resFilter, skill: e.target.value })}
            >
              <option value="all">All Skills</option>
              {["Python", "React", "TypeScript", "FastAPI", "SQL", "Pandas", "Scikit-learn", "LLMs", "Docker"].map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
            <select
              className="input-dark w-44 text-xs"
              value={resFilter.difficulty}
              onChange={(e) => setResFilter({ ...resFilter, difficulty: e.target.value })}
            >
              <option value="all">All Difficulties</option>
              <option value="beginner">Beginner</option>
              <option value="intermediate">Intermediate</option>
            </select>
          </div>
          <div className="grid gap-4 md:grid-cols-2">
            {filteredResources.map((r) => (
              <GlassCard key={r.id} hover className="space-y-2">
                <div className="flex flex-wrap items-center gap-1.5">
                  <Badge tone="cyan">{r.skill_name}</Badge>
                  <Badge tone="violet">{r.difficulty_level}</Badge>
                  <Badge tone="slate">{r.resource_type}</Badge>
                  <Badge tone="green">Verified {r.last_verified_at}</Badge>
                </div>
                <h3 className="text-sm font-bold text-[#F5F7FF]">{r.title}</h3>
                <p className="text-xs text-[#A7B0C5]">{r.relevance_note}</p>
                <div className="flex items-center justify-between pt-2 text-[11px] text-[#A7B0C5]">
                  <span>Source: {r.source_name} · ~{r.estimated_hours}h</span>
                  <a href={r.original_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-[#55D9ED] hover:underline">
                    Open Official <ExternalLink className="h-3 w-3" />
                  </a>
                </div>
              </GlassCard>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
