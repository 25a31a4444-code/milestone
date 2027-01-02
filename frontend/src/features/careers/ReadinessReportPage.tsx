import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Printer, ArrowLeft, ExternalLink, Lock } from "lucide-react";
import { apiRequest } from "../../lib/api";
import { Badge, GlassCard } from "../../components/ui/Shared";
import type { ReadinessInfo } from "../../types";

interface ReportPayload {
  generated_at: string;
  private_to_user_id: number;
  student: {
    full_name: string;
    email: string;
    college: string | null;
    degree: string | null;
    department: string | null;
    current_year: number | null;
    cgpa: number | null;
    cgpa_scale: number;
    target_role: string;
    project_count: number;
    certificate_count: number;
    application_count: number;
  };
  skills: string[];
  skill_gap: {
    target_role: string;
    match_estimate_pct: number;
    matching_skills: string[];
    missing_skills: string[];
    bonus_missing: string[];
  };
  readiness: ReadinessInfo;
  top_careers: {
    role_id: string;
    title: string;
    family: string;
    match_score: number;
    matching_skills: string[];
    missing_skills: string[];
  }[];
  next_steps: {
    step: number;
    skill_name: string;
    priority: string;
    resource_title: string;
    resource_url: string;
    estimated_hours: number;
  }[];
  actionable_tips: string[];
  disclaimer: string;
}

