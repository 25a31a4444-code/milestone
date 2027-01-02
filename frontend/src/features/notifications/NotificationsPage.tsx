import { useEffect, useState } from "react";
import { Bell, CheckCheck, Activity, Mail } from "lucide-react";
import { apiRequest } from "../../lib/api";
import { Badge, EmptyState, GlassCard } from "../../components/ui/Shared";
import type { NotificationItem } from "../../types";

interface Prefs {
  deadline_alerts: boolean;
  email_reminders: boolean;
  opportunity_alerts: boolean;
  weekly_reports: boolean;
  roadmap_reminders: boolean;
  deadline_window_days: number;
  min_match_score: number;
  email_status?: { configured: boolean; provider: string };
}

export function NotificationsPage() {
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [unread, setUnread] = useState(0);
  const [prefs, setPrefs] = useState<Prefs | null>(null);
  const [schedRunning, setSchedRunning] = useState(false);

  const load = async () => {
    const [n, p, st] = await Promise.all([
      apiRequest<{ unread_count: number; items: NotificationItem[] }>("/notifications"),
      apiRequest<Prefs>("/notifications/preferences"),
      apiRequest<{ running: boolean }>("/automation/status"),
    ]);
    setItems(n.items);
    setUnread(n.unread_count);
    setPrefs(p);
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
    if (!prefs || typeof prefs[key] !== "boolean") return;
    const updated = await apiRequest<Prefs>("/notifications/preferences", {
      method: "PUT",
      body: JSON.stringify({ [key]: !prefs[key] }),
    });
    setPrefs(updated);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-[#F5F7FF]">Notification Centre</h1>
          <p className="text-sm text-[#A7B0C5]">
            Deadline alerts (including your personal saved deadlines), opportunity matches, and weekly progress reports.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Badge tone={schedRunning ? "green" : "amber"}>
            <Activity className="h-3 w-3" />
            Scheduled Alerts: {schedRunning ? "Active" : "Paused"}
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
            <Bell className="h-4 w-4 text-[#55D9ED]" /> Alerts &amp; Reports
          </h2>
          {items.length === 0 ? (
            <EmptyState
              title="No notifications yet"
              description="Save opportunities with deadlines (or set your own deadline in the Tracker) to receive automated alerts."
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
                  ["email_reminders", "Email deadline reminders"],
                  ["opportunity_alerts", "New matching opportunity alerts"],
                  ["weekly_reports", "Weekly progress summary reports"],
                  ["roadmap_reminders", "Skill roadmap reminders"],
                ] as const
              ).map(([key, label]) => (
                <label
                  key={key}
                  className="flex items-center justify-between rounded-xl border border-white/8 bg-[#0B1222]/60 px-3.5 py-2.5 text-xs cursor-pointer"
                >
                  <span className="text-[#E5E9F5]">{label}</span>
                  <input
                    type="checkbox"
                    checked={Boolean(prefs[key])}
                    onChange={() => togglePref(key)}
                    className="h-4 w-4 accent-[#956BFF]"
                  />
                </label>
              ))}
              {prefs.email_status && (
                <div className="flex items-center gap-2 rounded-xl border border-white/8 bg-[#0B1222]/40 px-3 py-2 text-[11px] text-[#A7B0C5]">
                  <Mail className="h-3.5 w-3.5 shrink-0 text-[#55D9ED]" />
                  {prefs.email_status.configured
                    ? `Email delivery active via ${prefs.email_status.provider}. Each deadline bucket is emailed at most once.`
                    : "Email delivery is not configured on this server (in-app alerts remain active)."}
                </div>
              )}
            </GlassCard>
          )}
        </div>
      </div>
    </div>
  );
}
