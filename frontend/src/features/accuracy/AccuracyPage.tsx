import { useEffect, useState } from "react";
import { ShieldCheck, RefreshCw, ThumbsUp, ThumbsDown, Info, AlertTriangle } from "lucide-react";
import { apiRequest } from "../../lib/api";
import { Badge, GlassCard } from "../../components/ui/Shared";

export function AccuracyPage() {
  const [dashboard, setDashboard] = useState<any>(null);
  const [evidence, setEvidence] = useState<any[]>([]);
  const [running, setRunning] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  const load = async () => {
    const [d, ev] = await Promise.all([
      apiRequest<any>("/accuracy/dashboard"),
      apiRequest<{ items: any[] }>("/accuracy/evidence"),
    ]);
    setDashboard(d);
    setEvidence(ev.items);
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  const rerun = async () => {
    setRunning(true);
    try {
      const d = await apiRequest<any>("/accuracy/evaluate", { method: "POST" });
      setDashboard(d);
      setNotice("Saved new timestamped model evaluation snapshot.");
      setTimeout(() => setNotice(null), 3500);
    } finally {
      setRunning(false);
    }
  };

  const sendFeedback = async (targetId: string, feedback: "helpful" | "needs_fix") => {
    await apiRequest("/accuracy/feedback", {
      method: "POST",
      body: JSON.stringify({ target_id: targetId, rec_type: "career", feedback }),
    });
    await load();
    setNotice("Feedback recorded for real correction-rate tracking.");
    setTimeout(() => setNotice(null), 3500);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-[#F5F7FF]">AI Accuracy & Validation Engine</h1>
          <p className="text-sm text-[#A7B0C5]">
            Monitor real Precision/Recall/F1 metrics, dataset sizes, evidence provenance, and honest &ldquo;Insufficient data&rdquo; notices.
          </p>
        </div>
        <button onClick={rerun} disabled={running} className="btn-secondary text-xs">
          <RefreshCw className={`h-3.5 w-3.5 ${running ? "animate-spin" : ""}`} />
          {running ? "Evaluating…" : "Run Evaluation Suite"}
        </button>
      </div>

      {notice && (
        <div className="rounded-xl border border-emerald-400/35 bg-emerald-500/12 px-4 py-2.5 text-xs text-emerald-200">
          {notice}
        </div>
      )}

      {dashboard && (
        <div className="flex items-start gap-2 rounded-2xl border border-[#55D9ED]/25 bg-[#55D9ED]/8 px-4 py-3 text-xs text-[#BCEEF7]">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#55D9ED]" />
          <span>
            {dashboard.honesty_policy} <strong>Stored evaluation snapshots:</strong> {dashboard.history_count}
          </span>
        </div>
      )}

      {/* Evaluation Metric Cards */}
      {dashboard && (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {dashboard.latest.map((ev: any) => (
            <GlassCard key={ev.id} className="space-y-3">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h3 className="text-sm font-bold text-[#F5F7FF]">{ev.model_name}</h3>
                  <div className="text-[10px] font-mono text-[#A7B0C5]">
                    {ev.model_version} · n={ev.dataset_size}
                  </div>
                </div>
                <Badge tone={ev.sufficient_data ? "green" : "amber"}>
                  {ev.sufficient_data ? "Measured" : "Insufficient Data"}
                </Badge>
              </div>

              <div className="rounded-xl border border-white/10 bg-[#0B1222]/65 p-3 space-y-1.5 text-xs">
                {Object.entries(ev.metrics || {}).map(([k, v]) => (
                  <div key={k} className="flex items-center justify-between">
                    <span className="text-[#A7B0C5]">{k.replace(/_/g, " ")}</span>
                    <span className="font-mono font-semibold text-[#F5F7FF]">{String(v ?? "—")}</span>
                  </div>
                ))}
              </div>

              <p className="text-[11px] leading-relaxed text-[#A7B0C5]">{ev.methodology}</p>
            </GlassCard>
          ))}
        </div>
      )}

      {/* Recommendation Evidence & Confidence Inspector */}
      <div className="space-y-3">
        <h2 className="flex items-center gap-2 text-base font-bold text-[#F5F7FF]">
          <ShieldCheck className="h-4 w-4 text-[#55D9ED]" /> Recommendation Evidence & Calibration Honesty
        </h2>
        <div className="grid gap-4 md:grid-cols-2">
          {evidence.map((item) => (
            <GlassCard key={item.id} className="space-y-3">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h3 className="text-sm font-bold text-[#F5F7FF]">{item.result_title}</h3>
                  <span className="font-mono text-[10px] text-[#A7B0C5]">{item.model_version}</span>
                </div>
                <Badge tone="cyan" className="font-mono">Score: {item.score}</Badge>
              </div>

              <div className="flex items-start gap-2 rounded-xl border border-amber-400/25 bg-amber-500/8 px-3 py-2 text-[11px] text-amber-100">
                <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-300" />
                <span>{item.confidence_message}</span>
              </div>

              <p className="text-xs text-[#D8DFEE]">{item.evidence?.why_recommended}</p>

              {item.missing_info?.length > 0 && (
                <div className="text-[11px] text-[#A7B0C5]">
                  <strong className="text-[#F5F7FF]">Missing profile data:</strong> {item.missing_info.join(" · ")}
                </div>
              )}

              <div className="flex items-center justify-between border-t border-white/8 pt-2.5">
                <span className="text-[11px] text-[#A7B0C5]">Was this recommendation accurate?</span>
                <div className="flex gap-2">
                  <button
                    onClick={() => sendFeedback(item.target_id, "helpful")}
                    className={`btn-secondary px-2.5 py-1 text-[11px] ${
                      item.user_feedback === "helpful" ? "border-emerald-400/50 text-emerald-300" : ""
                    }`}
                  >
                    <ThumbsUp className="h-3 w-3" /> Helpful
                  </button>
                  <button
                    onClick={() => sendFeedback(item.target_id, "needs_fix")}
                    className={`btn-secondary px-2.5 py-1 text-[11px] ${
                      item.user_feedback === "needs_fix" ? "border-rose-400/50 text-rose-300" : ""
                    }`}
                  >
                    <ThumbsDown className="h-3 w-3" /> Needs Fix
                  </button>
                </div>
              </div>
            </GlassCard>
          ))}
        </div>
      </div>
    </div>
  );
}
