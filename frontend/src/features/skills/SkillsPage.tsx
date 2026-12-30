import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  CheckCircle2,
  Circle,
  ExternalLink,
  Sparkles,
  Clock,
  Plus,
  Trash2,
  ArrowUp,
  ArrowDown,
  AlertTriangle,
  Flame,
  Award,
  Search,
  GitBranch,
} from "lucide-react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Legend,
} from "recharts";
import { apiRequest } from "../../lib/api";
import { Badge, GlassCard, ProgressRing } from "../../components/ui/Shared";
import type { RoadmapStep } from "../../types";

interface SkillMatrixRow {
  skill_name: string;
  current_level: number;
  current_label: string;
  required_level: number;
  required_label: string;
  gap_levels: number;
  importance: string;
  is_required: boolean;
  priority: "High" | "Medium" | "Low";
  evidence_tier: string;
  evidence_sources: string[];
  prerequisites: string[];
  estimated_hours: number;
  resource_title: string;
  resource_url: string;
  bucket: string;
}

interface SkillGapData {
  target_role_id: string;
  target_role_title: string;
  role_family: string;
  description: string;
  match_score: number;
  skill_coverage_pct: number;
  tfidf_similarity: number;
  matching_skills: string[];
  missing_skills: string[];
  bonus_matched: string[];
  bonus_missing: string[];
  suggested_projects: string[];
  roadmap: RoadmapStep[];
  explanation: string;
  skill_matrix?: SkillMatrixRow[];
  dependency_edges?: { from: string; to: string }[];
  summary_buckets?: {
    possessed: string[];
    needs_improvement: string[];
    missing: string[];
    insufficient_evidence: string[];
    immediate_attention: string[];
  };
  priority_counts?: { High: number; Medium: number; Low: number };
  adaptive_alerts?: { skill_name: string; reason: string; action: string; resource_url: string }[];
}

