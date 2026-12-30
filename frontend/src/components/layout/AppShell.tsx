import React, { useEffect, useRef, useState } from "react";
import { NavLink, useNavigate, useLocation } from "react-router-dom";
import {
  Bell,
  Search,
  Sparkles,
  LogOut,
  User as UserIcon,
  LayoutDashboard,
  Target,
  Compass,
  BookmarkCheck,
  BarChart3,
  MessageSquare,
  BookOpen,
  ShieldCheck,
  Menu,
  X,
} from "lucide-react";
import { useAuth } from "../../app/AuthContext";
import { apiRequest } from "../../lib/api";
import type { LlmStatus, OpportunityItem } from "../../types";
import { Badge, BrandLogo } from "../ui/Shared";
import { AssistantDrawer } from "./AssistantDrawer";

const CATEGORY_TABS = [
  { label: "All", to: "/opportunities?category=all" },
  { label: "Internships", to: "/opportunities?category=internship" },
  { label: "Hackathons", to: "/opportunities?category=hackathon" },
  { label: "Scholarships", to: "/opportunities?category=scholarship" },
  { label: "Research", to: "/opportunities?category=research" },
  { label: "Fellowships", to: "/opportunities?category=fellowship" },
];

const SIDE_LINKS = [
  { label: "Dashboard", to: "/", icon: LayoutDashboard },
  { label: "Opportunities", to: "/opportunities", icon: Compass },
  { label: "Careers", to: "/careers", icon: Target },
  { label: "Skill Gap & Roadmap", to: "/skills", icon: Sparkles },
  { label: "Learning Hub", to: "/learning", icon: BookOpen },
  { label: "AI Accuracy", to: "/accuracy", icon: ShieldCheck },
  { label: "Tracker", to: "/tracker", icon: BookmarkCheck },
  { label: "AI Assistant", to: "/assistant", icon: MessageSquare },
  { label: "Progress", to: "/progress", icon: BarChart3 },
  { label: "Notifications", to: "/notifications", icon: Bell },
  { label: "Profile", to: "/profile", icon: UserIcon },
];

