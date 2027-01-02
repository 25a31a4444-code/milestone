import { useEffect, useState } from "react";
import { CalendarClock, ExternalLink, Trash2, X } from "lucide-react";
import { apiRequest } from "../../lib/api";
import { Badge, EmptyState, GlassCard } from "../../components/ui/Shared";
import type { OpportunityItem } from "../../types";

interface TrackedRow {
  id: number;
  opportunity_id: number;
  status: string;
  notes: string | null;
  next_step: string | null;
  user_deadline: string | null;
  applied_at: string | null;
  updated_at: string | null;
  opportunity: OpportunityItem;
}

const STATUSES = ["interested", "saved", "applied", "interview", "selected", "rejected"] as const;

export function TrackerPage() {
  const [rows, setRows] = useState<TrackedRow[]>([]);
  const [counts, setCounts] = useState<Record<string, number>>({});
  const [filter, setFilter] = useState<string>("all");
  const [loading, setLoading] = useState(true);

  const load = async (status = filter) => {
    setLoading(true);
    const qs = status !== "all" ? `?status=${status}` : "";
    const data = await apiRequest<{ items: TrackedRow[]; counts: Record<string, number> }>(`/tracker${qs}`);
    setRows(data.items);
    setCounts(data.counts);
    setLoading(false);
  };

  useEffect(() => {
    load(filter).catch(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filter]);

  const updateRow = async (oppId: number, status: string, notes?: string) => {
    await apiRequest(`/applications/${oppId}`, {
      method: "PUT",
      body: JSON.stringify({ status, notes }),
    });
    await load(filter);
  };

  const updateUserDeadline = async (oppId: number, deadline: string | null) => {
    await apiRequest(`/opportunities/${oppId}/deadline`, {
      method: "PUT",
      body: JSON.stringify({ deadline: deadline || null }),
    });
    await load(filter);
  };

  const removeRow = async (oppId: number) => {
    await apiRequest(`/applications/${oppId}`, { method: "DELETE" });
    await load(filter);
  };

  const toneFor = (st: string) => {
    if (st === "selected") return "green";
    if (st === "interview") return "cyan";
    if (st === "applied") return "violet";
    if (st === "rejected") return "red";
    if (st === "saved") return "lavender";
    return "slate";
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-[#F5F7FF]">Application &amp; Opportunity Tracker</h1>
        <p className="text-sm text-[#A7B0C5]">
          Track every saved internship, job, hackathon, scholarship, and research program — and optionally set your own reminder deadline.
        </p>
      </div>

      {/* Status Counts */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
        {STATUSES.map((s) => (
          <button
            key={s}
            onClick={() => setFilter(filter === s ? "all" : s)}
            className={`glass-card rounded-2xl p-3.5 text-left transition ${
              filter === s ? "border-[#55D9ED]/50 bg-[#55D9ED]/10" : "hover:border-white/25"
            }`}
          >
            <div className="font-mono text-2xl font-bold text-[#F5F7FF]">{counts[s] ?? 0}</div>
            <div className="text-xs capitalize text-[#A7B0C5]">{s}</div>
          </button>
        ))}
      </div>

      {loading ? (
        <div className="glass-card h-56 animate-pulse rounded-2xl" />
      ) : rows.length === 0 ? (
        <EmptyState
          title="No tracked applications in this view"
          description="Save or set an application status on any opportunity from the Discovery page to monitor deadlines and progress here."
        />
      ) : (
        <div className="space-y-3">
          {rows.map((row) => (
            <GlassCard key={row.id} className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
              <div className="min-w-0 flex-1 space-y-1.5">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge tone={toneFor(row.status)} className="capitalize">{row.status}</Badge>
                  <Badge tone="slate" className="capitalize">{row.opportunity.category}</Badge>
                  {row.user_deadline ? (
                    <Badge tone="cyan">My Deadline: {row.user_deadline}</Badge>
                  ) : row.opportunity.deadline ? (
                    <Badge tone="amber">Due {row.opportunity.deadline}</Badge>
                  ) : null}
                </div>
                <h3 className="text-sm font-bold text-[#F5F7FF]">{row.opportunity.title}</h3>
                <p className="text-xs text-[#A7B0C5]">
                  {row.opportunity.organization} · {row.opportunity.location}
                </p>
                {row.notes && <p className="text-xs text-[#CBB8FF]">Note: {row.notes}</p>}
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <div className="flex items-center gap-1 rounded-xl border border-white/10 bg-[#0B1222]/60 px-2 py-1">
                  <CalendarClock className="h-3.5 w-3.5 text-[#55D9ED] shrink-0" />
                  <input
                    type="date"
                    aria-label="Personal deadline reminder"
                    title="Set personal reminder deadline"
                    value={row.user_deadline || ""}
                    onChange={(e) => updateUserDeadline(row.opportunity_id, e.target.value || null)}
                    className="bg-transparent text-[11px] text-[#F5F7FF] focus:outline-none"
                  />
                  {row.user_deadline && (
                    <button
                      type="button"
                      onClick={() => updateUserDeadline(row.opportunity_id, null)}
                      title="Clear personal deadline"
                      aria-label="Clear personal deadline"
                      className="text-[#7B88A6] hover:text-rose-300"
                    >
                      <X className="h-3 w-3" />
                    </button>
                  )}
                </div>

                <select
                  className="input-dark py-1.5 text-xs w-32"
                  value={row.status}
                  onChange={(e) => updateRow(row.opportunity_id, e.target.value, row.notes || undefined)}
                >
                  {STATUSES.map((s) => (
                    <option key={s} value={s}>
                      {s.charAt(0).toUpperCase() + s.slice(1)}
                    </option>
                  ))}
                </select>
                <a
                  href={row.opportunity.official_url}
                  target="_blank"
                  rel="noreferrer"
                  className="btn-secondary px-3 py-1.5 text-xs"
                >
                  Open <ExternalLink className="h-3.5 w-3.5" />
                </a>
                <button
                  onClick={() => removeRow(row.opportunity_id)}
                  className="rounded-lg p-2 text-[#7B88A6] hover:bg-rose-500/15 hover:text-rose-200"
                  title="Remove from tracker"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </GlassCard>
          ))}
        </div>
      )}
    </div>
  );
}
