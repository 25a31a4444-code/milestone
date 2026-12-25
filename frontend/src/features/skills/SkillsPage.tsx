import { useEffect, useState } from "react";
import { CheckCircle2, Circle, ExternalLink, Sparkles, Clock } from "lucide-react";
import { apiRequest } from "../../lib/api";
import { Badge, GlassCard, ProgressRing } from "../../components/ui/Shared";
import type { RoadmapStep } from "../../types";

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
  score_source: string;
}

export function SkillsPage() {
  const [roles, setRoles] = useState<{ id: string; title: string; family: string }[]>([]);
  const [selectedRole, setSelectedRole] = useState<string>("");
  const [gap, setGap] = useState<SkillGapData | null>(null);
  const [loading, setLoading] = useState(true);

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
    fetchGap().catch(() => setLoading(false));
  }, []);

  const toggleStep = async (itemId: number) => {
    await apiRequest(`/skills/roadmap/${itemId}/toggle`, { method: "POST" });
    await fetchGap(selectedRole);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-[#F5F7FF]">Skill-Gap Analysis & Learning Roadmap</h1>
          <p className="text-sm text-[#A7B0C5]">
            Compare your skills against real target-role requirements using TF-IDF similarity and exact overlap.
          </p>
        </div>
        <div className="w-full sm:w-72">
          <label className="mb-1 block text-xs text-[#A7B0C5]">Analyse Against Target Role</label>
          <select
            value={selectedRole}
            onChange={(e) => fetchGap(e.target.value)}
            className="input-dark"
          >
            {roles.map((r) => (
              <option key={r.id} value={r.id}>
                {r.title}
              </option>
            ))}
          </select>
        </div>
      </div>

      {loading || !gap ? (
        <div className="glass-card h-80 animate-pulse rounded-3xl" />
      ) : (
        <>
          <GlassCard className="grid items-center gap-6 md:grid-cols-12">
            <div className="flex justify-center md:col-span-3">
              <ProgressRing value={gap.match_score} size={126} stroke={10} color="#55D9ED" label={`${gap.match_score}%`} sublabel="Match Score" />
            </div>
            <div className="space-y-3 md:col-span-9">
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="text-xl font-bold text-[#F5F7FF]">{gap.target_role_title}</h2>
                <Badge tone="violet">{gap.role_family}</Badge>
                <Badge tone="cyan" className="font-mono">TF-IDF: {gap.tfidf_similarity}</Badge>
              </div>
              <p className="text-sm text-[#A7B0C5]">{gap.description}</p>
              <div className="rounded-xl border border-[#55D9ED]/25 bg-[#55D9ED]/8 px-3.5 py-2 text-xs text-[#BCEEF7]">
                <strong>Why this score:</strong> {gap.explanation}
              </div>
              <div className="grid gap-4 pt-2 sm:grid-cols-2">
                <div>
                  <div className="mb-2 text-xs font-semibold uppercase tracking-wider text-emerald-300">
                    Matching Skills ({gap.matching_skills.length})
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {gap.matching_skills.length > 0 ? (
                      gap.matching_skills.map((s) => (
                        <Badge key={s} tone="green">{s}</Badge>
                      ))
                    ) : (
                      <span className="text-xs text-[#A7B0C5]">Add skills in Profile to match.</span>
                    )}
                  </div>
                </div>
                <div>
                  <div className="mb-2 text-xs font-semibold uppercase tracking-wider text-amber-200">
                    Missing Core Skills ({gap.missing_skills.length})
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {gap.missing_skills.length > 0 ? (
                      gap.missing_skills.map((s) => (
                        <Badge key={s} tone="amber">{s}</Badge>
                      ))
                    ) : (
                      <span className="text-xs text-emerald-300">All core skills covered!</span>
                    )}
                  </div>
                </div>
              </div>
            </div>
          </GlassCard>

          <div className="grid gap-6 lg:grid-cols-12">
            <GlassCard className="lg:col-span-8">
              <h3 className="mb-4 flex items-center gap-2 text-base font-bold text-[#F5F7FF]">
                <Sparkles className="h-4 w-4 text-[#55D9ED]" /> Personalised Step-by-Step Roadmap
              </h3>
              <p className="mb-4 text-xs text-[#A7B0C5]">
                Marking a skill complete persists it to your database and automatically adds it to your Student Profile.
              </p>
              <div className="space-y-3">
                {gap.roadmap.map((step) => (
                  <div
                    key={step.id}
                    className={`flex flex-wrap items-center justify-between gap-3 rounded-2xl border p-4 transition ${
                      step.completed
                        ? "border-emerald-400/25 bg-emerald-500/8"
                        : "border-white/10 bg-[#0B1222]/60"
                    }`}
                  >
                    <button
                      onClick={() => toggleStep(step.id)}
                      className="flex flex-1 items-start gap-3 text-left"
                    >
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
                    {step.resource_url && (
                      <a
                        href={step.resource_url}
                        target="_blank"
                        rel="noreferrer"
                        className="btn-secondary text-xs"
                      >
                        Learn <ExternalLink className="h-3.5 w-3.5" />
                      </a>
                    )}
                  </div>
                ))}
              </div>
            </GlassCard>

            <GlassCard className="lg:col-span-4 space-y-4">
              <h3 className="text-base font-bold text-[#F5F7FF]">Suggested Portfolio Projects</h3>
              <div className="space-y-3">
                {gap.suggested_projects.map((p, i) => (
                  <div key={i} className="rounded-xl border border-white/10 bg-[#0B1222]/60 p-3.5 text-xs leading-relaxed text-[#D8DFEE]">
                    {p}
                  </div>
                ))}
              </div>
              {gap.bonus_missing.length > 0 && (
                <div>
                  <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-[#B9A0FF]">
                    Recommended Bonus Skills
                  </h4>
                  <div className="flex flex-wrap gap-1.5">
                    {gap.bonus_missing.map((s) => (
                      <Badge key={s} tone="lavender">{s}</Badge>
                    ))}
                  </div>
                </div>
              )}
            </GlassCard>
          </div>
        </>
      )}
    </div>
  );
}
