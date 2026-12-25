import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import {
  Sparkles,
  CalendarClock,
  Bell,
  ArrowUpRight,
  Briefcase,
  Trophy,
  GraduationCap,
  Code2,
  Cpu,
  CheckCircle2,
} from "lucide-react";
import { apiRequest } from "../../lib/api";
import { MilestoneGlobe } from "../../components/globe/MilestoneGlobe";
import { Badge, GlassCard, ProgressRing, SourceBadge } from "../../components/ui/Shared";
import type { CareerRecommendation, LlmStatus, OpportunityItem, ReadinessInfo } from "../../types";

interface DashboardData {
  student: {
    full_name: string;
    degree: string | null;
    department: string | null;
    college: string | null;
    current_year: number | null;
    cgpa: number | null;
    cgpa_scale: number;
    academic_progress_pct: number;
    target_role: string;
  };
  ai_status: LlmStatus;
  readiness: ReadinessInfo;
  top_careers: CareerRecommendation[];
  highlights: {
    internships: OpportunityItem[];
    hackathons: OpportunityItem[];
    scholarships: OpportunityItem[];
    jobs: OpportunityItem[];
    research: OpportunityItem[];
  };
  counts: {
    skills: number;
    projects: number;
    certificates: number;
    applications: number;
    saved: number;
    unread_notifications: number;
  };
  upcoming_deadlines: {
    id: number;
    title: string;
    organization: string;
    category: string;
    deadline: string | null;
    deadline_note: string | null;
  }[];
  recent_notifications: {
    id: number;
    category: string;
    title: string;
    severity: string;
    is_read: boolean;
    created_at: string | null;
  }[];
}

