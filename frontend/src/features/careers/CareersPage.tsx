import { useEffect, useState } from "react";
import { RefreshCw, Cpu, ExternalLink, Info } from "lucide-react";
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

export function CareersPage() {
  const [recs, setRecs] = useState<CareerRecommendation[]>([]);
  const [readiness, setReadiness] = useState<ReadinessInfo | null>(null);
  const [mlMeta, setMlMeta] = useState<MlMeta | null>(null);
  const [retraining, setRetraining] = useState(false);

  const load = async () => {
    const [r, rd, ml] = await Promise.all([
      apiRequest<{ recommendations: CareerRecommendation[] }>("/careers/recommendations?top_k=8"),
      apiRequest<ReadinessInfo>("/readiness"),
      apiRequest<MlMeta>("/ml/status"),
    ]);
    setRecs(r.recommendations);
    setReadiness(rd);
    setMlMeta(ml);
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  const retrain = async () => {
    setRetraining(true);
    try {
      await apiRequest("/ml/retrain", { method: "POST" });
      await load();
    } finally {
      setRetraining(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-[#F5F7FF]">Career Recommendations & Readiness</h1>
          <p className="text-sm text-[#A7B0C5]">
            Explainable career paths pairing scikit-learn TF-IDF similarity with transparent readiness scoring.
          </p>
        </div>
        <button onClick={retrain} disabled={retraining} className="btn-secondary text-xs">
          <RefreshCw className={`h-3.5 w-3.5 ${retraining ? "animate-spin" : ""}`} />
          {retraining ? "Retraining…" : "Retrain TF-IDF Model"}
        </button>
      </div>

      {/* Readiness Breakdown */}
      {readiness && (
        <GlassCard className="grid gap-6 lg:grid-cols-12 items-center">
          <div className="flex flex-col items-center lg:col-span-3">
            <ProgressRing value={readiness.overall_score} size={132} stroke={10} color="#956BFF" label={`${readiness.overall_score}`} sublabel="/ 100" />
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

      {/* Career Cards */}
      <div className="grid gap-4 md:grid-cols-2">
        {recs.map((rec) => (
          <GlassCard key={rec.role_id} hover className="space-y-3">
            <div className="flex items-start justify-between gap-3">
              <div>
                <h3 className="text-base font-bold text-[#F5F7FF]">{rec.title}</h3>
                <p className="text-xs text-[#A7B0C5]">{rec.family}</p>
              </div>
              <div className="text-right">
                <div className="font-mono text-xl font-extrabold text-[#55D9ED]">{rec.match_score}%</div>
                <div className="text-[10px] text-[#A7B0C5]">TF-IDF: {rec.tfidf_similarity}</div>
              </div>
            </div>

            <p className="text-xs leading-relaxed text-[#D8DFEE]">{rec.description}</p>
            <div className="rounded-xl border border-[#956BFF]/25 bg-[#956BFF]/10 px-3 py-2 text-xs text-[#E4DCFF]">
              <strong>Why recommended:</strong> {rec.why_recommended}
            </div>

            <div className="grid gap-2 sm:grid-cols-2">
              <div>
                <div className="mb-1 text-[10px] font-semibold uppercase tracking-wider text-emerald-300">Matched Skills</div>
                <div className="flex flex-wrap gap-1">
                  {rec.matching_skills.length > 0 ? rec.matching_skills.map((s) => <Badge key={s} tone="green">{s}</Badge>) : <span className="text-[11px] text-[#A7B0C5]">None yet</span>}
                </div>
              </div>
              <div>
                <div className="mb-1 text-[10px] font-semibold uppercase tracking-wider text-amber-200">Missing Skills</div>
                <div className="flex flex-wrap gap-1">
                  {rec.missing_skills.slice(0, 4).map((s) => <Badge key={s} tone="amber">{s}</Badge>)}
                </div>
              </div>
            </div>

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
        ))}
      </div>

      {/* Honest ML Evaluation Panel */}
      {mlMeta && (
        <GlassCard className="border-[#55D9ED]/25">
          <div className="mb-3 flex flex-wrap items-center gap-2">
            <Cpu className="h-4 w-4 text-[#55D9ED]" />
            <h3 className="text-sm font-bold text-[#F5F7FF]">ML Model Card & Transparent Evaluation</h3>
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
