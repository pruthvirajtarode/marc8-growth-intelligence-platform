import React, { useEffect, useState } from "react";
import { Pause, Play, Plus } from "lucide-react";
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

const STAGE_LABELS = ["Market", "ICP", "Research", "Leads", "Outreach", "Engage", "Book", "Optimize"];

export const CampaignsPage: React.FC = () => {
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [name, setName] = useState("");
  const [targetService, setTargetService] = useState("Technical SEO & Conversion Optimization");
  const [goal, setGoal] = useState("");
  const [description, setDescription] = useState("");
  const [creating, setCreating] = useState(false);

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
      await apiRequest("/api/campaigns", {
        method: "POST",
        body: JSON.stringify({
          name: name.trim(),
          target_service: targetService.trim(),
          goal: goal.trim() || undefined,
          description: description.trim() || undefined,
        }),
      });
      setName("");
      setGoal("");
      setDescription("");
      setSuccess("Campaign created successfully.");
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create campaign");
    } finally {
      setCreating(false);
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
        subtitle="Create and orchestrate B2B growth campaigns across all 8 M.A.R.C.8 stages."
      />

      {error && <AlertBanner type="error" message={error} />}
      {success && <AlertBanner type="success" message={success} />}

      <form onSubmit={handleCreate} className="mb-6 rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="mb-4 text-sm font-bold uppercase tracking-wide text-navy-900">
          Create New Growth Campaign
        </h2>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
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
            <label className="mb-1 block text-xs font-semibold text-slate-600">Target Service Offering *</label>
            <input
              required
              value={targetService}
              onChange={(e) => setTargetService(e.target.value)}
              placeholder="Technical SEO & Demand Capture"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-marc-cyan focus:outline-none"
            />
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
            <label className="mb-1 block text-xs font-semibold text-slate-600">Description</label>
            <input
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Notes on target market and offer positioning"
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
          description="Create your first campaign above to begin Stage 1 Market Intelligence and Stage 2 ICP Architecture."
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
                <button
                  onClick={() => togglePause(c)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  {c.status === "paused" ? (
                    <>
                      <Play className="h-3.5 w-3.5 text-emerald-600" /> Resume Workflow
                    </>
                  ) : (
                    <>
                      <Pause className="h-3.5 w-3.5 text-amber-600" /> Pause Workflow
                    </>
                  )}
                </button>
              </div>

              <div className="mt-4 grid grid-cols-4 gap-1.5 sm:grid-cols-8">
                {STAGE_LABELS.map((label, idx) => {
                  const stageNum = idx + 1;
                  const active = stageNum <= c.current_stage;
                  return (
                    <div
                      key={label}
                      className={`rounded-md px-2 py-1.5 text-center text-[11px] font-semibold ${
                        active
                          ? "bg-marc-cyan text-white"
                          : "bg-slate-100 text-slate-500"
                      }`}
                    >
                      {stageNum}. {label}
                    </div>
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