export function DashboardPage({ onOpenAssistant }: { onOpenAssistant: () => void }) {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiRequest<DashboardData>("/dashboard")
      .then(setData)
      .catch((e) => setError(e?.message || "Failed to load dashboard."))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="grid gap-6 xl:grid-cols-12">
          <div className="glass-card h-[380px] animate-pulse rounded-3xl xl:col-span-8" />
          <div className="glass-card h-[380px] animate-pulse rounded-3xl xl:col-span-4" />
        </div>
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          {[1, 2, 3, 4].map((k) => (
            <div key={k} className="glass-card h-48 animate-pulse rounded-2xl" />
          ))}
        </div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <GlassCard className="border-rose-500/30">
        <p className="text-sm text-rose-200">{error || "Unable to load dashboard data."}</p>
      </GlassCard>
    );
  }

  const firstName = data.student.full_name.split(" ")[0];
  const sections = [
    {
      title: "Internships",
      icon: Briefcase,
      accent: "#55D9ED",
      to: "/opportunities?category=internship",
      items: data.highlights.internships,
    },
    {
      title: "Hackathons",
      icon: Trophy,
      accent: "#B9A0FF",
      to: "/opportunities?category=hackathon",
      items: data.highlights.hackathons,
    },
    {
      title: "Scholarships",
      icon: GraduationCap,
      accent: "#956BFF",
      to: "/opportunities?category=scholarship",
      items: data.highlights.scholarships,
    },
    {
      title: "Jobs & Careers",
      icon: Code2,
      accent: "#55D9ED",
      to: "/opportunities?category=job",
      items: data.highlights.jobs,
    },
  ];

  return (
    <div className="space-y-6">
      {/* Main Hero + Right Panels */}
      <div className="grid gap-6 xl:grid-cols-12">
        {/* Hero with REAL 3D Globe on Left */}
        <motion.section
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          className="glass-card relative overflow-hidden rounded-3xl p-5 sm:p-7 xl:col-span-8"
        >
          <div className="pointer-events-none absolute -left-24 -top-24 h-72 w-72 rounded-full bg-[#55D9ED]/12 blur-3xl" />
          <div className="pointer-events-none absolute -bottom-24 right-0 h-72 w-72 rounded-full bg-[#956BFF]/16 blur-3xl" />

          <div className="relative grid items-center gap-4 md:grid-cols-12">
            {/* Animated 3D Globe */}
            <div className="md:col-span-6 lg:col-span-7">
              <MilestoneGlobe />
            </div>

            {/* Welcome & AI Career Navigator Status */}
            <div className="space-y-4 md:col-span-6 lg:col-span-5">
              <Badge tone={data.ai_status.configured ? "green" : "cyan"}>
                <Cpu className="h-3 w-3" />
                {data.ai_status.configured
                  ? `AI Navigator Live (${data.ai_status.provider})`
                  : "Navigator · Local Structured Mode"}
              </Badge>

              <div>
                <p className="text-xs font-medium uppercase tracking-widest text-[#55D9ED]">
                  Every Step. A New Possibility.
                </p>
                <h1 className="mt-1.5 text-2xl font-extrabold leading-tight text-[#F5F7FF] sm:text-3xl">
                  Welcome back, <span className="text-gradient">{firstName}</span>
                </h1>
                <p className="mt-2 text-xs leading-relaxed text-[#A7B0C5]">
                  {data.student.degree || "Add your degree"}
                  {data.student.department ? ` · ${data.student.department}` : ""}
                  {data.student.current_year ? ` · Year ${data.student.current_year}` : ""}
                  <br />
                  Target Path: <span className="font-semibold text-[#F5F7FF]">{data.student.target_role}</span>
                </p>
              </div>

              <div className="flex items-center gap-3 rounded-2xl border border-white/10 bg-[#0B1222]/60 p-3">
                <ProgressRing
                  value={data.readiness.overall_score}
                  size={62}
                  stroke={6}
                  color="#55D9ED"
                  label={`${Math.round(data.readiness.overall_score)}`}
                  sublabel="/100"
                />
                <div>
                  <div className="text-xs font-semibold text-[#F5F7FF]">{data.readiness.tier}</div>
                  <div className="text-[11px] text-[#A7B0C5]">Rule-based Readiness Score</div>
                  <Link to="/careers" className="mt-0.5 inline-flex items-center gap-1 text-[11px] font-medium text-[#55D9ED] hover:underline">
                    View breakdown <ArrowUpRight className="h-3 w-3" />
                  </Link>
                </div>
              </div>

              <div className="flex flex-wrap gap-2.5 pt-1">
                <button onClick={onOpenAssistant} className="btn-primary">
                  <Sparkles className="h-4 w-4" /> Ask AI Assistant
                </button>
                <Link to="/skills" className="btn-secondary">
                  Skill Gap Analysis
                </Link>
              </div>
            </div>
          </div>
        </motion.section>

        {/* Right-Side Panels: Academic Progress, CGPA, Deadlines, Notifications */}
        <div className="grid gap-4 sm:grid-cols-2 xl:col-span-4 xl:grid-cols-1">
          <div className="grid grid-cols-2 gap-4">
            <GlassCard className="flex flex-col items-center justify-center text-center p-4">
              <ProgressRing
                value={data.student.academic_progress_pct || 0}
                size={74}
                stroke={6}
                color="#956BFF"
              />
              <div className="mt-2 text-xs font-semibold text-[#F5F7FF]">Academic Progress</div>
              <div className="text-[10px] text-[#A7B0C5]">
                {data.counts.skills} skills · {data.counts.projects} projects
              </div>
            </GlassCard>

            <GlassCard className="flex flex-col items-center justify-center text-center p-4">
              <div className="font-mono text-3xl font-extrabold text-gradient">
                {data.student.cgpa !== null ? data.student.cgpa.toFixed(2) : "—"}
              </div>
              <div className="mt-1 text-[11px] text-[#A7B0C5]">
                CGPA / {data.student.cgpa_scale.toFixed(1)}
              </div>
              <Link to="/profile" className="mt-2 rounded-full border border-[#55D9ED]/30 bg-[#55D9ED]/10 px-2.5 py-0.5 text-[10px] font-medium text-[#7BE4F4] hover:bg-[#55D9ED]/20">
                {data.student.cgpa !== null ? "Update" : "Add CGPA"}
              </Link>
            </GlassCard>
          </div>

          <GlassCard className="p-4">
            <div className="mb-3 flex items-center justify-between">
              <h3 className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-[#F5F7FF]">
                <CalendarClock className="h-3.5 w-3.5 text-[#55D9ED]" /> Upcoming Deadlines
              </h3>
              <Link to="/tracker" className="text-[11px] text-[#55D9ED] hover:underline">
                Tracker
              </Link>
            </div>
            <div className="space-y-2.5">
              {data.upcoming_deadlines.slice(0, 3).map((d) => (
                <div key={d.id} className="rounded-xl border border-white/8 bg-[#0B1222]/55 px-3 py-2">
                  <div className="flex items-center justify-between gap-2">
                    <span className="truncate text-xs font-semibold text-[#F5F7FF]">{d.title}</span>
                    <Badge tone="lavender" className="shrink-0 text-[9px] px-1.5">
                      {d.category}
                    </Badge>
                  </div>
                  <p className="mt-0.5 truncate text-[11px] text-[#A7B0C5]">
                    {d.deadline ? `Closes: ${d.deadline}` : d.deadline_note}
                  </p>
                </div>
              ))}
            </div>
          </GlassCard>

          <GlassCard className="p-4">
            <div className="mb-3 flex items-center justify-between">
              <h3 className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-[#F5F7FF]">
                <Bell className="h-3.5 w-3.5 text-[#B9A0FF]" /> Notifications
              </h3>
              <Link to="/notifications" className="text-[11px] text-[#B9A0FF] hover:underline">
                {data.counts.unread_notifications} unread
              </Link>
            </div>
            {data.recent_notifications.length === 0 ? (
              <p className="text-xs text-[#A7B0C5]">
                You&apos;re all caught up. Automation alerts and weekly reports will appear here.
              </p>
            ) : (
              <div className="space-y-2">
                {data.recent_notifications.slice(0, 3).map((n) => (
                  <div key={n.id} className="flex items-start gap-2 text-xs">
                    <CheckCircle2 className={`mt-0.5 h-3.5 w-3.5 shrink-0 ${n.is_read ? "text-[#54627E]" : "text-[#55D9ED]"}`} />
                    <span className="truncate text-[#D9DFEF]">{n.title}</span>
                  </div>
                ))}
              </div>
            )}
          </GlassCard>
        </div>
      </div>

      {/* Bottom Opportunity Cards: Internships, Hackathons, Scholarships, Jobs & Careers */}
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {sections.map((sec) => {
          const Icon = sec.icon;
          return (
            <GlassCard key={sec.title} hover className="flex flex-col justify-between p-5">
              <div>
                <div className="mb-4 flex items-center justify-between">
                  <div className="flex items-center gap-2.5">
                    <div
                      className="flex h-9 w-9 items-center justify-center rounded-xl border border-white/10"
                      style={{ background: `${sec.accent}20`, color: sec.accent }}
                    >
                      <Icon className="h-4 w-4" />
                    </div>
                    <h2 className="text-sm font-bold text-[#F5F7FF]">{sec.title}</h2>
                  </div>
                  <Link to={sec.to} className="text-xs font-medium text-[#55D9ED] hover:underline">
                    View all
                  </Link>
                </div>

                <div className="space-y-3">
                  {sec.items.length === 0 ? (
                    <p className="text-xs text-[#A7B0C5]">No active items yet.</p>
                  ) : (
                    sec.items.slice(0, 2).map((item) => (
                      <a
                        key={item.id}
                        href={item.official_url}
                        target="_blank"
                        rel="noreferrer"
                        className="block rounded-xl border border-white/8 bg-[#0B1222]/60 p-3 transition hover:border-[#55D9ED]/35"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div className="min-w-0">
                            <p className="truncate text-xs font-semibold text-[#F5F7FF]">{item.title}</p>
                            <p className="truncate text-[11px] text-[#A7B0C5]">{item.organization}</p>
                          </div>
                          {item.match && (
                            <span className="shrink-0 rounded-md bg-[#55D9ED]/14 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-[#7BE4F4]">
                              {Math.round(item.match.match_score)}%
                            </span>
                          )}
                        </div>
                        <div className="mt-2 flex flex-wrap items-center gap-1.5">
                          <SourceBadge sourceType={item.source_type} sourceName={item.source_name.split(" ")[0]} />
                        </div>
                      </a>
                    ))
                  )}
                </div>
              </div>
            </GlassCard>
          );
        })}
      </div>

      {/* Quick Recommended Career Paths Strip */}
      <GlassCard className="p-5">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h2 className="text-sm font-bold text-[#F5F7FF]">Top Recommended Career Paths (Explainable ML)</h2>
            <p className="text-xs text-[#A7B0C5]">Ranked using TF-IDF cosine similarity, skill coverage, interests & degree fit.</p>
          </div>
          <Link to="/careers" className="btn-secondary text-xs">
            Explore All Paths <ArrowUpRight className="h-3.5 w-3.5" />
          </Link>
        </div>
        <div className="grid gap-4 md:grid-cols-3">
          {data.top_careers.map((rec) => (
            <div key={rec.role_id} className="rounded-2xl border border-white/10 bg-[#0B1222]/60 p-4">
              <div className="flex items-center justify-between gap-2">
                <h3 className="text-sm font-bold text-[#F5F7FF]">{rec.title}</h3>
                <Badge tone="cyan" className="font-mono">
                  {rec.match_score}%
                </Badge>
              </div>
              <p className="mt-2 text-xs leading-relaxed text-[#A7B0C5]">{rec.why_recommended}</p>
              {rec.missing_skills.length > 0 && (
                <div className="mt-3 flex flex-wrap gap-1">
                  {rec.missing_skills.slice(0, 3).map((sk) => (
                    <Badge key={sk} tone="amber" className="text-[10px]">
                      Gap: {sk}
                    </Badge>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      </GlassCard>
    </div>
  );
}
