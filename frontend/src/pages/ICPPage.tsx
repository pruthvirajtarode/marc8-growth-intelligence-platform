import React, { useEffect, useState } from "react";
import { Target } from "lucide-react";
import { apiRequest } from "../lib/api";
import { AlertBanner, EmptyState, LoadingState, PageHeader } from "../components/UiPrimitives";

interface Campaign {
  id: string;
  name: string;
}
interface ICPProfile {
  id: string;
  name: string;
  natural_language_input?: string;
  industries: string[];
  geographies: string[];
  company_size_min?: number;
  company_size_max?: number;
  revenue_range?: string;
  decision_maker_roles: string[];
  positive_criteria: string[];
  negative_criteria: string[];
  exclusion_rules: string[];
  personas: Array<{
    id: string;
    title: string;
    department?: string;
    pain_points: string[];
    goals: string[];
    messaging_angle?: string;
  }>;
}

export const ICPPage: React.FC = () => {
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [icps, setIcps] = useState<ICPProfile[]>([]);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [campaignId, setCampaignId] = useState("");
  const [nlInput, setNlInput] = useState(
    "B2B SaaS and FinTech companies in North America with 50 to 250 employees targeting VP of Marketing and Head of Growth"
  );

  const load = () => {
    setLoading(true);
    Promise.all([
      apiRequest<{ items: Campaign[] }>("/api/campaigns"),
      apiRequest<{ items: ICPProfile[] }>("/api/icp"),
    ])
      .then(([cRes, iRes]) => {
        setCampaigns(cRes.items);
        setIcps(iRes.items);
        if (!campaignId && cRes.items.length > 0) setCampaignId(cRes.items[0].id);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load ICP profiles"))
      .finally(() => setLoading(false));
  };

  useEffect(load, []);

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    setRunning(true);
    try {
      await apiRequest("/api/icp/generate", {
        method: "POST",
        body: JSON.stringify({
          campaign_id: campaignId || undefined,
          natural_language_input: nlInput.trim(),
        }),
      });
      setSuccess("Structured ICP Profile, Buyer Personas, and Exclusion Rules generated.");
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "ICP generation failed");
    } finally {
      setRunning(false);
    }
  };

  return (
    <div>
      <PageHeader
        stage="Stage 2 — Audience & ICP Architecture"
        title="ICP Builder"
        subtitle="Describe your ideal customer in natural language to generate structured ICP criteria, buyer personas, and exclusion rules."
      />
      {error && <AlertBanner type="error" message={error} />}
      {success && <AlertBanner type="success" message={success} />}

      <form onSubmit={handleGenerate} className="mb-6 rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-3 grid grid-cols-1 gap-4 md:grid-cols-3">
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600">Link to Campaign</label>
            <select
              value={campaignId}
              onChange={(e) => setCampaignId(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="">Workspace-wide</option>
              {campaigns.map((c) => (
                <option key={c.id} value={c.id}>{c.name}</option>
              ))}
            </select>
          </div>
          <div className="md:col-span-2">
            <label className="mb-1 block text-xs font-semibold text-slate-600">
              Natural-Language ICP Brief *
            </label>
            <textarea
              required
              rows={2}
              value={nlInput}
              onChange={(e) => setNlInput(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
        </div>
        <div className="flex justify-end">
          <button
            type="submit"
            disabled={running}
            className="inline-flex items-center gap-1.5 rounded-lg bg-navy-900 px-4 py-2 text-sm font-semibold text-white hover:bg-navy-800 disabled:opacity-60"
          >
            <Target className="h-4 w-4" />
            {running ? "Generating ICP..." : "Generate Structured ICP"}
          </button>
        </div>
      </form>

      {loading ? (
        <LoadingState />
      ) : icps.length === 0 ? (
        <EmptyState
          title="No ICP profiles created yet"
          description="Submit a natural-language ICP brief above to create buyer personas and qualification rules."
        />
      ) : (
        <div className="space-y-4">
          {icps.map((icp) => (
            <div key={icp.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
                <div>
                  <h3 className="text-lg font-bold text-navy-900">{icp.name}</h3>
                  <div className="text-xs text-slate-500">
                    Industries: {icp.industries.join(", ")} · Geographies: {icp.geographies.join(", ")} · Size:{" "}
                    {icp.company_size_min}-{icp.company_size_max} FTE · {icp.revenue_range}
                  </div>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {icp.decision_maker_roles.map((r) => (
                    <span key={r} className="rounded-full bg-marc-cyan/10 px-2.5 py-0.5 text-xs font-semibold text-marc-cyan">
                      {r}
                    </span>
                  ))}
                </div>
              </div>

              <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-3">
                <div>
                  <h4 className="mb-1.5 text-xs font-bold uppercase text-emerald-700">Positive Criteria</h4>
                  <ul className="list-disc space-y-1 pl-4 text-xs text-slate-700">
                    {icp.positive_criteria.map((c, i) => <li key={i}>{c}</li>)}
                  </ul>
                </div>
                <div>
                  <h4 className="mb-1.5 text-xs font-bold uppercase text-rose-700">Negative Criteria</h4>
                  <ul className="list-disc space-y-1 pl-4 text-xs text-slate-700">
                    {icp.negative_criteria.map((c, i) => <li key={i}>{c}</li>)}
                  </ul>
                </div>
                <div>
                  <h4 className="mb-1.5 text-xs font-bold uppercase text-amber-700">Exclusion Rules</h4>
                  <ul className="list-disc space-y-1 pl-4 text-xs text-slate-700">
                    {icp.exclusion_rules.map((c, i) => <li key={i}>{c}</li>)}
                  </ul>
                </div>
              </div>

              {icp.personas.length > 0 && (
                <div className="mt-4 border-t border-slate-100 pt-4">
                  <h4 className="mb-2 text-xs font-bold uppercase text-navy-900">Buyer Personas</h4>
                  <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                    {icp.personas.map((p) => (
                      <div key={p.id} className="rounded-lg bg-slate-50 p-3 text-xs">
                        <div className="font-bold text-navy-900">{p.title}</div>
                        <div className="mt-1 text-slate-600">{p.messaging_angle}</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
