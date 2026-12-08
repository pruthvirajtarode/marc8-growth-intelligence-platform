import React, { useEffect, useState } from "react";
import { FileText, RefreshCw } from "lucide-react";
import { apiRequest } from "../lib/api";
import { AlertBanner, EmptyState, LoadingState, PageHeader, StatusBadge } from "../components/UiPrimitives";

interface Lead {
  id: string;
  contact_name?: string;
  company_name?: string;
}
interface Handoff {
  id: string;
  company_name?: string;
  assigned_sales_rep?: string;
  executive_briefing: string;
  recommended_talking_points: string[];
  crm_provider: string;
  crm_sync_status: string;
  handoff_status: string;
}

export const HandoffsPage: React.FC = () => {
  const [leads, setLeads] = useState<Lead[]>([]);
  const [handoffs, setHandoffs] = useState<Handoff[]>([]);
  const [leadId, setLeadId] = useState("");
  const [crmProvider, setCrmProvider] = useState("hubspot");
  const [salesRep, setSalesRep] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    Promise.all([
      apiRequest<{ items: Lead[] }>("/api/leads"),
      apiRequest<{ items: Handoff[] }>("/api/handoffs"),
    ])
      .then(([lRes, hRes]) => {
        setLeads(lRes.items);
        setHandoffs(hRes.items);
        if (!leadId && lRes.items.length > 0) setLeadId(lRes.items[0].id);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load handoffs"))
      .finally(() => setLoading(false));
  };

  useEffect(load, []);

  const generate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!leadId) return;
    setError(null);
    setSuccess(null);
    try {
      await apiRequest("/api/handoffs/generate", {
        method: "POST",
        body: JSON.stringify({
          lead_id: leadId,
          assigned_sales_rep: salesRep.trim() || undefined,
          crm_provider: crmProvider,
        }),
      });
      setSuccess("Sales Handoff Dossier generated.");
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate handoff dossier");
    }
  };

  const syncCrm = async (id: string) => {
    setError(null);
    try {
      const res = await apiRequest<Handoff>(`/api/handoffs/${id}/sync-crm`, { method: "POST" });
      setSuccess(`CRM sync completed (status: ${res.crm_sync_status}).`);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "CRM sync failed");
    }
  };

  return (
    <div>
      <PageHeader
        stage="Stage 7b — Sales Enablement & CRM Handoff"
        title="Sales Handoff Dossiers"
        subtitle="Generate structured prospect briefings and synchronize qualified opportunities with HubSpot, Zoho, or Salesforce."
      />
      {error && <AlertBanner type="error" message={error} />}
      {success && <AlertBanner type="success" message={success} />}

      <form onSubmit={generate} className="mb-6 rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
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
            value={salesRep}
            onChange={(e) => setSalesRep(e.target.value)}
            placeholder="Assigned Sales Rep (optional)"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <select
            value={crmProvider}
            onChange={(e) => setCrmProvider(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="hubspot">HubSpot CRM</option>
            <option value="zoho">Zoho CRM</option>
            <option value="salesforce">Salesforce CRM</option>
          </select>
          <button
            type="submit"
            className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-marc-cyan px-4 py-2 text-sm font-semibold text-white hover:bg-sky-600"
          >
            <FileText className="h-4 w-4" /> Generate Dossier
          </button>
        </div>
      </form>

      {loading ? (
        <LoadingState />
      ) : handoffs.length === 0 ? (
        <EmptyState title="No sales handoffs yet" description="Generate a Sales Handoff Dossier for a booked prospect above." />
      ) : (
        <div className="space-y-4">
          {handoffs.map((h) => (
            <div key={h.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
                <div>
                  <h3 className="text-base font-bold text-navy-900">{h.company_name} — Sales Briefing</h3>
                  <div className="text-xs text-slate-500">
                    Rep: {h.assigned_sales_rep || "Unassigned"} · CRM: {h.crm_provider}
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge status={h.handoff_status} />
                  <StatusBadge status={h.crm_sync_status} />
                  <button
                    onClick={() => syncCrm(h.id)}
                    className="inline-flex items-center gap-1 rounded-lg bg-navy-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-navy-800"
                  >
                    <RefreshCw className="h-3.5 w-3.5" /> Sync CRM
                  </button>
                </div>
              </div>
              <pre className="mt-3 whitespace-pre-wrap rounded-lg bg-slate-50 p-3 font-sans text-xs text-slate-800">
                {h.executive_briefing}
              </pre>
              {h.recommended_talking_points.length > 0 && (
                <div className="mt-3">
                  <h4 className="text-xs font-bold uppercase text-navy-900">Recommended Talking Points</h4>
                  <ul className="mt-1 list-disc space-y-1 pl-4 text-xs text-slate-600">
                    {h.recommended_talking_points.map((pt, i) => <li key={i}>{pt}</li>)}
                  </ul>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
