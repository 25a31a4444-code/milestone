import React, { useEffect, useState } from "react";
import { Send, Plus, Trash2, Cpu, ExternalLink, Sparkles } from "lucide-react";
import { apiRequest } from "../../lib/api";
import { Badge, GlassCard } from "../../components/ui/Shared";
import type { ChatMessage, LlmStatus } from "../../types";

interface ConvSummary {
  id: number;
  title: string;
  message_count: number;
  updated_at: string | null;
}

const STARTERS = [
  "Which career is suitable for me?",
  "What skills should I learn next?",
  "Which internships can I apply for?",
  "Am I eligible for scholarships right now?",
  "Which programming language should I focus on?",
  "What should I do this month?",
];

export function AssistantPage() {
  const [status, setStatus] = useState<LlmStatus | null>(null);
  const [convs, setConvs] = useState<ConvSummary[]>([]);
  const [activeId, setActiveId] = useState<number | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);

  const refreshConvs = async () => {
    const list = await apiRequest<ConvSummary[]>("/assistant/conversations");
    setConvs(list);
  };

  useEffect(() => {
    apiRequest<LlmStatus>("/assistant/status").then(setStatus).catch(() => {});
    refreshConvs().catch(() => {});
  }, []);

  const openConv = async (id: number) => {
    setActiveId(id);
    const data = await apiRequest<{ messages: ChatMessage[] }>(`/assistant/conversations/${id}`);
    setMessages(data.messages);
  };

  const send = async (text: string) => {
    const q = text.trim();
    if (!q || sending) return;
    setInput("");
    setMessages((prev) => [
      ...prev,
      {
        id: Date.now(),
        role: "user",
        content: q,
        mode: "user",
        agents_invoked: [],
        links: [],
        created_at: new Date().toISOString(),
      },
    ]);
    setSending(true);
    try {
      const res = await apiRequest<{ conversation_id: number; message: ChatMessage }>("/assistant/chat", {
        method: "POST",
        body: JSON.stringify({ message: q, conversation_id: activeId }),
      });
      setActiveId(res.conversation_id);
      setMessages((prev) => [...prev, res.message]);
      await refreshConvs();
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-[#F5F7FF]">
            {status?.configured ? "AI Career Assistant (6-Agent Orchestrator)" : "Career Assistant (Local Structured Mode)"}
          </h1>
          <p className="text-sm text-[#A7B0C5]">
            {status?.configured
              ? "One shared LLM integration coordinated with Skill, Career, Internship, Hackathon, Scholarship & Recommendation agents."
              : "Rule-based career analysis and scikit-learn TF-IDF matching using your saved profile. Configure an LLM API key to enable live AI replies."}
          </p>
        </div>
        {status && (
          <Badge tone={status.configured ? "green" : "amber"}>
            <Cpu className="h-3 w-3" />
            {status.configured ? `Live LLM: ${status.provider} (${status.model})` : "Local Structured Mode (No API Key)"}
          </Badge>
        )}
      </div>

      {status && !status.configured && (
        <div className="rounded-2xl border border-amber-400/25 bg-amber-500/8 px-4 py-3 text-xs text-amber-100">
          {status.message}
        </div>
      )}

      <div className="grid gap-5 lg:grid-cols-12 min-h-[560px]">
        {/* Saved Conversations */}
        <GlassCard className="lg:col-span-3 flex flex-col gap-3 p-4">
          <button
            onClick={() => {
              setActiveId(null);
              setMessages([]);
            }}
            className="btn-primary w-full text-xs"
          >
            <Plus className="h-4 w-4" /> New Session
          </button>
          <div className="flex-1 space-y-1.5 overflow-y-auto">
            {convs.map((c) => (
              <div
                key={c.id}
                className={`flex items-center justify-between rounded-xl px-3 py-2 text-xs transition ${
                  activeId === c.id ? "bg-[#956BFF]/22 text-white border border-[#956BFF]/35" : "text-[#A7B0C5] hover:bg-white/5"
                }`}
              >
                <button onClick={() => openConv(c.id)} className="truncate flex-1 text-left">
                  {c.title}
                </button>
                <button
                  onClick={async () => {
                    await apiRequest(`/assistant/conversations/${c.id}`, { method: "DELETE" });
                    if (activeId === c.id) {
                      setActiveId(null);
                      setMessages([]);
                    }
                    await refreshConvs();
                  }}
                  className="ml-2 text-[#7B88A6] hover:text-rose-300"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            ))}
          </div>
        </GlassCard>

        {/* Chat Area */}
        <GlassCard className="lg:col-span-9 flex flex-col p-0 overflow-hidden">
          <div className="flex-1 overflow-y-auto p-5 space-y-4">
            {messages.length === 0 ? (
              <div className="space-y-4 py-6">
                <div className="flex items-center gap-2 text-[#55D9ED] font-semibold text-sm">
                  <Sparkles className="h-4 w-4" /> Try asking one of these:
                </div>
                <div className="grid gap-2.5 sm:grid-cols-2">
                  {STARTERS.map((s) => (
                    <button
                      key={s}
                      onClick={() => send(s)}
                      className="rounded-xl border border-white/10 bg-[#0B1222]/65 px-4 py-3 text-left text-xs font-medium text-[#F5F7FF] transition hover:border-[#55D9ED]/40 hover:bg-[#55D9ED]/8"
                    >
                      {s}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((m) => (
                <div key={m.id} className={`flex flex-col ${m.role === "user" ? "items-end" : "items-start"}`}>
                  <div
                    className={`max-w-[88%] rounded-2xl px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap ${
                      m.role === "user"
                        ? "bg-gradient-to-br from-[#956BFF] to-[#6B7CFF] text-white"
                        : "border border-white/10 bg-[#0B1222]/70 text-[#E5E9F5]"
                    }`}
                  >
                    {m.content}
                    {m.role === "assistant" && m.agents_invoked?.length > 0 && (
                      <div className="mt-3 flex flex-wrap gap-1.5 border-t border-white/10 pt-2.5">
                        {m.agents_invoked.map((ag) => (
                          <Badge key={ag} tone="lavender" className="text-[10px]">
                            {ag}
                          </Badge>
                        ))}
                      </div>
                    )}
                    {m.role === "assistant" && m.links?.length > 0 && (
                      <div className="mt-2 flex flex-wrap gap-1.5">
                        {m.links.map((lk, i) => (
                          <a
                            key={i}
                            href={lk.url}
                            target={lk.type === "external" ? "_blank" : undefined}
                            rel={lk.type === "external" ? "noreferrer" : undefined}
                            className="inline-flex items-center gap-1 rounded-lg border border-[#55D9ED]/25 bg-[#55D9ED]/10 px-2.5 py-1 text-[10px] text-[#7BE4F4] hover:bg-[#55D9ED]/20"
                          >
                            {lk.title} {lk.type === "external" && <ExternalLink className="h-2.5 w-2.5" />}
                          </a>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              ))
            )}
            {sending && (
              <div className="text-xs text-[#A7B0C5]">
                {status?.configured ? "Generating response…" : "Analyzing your profile locally…"}
              </div>
            )}
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              send(input);
            }}
            className="flex gap-2 border-t border-white/10 bg-[#0B1222]/60 p-4"
          >
            <input
              className="input-dark flex-1"
              placeholder="Ask a follow-up question…"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              disabled={sending}
            />
            <button type="submit" disabled={sending || !input.trim()} className="btn-primary px-5">
              <Send className="h-4 w-4" /> Send
            </button>
          </form>
        </GlassCard>
      </div>
    </div>
  );
}