export function AppShell({
  children,
  onOpenAssistantExternal,
}: {
  children: React.ReactNode;
  onOpenAssistantExternal?: (fn: () => void) => void;
}) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [searchTerm, setSearchTerm] = useState("");
  const [suggestions, setSuggestions] = useState<OpportunityItem[]>([]);
  const [showSuggestions, setShowSuggestions] = useState(false);
  const searchBoxRef = useRef<HTMLFormElement>(null);
  const [unreadCount, setUnreadCount] = useState(0);
  const [assistantOpen, setAssistantOpen] = useState(false);
  const [mobileMenu, setMobileMenu] = useState(false);
  const [llmStatus, setLlmStatus] = useState<LlmStatus | null>(null);

  useEffect(() => {
    const trimmed = searchTerm.trim();
    if (trimmed.length < 2) {
      setSuggestions([]);
      return;
    }
    const timer = window.setTimeout(() => {
      apiRequest<{ items: OpportunityItem[] }>(`/search?q=${encodeURIComponent(trimmed)}`)
        .then((res) => setSuggestions((res.items || []).slice(0, 6)))
        .catch(() => setSuggestions([]));
    }, 220);
    return () => window.clearTimeout(timer);
  }, [searchTerm]);

  useEffect(() => {
    const onOutside = (e: MouseEvent) => {
      if (searchBoxRef.current && !searchBoxRef.current.contains(e.target as Node)) {
        setShowSuggestions(false);
      }
    };
    document.addEventListener("mousedown", onOutside);
    return () => document.removeEventListener("mousedown", onOutside);
  }, []);

  useEffect(() => {
    if (onOpenAssistantExternal) onOpenAssistantExternal(() => setAssistantOpen(true));
  }, [onOpenAssistantExternal]);

  useEffect(() => {
    apiRequest<{ unread_count: number }>("/notifications")
      .then((d) => setUnreadCount(d.unread_count))
      .catch(() => {});
    apiRequest<LlmStatus>("/assistant/status")
      .then(setLlmStatus)
      .catch(() => {});
  }, [location.pathname]);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    setShowSuggestions(false);
    navigate(`/opportunities?q=${encodeURIComponent(searchTerm.trim())}`);
  };

  return (
    <div className="min-h-screen flex flex-col">
      {/* Top Navigation */}
      <header className="sticky top-0 z-40 border-b border-[#B9A0FF]/12 bg-[#0B1222]/85 backdrop-blur-xl">
        <div className="mx-auto flex max-w-[1440px] items-center gap-3 px-4 py-3 lg:px-6">
          <button
            onClick={() => setMobileMenu((v) => !v)}
            className="rounded-lg p-2 text-[#A7B0C5] hover:bg-white/10 lg:hidden"
            aria-label="Toggle menu"
          >
            {mobileMenu ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>

          <NavLink to="/" className="shrink-0">
            <BrandLogo />
          </NavLink>

          {/* Global Search with Live Autocomplete */}
          <form
            ref={searchBoxRef}
            onSubmit={handleSearch}
            className="relative hidden max-w-sm flex-1 md:block lg:ml-4"
          >
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#7B88A6]" />
            <input
              value={searchTerm}
              onFocus={() => setShowSuggestions(true)}
              onKeyDown={(e) => {
                if (e.key === "Escape") setShowSuggestions(false);
              }}
              onChange={(e) => {
                setSearchTerm(e.target.value);
                setShowSuggestions(true);
              }}
              placeholder="Search internships, hackathons, scholarships…"
              className="input-dark py-2 pl-9 pr-3 text-xs"
              aria-label="Global opportunity search"
            />
            {showSuggestions && searchTerm.trim().length >= 2 && (
              <div className="absolute left-0 right-0 top-[calc(100%+6px)] z-50 overflow-hidden rounded-2xl border border-[#B9A0FF]/25 bg-[#0D162B]/98 shadow-2xl backdrop-blur-xl">
                {suggestions.length === 0 ? (
                  <div className="px-3.5 py-3 text-xs text-[#A7B0C5]">
                    Press Enter to search all opportunities for &ldquo;{searchTerm.trim()}&rdquo;
                  </div>
                ) : (
                  <div className="divide-y divide-white/5">
                    {suggestions.map((item) => (
                      <button
                        key={item.id}
                        type="button"
                        onClick={() => {
                          setShowSuggestions(false);
                          setSearchTerm(item.title);
                          navigate(
                            `/opportunities?category=${encodeURIComponent(item.category)}&q=${encodeURIComponent(item.title)}`
                          );
                        }}
                        className="flex w-full items-center justify-between gap-2 px-3.5 py-2.5 text-left transition hover:bg-[#956BFF]/15"
                      >
                        <div className="min-w-0">
                          <div className="truncate text-xs font-semibold text-[#F5F7FF]">{item.title}</div>
                          <div className="truncate text-[10px] text-[#A7B0C5]">
                            {item.organization} · {item.location}
                          </div>
                        </div>
                        <Badge tone="cyan" className="shrink-0 capitalize text-[9px] px-2">
                          {item.category}
                        </Badge>
                      </button>
                    ))}
                  </div>
                )}
              </div>
            )}
          </form>

          {/* Category Quick Filters */}
          <nav className="hidden xl:flex items-center gap-1 ml-2">
            {CATEGORY_TABS.map((tab) => {
              const active =
                location.pathname === "/opportunities" &&
                (location.search.includes(tab.to.split("?")[1]) ||
                  (tab.label === "All" && !location.search.includes("category=")));
              return (
                <NavLink
                  key={tab.label}
                  to={tab.to}
                  className={`rounded-full px-3 py-1.5 text-xs font-medium transition-all ${
                    active
                      ? "bg-[#956BFF]/22 text-white border border-[#956BFF]/40"
                      : "text-[#A7B0C5] hover:text-white hover:bg-white/5 border border-transparent"
                  }`}
                >
                  {tab.label}
                </NavLink>
              );
            })}
          </nav>

          {/* Right Actions */}
          <div className="ml-auto flex items-center gap-2">
            <NavLink
              to="/notifications"
              className="relative rounded-xl border border-white/10 bg-white/5 p-2 text-[#A7B0C5] transition hover:border-[#55D9ED]/35 hover:text-white"
              aria-label="Notifications"
            >
              <Bell className="h-4 w-4" />
              {unreadCount > 0 && (
                <span className="absolute -right-1 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-[#956BFF] px-1 text-[10px] font-bold text-white">
                  {unreadCount > 9 ? "9+" : unreadCount}
                </span>
              )}
            </NavLink>

            <NavLink
              to="/profile"
              className="flex items-center gap-2 rounded-xl border border-white/10 bg-white/5 px-2.5 py-1.5 text-xs transition hover:border-[#B9A0FF]/40"
            >
              <div className="flex h-6 w-6 items-center justify-center rounded-lg bg-gradient-to-br from-[#956BFF] to-[#55D9ED] text-[11px] font-bold text-white">
                {user?.full_name?.charAt(0)?.toUpperCase() || "S"}
              </div>
              <span className="hidden max-w-[120px] truncate font-medium text-[#F5F7FF] sm:inline">
                {user?.full_name || "Student"}
              </span>
              {user?.is_demo && (
                <Badge tone="amber" className="text-[9px] px-1.5 py-0">
                  Demo
                </Badge>
              )}
            </NavLink>

            <button
              onClick={async () => {
                await logout();
                navigate("/auth");
              }}
              className="rounded-xl border border-white/10 bg-white/5 p-2 text-[#A7B0C5] transition hover:border-rose-400/35 hover:text-rose-200"
              title="Sign out"
              aria-label="Sign out"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      </header>

      {/* Main Content Layout */}
      <div className="mx-auto flex w-full max-w-[1440px] flex-1 gap-6 px-4 py-5 lg:px-6">
        {/* Compact Left Nav Rail (Desktop) */}
        <aside className="hidden w-52 shrink-0 lg:block">
          <div className="glass-card sticky top-20 rounded-2xl p-2.5 space-y-1">
            {SIDE_LINKS.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === "/"}
                  className={({ isActive }) =>
                    `flex items-center gap-2.5 rounded-xl px-3 py-2.5 text-xs font-medium transition-all ${
                      isActive
                        ? "bg-gradient-to-r from-[#956BFF]/25 to-[#55D9ED]/12 text-white border border-[#956BFF]/35 shadow-sm"
                        : "text-[#A7B0C5] hover:bg-white/5 hover:text-white border border-transparent"
                    }`
                  }
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  <span>{item.label}</span>
                </NavLink>
              );
            })}
          </div>
        </aside>

        {/* Mobile Menu Drawer */}
        {mobileMenu && (
          <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm lg:hidden" onClick={() => setMobileMenu(false)}>
            <div
              className="h-full w-64 border-r border-[#B9A0FF]/20 bg-[#0B1222] p-4 space-y-2"
              onClick={(e) => e.stopPropagation()}
            >
              <div className="mb-4 flex items-center justify-between">
                <BrandLogo />
                <button onClick={() => setMobileMenu(false)} className="text-[#A7B0C5]">
                  <X className="h-5 w-5" />
                </button>
              </div>
              {SIDE_LINKS.map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    end={item.to === "/"}
                    onClick={() => setMobileMenu(false)}
                    className={({ isActive }) =>
                      `flex items-center gap-2.5 rounded-xl px-3 py-2.5 text-sm font-medium ${
                        isActive ? "bg-[#956BFF]/22 text-white" : "text-[#A7B0C5] hover:bg-white/5"
                      }`
                    }
                  >
                    <Icon className="h-4 w-4" />
                    {item.label}
                  </NavLink>
                );
              })}
            </div>
          </div>
        )}

        {/* Active Page */}
        <main className="min-w-0 flex-1 pb-16">{children}</main>
      </div>

      {/* Floating Corner AI Assistant Trigger */}
      <button
        onClick={() => setAssistantOpen(true)}
        className="fixed bottom-5 right-5 z-40 flex items-center gap-2 rounded-full bg-gradient-to-r from-[#956BFF] via-[#6B7CFF] to-[#55D9ED] px-4 py-3 text-sm font-semibold text-white shadow-[0_12px_32px_rgba(149,107,255,0.45)] transition hover:scale-105"
        aria-label="Open AI Career Assistant"
      >
        <Sparkles className="h-4 w-4" />
        <span className="hidden sm:inline">Ask AI</span>
      </button>

      <AssistantDrawer open={assistantOpen} onClose={() => setAssistantOpen(false)} llmStatus={llmStatus} />
    </div>
  );
}
