import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  Briefcase,
  Building2,
  CalendarCheck,
  Cpu,
  DollarSign,
  Globe2,
  Mail,
  MessageSquare,
  TrendingUp,
  UserCheck,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiRequest } from "../lib/api";
import { AlertBanner, LoadingState, StatusBadge } from "../components/UiPrimitives";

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

const PIE_COLORS = ["#0095D9", "#E41759", "#FBC02D", "#10B981", "#0B1933", "#6366F1"];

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
    { label: "Total Campaigns", value: kpis.total_campaigns, icon: Briefcase, bg: "bg-sky-50", color: "text-marc-cyan", border: "border-t-marc-cyan" },
    { label: "Markets Researched", value: kpis.markets_researched, icon: Globe2, bg: "bg-cyan-50", color: "text-marc-cyan", border: "border-t-marc-cyan" },
    { label: "Companies Discovered", value: kpis.companies_discovered, icon: Building2, bg: "bg-slate-100", color: "text-navy-900", border: "border-t-navy-900" },
    { label: "Qualified Leads", value: kpis.qualified_leads, icon: UserCheck, bg: "bg-emerald-50", color: "text-emerald-600", border: "border-t-emerald-500" },
    { label: "Outreach Sent", value: kpis.outreach_sent, sub: `${kpis.outreach_pending_approval} pending approval`, icon: Mail, bg: "bg-amber-50", color: "text-amber-600", border: "border-t-marc-yellow" },
    { label: "Reply Rate", value: `${kpis.reply_rate_pct}%`, sub: `${kpis.replies_received} replies`, icon: MessageSquare, bg: "bg-rose-50", color: "text-marc-magenta", border: "border-t-marc-magenta" },
    { label: "Meetings Confirmed", value: kpis.meetings_confirmed, icon: CalendarCheck, bg: "bg-emerald-50", color: "text-emerald-600", border: "border-t-emerald-500" },
    { label: "Opportunities", value: kpis.opportunities_generated, sub: `$${kpis.estimated_pipeline_value.toLocaleString()} est. pipeline`, icon: TrendingUp, bg: "bg-sky-50", color: "text-sky-600", border: "border-t-sky-500" },
    { label: "Actual Closed Revenue", value: `$${kpis.actual_closed_revenue.toLocaleString()}`, sub: "Verified closed-won only", icon: DollarSign, bg: "bg-emerald-50", color: "text-emerald-700", border: "border-t-emerald-600" },
  ];

  // Chart 1: 8-Stage Funnel Counts (actual stored data)
  const funnelChartData = [
    { stage: "Markets", count: kpis.markets_researched, fill: "#0095D9" },
    { stage: "Companies", count: kpis.companies_discovered, fill: "#0B1933" },
    { stage: "Leads", count: kpis.qualified_leads, fill: "#10B981" },
    { stage: "Outreach", count: kpis.outreach_sent, fill: "#FBC02D" },
    { stage: "Replies", count: kpis.replies_received, fill: "#E41759" },
    { stage: "Meetings", count: kpis.meetings_confirmed, fill: "#0EA5E9" },
    { stage: "Opps", count: kpis.opportunities_generated, fill: "#6366F1" },
  ];

  // Chart 2: AI Agent Status Distribution (Donut / Pie Chart from real agent_runs)
  const statusCounts: Record<string, number> = {};
  data.agent_runs.forEach((r) => {
    const key = r.status.replace(/_/g, " ");
    statusCounts[key] = (statusCounts[key] || 0) + 1;
  });
  const agentPieData = Object.entries(statusCounts).map(([name, value]) => ({
    name: name.charAt(0).toUpperCase() + name.slice(1),
    value,
  }));

  // Chart 3: Pipeline Distribution Pie (actual records across entities)
  const entityPieData = [
    { name: "Markets", value: kpis.markets_researched },
    { name: "Companies", value: kpis.companies_discovered },
    { name: "Qualified Leads", value: kpis.qualified_leads },
    { name: "Outreach Sent", value: kpis.outreach_sent },
    { name: "Meetings", value: kpis.meetings_confirmed },
    { name: "Opportunities", value: kpis.opportunities_generated },
  ].filter((d) => d.value > 0);

  // Chart 4: Campaign Revenue vs Estimated Pipeline (actual stored data)
  const revenueChartData =
    data.campaign_performance.length > 0
      ? data.campaign_performance.map((c) => ({
          name: c.name.length > 18 ? `${c.name.slice(0, 18)}…` : c.name,
          "Est. Pipeline ($)": c.estimated_pipeline_value,
          "Closed Revenue ($)": c.actual_closed_revenue,
        }))
      : [
          {
            name: "Workspace Total",
            "Est. Pipeline ($)": kpis.estimated_pipeline_value,
            "Closed Revenue ($)": kpis.actual_closed_revenue,
          },
        ];

  // Chart 5: Recent Agent Execution Performance (Duration ms)
  const agentPerfData = [...data.agent_runs]
    .reverse()
    .map((r, idx) => ({
      run: `S${r.stage_number} #${idx + 1}`,
      agent: r.agent_name,
      durationMs: Math.max(1, r.duration_ms),
    }));

  return (
    <div className="space-y-5">
      {/* Compact SaaS Overview Header */}
      <div className="flex flex-col gap-3 border-b border-slate-200/80 pb-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="font-display text-2xl font-bold tracking-tight text-slate-900">
              Executive Growth Overview
            </h1>
            <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-700">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
              Live Telemetry
            </span>
          </div>
          <p className="mt-0.5 text-[13px] text-slate-500">
            Real-time 8-stage B2B pipeline metrics calculated strictly from persisted workspace records.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Link
            to="/analytics"
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200/90 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 shadow-saas transition hover:bg-slate-50"
          >
            Weekly Report
          </Link>
          <Link
            to="/campaigns"
            className="inline-flex items-center gap-1.5 rounded-lg bg-navy-900 px-3.5 py-2 text-xs font-semibold text-white shadow-saas transition hover:bg-navy-800"
          >
            New Campaign <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </div>

      {/* Primary 4-Column Executive KPI Row */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {[statCards[0], statCards[3], statCards[6], statCards[8]].map((card) => {
          const Icon = card.icon;
          return (
            <div
              key={card.label}
              className="rounded-xl border border-slate-200/80 bg-white p-4 shadow-saas transition hover:border-slate-300 hover:shadow-saas-md"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-500">{card.label}</span>
                <div className={`rounded-lg p-1.5 ${card.bg}`}>
                  <Icon className={`h-4 w-4 ${card.color}`} />
                </div>
              </div>
              <div className="mt-2.5 font-display text-3xl font-bold tracking-tight text-slate-900 tabular-nums">
                {card.value}
              </div>
              <div className="mt-1 text-[11.5px] text-slate-400">
                {card.sub || "Updated in real time"}
              </div>
            </div>
          );
        })}
      </div>

      {/* Secondary 5-Column Pipeline Metrics Strip */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 xl:grid-cols-5">
        {[statCards[1], statCards[2], statCards[4], statCards[5], statCards[7]].map((card) => {
          const Icon = card.icon;
          return (
            <div
              key={card.label}
              className="flex items-center justify-between rounded-xl border border-slate-200/80 bg-white px-4 py-3 shadow-saas transition hover:border-slate-300"
            >
              <div className="min-w-0">
                <div className="truncate text-[11px] font-medium text-slate-500">{card.label}</div>
                <div className="mt-0.5 font-display text-xl font-bold text-slate-900 tabular-nums">
                  {card.value}
                </div>
                {card.sub && <div className="truncate text-[10.5px] text-slate-400">{card.sub}</div>}
              </div>
              <div className={`ml-2 shrink-0 rounded-lg p-2 ${card.bg}`}>
                <Icon className={`h-4 w-4 ${card.color}`} />
              </div>
            </div>
          );
        })}
      </div>

      {/* Primary Visual Analytics Row: Conversion Funnel Bar Chart + Pipeline Mix Donut Chart */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-3">
        <div className="rounded-xl border border-slate-200/80 bg-white p-5 shadow-saas xl:col-span-2">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="font-display text-[15px] font-bold text-slate-900">8-Stage Growth Conversion Funnel</h2>
              <p className="text-xs text-slate-500">Live volume across each M.A.R.C.8 pipeline milestone</p>
            </div>
            <span className="rounded-md border border-slate-200 bg-slate-50 px-2 py-0.5 font-mono text-[11px] font-medium text-slate-600">
              LIVE DB
            </span>
          </div>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={funnelChartData} margin={{ top: 10, right: 16, left: -12, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis dataKey="stage" tick={{ fontSize: 12, fill: "#475569" }} axisLine={false} tickLine={false} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: "#475569" }} axisLine={false} tickLine={false} />
                <Tooltip
                  contentStyle={{ borderRadius: "10px", border: "1px solid #e2e8f0", fontSize: "12px" }}
                />
                <Bar dataKey="count" name="Records" radius={[8, 8, 0, 0]} maxBarSize={48}>
                  {funnelChartData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.fill} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-4">
            <h2 className="text-base font-bold text-navy-900">Pipeline Composition</h2>
            <p className="text-xs text-slate-500">Active distribution of stored intelligence entities</p>
          </div>
          {entityPieData.length === 0 ? (
            <div className="flex h-72 flex-col items-center justify-center rounded-lg border border-dashed border-slate-200 bg-slate-50/70 p-6 text-center">
              <p className="text-sm font-semibold text-navy-900">No pipeline records yet</p>
              <p className="mt-1 text-xs text-slate-500">
                Run a campaign pipeline to populate the live composition chart.
              </p>
            </div>
          ) : (
            <div className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={entityPieData}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="46%"
                    innerRadius={52}
                    outerRadius={86}
                    paddingAngle={3}
                  >
                    {entityPieData.map((_, idx) => (
                      <Cell key={`pie-${idx}`} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip contentStyle={{ borderRadius: "10px", border: "1px solid #e2e8f0", fontSize: "12px" }} />
                  <Legend verticalAlign="bottom" height={36} iconType="circle" wrapperStyle={{ fontSize: "12px" }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>

      {/* Secondary Analytics Row: Revenue vs Pipeline + AI Agent Health Donut & Latency */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="text-base font-bold text-navy-900">Estimated Pipeline vs. Actual Closed Revenue</h2>
              <p className="text-xs text-slate-500">Strictly separates open pipeline estimates from closed-won revenue</p>
            </div>
            <Link to="/analytics" className="text-xs font-semibold text-marc-cyan hover:underline">
              Revenue Ledger
            </Link>
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={revenueChartData} margin={{ top: 10, right: 16, left: 0, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis dataKey="name" tick={{ fontSize: 11, fill: "#475569" }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fontSize: 11, fill: "#475569" }} axisLine={false} tickLine={false} />
                <Tooltip contentStyle={{ borderRadius: "10px", border: "1px solid #e2e8f0", fontSize: "12px" }} />
                <Legend wrapperStyle={{ fontSize: "12px" }} />
                <Bar dataKey="Est. Pipeline ($)" fill="#0095D9" radius={[6, 6, 0, 0]} maxBarSize={36} />
                <Bar dataKey="Closed Revenue ($)" fill="#10B981" radius={[6, 6, 0, 0]} maxBarSize={36} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-4 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Cpu className="h-4 w-4 text-marc-magenta" />
              <div>
                <h2 className="text-base font-bold text-navy-900">AI Agent Execution Telemetry</h2>
                <p className="text-xs text-slate-500">Recent orchestrator runs (duration in ms) & status split</p>
              </div>
            </div>
            <Link to="/agents" className="text-xs font-semibold text-marc-cyan hover:underline">
              All Traces
            </Link>
          </div>

          {agentPerfData.length === 0 ? (
            <div className="flex h-64 flex-col items-center justify-center rounded-lg border border-dashed border-slate-200 bg-slate-50/70 p-6 text-center">
              <p className="text-sm font-semibold text-navy-900">No agent runs yet</p>
              <p className="mt-1 text-xs text-slate-500">
                Execute any M.A.R.C.8 stage to visualize live agent latency and health.
              </p>
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <div className="h-60 sm:col-span-2">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={agentPerfData} margin={{ top: 10, right: 12, left: -16, bottom: 5 }}>
                    <defs>
                      <linearGradient id="agentCyanGrad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#0095D9" stopOpacity={0.35} />
                        <stop offset="95%" stopColor="#0095D9" stopOpacity={0.02} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                    <XAxis dataKey="run" tick={{ fontSize: 11, fill: "#475569" }} axisLine={false} tickLine={false} />
                    <YAxis tick={{ fontSize: 11, fill: "#475569" }} axisLine={false} tickLine={false} />
                    <Tooltip contentStyle={{ borderRadius: "10px", border: "1px solid #e2e8f0", fontSize: "12px" }} />
                    <Area
                      type="monotone"
                      dataKey="durationMs"
                      name="Duration (ms)"
                      stroke="#0095D9"
                      strokeWidth={2.5}
                      fill="url(#agentCyanGrad)"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={agentPieData}
                      dataKey="value"
                      nameKey="name"
                      cx="50%"
                      cy="45%"
                      innerRadius={30}
                      outerRadius={54}
                      paddingAngle={3}
                    >
                      {agentPieData.map((_, idx) => (
                        <Cell key={`ap-${idx}`} fill={idx === 0 ? "#10B981" : PIE_COLORS[idx % PIE_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip contentStyle={{ borderRadius: "10px", border: "1px solid #e2e8f0", fontSize: "11px" }} />
                    <Legend verticalAlign="bottom" iconType="circle" wrapperStyle={{ fontSize: "11px" }} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Campaign Performance Table */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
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
                    <td className="py-2.5 pr-4">
                      <span className="rounded-md bg-marc-cyan/10 px-2 py-0.5 text-xs font-semibold text-marc-cyan">
                        Stage {c.current_stage} / 8
                      </span>
                    </td>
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

      {/* Bottom Operational Activity Row */}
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
