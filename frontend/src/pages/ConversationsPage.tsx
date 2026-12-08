import React, { useEffect, useState } from "react";
import { Inbox, Send } from "lucide-react";
import { apiRequest } from "../lib/api";
import { AlertBanner, EmptyState, LoadingState, PageHeader, StatusBadge } from "../components/UiPrimitives";

interface Lead {
  id: string;
  contact_name?: string;
  company_name?: string;
}
interface Conversation {
  id: string;
  lead_id: string;
  company_name?: string;
  contact_name?: string;
  contact_email?: string;
  status: string;
  classification: string;
  detected_objections: string[];
  recommended_next_action?: string;
  messages: Array<{
    id: string;
    direction: string;
    sender: string;
    body: string;
    sent_at: string;
  }>;
}

export const ConversationsPage: React.FC = () => {
  const [leads, setLeads] = useState<Lead[]>([]);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [leadId, setLeadId] = useState("");
  const [replyText, setReplyText] = useState("");
  const [followUpMap, setFollowUpMap] = useState<Record<string, string>>({});

  const load = () => {
    setLoading(true);
    Promise.all([
      apiRequest<{ items: Lead[] }>("/api/leads"),
      apiRequest<{ items: Conversation[] }>("/api/conversations"),
    ])
      .then(([lRes, cRes]) => {
        setLeads(lRes.items);
        setConversations(cRes.items);
        if (!leadId && lRes.items.length > 0) setLeadId(lRes.items[0].id);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load conversations"))
      .finally(() => setLoading(false));
  };

  useEffect(load, []);

  const ingestReply = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!leadId || !replyText.trim()) return;
    setError(null);
    setSuccess(null);
    try {
      const res = await apiRequest<{ conversation: Conversation }>("/api/conversations/ingest-reply", {
        method: "POST",
        body: JSON.stringify({ lead_id: leadId, body: replyText.trim() }),
      });
      setReplyText("");
      setSuccess(`Inbound reply classified as "${res.conversation.classification}".`);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to process reply");
    }
  };

  const sendFollowUp = async (convId: string) => {
    const body = (followUpMap[convId] || "").trim();
    if (!body) return;
    setError(null);
    try {
      await apiRequest(`/api/conversations/${convId}/reply`, {
        method: "POST",
        body: JSON.stringify({ body }),
      });
      setFollowUpMap((prev) => ({ ...prev, [convId]: "" }));
      setSuccess("Follow-up message recorded in conversation thread.");
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to send follow-up");
    }
  };

  return (
    <div>
      <PageHeader
        stage="Stage 6 — Engagement, Follow-up & Conversation Intelligence"
        title="Conversation Inbox"
        subtitle="Process prospect replies, classify intent and objections, and maintain chronological conversation history."
      />
      {error && <AlertBanner type="error" message={error} />}
      {success && <AlertBanner type="success" message={success} />}

      <form onSubmit={ingestReply} className="mb-6 rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="mb-3 text-xs font-bold uppercase tracking-wide text-navy-900">
          Ingest & Classify Prospect Reply
        </h2>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-4">
          <select
            value={leadId}
            onChange={(e) => setLeadId(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Select Lead</option>
            {leads.map((l) => (
              <option key={l.id} value={l.id}>{l.contact_name} @ {l.company_name}</option>
            ))}
          </select>
          <input
            required
            value={replyText}
            onChange={(e) => setReplyText(e.target.value)}
            placeholder="Paste prospect reply (e.g., 'Sounds good, let's schedule a demo next week!')"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm md:col-span-2"
          />
          <button
            type="submit"
            className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-marc-cyan px-4 py-2 text-sm font-semibold text-white hover:bg-sky-600"
          >
            <Inbox className="h-4 w-4" /> Classify Reply
          </button>
        </div>
      </form>

      {loading ? (
        <LoadingState />
      ) : conversations.length === 0 ? (
        <EmptyState
          title="No conversations yet"
          description="Send approved outreach or ingest a prospect reply above to begin Stage 6 Conversation Intelligence."
        />
      ) : (
        <div className="space-y-4">
          {conversations.map((c) => (
            <div key={c.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
                <div>
                  <h3 className="text-base font-bold text-navy-900">
                    {c.contact_name} · {c.company_name}
                  </h3>
                  <div className="text-xs text-slate-500">{c.contact_email}</div>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <StatusBadge status={c.classification} />
                  <StatusBadge status={c.status} />
                </div>
              </div>

              {c.recommended_next_action && (
                <div className="mt-3 rounded-lg bg-amber-50 p-3 text-xs text-amber-900">
                  <span className="font-bold">AI Next Action:</span> {c.recommended_next_action}
                  {c.detected_objections.length > 0 && (
                    <span className="ml-2 font-semibold">
                      (Objections: {c.detected_objections.join(", ")})
                    </span>
                  )}
                </div>
              )}

              <div className="mt-3 space-y-2">
                {c.messages.map((m) => (
                  <div
                    key={m.id}
                    className={`rounded-lg p-3 text-sm ${
                      m.direction === "inbound"
                        ? "border border-marc-cyan/30 bg-sky-50"
                        : "bg-slate-50 text-slate-700"
                    }`}
                  >
                    <div className="mb-1 flex justify-between text-[11px] font-semibold uppercase text-slate-500">
                      <span>{m.direction} · {m.sender}</span>
                      <span>{new Date(m.sent_at).toLocaleString()}</span>
                    </div>
                    <p className="whitespace-pre-wrap">{m.body}</p>
                  </div>
                ))}
              </div>

              <div className="mt-3 flex gap-2">
                <input
                  value={followUpMap[c.id] || ""}
                  onChange={(e) => setFollowUpMap((prev) => ({ ...prev, [c.id]: e.target.value }))}
                  placeholder="Write a follow-up reply..."
                  className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
                <button
                  onClick={() => sendFollowUp(c.id)}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-navy-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-navy-800"
                >
                  <Send className="h-3.5 w-3.5" /> Reply
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
