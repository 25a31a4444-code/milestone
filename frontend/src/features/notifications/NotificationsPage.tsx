import { useEffect, useState } from "react";
import { Bell, CheckCheck, Play, Activity } from "lucide-react";
import { apiRequest } from "../../lib/api";
import { Badge, EmptyState, GlassCard } from "../../components/ui/Shared";
import type { NotificationItem } from "../../types";

interface Prefs {
  deadline_alerts: boolean;
  opportunity_alerts: boolean;
  weekly_reports: boolean;
  roadmap_reminders: boolean;
  deadline_window_days: number;
  min_match_score: number;
}

interface AutomationLog {
  id: number;
  job_name: string;
  trigger: string;
  status: string;
  items_processed: number;
  notifications_created: number;
  details: string;
  started_at: string | null;
}

export function NotificationsPage() {
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [unread, setUnread] = useState(0);
  const [prefs, setPrefs] = useState<Prefs | null>(null);
  const [logs, setLogs] = useState<AutomationLog[]>([]);
  const [schedRunning, setSchedRunning] = useState(false);
  const [runningJob, setRunningJob] = useState<string | null>(null);

  const load = async () => {
    const [n, p, l, st] = await Promise.all([
      apiRequest<{ unread_count: number; items: NotificationItem[] }>("/notifications"),
      apiRequest<Prefs>("/notifications/preferences"),
      apiRequest<AutomationLog[]>("/automation/logs"),
      apiRequest<{ running: boolean }>("/automation/status"),
    ]);
    setItems(n.items);
    setUnread(n.unread_count);
    setPrefs(p);
    setLogs(l);
    setSchedRunning(st.running);
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  const markRead = async (id: number) => {
    await apiRequest(`/notifications/${id}/read`, { method: "POST" });
    await load();
  };

  const markAllRead = async () => {
    await apiRequest("/notifications/read-all", { method: "POST" });
    await load();
  };

  const togglePref = async (key: keyof Prefs) => {
    if (!prefs) return;
    const updated = await apiRequest<Prefs>("/notifications/preferences", {
      method: "PUT",
      body: JSON.stringify({ [key]: !prefs[key] }),
    });
    setPrefs(updated);
  };

  const triggerJob = async (jobName: string) => {
    setRunningJob(jobName);
    try {
      await apiRequest(`/automation/run/${jobName}`, { method: "POST" });
      await load();
    } finally {
      setRunningJob(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-[#F5F7FF]">Notification Centre & Automation</h1>
          <p className="text-sm text-[#A7B0C5]">
            Deadline alerts, opportunity matches, weekly progress reports, and live APScheduler execution logs.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Badge tone={schedRunning ? "green" : "amber"}>
            <Activity className="h-3 w-3" />
            Scheduler: {schedRunning ? "Running" : "Paused"}
          </Badge>
          {unread > 0 && (
            <button onClick={markAllRead} className="btn-secondary text-xs">
              <CheckCheck className="h-3.5 w-3.5" /> Mark all read ({unread})
            </button>
          )}
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="lg:col-span-7 space-y-3">
          <h2 className="text-sm font-bold text-[#F5F7FF] flex items-center gap-2">
            <Bell className="h-4 w-4 text-[#55D9ED]" /> Alerts & Reports
          </h2>
          {items.length === 0 ? (
            <EmptyState
              title="No notifications yet"
              description="Run an automation check on the right or save opportunities with deadlines to receive alerts."
            />
          ) : (
            items.map((n) => (
              <GlassCard
                key={n.id}
                className={`p-4 ${n.is_read ? "opacity-70" : "border-[#55D9ED]/30"}`}
              >
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2 mb-1">
                      <Badge tone={n.severity === "warning" ? "amber" : n.severity === "success" ? "green" : "violet"}>
                        {n.category.replace("_", " ")}
                      </Badge>
                      {!n.is_read && <Badge tone="cyan">Unread</Badge>}
                    </div>
                    <h3 className="text-sm font-semibold text-[#F5F7FF]">{n.title}</h3>
                    <p className="mt-1 text-xs text-[#A7B0C5]">{n.body}</p>
                  </div>
                  {!n.is_read && (
                    <button onClick={() => markRead(n.id)} className="btn-secondary px-2.5 py-1 text-[11px]">
                      Mark read
                    </button>
                  )}
                </div>
              </GlassCard>
            ))
          )}
        </div>

        <div className="lg:col-span-5 space-y-5">
          {prefs && (
            <GlassCard className="space-y-3">
              <h2 className="text-sm font-bold text-[#F5F7FF]">Notification Preferences</h2>
              {(
                [
                  ["deadline_alerts", "Deadline monitoring alerts"],
                  ["opportunity_alerts", "New matching opportunity alerts"],
                  ["weekly_reports", "Weekly progress summary reports"],
                  ["roadmap_reminders", "Skill roadmap reminders"],
                ] as const
              ).map(([key, label]) => (
                <label key={key} className="flex items-center justify-between rounded-xl border border-white/8 bg-[#0B1222]/60 px-3.5 py-2.5 text-xs cursor-pointer">
                  <span className="text-[#E5E9F5]">{label}</span>
                  <input
                    type="checkbox"
                    checked={Boolean(prefs[key])}
                    onChange={() => togglePref(key)}
                    className="h-4 w-4 accent-[#956BFF]"
                  />
                </label>
              ))}
            </GlassCard>
          )}

          <GlassCard className="space-y-3">
            <h2 className="text-sm font-bold text-[#F5F7FF]">Run Automation Now</h2>
            <div className="grid gap-2">
              {[
                { id: "deadline_monitor", label: "Scan Tracked Deadlines" },
                { id: "opportunity_alerts", label: "Check High-Match Opportunities" },
                { id: "weekly_progress_report", label: "Generate Weekly Report" },
              ].map((job) => (
                <button
                  key={job.id}
                  onClick={() => triggerJob(job.id)}
                  disabled={runningJob !== null}
                  className="btn-secondary justify-between text-xs"
                >
                  <span>{job.label}</span>
                  <Play className="h-3.5 w-3.5 text-[#55D9ED]" />
                </button>
              ))}
            </div>
          </GlassCard>

          <GlassCard className="space-y-2.5">
            <h2 className="text-sm font-bold text-[#F5F7FF]">Recent Automation Logs</h2>
            <div className="max-h-64 overflow-y-auto space-y-2">
              {logs.length === 0 ? (
                <p className="text-xs text-[#A7B0C5]">No runs logged yet.</p>
              ) : (
                logs.slice(0, 10).map((l) => (
                  <div key={l.id} className="rounded-xl border border-white/8 bg-[#0B1222]/60 px-3 py-2 text-[11px]">
                    <div className="flex items-center justify-between">
                      <span className="font-mono font-semibold text-[#F5F7FF]">{l.job_name}</span>
                      <Badge tone={l.status === "success" ? "green" : "red"}>{l.status}</Badge>
                    </div>
                    <p className="mt-1 text-[#A7B0C5]">{l.details}</p>
                  </div>
                ))
              )}
            </div>
          </GlassCard>
        </div>
      </div>
    </div>
  );
}
