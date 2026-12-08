import React, { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { FileBarChart2, Plus } from "lucide-react";
import { apiRequest } from "../lib/api";
import { AlertBanner, LoadingState, PageHeader, StatusBadge } from "../components/UiPrimitives";

interface Campaign {
  id: string;
  name: string;
}
interface RevenueRecord {
  id: string;
  opportunity_name: string;
  stage: string;
  estimated_pipeline_value: number;
  actual_closed_revenue: number;
  currency: string;
}
interface WeeklyReport {
  id: string;
  period_label: string;
  summary: string;
  recommendations: Array<{ area: string; priority: string; recommendation: string }>;
  created_at: string;
}

export const AnalyticsPage: React.FC = () => {
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [kpis, setKpis] = useState<Record<string, number>>({});
  const [revenue, setRevenue] = useState<RevenueRecord[]>([]);
  const [reports, setReports] = useState<WeeklyReport[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [campaignId, setCampaignId] = useState("");
  const [oppName, setOppName] = useState("");
  const [stage, setStage] = useState("opportunity");
  const [pipelineVal, setPipelineVal] = useState("15000");
  const [closedVal, setClosedVal] = useState("0");

  const load = () => {
    setLoading(true);
    Promise.all([
      apiRequest<{ items: Campaign[] }>("/api/campaigns"),
      apiRequest<{ kpis: Record<string, number> }>("/api/analytics/dashboard"),
      apiRequest<{ items: RevenueRecord[] }>("/api/analytics/revenue"),
      apiRequest<{ items: WeeklyReport[] }>("/api/analytics/reports"),
    ])
      .then(([cRes, dRes, rRes, wRes]) => {
        setCampaigns(cRes.items);
        setKpis(dRes.kpis);
        setRevenue(rRes.items);
        setReports(wRes.items);
        if (!campaignId && cRes.items.length > 0) setCampaignId(cRes.items[0].id);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load analytics"))
      .finally(() => setLoading(false));
  };

  useEffect(load, []);

  const addRevenue = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!campaignId || !oppName.trim()) return;
    setError(null);
    setSuccess(null);
    try {
      await apiRequest("/api/analytics/revenue", {
        method: "POST",
        body: JSON.stringify({
          campaign_id: campaignId,
          opportunity_name: oppName.trim(),
          stage,
          estimated_pipeline_value: Number(pipelineVal) || 0,
          actual_closed_revenue: stage === "closed_won" ? Number(closedVal) || 0 : 0,
        }),
      });
      setOppName("");
      setSuccess("Revenue record saved (closed revenue is only attributed to closed-won deals).");
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save revenue record");
    }
  };

  const generateReport = async () => {
    setError(null);
    setSuccess(null);
    try {
      await apiRequest("/api/analytics/weekly-report", {
        method: "POST",
        body: JSON.stringify({
          campaign_id: campaignId || undefined,
          period_label: `Week of ${new Date().toISOString().slice(0, 10)}`,
        }),
      });
      setSuccess("Stage 8 Revenue Optimization Agent generated a Weekly Growth Intelligence Report.");
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Report generation failed");
    }
  };

  const funnelData = [
    { stage: "Companies", count: kpis.companies_discovered || 0 },
    { stage: "Qualified Leads", count: kpis.qualified_leads || 0 },
    { stage: "Outreach Sent", count: kpis.outreach_sent || 0 },
    { stage: "Replies", count: kpis.replies_received || 0 },
    { stage: "Meetings", count: kpis.meetings_confirmed || 0 },
    { stage: "Opportunities", count: kpis.opportunities_generated || 0 },
  ];

  return (
    <div>
      <PageHeader
        stage="Stage 8 — Optimization, Analytics & Revenue Learning"
        title="Analytics & Revenue Attribution"
        subtitle="Track actual conversion funnels and strictly separate estimated pipeline value from verified closed-won revenue."
        actions={
          <button
            onClick={generateReport}
            className="inline-flex items-center gap-1.5 rounded-lg bg-marc-magenta px-4 py-2 text-sm font-semibold text-white hover:bg-rose-700"
          >
            <FileBarChart2 className="h-4 w-4" /> Generate Weekly Growth Report
          </button>
        }
      />
      {error && <AlertBanner type="error" message={error} />}
      {success && <AlertBanner type="success" message={success} />}

      {loading ? (
        <LoadingState />
      ) : (
        <>
          <div className="mb-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <h2 className="mb-4 text-sm font-bold uppercase tracking-wide text-navy-900">
                Conversion Funnel (Actual Stored Counts)
              </h2>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={funnelData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="stage" tick={{ fontSize: 11 }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="count" fill="#0095D9" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <form onSubmit={addRevenue} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <h2 className="mb-3 text-sm font-bold uppercase tracking-wide text-navy-900">
                Record Pipeline Opportunity / Closed Revenue
              </h2>
              <div className="space-y-3">
                <select
                  required
                  value={campaignId}
                  onChange={(e) => setCampaignId(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                >
                  <option value="">Select Campaign *</option>
                  {campaigns.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                </select>
                <input
                  required
                  value={oppName}
                  onChange={(e) => setOppName(e.target.value)}
                  placeholder="Opportunity Name *"
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
                <div className="grid grid-cols-3 gap-2">
                  <select
                    value={stage}
                    onChange={(e) => setStage(e.target.value)}
                    className="rounded-lg border border-slate-300 px-2.5 py-2 text-sm"
                  >
                    <option value="opportunity">Opportunity</option>
                    <option value="proposal">Proposal</option>
                    <option value="negotiation">Negotiation</option>
                    <option value="closed_won">Closed Won</option>
                    <option value="closed_lost">Closed Lost</option>
                  </select>
                  <input
                    type="number"
                    min="0"
                    value={pipelineVal}
                    onChange={(e) => setPipelineVal(e.target.value)}
                    placeholder="Est. Pipeline ($)"
                    className="rounded-lg border border-slate-300 px-2.5 py-2 text-sm"
                  />
                  <input
                    type="number"
                    min="0"
                    disabled={stage !== "closed_won"}
                    value={closedVal}
                    onChange={(e) => setClosedVal(e.target.value)}
                    placeholder="Actual Closed ($)"
                    className="rounded-lg border border-slate-300 px-2.5 py-2 text-sm disabled:bg-slate-100"
                  />
                </div>
                <button
                  type="submit"
                  className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-navy-900 px-4 py-2 text-sm font-semibold text-white hover:bg-navy-800"
                >
                  <Plus className="h-4 w-4" /> Save Revenue Record
                </button>
              </div>
            </form>
          </div>

          {revenue.length > 0 && (
            <div className="mb-6 overflow-x-auto rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <h2 className="mb-3 text-sm font-bold uppercase tracking-wide text-navy-900">
                Revenue & Pipeline Ledger
              </h2>
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
                  <tr>
                    <th className="py-2 pr-4">Opportunity</th>
                    <th className="py-2 pr-4">Stage</th>
                    <th className="py-2 pr-4">Estimated Pipeline</th>
                    <th className="py-2">Actual Closed Revenue</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {revenue.map((r) => (
                    <tr key={r.id}>
                      <td className="py-2 pr-4 font-semibold text-navy-900">{r.opportunity_name}</td>
                      <td className="py-2 pr-4"><StatusBadge status={r.stage} /></td>
                      <td className="py-2 pr-4">${r.estimated_pipeline_value.toLocaleString()}</td>
                      <td className="py-2 font-bold text-emerald-700">${r.actual_closed_revenue.toLocaleString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {reports.length > 0 && (
            <div className="space-y-4">
              <h2 className="text-base font-bold text-navy-900">Weekly Growth Intelligence Reports</h2>
              {reports.map((rep) => (
                <div key={rep.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                  <div className="flex items-center justify-between">
                    <h3 className="font-bold text-navy-900">{rep.period_label}</h3>
                    <span className="text-xs text-slate-500">{new Date(rep.created_at).toLocaleString()}</span>
                  </div>
                  <p className="mt-2 text-sm text-slate-700">{rep.summary}</p>
                  <div className="mt-3 space-y-1.5">
                    {rep.recommendations.map((rec, i) => (
                      <div key={i} className="rounded-lg bg-slate-50 p-2.5 text-xs">
                        <span className="font-bold text-marc-cyan">[{rec.priority.toUpperCase()}] {rec.area}:</span>{" "}
                        {rec.recommendation}
                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
};
