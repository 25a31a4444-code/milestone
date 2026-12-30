import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  Search,
  Bookmark,
  BookmarkCheck,
  ExternalLink,
  RefreshCw,
  ShieldCheck,
  Calendar,
  MapPin,
  ChevronDown,
  ChevronUp,
  Building2,
  Globe2,
  Clock,
  CalendarClock,
  X,
} from "lucide-react";
import { apiRequest } from "../../lib/api";
import { Badge, EmptyState, GlassCard, SourceBadge } from "../../components/ui/Shared";
import type { OpportunityItem } from "../../types";

const CATEGORIES = [
  { key: "all", label: "All Opportunities" },
  { key: "internship", label: "Internships" },
  { key: "job", label: "Jobs" },
  { key: "hackathon", label: "Hackathons" },
  { key: "scholarship", label: "Scholarships" },
  { key: "research", label: "Research" },
  { key: "fellowship", label: "Fellowships" },
];

const MODE_CHIPS = [
  { key: "all", label: "All Modes" },
  { key: "offline", label: "Offline / In-Person" },
  { key: "online", label: "Online" },
  { key: "hybrid", label: "Hybrid" },
  { key: "remote", label: "Remote" },
];

const EVENT_STATUS_CHIPS = [
  { key: "ALL", label: "All Statuses" },
  { key: "UPCOMING", label: "Upcoming" },
  { key: "ONGOING", label: "Ongoing" },
  { key: "REGISTRATION_CLOSED", label: "Reg Closed" },
  { key: "POSTPONED", label: "Postponed" },
  { key: "COMPLETED", label: "Completed" },
  { key: "CANCELLED", label: "Cancelled" },
];

const eventStatusTone = (st?: string): "green" | "cyan" | "amber" | "red" | "violet" | "slate" => {
  switch ((st || "").toUpperCase()) {
    case "UPCOMING":
      return "cyan";
    case "ONGOING":
      return "green";
    case "REGISTRATION_CLOSED":
      return "amber";
    case "POSTPONED":
      return "violet";
    case "CANCELLED":
      return "red";
    case "COMPLETED":
      return "slate";
    default:
      return "slate";
  }
};

const regStatusLabel = (st?: string): string => {
  switch ((st || "").toUpperCase()) {
    case "OPEN":
      return "Registration Open";
    case "CLOSED":
      return "Registration Closed";
    case "NOT_OPEN":
      return "Registration Opens Soon";
    default:
      return "Not announced";
  }
};

const countdownBadgeStyle = (urgency?: string): string => {
  switch (urgency) {
    case "critical":
      return "border-red-400/50 bg-red-500/15 text-red-200";
    case "high":
      return "border-amber-400/50 bg-amber-500/15 text-amber-200";
    case "medium":
      return "border-[#55D9ED]/45 bg-[#55D9ED]/12 text-[#BCEEF7]";
    case "live":
      return "border-emerald-400/50 bg-emerald-500/15 text-emerald-200";
    case "closed":
      return "border-white/12 bg-white/5 text-[#A7B0C5]";
    default:
      return "border-[#956BFF]/35 bg-[#956BFF]/12 text-[#DCD0FF]";
  }
};

const APP_STATUSES = ["interested", "saved", "applied", "interview", "selected", "rejected"];