export function ReadinessReportPage() {
  const [report, setReport] = useState<ReportPayload | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiRequest<ReportPayload>("/readiness/report")
      .then(setReport)
      .catch((e) => setError(e?.message || "Failed to load readiness report."));
  }, []);

  if (error) {
    return (
      <GlassCard className="border-rose-500/35">
        <p className="text-sm text-rose-200">{error}</p>
      </GlassCard>
    );
  }

  if (!report) {
    return <div className="glass-card h-96 animate-pulse rounded-3xl" />;
  }

  const generatedDate = new Date(report.generated_at).toLocaleDateString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
  });

  return (
    <div className="space-y-4">
      {/* Top Action Bar (hidden in PDF print) */}
      <div className="no-print flex flex-wrap items-center justify-between gap-3">
        <Link to="/careers" className="btn-secondary text-xs">
          <ArrowLeft className="h-3.5 w-3.5" /> Back to Careers
        </Link>
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone="cyan">
            <Lock className="h-3 w-3" /> Private to your account
          </Badge>
          <button
            type="button"
            onClick={() => window.print()}
            className="btn-primary text-xs"
          >
            <Printer className="h-3.5 w-3.5" /> Save as PDF / Print
          </button>
        </div>
      </div>

      {/* Printable One-Page Report Sheet */}
      <article className="print-sheet glass-card rounded-3xl p-5 sm:p-8 space-y-5">
        {/* Header */}
        <header className="flex flex-wrap items-start justify-between gap-4 border-b border-white/10 pb-4">
          <div>
            <div className="text-[11px] font-bold uppercase tracking-[0.16em] text-[#55D9ED]">
              MILESTONE · Career Readiness Report
            </div>
            <h1 className="mt-1 text-2xl font-extrabold text-[#F5F7FF]">{report.student.full_name}</h1>
            <p className="mt-0.5 text-xs text-[#A7B0C5]">
              {report.student.degree || "Degree not set"}
              {report.student.department ? ` · ${report.student.department}` : ""}
              {report.student.current_year ? ` · Year ${report.student.current_year}` : ""}
              {report.student.college ? ` · ${report.student.college}` : ""}
            </p>
            <p className="mt-0.5 text-[11px] text-[#A7B0C5]">
              Target Role: <strong className="text-[#F5F7FF]">{report.student.target_role}</strong>
              {report.student.cgpa !== null ? ` · CGPA: ${report.student.cgpa}/${report.student.cgpa_scale}` : ""}
              {` · Generated: ${generatedDate}`}
            </p>
          </div>

          <div className="print-card rounded-2xl border border-[#956BFF]/35 bg-[#956BFF]/12 px-5 py-3 text-center">
            <div className="font-mono text-3xl font-extrabold text-[#F5F7FF]">
              {report.readiness.overall_score}
              <span className="text-sm font-normal text-[#A7B0C5]">/100</span>
            </div>
            <div className="text-xs font-semibold text-[#CBB8FF]">{report.readiness.tier}</div>
            <div className="text-[10px] text-[#A7B0C5]">Rule-based rubric</div>
          </div>
        </header>

        {/* Readiness Breakdown */}
        <section className="space-y-2">
          <h2 className="text-xs font-bold uppercase tracking-wider text-[#55D9ED]">Readiness Score Breakdown</h2>
          <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-5">
            {report.readiness.breakdown.map((b) => (
              <div key={b.dimension} className="print-card rounded-xl border border-white/10 bg-[#0B1222]/60 p-2.5">
                <div className="text-[10px] font-semibold text-[#A7B0C5]">{b.dimension}</div>
                <div className="mt-0.5 font-mono text-sm font-bold text-[#F5F7FF]">
                  {b.earned} / {b.max}
                </div>
                <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-white/10">
                  <div
                    className="h-full rounded-full bg-[#55D9ED]"
                    style={{ width: `${Math.min(100, (b.earned / b.max) * 100)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* Skills & Gaps */}
        <section className="grid gap-4 md:grid-cols-2">
          <div className="print-card rounded-2xl border border-white/10 bg-[#0B1222]/55 p-4 space-y-2">
            <h2 className="text-xs font-bold uppercase tracking-wider text-emerald-300">
              Current Skills ({report.skills.length})
            </h2>
            <div className="flex flex-wrap gap-1.5">
              {report.skills.length > 0 ? (
                report.skills.map((s) => (
                  <Badge key={s} tone="green" className="text-[10px]">
                    {s}
                  </Badge>
                ))
              ) : (
                <span className="text-xs text-[#A7B0C5]">No skills added yet.</span>
              )}
            </div>
          </div>

          <div className="print-card rounded-2xl border border-white/10 bg-[#0B1222]/55 p-4 space-y-2">
            <div className="flex items-center justify-between gap-2">
              <h2 className="text-xs font-bold uppercase tracking-wider text-amber-200">
                Core Skill Gaps ({report.skill_gap.missing_skills.length})
              </h2>
              <span className="text-[10px] font-mono text-[#A7B0C5]">
                Match est.: {report.skill_gap.match_estimate_pct}%
              </span>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {report.skill_gap.missing_skills.length > 0 ? (
                report.skill_gap.missing_skills.map((s) => (
                  <Badge key={s} tone="amber" className="text-[10px]">
                    {s}
                  </Badge>
                ))
              ) : (
                <span className="text-xs text-emerald-200">All listed core skills matched!</span>
              )}
            </div>
          </div>
        </section>

        {/* Top 3 Careers */}
        <section className="space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-xs font-bold uppercase tracking-wider text-[#B9A0FF]">
              Top 3 Career Match Estimates
            </h2>
            <span className="text-[10px] text-[#7B88A6]">Match estimates, not hiring chances</span>
          </div>
          <div className="grid gap-3 md:grid-cols-3">
            {report.top_careers.map((c, idx) => (
              <div key={c.role_id} className="print-card rounded-xl border border-white/10 bg-[#0B1222]/60 p-3.5 space-y-1.5">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="text-[10px] text-[#A7B0C5]">#{idx + 1} · {c.family}</div>
                    <h3 className="text-sm font-bold text-[#F5F7FF]">{c.title}</h3>
                  </div>
                  <span className="font-mono text-base font-extrabold text-[#55D9ED]">{c.match_score}%</span>
                </div>
                <p className="text-[11px] text-[#A7B0C5]">
                  <strong className="text-emerald-300">Matched:</strong>{" "}
                  {c.matching_skills.length > 0 ? c.matching_skills.slice(0, 4).join(", ") : "None yet"}
                </p>
                <p className="text-[11px] text-[#A7B0C5]">
                  <strong className="text-amber-200">Gaps:</strong>{" "}
                  {c.missing_skills.length > 0 ? c.missing_skills.join(", ") : "None listed"}
                </p>
              </div>
            ))}
          </div>
        </section>

        {/* Recommended Next Steps */}
        <section className="space-y-2">
          <h2 className="text-xs font-bold uppercase tracking-wider text-[#55D9ED]">Prioritized Next Steps</h2>
          <div className="space-y-2">
            {report.next_steps.length > 0 ? (
              report.next_steps.map((step) => (
                <div
                  key={step.skill_name}
                  className="print-card flex flex-wrap items-center justify-between gap-2 rounded-xl border border-white/10 bg-[#0B1222]/55 px-3.5 py-2.5 text-xs"
                >
                  <div>
                    <span className="font-mono font-bold text-[#55D9ED] mr-2">Step {step.step}</span>
                    <strong className="text-[#F5F7FF]">{step.skill_name}</strong>
                    <span className="text-[#A7B0C5]">
                      {" "}— {step.resource_title} (~{step.estimated_hours}h)
                    </span>
                  </div>
                  <a
                    href={step.resource_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 text-[11px] font-medium text-[#7BE4F4] hover:underline"
                  >
                    Official Resource <ExternalLink className="h-3 w-3 no-print" />
                  </a>
                </div>
              ))
            ) : (
              <p className="text-xs text-[#A7B0C5]">Build portfolio projects and apply to target roles to raise readiness further.</p>
            )}
          </div>
          {report.actionable_tips.length > 0 && (
            <ul className="list-disc pl-5 pt-1 text-[11px] text-[#A7B0C5] space-y-0.5">
              {report.actionable_tips.map((tip) => (
                <li key={tip}>{tip}</li>
              ))}
            </ul>
          )}
        </section>

        {/* Honest Disclaimer Footer */}
        <footer className="border-t border-white/10 pt-3 text-[10px] text-[#7B88A6]">
          {report.disclaimer}
        </footer>
      </article>
    </div>
  );
}
