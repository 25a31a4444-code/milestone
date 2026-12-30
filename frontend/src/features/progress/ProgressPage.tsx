import { useEffect, useState } from "react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Cell,
} from "recharts";
import { apiRequest } from "../../lib/api";
import { GlassCard, ProgressRing } from "../../components/ui/Shared";
import type { ReadinessInfo } from "../../types";

interface ProgressData {
  metrics: {
    skills_completed: number;
    courses_completed: number;
    certificates_earned: number;
    projects_completed: number;
    projects_total: number;
    internship_applications: number;
    total_applications: number;
    hackathons_participated: number;
    roadmap_completed: number;
    roadmap_total: number;
    roadmap_pct: number;
  };
  readiness: ReadinessInfo;
  status_breakdown: { status: string; count: number }[];
  career_fit_chart: { role: string; match: number; coverage: number }[];
  readiness_chart: { dimension: string; earned: number; max: number }[];
}

const CHART_COLORS = ["#55D9ED", "#956BFF", "#B9A0FF", "#6B7CFF", "#34D399", "#F59E0B"];

export function ProgressPage() {
  const [data, setData] = useState<ProgressData | null>(null);
  const [learning, setLearning] = useState<any>(null);
  const [analytics, setAnalytics] = useState<any>(null);

  useEffect(() => {
    Promise.all([
      apiRequest<ProgressData>("/progress/summary"),
      apiRequest<any>("/learning/overview"),
      apiRequest<any>("/learning/analytics"),
    ])
      .then(([p, l, a]) => {
        setData(p);
        setLearning(l);
        setAnalytics(a);
      })
      .catch(() => {});
  }, []);

  if (!data) return <div className="glass-card h-80 animate-pulse rounded-3xl" />;

  const kpis = [
    { label: "Skills Tracked", value: data.metrics.skills_completed, color: "#55D9ED" },
    { label: "Courses Completed", value: data.metrics.courses_completed, color: "#956BFF" },
    { label: "Certificates Earned", value: data.metrics.certificates_earned, color: "#B9A0FF" },
    { label: "Projects Completed", value: `${data.metrics.projects_completed}/${data.metrics.projects_total}`, color: "#34D399" },
    { label: "Internship Apps", value: data.metrics.internship_applications, color: "#55D9ED" },
    { label: "Hackathons", value: data.metrics.hackathons_participated, color: "#956BFF" },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-[#F5F7FF]">Student Progress Tracker</h1>
        <p className="text-sm text-[#A7B0C5]">Interactive analytics summarizing your academic growth, roadmap progress, and career readiness.</p>
      </div>

      {/* KPI Row */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
        {kpis.map((k) => (
          <GlassCard key={k.label} className="p-4 text-center">
            <div className="font-mono text-2xl font-extrabold" style={{ color: k.color }}>
              {k.value}
            </div>
            <div className="mt-1 text-[11px] text-[#A7B0C5]">{k.label}</div>
          </GlassCard>
        ))}
      </div>

      {/* Rings + Readiness */}
      <div className="grid gap-6 lg:grid-cols-2">
        <GlassCard className="flex items-center justify-around gap-4 py-7">
          <div className="text-center">
            <ProgressRing value={data.readiness.overall_score} size={118} stroke={10} color="#55D9ED" label={`${data.readiness.overall_score}`} sublabel="Readiness" />
            <div className="mt-2 text-xs font-semibold text-[#F5F7FF]">{data.readiness.tier}</div>
          </div>
          <div className="text-center">
            <ProgressRing value={data.metrics.roadmap_pct} size={118} stroke={10} color="#956BFF" label={`${data.metrics.roadmap_pct}%`} sublabel="Roadmap" />
            <div className="mt-2 text-xs font-semibold text-[#F5F7FF]">
              {data.metrics.roadmap_completed}/{data.metrics.roadmap_total} steps done
            </div>
          </div>
        </GlassCard>

        <GlassCard>
          <h3 className="mb-3 text-sm font-bold text-[#F5F7FF]">Readiness Points by Dimension</h3>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.readiness_chart} layout="vertical" margin={{ left: 10, right: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                <XAxis type="number" stroke="#7B88A6" fontSize={11} />
                <YAxis type="category" dataKey="dimension" stroke="#A7B0C5" fontSize={11} width={128} />
                <Tooltip
                  contentStyle={{ background: "#0B1222", border: "1px solid rgba(185,160,255,0.3)", borderRadius: 12, fontSize: 12 }}
                />
                <Bar dataKey="earned" fill="#55D9ED" radius={[0, 6, 6, 0]} name="Earned" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </GlassCard>
      </div>

      {/* Career Fit & Applications */}
      <div className="grid gap-6 lg:grid-cols-2">
        <GlassCard>
          <h3 className="mb-3 text-sm font-bold text-[#F5F7FF]">Top Career Fit Scores (%)</h3>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.career_fit_chart}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                <XAxis dataKey="role" stroke="#A7B0C5" fontSize={10} interval={0} angle={-12} textAnchor="end" height={45} />
                <YAxis stroke="#7B88A6" fontSize={11} domain={[0, 100]} />
                <Tooltip
                  contentStyle={{ background: "#0B1222", border: "1px solid rgba(185,160,255,0.3)", borderRadius: 12, fontSize: 12 }}
                />
                <Bar dataKey="match" radius={[6, 6, 0, 0]} name="Hybrid Match %">
                  {data.career_fit_chart.map((_, i) => (
                    <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </GlassCard>

        <GlassCard>
          <h3 className="mb-3 text-sm font-bold text-[#F5F7FF]">Application Pipeline</h3>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.status_breakdown}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                <XAxis dataKey="status" stroke="#A7B0C5" fontSize={11} />
                <YAxis stroke="#7B88A6" fontSize={11} allowDecimals={false} />
                <Tooltip
                  contentStyle={{ background: "#0B1222", border: "1px solid rgba(185,160,255,0.3)", borderRadius: 12, fontSize: 12 }}
                />
                <Bar dataKey="count" fill="#956BFF" radius={[6, 6, 0, 0]} name="Applications" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </GlassCard>
      </div>

      {/* Real Learning Time & Weekly Analytics */}
      {learning && analytics && (
        <div className="grid gap-6 lg:grid-cols-2">
          <GlassCard>
            <h3 className="mb-3 text-sm font-bold text-[#F5F7FF]">Daily Learning Minutes (Last 7 Days)</h3>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={analytics.daily}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                  <XAxis dataKey="label" stroke="#A7B0C5" fontSize={11} />
                  <YAxis stroke="#7B88A6" fontSize={11} />
                  <Tooltip contentStyle={{ background: "#0B1222", border: "1px solid rgba(185,160,255,0.3)", borderRadius: 12, fontSize: 12 }} />
                  <Bar dataKey="minutes" fill="#55D9ED" radius={[6, 6, 0, 0]} name="Minutes Logged" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </GlassCard>
          <GlassCard className="flex flex-col justify-center gap-3">
            <h3 className="text-sm font-bold text-[#F5F7FF]">Learning Completion & Pace</h3>
            <div className="grid grid-cols-2 gap-3 text-xs">
              <div className="rounded-xl border border-white/10 bg-[#0B1222]/60 p-3">
                <div className="font-mono text-xl font-bold text-[#55D9ED]">{learning.overall_roadmap_completion_pct}%</div>
                <div className="text-[#A7B0C5]">Overall Courses</div>
              </div>
              <div className="rounded-xl border border-white/10 bg-[#0B1222]/60 p-3">
                <div className="font-mono text-xl font-bold text-[#B9A0FF]">{learning.total_learning_hours}h</div>
                <div className="text-[#A7B0C5]">Actual Time Logged</div>
              </div>
              <div className="rounded-xl border border-white/10 bg-[#0B1222]/60 p-3">
                <div className="font-mono text-xl font-bold text-emerald-300">{learning.skills.mastered}</div>
                <div className="text-[#A7B0C5]">Verified Mastered</div>
              </div>
              <div className="rounded-xl border border-white/10 bg-[#0B1222]/60 p-3">
                <div className="font-mono text-xl font-bold text-[#F5F7FF]">{learning.estimates.estimated_hours_remaining}h</div>
                <div className="text-[#A7B0C5]">Est. Remaining</div>
              </div>
            </div>
            <p className="text-[11px] text-[#7B88A6]">{learning.estimates.disclaimer}</p>
          </GlassCard>
        </div>
      )}
    </div>
  );
}
