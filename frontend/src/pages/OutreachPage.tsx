import React, { useEffect, useState } from "react";
import { Check, Send, Sparkles, X } from "lucide-react";
import { apiRequest } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { AlertBanner, EmptyState, LoadingState, PageHeader, StatusBadge } from "../components/UiPrimitives";

interface Lead {
  id: string;
  contact_name?: string;
  company_name?: string;
  score: number;
}
interface OutreachAsset {
  id: string;
  lead_id: string;
  company_name?: string;
  contact_name?: string;
  contact_email?: string;
  matched_service: string;
  subject: string;
  body: string;
  mini_audit_summary?: string;
  follow_up_sequence: Array<{ step: number; delay_days: number; subject: string; body: string }>;
  approval_status: string;
  delivery_status: string;
}

export const OutreachPage: React.FC = () => {
  const { hasPermission } = useAuth();
  const [leads, setLeads] = useState<Lead[]>([]);
  const [assets, setAssets] = useState<OutreachAsset[]>([]);
  const [selectedLeadId, setSelectedLeadId] = useState("");
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    Promise.all([
      apiRequest<{ items: Lead[] }>("/api/leads"),
      apiRequest<{ items: OutreachAsset[] }>("/api/outreach"),
    ])
      .then(([lRes, oRes]) => {
        setLeads(lRes.items);
        setAssets(oRes.items);
        if (!selectedLeadId && lRes.items.length > 0) setSelectedLeadId(lRes.items[0].id);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load outreach"))
      .finally(() => setLoading(false));
  };

  useEffect(load, []);

  const generateDraft = async () => {
    if (!selectedLeadId) return;
    setError(null);
    setSuccess(null);
    setGenerating(true);
    try {
      await apiRequest("/api/outreach/generate", {
        method: "POST",
        body: JSON.stringify({ lead_id: selectedLeadId, channel: "email" }),
      });
      setSuccess("Personalized outreach draft & follow-up sequence generated (queued for human approval).");
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate outreach");
    } finally {
      setGenerating(false);
    }
  };

  const decide = async (id: string, decision: "approved" | "rejected") => {
    setError(null);
    setSuccess(null);
    try {
      await apiRequest(`/api/outreach/${id}/approval`, {
        method: "POST",
        body: JSON.stringify({ decision }),
      });
      setSuccess(`Outreach marked as ${decision}.`);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Approval action failed");
    }
  };

  const sendAsset = async (id: string) => {
    setError(null);
    setSuccess(null);
    try {
      const res = await apiRequest<OutreachAsset>(`/api/outreach/${id}/send`, { method: "POST" });
      setSuccess(`Outreach dispatched (delivery status: ${res.delivery_status}).`);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Send failed");
    }
  };

  return (
    <div>
      <PageHeader
        stage="Stage 5 — Offer Intelligence & Personalized Outreach"
        title="Outreach & Approval Queue"
        subtitle="Generate evidence-led outreach assets and enforce mandatory human approval before any outbound send."
      />

      {error && <AlertBanner type="error" message={error} />}
      {success && <AlertBanner type="success" message={success} />}

      <div className="mb-6 flex flex-wrap items-center gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <select
          value={selectedLeadId}
          onChange={(e) => setSelectedLeadId(e.target.value)}
          className="min-w-[260px] flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
        >
          <option value="">Select Lead to Generate Outreach</option>
          {leads.map((l) => (
            <option key={l.id} value={l.id}>
              {l.contact_name} @ {l.company_name} (Score: {l.score})
            </option>
          ))}
        </select>
        <button
          onClick={generateDraft}
          disabled={!selectedLeadId || generating}
          className="inline-flex items-center gap-1.5 rounded-lg bg-navy-900 px-4 py-2 text-sm font-semibold text-white hover:bg-navy-800 disabled:opacity-60"
        >
          <Sparkles className="h-4 w-4 text-marc-yellow" />
          {generating ? "Generating..." : "Generate Personalized Outreach"}
        </button>
      </div>

      {loading ? (
        <LoadingState />
      ) : assets.length === 0 ? (
        <EmptyState
          title="No outreach drafts yet"
          description="Select a qualified lead above to generate a personalized email, mini-audit, and follow-up sequence."
        />
      ) : (
        <div className="space-y-4">
          {assets.map((a) => (
            <div key={a.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-3">
                <div>
                  <div className="text-xs font-semibold text-marc-cyan">
                    {a.company_name} · {a.contact_name} ({a.contact_email || "no email"})
                  </div>
                  <h3 className="mt-0.5 text-base font-bold text-navy-900">{a.subject}</h3>
                  <div className="text-xs text-slate-500">Matched Offer: {a.matched_service}</div>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <StatusBadge status={a.approval_status} />
                  <StatusBadge status={a.delivery_status} />
                </div>
              </div>

              <pre className="mt-3 whitespace-pre-wrap rounded-lg bg-slate-50 p-3 font-sans text-sm text-slate-800">
                {a.body}
              </pre>

              {a.mini_audit_summary && (
                <div className="mt-3 rounded-lg border border-sky-100 bg-sky-50/60 p-3 text-xs text-slate-700">
                  <div className="font-bold text-navy-900">Attached Mini-Audit Summary</div>
                  <pre className="mt-1 whitespace-pre-wrap font-sans">{a.mini_audit_summary}</pre>
                </div>
              )}

              <div className="mt-4 flex flex-wrap items-center justify-end gap-2">
                {hasPermission("outreach:approve") && a.delivery_status === "not_sent" && (
                  <>
                    <button
                      onClick={() => decide(a.id, "approved")}
                      className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700"
                    >
                      <Check className="h-3.5 w-3.5" /> Approve
                    </button>
                    <button
                      onClick={() => decide(a.id, "rejected")}
                      className="inline-flex items-center gap-1 rounded-lg bg-rose-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-rose-700"
                    >
                      <X className="h-3.5 w-3.5" /> Reject
                    </button>
                  </>
                )}
                {hasPermission("outreach:send") &&
                  a.approval_status === "approved" &&
                  a.delivery_status === "not_sent" && (
                    <button
                      onClick={() => sendAsset(a.id)}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-marc-cyan px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-sky-600"
                    >
                      <Send className="h-3.5 w-3.5" /> Send Approved Outreach
                    </button>
                  )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
