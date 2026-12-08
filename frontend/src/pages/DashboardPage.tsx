import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  Briefcase,
  Building2,
  CalendarCheck,
  DollarSign,
  Globe2,
  Mail,
  MessageSquare,
  TrendingUp,
  UserCheck,
} from "lucide-react";
import { apiRequest } from "../lib/api";
import { AlertBanner, LoadingState, PageHeader, StatusBadge } from "../components/UiPrimitives";

interface DashboardResponse {
  kpis: {
    total_campaigns: number;
    markets_researched: number;
    companies_discovered: number;
    qualified_leads: number;
    outreach_sent: number;
    outreach_pending_approval: number;
    replies_received: number;
    reply_rate_pct: number;
    meetings_confirmed: number;
    opportunities_generated: number;
    estimated_pipeline_value: number;
    actual_closed_revenue: number;
  };
  agent_runs: Array<{
    id: string;
    stage_number: number;
    agent_name: string;
    status: string;
    duration_ms: number;
    provider_mode: string;
    created_at: string;
  }>;
  recent_activities: Array<{
    id: string;
    action: string;
    resource_type: string;
    created_at: string;
  }>;
  campaign_performance: Array<{
    id: string;
    name: string;
    status: string;
    current_stage: number;
    companies_discovered: number;
    qualified_leads: number;
    outreach_sent: number;
    replies_received: number;
    meetings_confirmed: number;
    estimated_pipeline_value: number;
    actual_closed_revenue: number;
  }>;
}

export const DashboardPage: React.FC = () => {
  const [data, setData] = useState<DashboardResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiRequest<DashboardResponse>("/api/analytics/dashboard")
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load dashboard"))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingState label="Loading live workspace metrics..." />;
  if (error) return <AlertBanner type="error" message={error} />;
  if (!data) return null;

  const { kpis } = data;
  const statCards = [
    { label: "Total Campaigns", value: kpis.total_campaigns, icon: Briefcase, accent: "text-marc-cyan" },
    { label: "Markets Researched", value: kpis.markets_researched, icon: Globe2, accent: "text-marc-cyan" },
    { label: "Companies Discovered", value: kpis.companies_discovered, icon: Building2, accent: "text-navy-800" },
    { label: "Qualified Leads", value: kpis.qualified_leads, icon: UserCheck, accent: "text-emerald-600" },
    { label: "Outreach Sent", value: kpis.outreach_sent, sub: `${kpis.outreach_pending_approval} pending approval`, icon: Mail, accent: "text-amber-600" },
    { label: "Reply Rate", value: `${kpis.reply_rate_pct}%`, sub: `${kpis.replies_received} replies`, icon: MessageSquare, accent: "text-marc-magenta" },
    { label: "Meetings Confirmed", value: kpis.meetings_confirmed, icon: CalendarCheck, accent: "text-emerald-600" },
    { label: "Opportunities", value: kpis.opportunities_generated, sub: `$${kpis.estimated_pipeline_value.toLocaleString()} est. pipeline`, icon: TrendingUp, accent: "text-sky-600" },
    { label: "Actual Closed Revenue", value: `$${kpis.actual_closed_revenue.toLocaleString()}`, sub: "Verified closed-won only", icon: DollarSign, accent: "text-emerald-700" },
  ];

  return (
    <div>
      <PageHeader
        title="Executive Growth Dashboard"
        subtitle="All metrics are calculated directly from stored workspace records — no simulated or fabricated figures."
        actions={
          <Link
            to="/campaigns"
            className="inline-flex items-center gap-1.5 rounded-lg bg-marc-cyan px-4 py-2 text-sm font-semibold text-white transition hover:bg-sky-600"
          >
            Launch Campaign <ArrowRight className="h-4 w-4" />
          </Link>
        }
      />

      <div className="mb-8 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {statCards.map((card) => {
          const Icon = card.icon;
          return (
            <div key={card.label} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                  {card.label}
                </span>
                <Icon className={`h-5 w-5 ${card.accent}`} />
              </div>
              <div className="mt-2 text-2xl font-bold text-navy-900">{card.value}</div>
              {card.sub && <div className="mt-1 text-xs text-slate-500">{card.sub}</div>}
            </div>
          );
        })}
      </div>

      <div className="mb-8 rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-base font-bold text-navy-900">Campaign Performance</h2>
          <Link to="/campaigns" className="text-xs font-semibold text-marc-cyan hover:underline">
            Manage Campaigns
          </Link>
        </div>
        {data.campaign_performance.length === 0 ? (
          <p className="text-sm text-slate-500">
            No campaigns created yet. Create your first campaign to start the 8-stage workflow.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr>
                  <th className="py-2 pr-4">Campaign</th>
                  <th className="py-2 pr-4">Status</th>
                  <th className="py-2 pr-4">Stage</th>
                  <th className="py-2 pr-4">Companies</th>
                  <th className="py-2 pr-4">Qualified Leads</th>
                  <th className="py-2 pr-4">Sent / Replies</th>
                  <th className="py-2 pr-4">Meetings</th>
                  <th className="py-2">Closed Revenue</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.campaign_performance.map((c) => (
                  <tr key={c.id} className="hover:bg-slate-50">
                    <td className="py-2.5 pr-4 font-semibold text-navy-900">{c.name}</td>
                    <td className="py-2.5 pr-4"><StatusBadge status={c.status} /></td>
                    <td className="py-2.5 pr-4">Stage {c.current_stage} / 8</td>
                    <td className="py-2.5 pr-4">{c.companies_discovered}</td>
                    <td className="py-2.5 pr-4">{c.qualified_leads}</td>
                    <td className="py-2.5 pr-4">{c.outreach_sent} / {c.replies_received}</td>
                    <td className="py-2.5 pr-4">{c.meetings_confirmed}</td>
                    <td className="py-2.5 font-semibold text-emerald-700">${c.actual_closed_revenue.toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-base font-bold text-navy-900">Recent AI Agent Executions</h2>
            <Link to="/agents" className="text-xs font-semibold text-marc-cyan hover:underline">
              View All Traces
            </Link>
          </div>
          {data.agent_runs.length === 0 ? (
            <p className="text-sm text-slate-500">No agent executions recorded yet.</p>
          ) : (
            <div className="space-y-2.5">
              {data.agent_runs.map((run) => (
                <div key={run.id} className="flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50 px-3 py-2 text-xs">
                  <div>
                    <div className="font-semibold text-navy-900">
                      Stage {run.stage_number}: {run.agent_name}
                    </div>
                    <div className="text-slate-500">
                      {run.duration_ms}ms · mode: {run.provider_mode}
                    </div>
                  </div>
                  <StatusBadge status={run.status} />
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-3 flex items-center gap-2">
            <Activity className="h-4 w-4 text-marc-magenta" />
            <h2 className="text-base font-bold text-navy-900">Recent Audit Activity</h2>
          </div>
          {data.recent_activities.length === 0 ? (
            <p className="text-sm text-slate-500">No audit events recorded yet.</p>
          ) : (
            <div className="space-y-2">
              {data.recent_activities.map((a) => (
                <div key={a.id} className="flex items-center justify-between border-b border-slate-100 pb-2 text-xs last:border-0">
                  <div>
                    <span className="font-semibold text-navy-900">{a.action}</span>{" "}
                    <span className="text-slate-500">({a.resource_type})</span>
                  </div>
                  <span className="text-slate-400">
                    {new Date(a.created_at).toLocaleString()}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
