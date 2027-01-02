import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Cpu,
  ExternalLink,
  Info,
  FileSearch,
  ChevronDown,
  ChevronUp,
  SlidersHorizontal,
  RotateCcw,
  FileText,
  ArrowUp,
  ArrowDown,
} from "lucide-react";
import { apiRequest } from "../../lib/api";
import { Badge, GlassCard, ProgressRing } from "../../components/ui/Shared";
import type { CareerRecommendation, ReadinessInfo } from "../../types";

interface MlMeta {
  model_name: string;
  algorithm: string;
  sklearn_version: string;
  trained_at: string;
  corpus_documents: number;
  vocabulary_size: number;
  evaluation: {
    evaluation_type: string;
    disclaimer: string;
    num_roles: number;
    num_queries: number;
    recall_at_1: number;
    recall_at_3: number;
    mrr: number;
  };
  readiness_model_note: string;
}

interface JdCheckResult {
  status: "ok" | "empty" | "too_short" | "unrelated" | "no_skills_detected";
  message: string;
  match_score: number | null;
  score_label: string;
  tfidf_similarity: number | null;
  skill_coverage_pct: number | null;
  extracted_skills: string[];
  matching_skills: string[];
  missing_skills: string[];
  learning_plan: {
    step: number;
    skill_name: string;
    priority: string;
    resource_title: string;
    resource_url: string;
    estimated_hours: number;
  }[];
}

interface WhatIfResult {
  saved_to_profile: boolean;
  score_label: string;
  simulated_skills_added: string[];
  baseline_readiness: number;
  simulated_readiness: number;
  readiness_delta: number;
  baseline_tier: string;
  simulated_tier: string;
  target_role: string;
  careers: {
    role_id: string;
    title: string;
    family: string;
    baseline_score: number;
    simulated_score: number;
    delta: number;
    baseline_rank: number;
    simulated_rank: number;
    rank_change: number;
  }[];
}