export function OpportunitiesPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [items, setItems] = useState<OpportunityItem[]>([]);
  const [inPersonItems, setInPersonItems] = useState<OpportunityItem[]>([]);
  const [onlineItems, setOnlineItems] = useState<OpportunityItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [syncMsg, setSyncMsg] = useState<string | null>(null);
  const [expandedId, setExpandedId] = useState<number | null>(null);
  const [datesModalOpp, setDatesModalOpp] = useState<OpportunityItem | null>(null);

  const category = searchParams.get("category") || "all";
  const mode = searchParams.get("mode") || "all";
  const eventStatus = (searchParams.get("event_status") || "ALL").toUpperCase();
  const initialQ = searchParams.get("q") || "";
  const [q, setQ] = useState(initialQ);
  const [locationFilter, setLocationFilter] = useState("");
  const [skillFilter, setSkillFilter] = useState("");
  const [sort, setSort] = useState("match");

  const setMode = (nextMode: string) => {
    const next = new URLSearchParams(searchParams);
    if (nextMode === "all") next.delete("mode");
    else next.set("mode", nextMode);
    setSearchParams(next);
  };

  const setEventStatusFilter = (nextStatus: string) => {
    const next = new URLSearchParams(searchParams);
    if (nextStatus === "ALL") next.delete("event_status");
    else next.set("event_status", nextStatus);
    setSearchParams(next);
  };

  useEffect(() => {
    setQ(searchParams.get("q") || "");
  }, [searchParams]);

  const fetchItems = async () => {
    setLoading(true);
    const params = new URLSearchParams();
    if (category && category !== "all") params.set("category", category);
    if (mode !== "all") params.set("mode", mode);
    if (eventStatus && eventStatus !== "ALL") params.set("event_status", eventStatus);
    if (q.trim()) params.set("q", q.trim());
    if (locationFilter.trim()) params.set("location", locationFilter.trim());
    if (skillFilter.trim()) params.set("skill", skillFilter.trim());
    params.set("sort", sort);
    try {
      const res = await apiRequest<{
        items: OpportunityItem[];
        in_person_items?: OpportunityItem[];
        online_items?: OpportunityItem[];
        total: number;
      }>(`/opportunities?${params.toString()}`);
      setItems(res.items);
      if (res.in_person_items || res.online_items) {
        setInPersonItems(res.in_person_items || []);
        setOnlineItems(res.online_items || []);
      } else {
        setInPersonItems([]);
        setOnlineItems([]);
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchItems().catch(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [category, mode, eventStatus, sort]);

  const syncFeeds = async () => {
    setSyncing(true);
    setSyncMsg(null);
    try {
      const res = await apiRequest<{ inserted: number; notes: string[] }>("/opportunities/sync", { method: "POST" });
      setSyncMsg(`Synced live feeds (${res.inserted} new). ${res.notes.join(" ")}`);
      await fetchItems();
    } catch (e: any) {
      setSyncMsg(e?.message || "Live feed sync unavailable.");
    } finally {
      setSyncing(false);
    }
  };

  const toggleSave = async (opp: OpportunityItem) => {
    if (opp.is_saved) {
      await apiRequest(`/opportunities/${opp.id}/save`, { method: "DELETE" });
    } else {
      await apiRequest(`/opportunities/${opp.id}/save`, { method: "POST" });
    }
    await fetchItems();
  };

  const updateStatus = async (oppId: number, status: string) => {
    await apiRequest(`/applications/${oppId}`, {
      method: "PUT",
      body: JSON.stringify({ status }),
    });
    await fetchItems();
  };

  const eligibilityTone = (status?: string) => {
    if (status === "eligible_likely") return "green";
    if (status === "not_eligible") return "red";
    if (status === "needs_attention") return "amber";
    return "slate";
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-[#F5F7FF]">Opportunity Discovery</h1>
          <p className="text-sm text-[#A7B0C5]">
            Verified official programs & optional live public API feeds with TF-IDF skill matching and honest eligibility checks.
          </p>
        </div>
        <button onClick={syncFeeds} disabled={syncing} className="btn-secondary text-xs">
          <RefreshCw className={`h-3.5 w-3.5 ${syncing ? "animate-spin" : ""}`} />
          {syncing ? "Syncing Live Feeds…" : "Sync Live Public Feeds"}
        </button>
      </div>

      {syncMsg && (
        <div className="rounded-xl border border-[#55D9ED]/30 bg-[#55D9ED]/10 px-4 py-2.5 text-xs text-[#BCEEF7]">
          {syncMsg}
        </div>
      )}

      {/* Category Pills */}
      <div className="flex flex-wrap gap-2">
        {CATEGORIES.map((c) => {
          const active = category === c.key;
          return (
            <button
              key={c.key}
              onClick={() => {
                const next = new URLSearchParams(searchParams);
                next.set("category", c.key);
                setSearchParams(next);
              }}
              className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition ${
                active
                  ? "bg-gradient-to-r from-[#956BFF] to-[#55D9ED] text-white shadow-glow"
                  : "border border-white/12 bg-white/5 text-[#A7B0C5] hover:text-white"
              }`}
            >
              {c.label}
            </button>
          );
        })}
      </div>

      {/* Quick Mode Filter Chips (makes Offline / In-Person hackathons 1 click away) */}
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-[11px] font-medium uppercase tracking-wider text-[#7B88A6]">Mode:</span>
        {MODE_CHIPS.map((m) => {
          const active = mode === m.key;
          return (
            <button
              key={m.key}
              type="button"
              onClick={() => setMode(m.key)}
              className={`rounded-full px-3 py-1 text-[11px] font-medium transition ${
                active
                  ? "border border-[#55D9ED]/60 bg-[#55D9ED]/18 text-[#E8FBFF]"
                  : "border border-white/10 bg-[#0B1222]/60 text-[#A7B0C5] hover:border-[#55D9ED]/30 hover:text-white"
              }`}
            >
              {m.label}
            </button>
          );
        })}
      </div>

      {/* Hackathon Lifecycle Status Filter Chips */}
      {category === "hackathon" && (
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-[11px] font-medium uppercase tracking-wider text-[#7B88A6]">Status:</span>
          {EVENT_STATUS_CHIPS.map((st) => {
            const active = eventStatus === st.key;
            return (
              <button
                key={st.key}
                type="button"
                onClick={() => setEventStatusFilter(st.key)}
                className={`rounded-full px-3 py-1 text-[11px] font-medium transition ${
                  active
                    ? "border border-[#956BFF]/65 bg-[#956BFF]/22 text-white"
                    : "border border-white/10 bg-[#0B1222]/60 text-[#A7B0C5] hover:border-[#956BFF]/35 hover:text-white"
                }`}
              >
                {st.label}
              </button>
            );
          })}
        </div>
      )}

      {/* Filter Bar */}
      <GlassCard className="p-4">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            fetchItems();
          }}
          className="grid gap-3 md:grid-cols-12"
        >
          <div className="relative md:col-span-4">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#7B88A6]" />
            <input
              className="input-dark pl-9"
              placeholder="Keyword, company, domain…"
              value={q}
              onChange={(e) => setQ(e.target.value)}
            />
          </div>
          <select className="input-dark md:col-span-2" value={mode} onChange={(e) => setMode(e.target.value)}>
            <option value="all">All Modes</option>
            <option value="remote">Remote</option>
            <option value="online">Online</option>
            <option value="hybrid">Hybrid</option>
            <option value="offline">Offline / In-person</option>
          </select>
          <input
            className="input-dark md:col-span-2"
            placeholder="Location…"
            value={locationFilter}
            onChange={(e) => setLocationFilter(e.target.value)}
          />
          <input
            className="input-dark md:col-span-2"
            placeholder="Skill filter…"
            value={skillFilter}
            onChange={(e) => setSkillFilter(e.target.value)}
          />
          <div className="flex gap-2 md:col-span-2">
            <select className="input-dark flex-1" value={sort} onChange={(e) => setSort(e.target.value)}>
              <option value="match">{category === "hackathon" ? "Geo Priority" : "Best Match"}</option>
              <option value="deadline">Deadline</option>
              <option value="recent">Verified</option>
              <option value="title">A–Z</option>
            </select>
            <button type="submit" className="btn-primary px-3 text-xs">Go</button>
          </div>
        </form>
      </GlassCard>

      {/* Custom Geographic Priority Banner (Hackathons only) */}
      {category === "hackathon" && (
        <div className="rounded-xl border border-[#55D9ED]/25 bg-[#55D9ED]/8 px-4 py-2.5 text-[11px] text-[#BCEEF7] flex flex-wrap items-center gap-x-2 gap-y-1">
          <MapPin className="h-3.5 w-3.5 text-[#55D9ED] shrink-0" />
          <span className="font-semibold text-[#F5F7FF]">Offline Priority Order:</span>
          <span>
            1. Konaseema → 2. Eluru → 3. Krishna → 4. Other AP → 5. Telangana → 6. India → 7. International
          </span>
          <span className="text-[#7B88A6]">· Online hackathons are ranked separately without location penalty.</span>
        </div>
      )}

      {/* Results */}
      {(() => {
        const geoTierTone = (tier?: number): "cyan" | "violet" | "green" | "amber" | "slate" => {
          if (tier === 1) return "cyan";
          if (tier === 2 || tier === 3) return "green";
          if (tier === 4 || tier === 5) return "violet";
          if (tier === 6) return "amber";
          return "slate";
        };

        const renderCard = (opp: OpportunityItem) => {
          const expanded = expandedId === opp.id;
          const isHack = opp.category === "hackathon";
          const isOnlineHack = isHack && opp.mode.toLowerCase() === "online";
          const geoTier = opp.detail?.geo_tier as number | undefined;
          const geoLabel = opp.detail?.geo_label as string | undefined;
          const orgType = opp.detail?.organizer_type as string | undefined;
          const orgVerified = Boolean(opp.detail?.organizer_verified);

          return (
            <GlassCard key={opp.id} hover className="flex flex-col justify-between gap-4">
              <div className="space-y-3">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-1.5 mb-1.5">
                      <Badge tone="violet" className="capitalize">{opp.category}</Badge>
                      <Badge tone="slate" className="capitalize">{opp.mode}</Badge>
                      {isHack && !isOnlineHack && geoTier && geoLabel && (
                        <Badge tone={geoTierTone(geoTier)}>
                          P{geoTier} · {geoLabel}
                        </Badge>
                      )}
                      {isHack && opp.detail?.event_status && (
                        <Badge tone={eventStatusTone(opp.detail.event_status)}>
                          {String(opp.detail.event_status).replace("_", " ")}
                        </Badge>
                      )}
                      {isHack && opp.detail?.registration_status && (
                        <Badge tone={opp.detail.registration_status === "OPEN" ? "green" : opp.detail.registration_status === "CLOSED" ? "red" : "slate"}>
                          {regStatusLabel(opp.detail.registration_status)}
                        </Badge>
                      )}
                      <SourceBadge sourceType={opp.source_type} sourceName={opp.source_name.split(" ")[0]} />
                    </div>
                    <h3 className="text-base font-bold text-[#F5F7FF] leading-snug">{opp.title}</h3>
                    <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-[#A7B0C5]">
                      <span>{opp.organization}</span>
                      {isHack && orgType && (
                        <span
                          className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[10px] font-medium ${
                            orgVerified
                              ? "border-[#55D9ED]/30 bg-[#55D9ED]/10 text-[#BCEEF7]"
                              : "border-amber-400/35 bg-amber-400/10 text-amber-200"
                          }`}
                        >
                          <Building2 className="h-2.5 w-2.5" />
                          {orgType}
                          {orgVerified ? " · Verified" : " · Unverified"}
                        </span>
                      )}
                    </div>
                  </div>
                  {opp.match && (
                    <div className="shrink-0 rounded-xl border border-[#55D9ED]/30 bg-[#55D9ED]/10 px-2.5 py-1.5 text-center">
                      <div className="font-mono text-base font-extrabold text-[#7BE4F4]">{Math.round(opp.match.match_score)}%</div>
                      <div className="text-[9px] text-[#A7B0C5]">Match</div>
                    </div>
                  )}
                </div>

                <p className="text-xs leading-relaxed text-[#D8DFEE] line-clamp-3">{opp.summary}</p>

                <div className="flex flex-wrap items-center gap-3 text-[11px] text-[#A7B0C5]">
                  <span className="inline-flex items-center gap-1">
                    <MapPin className="h-3 w-3 text-[#55D9ED]" /> {opp.location}
                  </span>
                  {!isHack && (
                    <span className="inline-flex items-center gap-1">
                      <Calendar className="h-3 w-3 text-[#B9A0FF]" />
                      {opp.deadline ? `Deadline: ${opp.deadline}` : opp.deadline_note || "Verify on official site"}
                    </span>
                  )}
                </div>

                {/* Prominent Hackathon Dates & Countdown Box */}
                {isHack && (() => {
                  const imp = opp.detail?.important_dates || {};
                  const cds = opp.detail?.countdowns || {};
                  const regCd = cds.registration as { label: string; urgency: string } | null | undefined;
                  const evCd = cds.event as { label: string; urgency: string } | null | undefined;
                  const regDateText = imp.registration_deadline_display || (opp.deadline ? opp.deadline : "Not announced");
                  const evStartText = imp.event_start_display as string | undefined;
                  const evEndText = imp.event_end_display as string | undefined;
                  const hasStart = evStartText && evStartText !== "Not announced";
                  const hasEnd = evEndText && evEndText !== "Not announced";
                  const hackDateText = hasStart && hasEnd
                    ? `${evStartText} – ${evEndText}`
                    : hasStart
                      ? evStartText!
                      : hasEnd
                        ? `Ends ${evEndText}`
                        : "Not announced";
                  const tzLabel = opp.detail?.event_timezone || "UTC";

                  return (
                    <div className="rounded-xl border border-[#55D9ED]/22 bg-[#0B1222]/80 p-3 space-y-2">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div>
                          <div className="flex items-center gap-1 text-[10px] font-semibold uppercase tracking-wider text-[#55D9ED]">
                            <CalendarClock className="h-3 w-3" /> Registration Date
                          </div>
                          <div className={`text-xs font-bold mt-0.5 ${regDateText === "Not announced" ? "text-[#7B88A6] italic" : "text-[#F5F7FF]"}`}>
                            {regDateText}
                          </div>
                        </div>
                        {regCd ? (
                          <span className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[10px] font-semibold ${countdownBadgeStyle(regCd.urgency)}`}>
                            <Clock className="h-2.5 w-2.5" /> {regCd.label}
                          </span>
                        ) : (
                          <span className="text-[10px] text-[#7B88A6]">TZ: {tzLabel}</span>
                        )}
                      </div>

                      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-white/8 pt-2">
                        <div>
                          <div className="flex items-center gap-1 text-[10px] font-semibold uppercase tracking-wider text-[#B9A0FF]">
                            <Calendar className="h-3 w-3" /> Hackathon Date
                          </div>
                          <div className={`text-xs font-semibold mt-0.5 ${hackDateText === "Not announced" ? "text-[#7B88A6] italic" : "text-[#D8DFEE]"}`}>
                            {hackDateText}
                          </div>
                        </div>
                        {evCd && (
                          <span className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[10px] font-medium ${countdownBadgeStyle(evCd.urgency)}`}>
                            <Clock className="h-2.5 w-2.5" /> {evCd.label}
                          </span>
                        )}
                      </div>

                      <div className="flex flex-wrap items-center justify-between gap-2 pt-0.5">
                        <span className="text-[10px] text-[#7B88A6]">
                          {opp.deadline_note || "Verify exact dates on the official site."}
                        </span>
                        <button
                          type="button"
                          onClick={() => setDatesModalOpp(opp)}
                          className="text-[10px] font-semibold text-[#55D9ED] hover:underline"
                        >
                          View Dates →
                        </button>
                      </div>
                    </div>
                  );
                })()}

                {opp.required_skills.length > 0 && (
                  <div className="flex flex-wrap gap-1">
                    {opp.required_skills.slice(0, 6).map((sk) => {
                      const matched = opp.match?.matching_skills?.includes(sk);
                      return (
                        <Badge key={sk} tone={matched ? "green" : "slate"} className="text-[10px]">
                          {sk}
                        </Badge>
                      );
                    })}
                  </div>
                )}

                {/* Type-specific verified details */}
                <div className="flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-[#A7B0C5]">
                  {opp.detail?.stipend_info && <span><strong className="text-[#F5F7FF]">Stipend:</strong> {opp.detail.stipend_info}</span>}
                  {opp.detail?.salary_info && <span><strong className="text-[#F5F7FF]">Salary:</strong> {opp.detail.salary_info}</span>}
                  {opp.detail?.duration && <span><strong className="text-[#F5F7FF]">Duration:</strong> {opp.detail.duration}</span>}
                  {opp.detail?.team_size && <span><strong className="text-[#F5F7FF]">Team:</strong> {opp.detail.team_size}</span>}
                  {opp.detail?.prize_info && <span><strong className="text-[#F5F7FF]">Prizes:</strong> {opp.detail.prize_info}</span>}
                  {opp.detail?.award_info && <span><strong className="text-[#F5F7FF]">Award:</strong> {opp.detail.award_info}</span>}
                  {opp.detail?.research_area && <span><strong className="text-[#F5F7FF]">Area:</strong> {opp.detail.research_area}</span>}
                </div>

                {/* Why matched + Eligibility Expandable */}
                <button
                  onClick={() => setExpandedId(expanded ? null : opp.id)}
                  className="flex items-center gap-1 text-[11px] font-medium text-[#55D9ED] hover:underline"
                >
                  <ShieldCheck className="h-3.5 w-3.5" />
                  Why matched & Eligibility ({opp.eligibility?.status?.replace("_", " ") || "verify"})
                  {expanded ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
                </button>

                {expanded && (
                  <div className="space-y-2 rounded-xl border border-white/10 bg-[#0B1222]/75 p-3 text-[11px]">
                    {opp.match && (
                      <p className="text-[#BCEEF7]"><strong>Match explanation:</strong> {opp.match.explanation}</p>
                    )}
                    <p className="text-[#D8DFEE]"><strong>Published criteria:</strong> {opp.eligibility_text}</p>
                    {opp.eligibility && (
                      <div className="flex items-center gap-2">
                        <Badge tone={eligibilityTone(opp.eligibility.status)}>
                          {opp.eligibility.status.replace("_", " ")}
                        </Badge>
                        <span className="text-[#A7B0C5]">{opp.eligibility.summary}</span>
                      </div>
                    )}
                    {Array.isArray(opp.detail?.required_documents) && opp.detail.required_documents.length > 0 && (
                      <div>
                        <strong className="text-[#F5F7FF]">Documents checklist:</strong>
                        <ul className="mt-1 list-disc pl-4 text-[#A7B0C5]">
                          {opp.detail.required_documents.map((d: string) => (
                            <li key={d}>{d}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                    <p className="text-[10px] text-[#7B88A6]">
                      Last verified: {opp.last_verified_at || "N/A"} · Source: {opp.source_name}
                    </p>
                  </div>
                )}
              </div>

              {/* Card Actions */}
              <div className="flex flex-wrap items-center justify-between gap-2 border-t border-white/8 pt-3">
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => toggleSave(opp)}
                    className={`btn-secondary px-3 py-1.5 text-xs ${opp.is_saved ? "border-[#55D9ED]/45 text-[#7BE4F4]" : ""}`}
                  >
                    {opp.is_saved ? <BookmarkCheck className="h-3.5 w-3.5" /> : <Bookmark className="h-3.5 w-3.5" />}
                    {opp.is_saved ? "Saved" : "Save"}
                  </button>
                  <select
                    aria-label="Application status"
                    className="input-dark py-1.5 text-xs w-32"
                    value={opp.application_status || ""}
                    onChange={(e) => e.target.value && updateStatus(opp.id, e.target.value)}
                  >
                    <option value="">Track status…</option>
                    {APP_STATUSES.map((s) => (
                      <option key={s} value={s} className="capitalize">
                        {s.charAt(0).toUpperCase() + s.slice(1)}
                      </option>
                    ))}
                  </select>
                </div>
                <a href={opp.official_url} target="_blank" rel="noreferrer" className="btn-primary px-3.5 py-1.5 text-xs">
                  Official Link <ExternalLink className="h-3.5 w-3.5" />
                </a>
              </div>
            </GlassCard>
          );
        };

        if (loading) {
          return (
            <div className="grid gap-4 md:grid-cols-2">
              {[1, 2, 3, 4].map((k) => (
                <div key={k} className="glass-card h-56 animate-pulse rounded-2xl" />
              ))}
            </div>
          );
        }

        if (items.length === 0) {
          return (
            <EmptyState
              title="No matching opportunities found"
              description="Try broadening your keyword, mode, location, or skill filter — or sync live public API feeds."
              action={
                <button
                  onClick={() => {
                    setQ("");
                    setLocationFilter("");
                    setSkillFilter("");
                    setSearchParams({ category: "all" });
                  }}
                  className="btn-secondary text-xs"
                >
                  Reset Filters
                </button>
              }
            />
          );
        }

        if (category === "hackathon") {
          const showInPerson = mode !== "online" && inPersonItems.length > 0;
          const showOnline = (mode === "all" || mode === "online") && onlineItems.length > 0;
          return (
            <div className="space-y-8">
              {showInPerson && (
                <section className="space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <MapPin className="h-4 w-4 text-[#55D9ED]" />
                      <h2 className="text-base font-bold text-[#F5F7FF]">
                        Offline &amp; Hybrid Hackathons
                      </h2>
                      <Badge tone="cyan">{inPersonItems.length}</Badge>
                    </div>
                    <span className="text-[11px] text-[#7B88A6]">
                      Ranked by Geographic Tier → Organizer Relevance → Eligibility → Skill Match → Deadline
                    </span>
                  </div>
                  <div className="grid gap-4 md:grid-cols-2">
                    {inPersonItems.map(renderCard)}
                  </div>
                </section>
              )}

              {showOnline && (
                <section className="space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <Globe2 className="h-4 w-4 text-[#B9A0FF]" />
                      <h2 className="text-base font-bold text-[#F5F7FF]">
                        Online Hackathons
                      </h2>
                      <Badge tone="violet">{onlineItems.length}</Badge>
                    </div>
                    <span className="text-[11px] text-[#7B88A6]">
                      Open to India / Global · Not penalized by organizer physical location
                    </span>
                  </div>
                  <div className="grid gap-4 md:grid-cols-2">
                    {onlineItems.map(renderCard)}
                  </div>
                </section>
              )}
            </div>
          );
        }

        return (
          <div className="grid gap-4 md:grid-cols-2">
            {items.map(renderCard)}
          </div>
        );
      })()}

      {/* Hackathon Important Dates Detail Modal */}
      {datesModalOpp && (() => {
        const d = datesModalOpp.detail || {};
        const imp = d.important_dates || {};
        const cds = d.countdowns || {};
        const evStart = imp.event_start_display as string | undefined;
        const evEnd = imp.event_end_display as string | undefined;
        const hasStart = Boolean(evStart && evStart !== "Not announced");
        const hasEnd = Boolean(evEnd && evEnd !== "Not announced");
        const hackDateValue = hasStart && hasEnd
          ? `${evStart} – ${evEnd}`
          : hasStart
            ? evStart!
            : hasEnd
              ? `Ends ${evEnd}`
              : "Not announced";
        const rows = [
          {
            label: "Registration Date",
            value: imp.registration_deadline_display || (datesModalOpp.deadline || "Not announced"),
            cd: cds.registration as { label: string; urgency: string } | null | undefined,
            highlight: true,
          },
          {
            label: "Hackathon Date",
            value: hackDateValue,
            cd: cds.event as { label: string; urgency: string } | null | undefined,
          },
        ];

        return (
          <div
            className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm"
            onClick={() => setDatesModalOpp(null)}
          >
            <div
              className="glass-card w-full max-w-lg rounded-2xl border border-[#55D9ED]/30 p-5 space-y-4 shadow-2xl"
              onClick={(e) => e.stopPropagation()}
            >
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="flex flex-wrap items-center gap-1.5 mb-1">
                    {d.event_status && (
                      <Badge tone={eventStatusTone(d.event_status)}>
                        Event: {String(d.event_status).replace("_", " ")}
                      </Badge>
                    )}
                    {d.registration_status && (
                      <Badge tone={d.registration_status === "OPEN" ? "green" : d.registration_status === "CLOSED" ? "red" : "slate"}>
                        {regStatusLabel(d.registration_status)}
                      </Badge>
                    )}
                  </div>
                  <h3 className="text-base font-bold text-[#F5F7FF]">{datesModalOpp.title}</h3>
                  <p className="text-xs text-[#A7B0C5]">
                    {datesModalOpp.organization} · {datesModalOpp.location} · Timezone: <strong className="text-[#BCEEF7]">{d.event_timezone || "UTC"}</strong>
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => setDatesModalOpp(null)}
                  aria-label="Close dates modal"
                  className="rounded-lg p-1 text-[#A7B0C5] hover:bg-white/10 hover:text-white"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>

              <div className="space-y-2">
                {rows.map((row) => (
                  <div
                    key={row.label}
                    className={`rounded-xl border px-3 py-2.5 flex flex-wrap items-center justify-between gap-2 ${
                      row.highlight
                        ? "border-[#55D9ED]/45 bg-[#55D9ED]/10"
                        : "border-white/10 bg-[#0B1222]/70"
                    }`}
                  >
                    <div>
                      <div className={`text-[10px] font-semibold uppercase tracking-wider ${row.highlight ? "text-[#55D9ED]" : "text-[#7B88A6]"}`}>
                        {row.label}
                      </div>
                      <div className={`text-xs font-semibold mt-0.5 ${row.value === "Not announced" ? "text-[#7B88A6] italic" : "text-[#F5F7FF]"}`}>
                        {row.value}
                      </div>
                    </div>
                    {row.cd && (
                      <span className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[10px] font-semibold ${countdownBadgeStyle(row.cd.urgency)}`}>
                        <Clock className="h-2.5 w-2.5" /> {row.cd.label}
                      </span>
                    )}
                  </div>
                ))}
              </div>

              {d.status_reason && (
                <p className="text-[11px] text-[#A7B0C5] bg-white/5 rounded-lg px-3 py-2">
                  <strong className="text-[#F5F7FF]">Status note:</strong> {d.status_reason}
                </p>
              )}

              <div className="flex items-center justify-between gap-2 border-t border-white/10 pt-3">
                <span className="text-[10px] text-[#7B88A6]">
                  Missing dates are never invented. Last verified: {datesModalOpp.last_verified_at || "N/A"}
                </span>
                <a
                  href={datesModalOpp.official_url}
                  target="_blank"
                  rel="noreferrer"
                  className="btn-primary px-3.5 py-1.5 text-xs shrink-0"
                >
                  Official Portal <ExternalLink className="h-3.5 w-3.5" />
                </a>
              </div>
            </div>
          </div>
        );
      })()}
    </div>
  );
}
