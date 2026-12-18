import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Pause, Play, PlayCircle, Plus } from "lucide-react";
import { apiRequest } from "../lib/api";
import { AlertBanner, EmptyState, LoadingState, PageHeader, StatusBadge } from "../components/UiPrimitives";

interface Campaign {
  id: string;
  name: string;
  description?: string;
  goal?: string;
  target_service: string;
  status: string;
  current_stage: number;
  created_at: string;
}

const STAGES = [
  { num: 1, label: "Market", path: "/markets" },
  { num: 2, label: "ICP", path: "/icp" },
  { num: 3, label: "Research", path: "/companies" },
  { num: 4, label: "Leads", path: "/leads" },
  { num: 5, label: "Outreach", path: "/outreach" },
  { num: 6, label: "Engage", path: "/conversations" },
  { num: 7, label: "Book", path: "/meetings" },
  { num: 8, label: "Optimize", path: "/analytics" },
];

export const CampaignsPage: React.FC = () => {
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [name, setName] = useState("");
  const [industry, setIndustry] = useState("B2B SaaS");
  const [geography, setGeography] = useState("North America");
  const [targetService, setTargetService] = useState("AI Automations — Conversational AI & Workflow Automation");
  const [goal, setGoal] = useState("");
  const [icpBrief, setIcpBrief] = useState(
    "B2B SaaS companies in North America with 50 to 250 employees targeting VP of Marketing and Head of Growth"
  );
  const [targetCompanyName, setTargetCompanyName] = useState("");
  const [targetCompanyUrl, setTargetCompanyUrl] = useState("");
  const [creating, setCreating] = useState(false);
  const [runningId, setRunningId] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    apiRequest<{ items: Campaign[] }>("/api/campaigns")
      .then((res) => setCampaigns(res.items))
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load campaigns"))
      .finally(() => setLoading(false));
  };

  useEffect(load, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    if (name.trim().length < 2) {
      setError("Campaign name must be at least 2 characters.");
      return;
    }
    setCreating(true);
    try {
      const created = await apiRequest<Campaign>("/api/campaigns", {
        method: "POST",
        body: JSON.stringify({
          name: name.trim(),
          target_service: targetService.trim(),
          goal: goal.trim() || undefined,
          description: `Industry: ${industry.trim()} | Region: ${geography.trim()}`,
        }),
      });
      setName("");
      setGoal("");
      setSuccess(
        `Campaign "${created.name}" created. Click "Run AI Pipeline (Stages 1–5)" below to execute the multi-agent workflow.`
      );
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create campaign");
    } finally {
      setCreating(false);
    }
  };

  const runPipeline = async (c: Campaign) => {
    setError(null);
    setSuccess(null);
    setRunningId(c.id);
    try {
      const res = await apiRequest<{
        summary: {
          markets_created: number;
          icp_created: string;
          company_researched?: string;
          leads_scored: number;
          outreach_pending_approval: number;
          next_step: string;
        };
      }>(`/api/campaigns/${c.id}/run-pipeline`, {
        method: "POST",
        body: JSON.stringify({
          industry: industry.trim(),
          geography: geography.trim(),
          natural_language_icp: icpBrief.trim() || undefined,
          target_company_name: targetCompanyName.trim() || undefined,
          target_company_url: targetCompanyUrl.trim() || undefined,
        }),
      });
      const s = res.summary;
      setSuccess(
        `Pipeline completed for "${c.name}": ${s.markets_created} market opportunities, ICP "${s.icp_created}"` +
          (s.company_researched
            ? `, researched ${s.company_researched}, ${s.leads_scored} lead(s) scored, ${s.outreach_pending_approval} outreach draft(s) queued for approval. `
            : ". ") +
          s.next_step
      );
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Pipeline execution failed");
    } finally {
      setRunningId(null);
    }
  };

  const togglePause = async (c: Campaign) => {
    setError(null);
    const endpoint = c.status === "paused" ? "resume" : "pause";
    try {
      await apiRequest(`/api/campaigns/${c.id}/${endpoint}`, { method: "POST" });
      setSuccess(`Campaign "${c.name}" ${endpoint === "pause" ? "paused" : "resumed"}.`);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Action failed");
    }
  };

  return (
    <div>
      <PageHeader
        title="Campaign Management"
        subtitle="Configure campaign inputs (industry, region, goals, ICP) and orchestrate all 8 M.A.R.C.8 AI stages."
      />

      {error && <AlertBanner type="error" message={error} />}
      {success && <AlertBanner type="success" message={success} />}

      <form onSubmit={handleCreate} className="mb-6 rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="mb-4 text-sm font-bold uppercase tracking-wide text-navy-900">
          Create New Growth Campaign & Pipeline Inputs
        </h2>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600">Campaign Name *</label>
            <input
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Q4 Mid-Market SaaS Expansion"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-marc-cyan focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600">Target Industry *</label>
            <input
              required
              value={industry}
              onChange={(e) => setIndustry(e.target.value)}
              placeholder="B2B SaaS / FinTech"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-marc-cyan focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600">Target Region / Geography *</label>
            <input
              required
              value={geography}
              onChange={(e) => setGeography(e.target.value)}
              placeholder="North America / UK / India"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-marc-cyan focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600">Target CANVASA Service Offering *</label>
            <input
              required
              list="canvasa-service-presets"
              value={targetService}
              onChange={(e) => setTargetService(e.target.value)}
              placeholder="Select or type a CANVASA service"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-marc-cyan focus:outline-none"
            />
            <datalist id="canvasa-service-presets">
              <option value="AI Automations — Conversational AI & Workflow Automation" />
              <option value="AI Automations — Multi-Agent Orchestration & Enterprise RAG" />
              <option value="Web & App Development — Custom Web, SaaS & Mobile Apps" />
              <option value="Web & App Development — E-Commerce, WhatsApp Commerce & ONDC" />
              <option value="Performance & Growth Marketing — Paid Media, CRO & B2B Outbound" />
              <option value="Performance & Growth Marketing — E-Commerce & Q-Commerce Scaling" />
              <option value="Branding & Digital Marketing — Brand Identity, SEO/GEO & Content" />
              <option value="Branding & Digital Marketing — Video Production, UGC & ORM" />
            </datalist>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600">Business Goal</label>
            <input
              value={goal}
              onChange={(e) => setGoal(e.target.value)}
              placeholder="Book 15 qualified enterprise demos"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-marc-cyan focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600">
              Sample Target Company Website (optional)
            </label>
            <input
              value={targetCompanyUrl}
              onChange={(e) => setTargetCompanyUrl(e.target.value)}
              placeholder="https://example.com"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-marc-cyan focus:outline-none"
            />
          </div>
          <div className="md:col-span-2">
            <label className="mb-1 block text-xs font-semibold text-slate-600">
              Target Audience / ICP Brief (Natural Language)
            </label>
            <input
              value={icpBrief}
              onChange={(e) => setIcpBrief(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-marc-cyan focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600">
              Sample Company Name (optional)
            </label>
            <input
              value={targetCompanyName}
              onChange={(e) => setTargetCompanyName(e.target.value)}
              placeholder="Acme Cloud Systems"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-marc-cyan focus:outline-none"
            />
          </div>
        </div>
        <div className="mt-4 flex justify-end">
          <button
            type="submit"
            disabled={creating}
            className="inline-flex items-center gap-1.5 rounded-lg bg-navy-900 px-4 py-2 text-sm font-semibold text-white hover:bg-navy-800 disabled:opacity-60"
          >
            <Plus className="h-4 w-4" />
            {creating ? "Creating..." : "Create Campaign"}
          </button>
        </div>
      </form>

      {loading ? (
        <LoadingState label="Loading campaigns..." />
      ) : campaigns.length === 0 ? (
        <EmptyState
          title="No campaigns yet"
          description="Create your first campaign above, then click Run AI Pipeline (Stages 1–5) to run the multi-agent growth engine."
        />
      ) : (
        <div className="space-y-4">
          {campaigns.map((c) => (
            <div key={c.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2.5">
                    <h3 className="text-lg font-bold text-navy-900">{c.name}</h3>
                    <StatusBadge status={c.status} />
                  </div>
                  <p className="mt-1 text-sm text-slate-600">
                    Service: <span className="font-medium text-navy-900">{c.target_service}</span>
                    {c.goal && <> · Goal: {c.goal}</>}
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <button
                    onClick={() => runPipeline(c)}
                    disabled={runningId === c.id || c.status === "paused"}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-marc-cyan px-3.5 py-1.5 text-xs font-semibold text-white transition hover:bg-sky-600 disabled:opacity-50"
                  >
                    <PlayCircle className="h-3.5 w-3.5" />
                    {runningId === c.id ? "Running Pipeline..." : "Run Pipeline (Stages 1–5)"}
                  </button>
                  <button
                    onClick={() => togglePause(c)}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                  >
                    {c.status === "paused" ? (
                      <>
                        <Play className="h-3.5 w-3.5 text-emerald-600" /> Resume
                      </>
                    ) : (
                      <>
                        <Pause className="h-3.5 w-3.5 text-amber-600" /> Pause
                      </>
                    )}
                  </button>
                </div>
              </div>

              {runningId === c.id && (
                <div className="mt-3 flex items-center gap-2 rounded-lg border border-sky-200 bg-sky-50 px-3 py-2 text-xs font-medium text-sky-900">
                  <span className="h-2 w-2 animate-ping rounded-full bg-marc-cyan" />
                  Running M.A.R.C.8 AI Pipeline (Stages 1 → 5): Market Research → ICP → Company Discovery &amp; Audit → Lead Qualification → Outreach Drafts...
                </div>
              )}

              <div className="mt-4 grid grid-cols-2 gap-1.5 sm:grid-cols-4 lg:grid-cols-8">
                {STAGES.map((s) => {
                  const active = s.num <= c.current_stage;
                  return (
                    <Link
                      key={s.label}
                      to={s.path}
                      className={`rounded-md px-2 py-1.5 text-center text-[11px] font-semibold transition ${
                        active
                          ? "bg-marc-cyan text-white hover:bg-sky-600"
                          : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                      }`}
                    >
                      {s.num}. {s.label}
                    </Link>
                  );
                })}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