export function CareersPage() {
  const [recs, setRecs] = useState<CareerRecommendation[]>([]);
  const [readiness, setReadiness] = useState<ReadinessInfo | null>(null);
  const [mlMeta, setMlMeta] = useState<MlMeta | null>(null);
  const [catalogSkills, setCatalogSkills] = useState<string[]>([]);
  const [ownedSkills, setOwnedSkills] = useState<Set<string>>(new Set());

  // 1. Job Description Checker state
  const [jdText, setJdText] = useState("");
  const [jdLoading, setJdLoading] = useState(false);
  const [jdResult, setJdResult] = useState<JdCheckResult | null>(null);

  // 2. "Why this match?" expansion state
  const [openWhyId, setOpenWhyId] = useState<string | null>(null);

  // 3. What-If Simulator state (never saved to profile)
  const [simSkills, setSimSkills] = useState<string[]>([]);
  const [simFilter, setSimFilter] = useState("");
  const [simLoading, setSimLoading] = useState(false);
  const [simResult, setSimResult] = useState<WhatIfResult | null>(null);

  const load = async () => {
    const [r, rd, ml, cat, prof] = await Promise.all([
      apiRequest<{ recommendations: CareerRecommendation[] }>("/careers/recommendations?top_k=8"),
      apiRequest<ReadinessInfo>("/readiness"),
      apiRequest<MlMeta>("/ml/status"),
      apiRequest<{ skills: string[] }>("/skills/catalog"),
      apiRequest<{ skills: string[] }>("/profile"),
    ]);
    setRecs(r.recommendations);
    setReadiness(rd);
    setMlMeta(ml);
    setCatalogSkills(cat.skills || []);
    setOwnedSkills(new Set((prof.skills || []).map((s) => s.toLowerCase())));
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  // Re-run read-only What-If simulation whenever ticked skills change
  useEffect(() => {
    if (simSkills.length === 0) {
      setSimResult(null);
      return;
    }
    const timer = window.setTimeout(() => {
      setSimLoading(true);
      apiRequest<WhatIfResult>("/careers/simulate", {
        method: "POST",
        body: JSON.stringify({ skills: simSkills }),
      })
        .then(setSimResult)
        .catch(() => {})
        .finally(() => setSimLoading(false));
    }, 180);
    return () => window.clearTimeout(timer);
  }, [simSkills]);

  const checkJd = async (e: React.FormEvent) => {
    e.preventDefault();
    setJdLoading(true);
    try {
      const res = await apiRequest<JdCheckResult>("/careers/check-jd", {
        method: "POST",
        body: JSON.stringify({ text: jdText }),
      });
      setJdResult(res);
    } finally {
      setJdLoading(false);
    }
  };

  const toggleSimSkill = (sk: string) => {
    setSimSkills((prev) =>
      prev.includes(sk) ? prev.filter((x) => x !== sk) : [...prev, sk].slice(0, 20)
    );
  };

  const availableSimSkills = catalogSkills
    .filter((s) => !ownedSkills.has(s.toLowerCase()))
    .filter((s) => !simFilter.trim() || s.toLowerCase().includes(simFilter.trim().toLowerCase()))
    .slice(0, 30);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-[#F5F7FF]">Career Recommendations &amp; Readiness</h1>
          <p className="text-sm text-[#A7B0C5]">
            Explainable career match estimates pairing scikit-learn TF-IDF similarity with rule-based readiness scoring.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Link to="/report" className="btn-primary text-xs">
            <FileText className="h-3.5 w-3.5" /> Readiness Report (PDF)
          </Link>
        </div>
      </div>

      {/* Readiness Breakdown */}
      {readiness && (
        <GlassCard className="grid gap-6 lg:grid-cols-12 items-center">
          <div className="flex flex-col items-center lg:col-span-3">
            <ProgressRing
              value={readiness.overall_score}
              size={132}
              stroke={10}
              color="#956BFF"
              label={`${readiness.overall_score}`}
              sublabel="/ 100"
            />
            <div className="mt-2 text-sm font-bold text-[#F5F7FF]">{readiness.tier}</div>
            <Badge tone="lavender" className="mt-1">Rule-Based Score</Badge>
          </div>
          <div className="space-y-3 lg:col-span-9">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-base font-bold text-[#F5F7FF]">Career Readiness Breakdown — {readiness.target_role}</h2>
              <span className="text-[11px] text-[#A7B0C5]">{readiness.score_disclaimer}</span>
            </div>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {readiness.breakdown.map((b) => (
                <div key={b.dimension} className="rounded-xl border border-white/10 bg-[#0B1222]/60 p-3">
                  <div className="flex items-center justify-between text-xs font-semibold text-[#F5F7FF]">
                    <span>{b.dimension}</span>
                    <span className="font-mono text-[#55D9ED]">{b.earned}/{b.max}</span>
                  </div>
                  <div className="mt-2 h-1.5 w-full rounded-full bg-white/10 overflow-hidden">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-[#956BFF] to-[#55D9ED]"
                      style={{ width: `${Math.min(100, (b.earned / b.max) * 100)}%` }}
                    />
                  </div>
                  <p className="mt-1.5 text-[11px] text-[#A7B0C5]">{b.detail}</p>
                </div>
              ))}
            </div>
          </div>
        </GlassCard>
      )}

      {/* 1. Job Description Checker */}
      <GlassCard className="space-y-4 border-[#55D9ED]/25">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="flex items-center gap-2 text-base font-bold text-[#F5F7FF]">
              <FileSearch className="h-4 w-4 text-[#55D9ED]" /> Job Description Checker
            </h2>
            <p className="text-xs text-[#A7B0C5]">
              Paste any job post to compare its required skills against your profile — works offline with no LLM key.
            </p>
          </div>
          <Badge tone="slate">Match estimate — not a hiring chance</Badge>
        </div>

        <form onSubmit={checkJd} className="space-y-3">
          <textarea
            rows={4}
            value={jdText}
            onChange={(e) => setJdText(e.target.value)}
            placeholder="Paste the job description or required skills here (e.g., Python, FastAPI, PostgreSQL, Docker, Git, REST APIs)…"
            className="input-dark resize-y text-xs leading-relaxed"
          />
          <div className="flex flex-wrap items-center gap-2">
            <button type="submit" disabled={jdLoading} className="btn-primary text-xs">
              {jdLoading ? "Analyzing…" : "Check Match Estimate"}
            </button>
            {jdText && (
              <button
                type="button"
                onClick={() => {
                  setJdText("");
                  setJdResult(null);
                }}
                className="btn-secondary text-xs"
              >
                Clear
              </button>
            )}
          </div>
        </form>

        {jdResult && (
          <div className="rounded-2xl border border-white/10 bg-[#0B1222]/70 p-4 space-y-3">
            {jdResult.status !== "ok" ? (
              <div className="text-xs text-amber-200">{jdResult.message}</div>
            ) : (
              <>
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <div className="font-mono text-2xl font-extrabold text-[#55D9ED]">
                      {jdResult.match_score}% <span className="text-xs font-sans font-normal text-[#A7B0C5]">match estimate</span>
                    </div>
                    <p className="text-[11px] text-[#A7B0C5]">
                      {jdResult.score_label} (Skill overlap: {jdResult.skill_coverage_pct}% · TF-IDF: {jdResult.tfidf_similarity})
                    </p>
                  </div>
                </div>

                <div className="grid gap-3 sm:grid-cols-2">
                  <div>
                    <div className="mb-1 text-[10px] font-semibold uppercase tracking-wider text-emerald-300">
                      Matched Skills ({jdResult.matching_skills.length})
                    </div>
                    <div className="flex flex-wrap gap-1">
                      {jdResult.matching_skills.length > 0 ? (
                        jdResult.matching_skills.map((s) => <Badge key={s} tone="green">{s}</Badge>)
                      ) : (
                        <span className="text-[11px] text-[#A7B0C5]">No listed skills matched yet.</span>
                      )}
                    </div>
                  </div>
                  <div>
                    <div className="mb-1 text-[10px] font-semibold uppercase tracking-wider text-amber-200">
                      Missing Skills ({jdResult.missing_skills.length})
                    </div>
                    <div className="flex flex-wrap gap-1">
                      {jdResult.missing_skills.length > 0 ? (
                        jdResult.missing_skills.map((s) => <Badge key={s} tone="amber">{s}</Badge>)
                      ) : (
                        <span className="text-[11px] text-emerald-200">All detected skills are on your profile!</span>
                      )}
                    </div>
                  </div>
                </div>

                {jdResult.learning_plan.length > 0 && (
                  <div className="space-y-1.5 border-t border-white/10 pt-3">
                    <div className="text-[10px] font-semibold uppercase tracking-wider text-[#B9A0FF]">
                      Short Learning Plan
                    </div>
                    <div className="grid gap-2 sm:grid-cols-2">
                      {jdResult.learning_plan.map((step) => (
                        <a
                          key={step.skill_name}
                          href={step.resource_url}
                          target="_blank"
                          rel="noreferrer"
                          className="flex items-center justify-between gap-2 rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-[11px] hover:border-[#55D9ED]/40"
                        >
                          <span className="min-w-0 truncate text-[#F5F7FF]">
                            <strong className="text-[#55D9ED]">{step.step}. {step.skill_name}</strong> · {step.resource_title} (~{step.estimated_hours}h)
                          </span>
                          <ExternalLink className="h-3 w-3 shrink-0 text-[#55D9ED]" />
                        </a>
                      ))}
                    </div>
                  </div>
                )}
              </>
            )}
          </div>
        )}
      </GlassCard>

      {/* 2. Career Cards with "Why this match?" Score Breakdown */}
      <div className="space-y-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-base font-bold text-[#F5F7FF]">Top Recommended Careers</h2>
          <span className="text-[11px] text-[#7B88A6]">Percentages are match estimates, not hiring chances.</span>
        </div>
        <div className="grid gap-4 md:grid-cols-2">
          {recs.map((rec) => {
            const whyOpen = openWhyId === rec.role_id;
            const sb = rec.score_breakdown;
            return (
              <GlassCard key={rec.role_id} hover className="space-y-3">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h3 className="text-base font-bold text-[#F5F7FF]">{rec.title}</h3>
                    <p className="text-xs text-[#A7B0C5]">{rec.family}</p>
                  </div>
                  <div className="text-right">
                    <div className="font-mono text-xl font-extrabold text-[#55D9ED]">{rec.match_score}%</div>
                    <div className="text-[10px] text-[#A7B0C5]">Match est. · TF-IDF {rec.tfidf_similarity}</div>
                  </div>
                </div>

                <p className="text-xs leading-relaxed text-[#D8DFEE]">{rec.description}</p>

                <div className="grid gap-2 sm:grid-cols-2">
                  <div>
                    <div className="mb-1 text-[10px] font-semibold uppercase tracking-wider text-emerald-300">Matched Skills</div>
                    <div className="flex flex-wrap gap-1">
                      {rec.matching_skills.length > 0
                        ? rec.matching_skills.map((s) => <Badge key={s} tone="green">{s}</Badge>)
                        : <span className="text-[11px] text-[#A7B0C5]">None yet</span>}
                    </div>
                  </div>
                  <div>
                    <div className="mb-1 text-[10px] font-semibold uppercase tracking-wider text-amber-200">Missing Skills</div>
                    <div className="flex flex-wrap gap-1">
                      {rec.missing_skills.slice(0, 4).map((s) => <Badge key={s} tone="amber">{s}</Badge>)}
                    </div>
                  </div>
                </div>

                {/* Expandable "Why this match?" */}
                <button
                  type="button"
                  onClick={() => setOpenWhyId(whyOpen ? null : rec.role_id)}
                  className="flex items-center gap-1.5 text-xs font-semibold text-[#CBB8FF] hover:text-white"
                >
                  Why this match?
                  {whyOpen ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
                </button>

                {whyOpen && (
                  <div className="space-y-2 rounded-xl border border-[#956BFF]/30 bg-[#0B1222]/75 p-3 text-[11px]">
                    <p className="text-[#E4DCFF]">{rec.why_recommended}</p>
                    {sb && (
                      <div className="space-y-1.5 pt-1">
                        {[
                          ["Core Skill Coverage", sb.skill_coverage],
                          ["TF-IDF Profile Similarity", sb.tfidf_similarity],
                          ["Interest Alignment", sb.interest_alignment],
                          ["Degree Compatibility", sb.degree_fit],
                          ["Target Role Bonus", sb.target_role_bonus],
                        ].map(([label, part]) => {
                          const p = part as { earned: number; max: number; detail: string };
                          return (
                            <div key={label as string} className="space-y-0.5">
                              <div className="flex items-center justify-between text-[#D8DFEE]">
                                <span>{label as string}</span>
                                <span className="font-mono text-[#55D9ED]">{p.earned} / {p.max} pts</span>
                              </div>
                              <div className="h-1 w-full overflow-hidden rounded-full bg-white/10">
                                <div
                                  className="h-full rounded-full bg-gradient-to-r from-[#956BFF] to-[#55D9ED]"
                                  style={{ width: `${Math.min(100, (p.earned / Math.max(1, p.max)) * 100)}%` }}
                                />
                              </div>
                              <div className="text-[10px] text-[#7B88A6]">{p.detail}</div>
                            </div>
                          );
                        })}
                        {rec.missing_skills.length > 0 && (
                          <p className="border-t border-white/10 pt-1.5 text-[10px] text-amber-200">
                            Each missing core skill adds about <strong>+{sb.per_skill_impact_pts} pts</strong> (up to +{sb.missing_potential_pts} pts potential). Match estimate — not a hiring chance.
                          </p>
                        )}
                      </div>
                    )}
                  </div>
                )}

                {rec.roadmap_preview.length > 0 && (
                  <div className="flex flex-wrap gap-1.5 pt-1">
                    {rec.roadmap_preview.slice(0, 2).map((rp) => (
                      <a
                        key={rp.skill_name}
                        href={rp.resource_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 rounded-lg border border-white/12 bg-white/5 px-2.5 py-1 text-[10px] text-[#7BE4F4] hover:bg-white/10"
                      >
                        Learn {rp.skill_name} <ExternalLink className="h-2.5 w-2.5" />
                      </a>
                    ))}
                  </div>
                )}
              </GlassCard>
            );
          })}
        </div>
      </div>

      {/* 3. What-If Simulator (never saved to profile) */}
      <GlassCard className="space-y-4 border-[#956BFF]/30">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="flex items-center gap-2 text-base font-bold text-[#F5F7FF]">
              <SlidersHorizontal className="h-4 w-4 text-[#B9A0FF]" /> What-If Skill Simulator
            </h2>
            <p className="text-xs text-[#A7B0C5]">
              Tick skills you plan to learn to preview how your readiness score and career ranking change. Nothing is saved to your profile.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Badge tone="amber">Preview Only · Not Saved</Badge>
            {simSkills.length > 0 && (
              <button
                type="button"
                onClick={() => {
                  setSimSkills([]);
                  setSimResult(null);
                }}
                className="btn-secondary px-3 py-1.5 text-xs"
              >
                <RotateCcw className="h-3 w-3" /> Reset
              </button>
            )}
          </div>
        </div>

        <input
          className="input-dark max-w-xs py-2 text-xs"
          placeholder="Filter skills to test (e.g., Docker, SQL, AWS)…"
          value={simFilter}
          onChange={(e) => setSimFilter(e.target.value)}
        />

        <div className="flex flex-wrap gap-1.5">
          {availableSimSkills.map((sk) => {
            const active = simSkills.includes(sk);
            return (
              <button
                key={sk}
                type="button"
                onClick={() => toggleSimSkill(sk)}
                className={`rounded-full border px-3 py-1 text-[11px] font-medium transition ${
                  active
                    ? "border-[#55D9ED] bg-[#55D9ED]/20 text-white"
                    : "border-white/12 bg-white/5 text-[#A7B0C5] hover:border-[#B9A0FF]/40 hover:text-white"
                }`}
              >
                {active ? "✓ " : "+ "}
                {sk}
              </button>
            );
          })}
        </div>

        {simLoading && <div className="text-xs text-[#A7B0C5]">Recalculating simulation…</div>}

        {simResult && !simLoading && (
          <div className="space-y-4 rounded-2xl border border-white/10 bg-[#0B1222]/70 p-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <div className="text-[11px] text-[#A7B0C5]">
                  Simulated Readiness ({simResult.target_role})
                </div>
                <div className="flex items-baseline gap-2 font-mono">
                  <span className="text-lg text-[#A7B0C5]">{simResult.baseline_readiness}</span>
                  <span className="text-[#7B88A6]">→</span>
                  <span className="text-2xl font-extrabold text-[#55D9ED]">{simResult.simulated_readiness}</span>
                  <Badge tone={simResult.readiness_delta > 0 ? "green" : "slate"}>
                    {simResult.readiness_delta >= 0 ? `+${simResult.readiness_delta}` : simResult.readiness_delta} pts
                  </Badge>
                </div>
              </div>
              <div className="text-[11px] text-[#A7B0C5] max-w-sm">
                {simResult.score_label}
              </div>
            </div>

            <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
              {simResult.careers.slice(0, 4).map((c) => (
                <div key={c.role_id} className="rounded-xl border border-white/10 bg-white/5 p-3 space-y-1">
                  <div className="flex items-center justify-between gap-1">
                    <span className="text-[10px] font-mono text-[#A7B0C5]">
                      Rank #{c.simulated_rank}
                    </span>
                    {c.rank_change > 0 && (
                      <span className="inline-flex items-center text-[10px] font-semibold text-emerald-300">
                        <ArrowUp className="h-2.5 w-2.5" />+{c.rank_change}
                      </span>
                    )}
                    {c.rank_change < 0 && (
                      <span className="inline-flex items-center text-[10px] font-semibold text-rose-300">
                        <ArrowDown className="h-2.5 w-2.5" />{c.rank_change}
                      </span>
                    )}
                  </div>
                  <div className="text-xs font-bold text-[#F5F7FF] truncate">{c.title}</div>
                  <div className="flex items-center gap-1.5 font-mono text-xs">
                    <span className="text-[#A7B0C5]">{c.baseline_score}%</span>
                    <span className="text-[#7B88A6]">→</span>
                    <span className="font-bold text-[#55D9ED]">{c.simulated_score}%</span>
                    {c.delta > 0 && <span className="text-[10px] text-emerald-300">(+{c.delta})</span>}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </GlassCard>

      {/* Honest ML Evaluation Panel */}
      {mlMeta && (
        <GlassCard className="border-[#55D9ED]/25">
          <div className="mb-3 flex flex-wrap items-center gap-2">
            <Cpu className="h-4 w-4 text-[#55D9ED]" />
            <h3 className="text-sm font-bold text-[#F5F7FF]">ML Model Card &amp; Transparent Evaluation</h3>
            <Badge tone="cyan">scikit-learn {mlMeta.sklearn_version}</Badge>
          </div>
          <p className="text-xs text-[#A7B0C5]">{mlMeta.algorithm}</p>
          <div className="mt-4 grid gap-3 sm:grid-cols-4">
            <div className="rounded-xl border border-white/10 bg-[#0B1222]/60 p-3">
              <div className="text-[11px] text-[#A7B0C5]">Recall@1 (taxonomy)</div>
              <div className="font-mono text-lg font-bold text-[#F5F7FF]">{(mlMeta.evaluation.recall_at_1 * 100).toFixed(1)}%</div>
            </div>
            <div className="rounded-xl border border-white/10 bg-[#0B1222]/60 p-3">
              <div className="text-[11px] text-[#A7B0C5]">Recall@3 (taxonomy)</div>
              <div className="font-mono text-lg font-bold text-[#55D9ED]">{(mlMeta.evaluation.recall_at_3 * 100).toFixed(1)}%</div>
            </div>
            <div className="rounded-xl border border-white/10 bg-[#0B1222]/60 p-3">
              <div className="text-[11px] text-[#A7B0C5]">MRR</div>
              <div className="font-mono text-lg font-bold text-[#B9A0FF]">{mlMeta.evaluation.mrr.toFixed(3)}</div>
            </div>
            <div className="rounded-xl border border-white/10 bg-[#0B1222]/60 p-3">
              <div className="text-[11px] text-[#A7B0C5]">Vocabulary / Docs</div>
              <div className="font-mono text-lg font-bold text-[#F5F7FF]">{mlMeta.vocabulary_size} / {mlMeta.corpus_documents}</div>
            </div>
          </div>
          <div className="mt-3 flex items-start gap-2 rounded-xl border border-white/10 bg-white/5 p-3 text-[11px] text-[#A7B0C5]">
            <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#55D9ED]" />
            <span>{mlMeta.evaluation.disclaimer}</span>
          </div>
        </GlassCard>
      )}
    </div>
  );
}