export function SkillsPage() {
  const [roles, setRoles] = useState<{ id: string; title: string; family: string }[]>([]);
  const [roleSearch, setRoleSearch] = useState("");
  const [selectedRole, setSelectedRole] = useState<string>("");
  const [secondaryRoles, setSecondaryRoles] = useState<string[]>([]);
  const [gap, setGap] = useState<SkillGapData | null>(null);
  const [loading, setLoading] = useState(true);
  const [roadmapMode, setRoadmapMode] = useState<"adaptive" | "custom">("custom");

  // Adaptive generator controls
  const [dailyHours, setDailyHours] = useState(1.5);
  const [pace, setPace] = useState<"relaxed" | "steady" | "intensive">("steady");
  const [expLevel, setExpLevel] = useState<"beginner" | "intermediate" | "advanced">("beginner");
  const [targetDate, setTargetDate] = useState("");
  const [adaptivePlan, setAdaptivePlan] = useState<any>(null);
  const [generating, setGenerating] = useState(false);

  // Custom roadmap add form
  const [customSkill, setCustomSkill] = useState("");
  const [customPriority, setCustomPriority] = useState("medium");
  const [customHours, setCustomHours] = useState("6");

  // Optional gamification
  const [showGamification, setShowGamification] = useState(true);
  const [gamification, setGamification] = useState<any>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const flash = (msg: string) => {
    setNotice(msg);
    setTimeout(() => setNotice(null), 3500);
  };

  const fetchGap = async (role?: string) => {
    setLoading(true);
    const qs = role ? `?role=${encodeURIComponent(role)}` : "";
    const data = await apiRequest<SkillGapData>(`/skills/gap${qs}`);
    setGap(data);
    setSelectedRole(data.target_role_id);
    setLoading(false);
  };

  useEffect(() => {
    apiRequest<{ roles: { id: string; title: string; family: string }[] }>("/skills/catalog")
      .then((d) => setRoles(d.roles))
      .catch(() => {});
    apiRequest<{ target_role: string | null; secondary_roles: string[] }>("/skills/multi-goal")
      .then((d) => setSecondaryRoles(d.secondary_roles || []))
      .catch(() => {});
    apiRequest<any>("/skills/gamification").then(setGamification).catch(() => {});
    fetchGap().catch(() => setLoading(false));
  }, []);

  const toggleStep = async (itemId: number) => {
    await apiRequest(`/skills/roadmap/${itemId}/toggle`, { method: "POST" });
    await fetchGap(selectedRole);
    apiRequest<any>("/skills/gamification").then(setGamification).catch(() => {});
  };

  const generateAdaptive = async () => {
    setGenerating(true);
    try {
      const plan = await apiRequest<any>("/skills/roadmap/generate", {
        method: "POST",
        body: JSON.stringify({
          role: selectedRole,
          daily_hours: dailyHours,
          pace,
          experience_level: expLevel,
          target_date: targetDate || null,
        }),
      });
      setAdaptivePlan(plan);
      setRoadmapMode("adaptive");
    } finally {
      setGenerating(false);
    }
  };

  const addCustomItem = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!customSkill.trim()) return;
    try {
      await apiRequest("/skills/roadmap/custom", {
        method: "POST",
        body: JSON.stringify({
          target_role: selectedRole,
          skill_name: customSkill.trim(),
          priority: customPriority,
          estimated_hours: Number(customHours || 6),
        }),
      });
      setCustomSkill("");
      await fetchGap(selectedRole);
      flash("Custom learning activity added.");
    } catch (err: any) {
      flash(err?.message || "Could not add item.");
    }
  };

  const moveItem = async (idx: number, dir: -1 | 1) => {
    if (!gap) return;
    const list = [...gap.roadmap];
    const swapIdx = idx + dir;
    if (swapIdx < 0 || swapIdx >= list.length) return;
    [list[idx], list[swapIdx]] = [list[swapIdx], list[idx]];
    await apiRequest("/skills/roadmap/reorder", {
      method: "PUT",
      body: JSON.stringify({ ordered_ids: list.map((x) => x.id) }),
    });
    await fetchGap(selectedRole);
  };

  const toggleSecondaryGoal = async (roleTitle: string) => {
    const exists = secondaryRoles.includes(roleTitle);
    const next = exists
      ? secondaryRoles.filter((r) => r !== roleTitle)
      : [...secondaryRoles, roleTitle].slice(0, 4);
    setSecondaryRoles(next);
    await apiRequest("/skills/multi-goal", {
      method: "POST",
      body: JSON.stringify({
        target_role: gap?.target_role_title || roleTitle,
        secondary_roles: next,
      }),
    });
    flash("Career goals updated.");
  };

  const filteredRoles = roles.filter((r) =>
    r.title.toLowerCase().includes(roleSearch.trim().toLowerCase())
  );

  const chartData = (gap?.skill_matrix || []).slice(0, 8).map((row) => ({
    skill: row.skill_name.length > 12 ? row.skill_name.slice(0, 12) + "…" : row.skill_name,
    Current: row.current_level,
    Required: row.required_level,
  }));

  return (
    <div className="space-y-6">
      {/* Header + Searchable Career Selector */}
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-[#F5F7FF]">Skill Gap Analysis & AI Roadmap</h1>
          <p className="text-sm text-[#A7B0C5]">
            Evidence-backed 5-level skill matrix, prerequisite dependency flow, adaptive roadmap & optional motivation tracking.
          </p>
        </div>
        <div className="flex flex-wrap gap-2 w-full sm:w-auto">
          <div className="relative flex-1 sm:w-48">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[#7B88A6]" />
            <input
              value={roleSearch}
              onChange={(e) => setRoleSearch(e.target.value)}
              placeholder="Search careers…"
              className="input-dark pl-8 text-xs"
            />
          </div>
          <select
            value={selectedRole}
            onChange={(e) => fetchGap(e.target.value)}
            className="input-dark sm:w-64 text-xs"
          >
            {(filteredRoles.length ? filteredRoles : roles).map((r) => (
              <option key={r.id} value={r.id}>
                {r.title}
              </option>
            ))}
          </select>
        </div>
      </div>

      {notice && (
        <div className="rounded-xl border border-[#55D9ED]/35 bg-[#55D9ED]/12 px-4 py-2 text-xs text-[#E8FBFF]">
          {notice}
        </div>
      )}

      {/* Optional Multi-Goal Quick Chips */}
      <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
        <span className="text-[#7B88A6] mr-1">Secondary goals:</span>
        {roles.slice(0, 6).map((r) => {
          const active = secondaryRoles.includes(r.title);
          return (
            <button
              key={r.id}
              onClick={() => toggleSecondaryGoal(r.title)}
              className={`rounded-full px-2.5 py-0.5 transition border ${
                active
                  ? "border-[#956BFF]/55 bg-[#956BFF]/22 text-white"
                  : "border-white/10 bg-white/5 text-[#A7B0C5] hover:text-white"
              }`}
            >
              {active ? "★ " : "+ "}
              {r.title}
            </button>
          );
        })}
        <label className="ml-auto inline-flex items-center gap-1.5 text-[#A7B0C5] cursor-pointer">
          <input
            type="checkbox"
            checked={showGamification}
            onChange={(e) => setShowGamification(e.target.checked)}
            className="accent-[#956BFF]"
          />
          Show streaks & badges
        </label>
      </div>

      {/* Optional Meaningful Gamification Strip */}
      {showGamification && gamification && (
        <GlassCard className="p-4 flex flex-wrap items-center justify-between gap-4 border-[#956BFF]/25">
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-2 rounded-xl border border-amber-400/30 bg-amber-500/10 px-3 py-2">
              <Flame className="h-4 w-4 text-amber-300" />
              <div>
                <div className="font-mono text-sm font-bold text-[#F5F7FF]">{gamification.streak_days}d Streak</div>
                <div className="text-[10px] text-[#A7B0C5]">Verified study days</div>
              </div>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {gamification.badges.map((b: any) => (
                <Badge key={b.id} tone={b.earned ? "green" : "slate"} className={b.earned ? "" : "opacity-55"}>
                  <Award className="h-3 w-3" /> {b.title}
                </Badge>
              ))}
            </div>
          </div>
          <div className="text-[11px] text-[#A7B0C5]">
            <strong className="text-[#55D9ED]">Weekly Challenge:</strong> {gamification.weekly_challenge.title} (
            {gamification.weekly_challenge.assessments_passed}/{gamification.weekly_challenge.assessments_target} quiz ·{" "}
            {gamification.weekly_challenge.activities_done}/{gamification.weekly_challenge.activities_target} activities)
          </div>
        </GlassCard>
      )}

      {loading || !gap ? (
        <div className="glass-card h-80 animate-pulse rounded-3xl" />
      ) : (
        <>
          {/* Adaptive Remediation Alerts */}
          {gap.adaptive_alerts && gap.adaptive_alerts.length > 0 && (
            <div className="space-y-2">
              {gap.adaptive_alerts.map((al) => (
                <div key={al.skill_name} className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-amber-400/35 bg-amber-500/10 px-4 py-2.5 text-xs text-amber-100">
                  <span className="flex items-center gap-2">
                    <AlertTriangle className="h-4 w-4 text-amber-300 shrink-0" />
                    <strong>Adaptive Revision ({al.skill_name}):</strong> {al.reason} {al.action}
                  </span>
                  <a href={al.resource_url} target="_blank" rel="noreferrer" className="text-[#55D9ED] hover:underline">
                    Review Resource
                  </a>
                </div>
              ))}
            </div>
          )}

          {/* Priority Summary + Role Overview */}
          <div className="grid gap-4 md:grid-cols-12">
            <GlassCard className="md:col-span-8 flex flex-wrap items-center gap-6">
              <ProgressRing value={gap.match_score} size={114} stroke={9} color="#55D9ED" label={`${gap.match_score}%`} sublabel="Match" />
              <div className="flex-1 min-w-[220px] space-y-2">
                <div className="flex flex-wrap items-center gap-2">
                  <h2 className="text-xl font-bold text-[#F5F7FF]">{gap.target_role_title}</h2>
                  <Badge tone="violet">{gap.role_family}</Badge>
                </div>
                <p className="text-xs text-[#A7B0C5]">{gap.explanation}</p>
                <div className="flex flex-wrap gap-1.5 pt-1">
                  <Badge tone="green">Possessed: {gap.summary_buckets?.possessed.length ?? gap.matching_skills.length}</Badge>
                  <Badge tone="amber">Needs Improvement: {gap.summary_buckets?.needs_improvement.length ?? 0}</Badge>
                  <Badge tone="red">Missing: {gap.summary_buckets?.missing.length ?? gap.missing_skills.length}</Badge>
                  <Badge tone="lavender">Insufficient Evidence: {gap.summary_buckets?.insufficient_evidence.length ?? 0}</Badge>
                </div>
              </div>
            </GlassCard>

            <GlassCard className="md:col-span-4 grid grid-cols-3 gap-2 items-center text-center">
              <div className="rounded-xl border border-rose-400/25 bg-rose-500/8 p-3">
                <div className="font-mono text-2xl font-extrabold text-rose-300">{gap.priority_counts?.High ?? 0}</div>
                <div className="text-[10px] text-[#A7B0C5]">High Priority</div>
              </div>
              <div className="rounded-xl border border-amber-400/25 bg-amber-500/8 p-3">
                <div className="font-mono text-2xl font-extrabold text-amber-200">{gap.priority_counts?.Medium ?? 0}</div>
                <div className="text-[10px] text-[#A7B0C5]">Medium</div>
              </div>
              <div className="rounded-xl border border-white/10 bg-white/5 p-3">
                <div className="font-mono text-2xl font-extrabold text-[#55D9ED]">{gap.priority_counts?.Low ?? 0}</div>
                <div className="text-[10px] text-[#A7B0C5]">Low</div>
              </div>
            </GlassCard>
          </div>

          {/* Charts + Dependency Graph */}
          <div className="grid gap-6 lg:grid-cols-12">
            <GlassCard className="lg:col-span-7">
              <h3 className="mb-3 text-sm font-bold text-[#F5F7FF]">Current vs Required Proficiency (0–4 Scale)</h3>
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                    <XAxis dataKey="skill" stroke="#A7B0C5" fontSize={10} />
                    <YAxis domain={[0, 4]} ticks={[0, 1, 2, 3, 4]} stroke="#7B88A6" fontSize={11} />
                    <Tooltip contentStyle={{ background: "#0B1222", border: "1px solid rgba(185,160,255,0.3)", borderRadius: 12, fontSize: 12 }} />
                    <Legend wrapperStyle={{ fontSize: 11 }} />
                    <Bar dataKey="Current" fill="#55D9ED" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="Required" fill="#956BFF" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <p className="mt-2 text-[10px] text-[#7B88A6]">
                Scale: 0 Not Started · 1 Beginner · 2 Basic · 3 Intermediate · 4 Advanced. Resume mentions alone never exceed Level 1 without project/assessment proof.
              </p>
            </GlassCard>

            <GlassCard className="lg:col-span-5 space-y-3">
              <h3 className="flex items-center gap-2 text-sm font-bold text-[#F5F7FF]">
                <GitBranch className="h-4 w-4 text-[#55D9ED]" /> Skill Dependency Graph
              </h3>
              {(gap.dependency_edges || []).length === 0 ? (
                <p className="text-xs text-[#A7B0C5]">No strict prerequisite chains stored for this role's core skills.</p>
              ) : (
                <div className="space-y-2 max-h-60 overflow-y-auto pr-1">
                  {gap.dependency_edges!.map((edge, idx) => (
                    <div key={idx} className="flex items-center justify-between rounded-xl border border-white/10 bg-[#0B1222]/65 px-3 py-2 text-xs">
                      <Badge tone="cyan">{edge.from}</Badge>
                      <span className="text-[#7B88A6]">→ unlocks →</span>
                      <Badge tone="violet">{edge.to}</Badge>
                    </div>
                  ))}
                </div>
              )}
            </GlassCard>
          </div>

          {/* 5-Level Evidence Matrix */}
          {gap.skill_matrix && (
            <GlassCard className="space-y-3">
              <h3 className="text-sm font-bold text-[#F5F7FF]">Evidence-Backed Skill Assessment Matrix</h3>
              <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
                {gap.skill_matrix.map((row) => (
                  <div key={row.skill_name} className="rounded-xl border border-white/10 bg-[#0B1222]/60 p-3 space-y-2">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-sm font-semibold text-[#F5F7FF]">{row.skill_name}</span>
                      <Badge tone={row.priority === "High" ? "red" : row.priority === "Medium" ? "amber" : "green"}>
                        {row.priority}
                      </Badge>
                    </div>
                    <div className="flex items-center justify-between text-[11px] text-[#A7B0C5]">
                      <span>{row.current_label} → <strong className="text-[#F5F7FF]">{row.required_label}</strong></span>
                      <span>~{row.estimated_hours}h</span>
                    </div>
                    <div className="h-1.5 rounded-full bg-white/10 overflow-hidden">
                      <div
                        className="h-full rounded-full bg-gradient-to-r from-[#956BFF] to-[#55D9ED]"
                        style={{ width: `${Math.min(100, (row.current_level / Math.max(1, row.required_level)) * 100)}%` }}
                      />
                    </div>
                    <div className="text-[10px] text-[#A7B0C5]">
                      Evidence: {row.evidence_sources.length > 0 ? row.evidence_sources.join(" · ") : "None entered yet"}
                    </div>
                  </div>
                ))}
              </div>
            </GlassCard>
          )}

          {/* Dual-Mode Roadmap: AI-Generated Adaptive vs Customizable */}
          <GlassCard className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex gap-2">
                <button
                  onClick={() => setRoadmapMode("custom")}
                  className={`rounded-full px-4 py-1.5 text-xs font-semibold ${
                    roadmapMode === "custom" ? "bg-[#956BFF]/30 text-white border border-[#956BFF]/50" : "border border-white/10 text-[#A7B0C5]"
                  }`}
                >
                  Customizable Roadmap
                </button>
                <button
                  onClick={() => setRoadmapMode("adaptive")}
                  className={`rounded-full px-4 py-1.5 text-xs font-semibold ${
                    roadmapMode === "adaptive" ? "bg-[#55D9ED]/25 text-white border border-[#55D9ED]/50" : "border border-white/10 text-[#A7B0C5]"
                  }`}
                >
                  AI-Generated Adaptive Plan
                </button>
              </div>
              <Link to="/learning" className="btn-secondary text-xs">
                Open Learning Hub & Quizzes
              </Link>
            </div>

            {/* Adaptive Generator Controls */}
            <div className="grid gap-3 sm:grid-cols-5 items-end rounded-2xl border border-white/10 bg-[#0B1222]/55 p-3.5">
              <div>
                <label className="mb-1 block text-[10px] text-[#A7B0C5]">Hours / Day</label>
                <input type="number" step="0.5" min="0.5" max="10" className="input-dark py-1.5 text-xs" value={dailyHours} onChange={(e) => setDailyHours(Number(e.target.value))} />
              </div>
              <div>
                <label className="mb-1 block text-[10px] text-[#A7B0C5]">Pace</label>
                <select className="input-dark py-1.5 text-xs" value={pace} onChange={(e) => setPace(e.target.value as any)}>
                  <option value="relaxed">Relaxed</option>
                  <option value="steady">Steady</option>
                  <option value="intensive">Intensive</option>
                </select>
              </div>
              <div>
                <label className="mb-1 block text-[10px] text-[#A7B0C5]">Experience</label>
                <select className="input-dark py-1.5 text-xs" value={expLevel} onChange={(e) => setExpLevel(e.target.value as any)}>
                  <option value="beginner">Beginner</option>
                  <option value="intermediate">Intermediate</option>
                  <option value="advanced">Advanced</option>
                </select>
              </div>
              <div>
                <label className="mb-1 block text-[10px] text-[#A7B0C5]">Target Date</label>
                <input type="date" className="input-dark py-1.5 text-xs" value={targetDate} onChange={(e) => setTargetDate(e.target.value)} />
              </div>
              <button onClick={generateAdaptive} disabled={generating} className="btn-primary py-2 text-xs">
                <Sparkles className="h-3.5 w-3.5" /> {generating ? "Planning…" : "Generate Plan"}
              </button>
            </div>

            {roadmapMode === "adaptive" ? (
              !adaptivePlan ? (
                <p className="text-xs text-[#A7B0C5]">Click <strong>Generate Plan</strong> above to build a prerequisite-ordered weekly/daily adaptive roadmap.</p>
              ) : (
                <div className="space-y-3">
                  <div className="flex flex-wrap gap-2 text-xs">
                    <Badge tone="cyan">Total: {adaptivePlan.total_estimated_hours}h</Badge>
                    <Badge tone="violet">Est. Duration: {adaptivePlan.estimated_days} days</Badge>
                    <Badge tone={adaptivePlan.on_track ? "green" : "amber"}>
                      Est. Finish: {adaptivePlan.estimated_completion_date} {adaptivePlan.target_date ? (adaptivePlan.on_track ? "(On Track)" : "(Behind Target)") : ""}
                    </Badge>
                  </div>
                  {adaptivePlan.phases.map((p: any) => (
                    <div key={p.phase_number} className="rounded-2xl border border-white/10 bg-[#0B1222]/65 p-4 space-y-2">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-2">
                          <Badge tone="lavender">{p.week} · {p.day_range}</Badge>
                          <span className="text-sm font-bold text-[#F5F7FF]">Phase {p.phase_number}: {p.skill_name}</span>
                          <Badge tone={p.priority === "High" ? "red" : p.priority === "Medium" ? "amber" : "slate"}>{p.priority}</Badge>
                          {p.needs_remediation && <Badge tone="amber">Revision Priority</Badge>}
                        </div>
                        <span className="text-xs text-[#55D9ED]">~{p.estimated_hours}h ({p.current_label} → {p.target_label})</span>
                      </div>
                      <ul className="list-disc pl-5 text-xs text-[#D8DFEE] space-y-0.5">
                        {p.learning_objectives.map((obj: string, i: number) => (
                          <li key={i}>{obj}</li>
                        ))}
                      </ul>
                      <div className="flex flex-wrap items-center justify-between gap-2 pt-1 text-[11px] text-[#A7B0C5]">
                        <span><strong>Practice:</strong> {p.practice_task}</span>
                        <a href={p.resource_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-[#55D9ED] hover:underline">
                          {p.resource_title} <ExternalLink className="h-3 w-3" />
                        </a>
                      </div>
                    </div>
                  ))}
                </div>
              )
            ) : (
              <div className="space-y-3">
                {/* Add Custom Activity Form */}
                <form onSubmit={addCustomItem} className="flex flex-wrap gap-2">
                  <input className="input-dark flex-1 min-w-[160px] text-xs" placeholder="Add custom skill / topic…" value={customSkill} onChange={(e) => setCustomSkill(e.target.value)} />
                  <select className="input-dark w-32 text-xs" value={customPriority} onChange={(e) => setCustomPriority(e.target.value)}>
                    <option value="high">High</option>
                    <option value="medium">Medium</option>
                    <option value="low">Low</option>
                  </select>
                  <input type="number" min="1" max="100" className="input-dark w-24 text-xs" placeholder="Hrs" value={customHours} onChange={(e) => setCustomHours(e.target.value)} />
                  <button type="submit" className="btn-secondary text-xs">
                    <Plus className="h-3.5 w-3.5" /> Add
                  </button>
                </form>

                {gap.roadmap.map((step, idx) => (
                  <div
                    key={step.id}
                    className={`flex flex-wrap items-center justify-between gap-3 rounded-2xl border p-4 transition ${
                      step.completed ? "border-emerald-400/25 bg-emerald-500/8" : "border-white/10 bg-[#0B1222]/60"
                    }`}
                  >
                    <button onClick={() => toggleStep(step.id)} className="flex flex-1 items-start gap-3 text-left">
                      {step.completed ? (
                        <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-emerald-300" />
                      ) : (
                        <Circle className="mt-0.5 h-5 w-5 shrink-0 text-[#7B88A6]" />
                      )}
                      <div>
                        <div className="flex flex-wrap items-center gap-2">
                          <span className={`text-sm font-semibold ${step.completed ? "line-through text-[#A7B0C5]" : "text-[#F5F7FF]"}`}>
                            Step {step.phase_order}: {step.skill_name}
                          </span>
                          <Badge tone={step.priority === "high" ? "amber" : step.priority === "medium" ? "violet" : "slate"}>
                            {step.priority}
                          </Badge>
                        </div>
                        <div className="mt-1 flex items-center gap-3 text-xs text-[#A7B0C5]">
                          <span>{step.resource_title}</span>
                          {step.estimated_hours && (
                            <span className="inline-flex items-center gap-1">
                              <Clock className="h-3 w-3" /> ~{step.estimated_hours}h
                            </span>
                          )}
                        </div>
                      </div>
                    </button>
                    <div className="flex items-center gap-1.5">
                      <button onClick={() => moveItem(idx, -1)} disabled={idx === 0} className="rounded-lg p-1.5 text-[#A7B0C5] hover:bg-white/10 disabled:opacity-30" title="Move up">
                        <ArrowUp className="h-3.5 w-3.5" />
                      </button>
                      <button onClick={() => moveItem(idx, 1)} disabled={idx === gap.roadmap.length - 1} className="rounded-lg p-1.5 text-[#A7B0C5] hover:bg-white/10 disabled:opacity-30" title="Move down">
                        <ArrowDown className="h-3.5 w-3.5" />
                      </button>
                      <button
                        onClick={async () => {
                          await apiRequest(`/skills/roadmap/${step.id}`, { method: "DELETE" });
                          await fetchGap(selectedRole);
                        }}
                        className="rounded-lg p-1.5 text-[#7B88A6] hover:text-rose-300"
                        title="Remove"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                      {step.resource_url && (
                        <a href={step.resource_url} target="_blank" rel="noreferrer" className="btn-secondary px-2.5 py-1.5 text-xs">
                          Learn <ExternalLink className="h-3 w-3" />
                        </a>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </GlassCard>
        </>
      )}
    </div>
  );
}
