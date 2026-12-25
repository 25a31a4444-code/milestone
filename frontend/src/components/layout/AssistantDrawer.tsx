import React, { useState } from "react";
import { Send, Sparkles, X, ExternalLink, Bot, Cpu } from "lucide-react";
import { apiRequest } from "../../lib/api";
import type { ChatMessage, LlmStatus } from "../../types";
import { Badge } from "../ui/Shared";

const SUGGESTED_PROMPTS = [
  "Which career is suitable for me?",
  "What skills should I learn next?",
  "Which internships can I apply for?",
  "What should I do this month?",
];

function renderSimpleMarkdown(text: string) {
  return text.split("\n").map((line, i) => {
    const trimmed = line.trim();
    if (!trimmed) return <div key={i} className="h-2" />;
    if (trimmed.startsWith("### ")) {
      return (
        <h4 key={i} className="mt-2 text-xs font-bold uppercase tracking-wider text-[#55D9ED]">
          {trimmed.slice(4)}
        </h4>
      );
    }
    if (trimmed.startsWith("> ")) {
      return (
        <p key={i} className="mt-2 rounded-lg border border-[#B9A0FF]/20 bg-[#956BFF]/10 px-3 py-1.5 text-[11px] text-[#CBB8FF]">
          {trimmed.slice(2).replace(/\*/g, "")}
        </p>
      );
    }
    const parts = line.split(/(\*\*[^*]+\*\*)/g);
    return (
      <p key={i} className="text-[13px] leading-relaxed text-[#E5E9F5]">
        {parts.map((part, j) =>
          part.startsWith("**") && part.endsWith("**") ? (
            <strong key={j} className="font-semibold text-white">
              {part.slice(2, -2)}
            </strong>
          ) : (
            <React.Fragment key={j}>{part}</React.Fragment>
          )
        )}
      </p>
    );
  });
}

export function AssistantDrawer({
  open,
  onClose,
  llmStatus,
}: {
  open: boolean;
  onClose: () => void;
  llmStatus: LlmStatus | null;
}) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [convId, setConvId] = useState<number | null>(null);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!open) return null;

  const sendMessage = async (text: string) => {
    const q = text.trim();
    if (!q || sending) return;
    setError(null);
    setInput("");
    const optimistic: ChatMessage = {
      id: Date.now(),
      role: "user",
      content: q,
      mode: "user",
      agents_invoked: [],
      links: [],
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, optimistic]);
    setSending(true);
    try {
      const res = await apiRequest<{
        conversation_id: number;
        message: ChatMessage;
      }>("/assistant/chat", {
        method: "POST",
        body: JSON.stringify({ message: q, conversation_id: convId }),
      });
      setConvId(res.conversation_id);
      setMessages((prev) => [...prev, res.message]);
    } catch (e: any) {
      setError(e?.message || "Failed to reach MILESTONE AI Orchestrator.");
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="fixed inset-y-0 right-0 z-50 flex w-full max-w-md flex-col border-l border-[#B9A0FF]/20 bg-[#0B1222]/95 shadow-2xl backdrop-blur-2xl">
      <div className="flex items-center justify-between border-b border-white/10 px-5 py-4">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-[#956BFF] to-[#55D9ED]">
            <Sparkles className="h-4 w-4 text-white" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-[#F5F7FF]">MILESTONE AI Navigator</h3>
            <p className="text-[11px] text-[#A7B0C5]">
              {llmStatus?.configured
                ? `Live LLM (${llmStatus.provider})`
                : "Local Structured Mode · 6 Agents Active"}
            </p>
          </div>
        </div>
        <button
          onClick={onClose}
          className="rounded-lg p-1.5 text-[#A7B0C5] hover:bg-white/10 hover:text-white"
          aria-label="Close AI assistant"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto px-4 py-4 space-y-4">
        {messages.length === 0 && (
          <div className="space-y-4 py-4">
            <div className="glass-card rounded-2xl p-4 text-sm text-[#A7B0C5]">
              <div className="mb-2 flex items-center gap-2 text-[#55D9ED] font-semibold">
                <Bot className="h-4 w-4" /> Context-Aware 6-Agent Assistant
              </div>
              Ask anything about your career path, skill gaps, internships, hackathons, scholarships, or monthly plan. Responses pull directly from your saved profile and verified catalog.
            </div>
            <div className="grid gap-2">
              {SUGGESTED_PROMPTS.map((p) => (
                <button
                  key={p}
                  onClick={() => sendMessage(p)}
                  className="glass-card-hover rounded-xl px-3.5 py-2.5 text-left text-xs font-medium text-[#F5F7FF]"
                >
                  {p}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m) => (
          <div key={m.id} className={`flex flex-col ${m.role === "user" ? "items-end" : "items-start"}`}>
            <div
              className={`max-w-[92%] rounded-2xl px-4 py-3 ${
                m.role === "user"
                  ? "bg-gradient-to-br from-[#956BFF] to-[#6B7CFF] text-white text-sm"
                  : "glass-card text-[#E5E9F5]"
              }`}
            >
              {m.role === "assistant" ? renderSimpleMarkdown(m.content) : m.content}

              {m.role === "assistant" && m.agents_invoked?.length > 0 && (
                <div className="mt-3 flex flex-wrap gap-1.5 border-t border-white/10 pt-2.5">
                  <span className="inline-flex items-center gap-1 text-[10px] text-[#A7B0C5]">
                    <Cpu className="h-3 w-3 text-[#55D9ED]" />
                  </span>
                  {m.agents_invoked.map((ag) => (
                    <Badge key={ag} tone="lavender" className="text-[10px] px-2 py-0">
                      {ag}
                    </Badge>
                  ))}
                </div>
              )}

              {m.role === "assistant" && m.links?.length > 0 && (
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {m.links.slice(0, 4).map((lk, idx) => (
                    <a
                      key={idx}
                      href={lk.url}
                      target={lk.type === "external" ? "_blank" : undefined}
                      rel={lk.type === "external" ? "noreferrer" : undefined}
                      className="inline-flex items-center gap-1 rounded-lg border border-[#55D9ED]/25 bg-[#55D9ED]/10 px-2.5 py-1 text-[10px] font-medium text-[#7BE4F4] hover:bg-[#55D9ED]/20"
                    >
                      {lk.title.slice(0, 32)}
                      {lk.type === "external" && <ExternalLink className="h-2.5 w-2.5" />}
                    </a>
                  ))}
                </div>
              )}
            </div>
          </div>
        ))}

        {sending && (
          <div className="glass-card max-w-[80%] rounded-2xl px-4 py-3 text-xs text-[#A7B0C5]">
            Orchestrating specialised agents…
          </div>
        )}
        {error && (
          <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-200">
            {error}
          </div>
        )}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          sendMessage(input);
        }}
        className="border-t border-white/10 p-4"
      >
        <div className="flex gap-2">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask your AI Career Navigator…"
            className="input-dark flex-1"
            disabled={sending}
          />
          <button type="submit" disabled={sending || !input.trim()} className="btn-primary px-3.5">
            <Send className="h-4 w-4" />
          </button>
        </div>
      </form>
    </div>
  );
}
