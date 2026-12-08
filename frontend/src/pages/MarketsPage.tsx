import React, { useEffect, useState } from "react";
import { Sparkles } from "lucide-react";
import { apiRequest } from "../lib/api";
import { AlertBanner, EmptyState, LoadingState, PageHeader, StatusBadge } from "../components/UiPrimitives";

interface Campaign {
  id: string;
  name: string;
}
interface Market {
  id: string;
  industry: string;
  sub_industry?: string;
  geography: string;
  market_description: string;
  opportunity_score: number;
  rank: number;
  rationale: string;
  confidence_indicator: string;
  research_timestamp: string;
  research_sources: Array<{ title: string; url: string; verification: string }>;
}

export const MarketsPage: React.FC = () => {
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [markets, setMarkets] = useState<Market[]>([]);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [campaignId, setCampaignId] = useState("");
  const [industry, setIndustry] = useState("B2B SaaS");
  const [geography, setGeography] = useState("North America");
  const [targetService, setTargetService] = useState("Technical SEO & Pipeline Acceleration");

  const load = () => {
    setLoading(true);
    Promise.all([
      apiRequest<{ items: Campaign[] }>("/api/campaigns"),
      apiRequest<{ items: Market[] }>("/api/markets"),
    ])
      .then(([cRes, mRes]) => {
        setCampaigns(cRes.items);
        setMarkets(mRes.items);
        if (!campaignId && cRes.items.length > 0) setCampaignId(cRes.items[0].id);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load market data"))
      .finally(() => setLoading(false));
  };

  useEffect(load, []);

  const runResearch = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    setRunning(true);
    try {
      const res = await apiRequest<{ markets: Market[] }>("/api/markets/research", {
        method: "POST",
        body: JSON.stringify({
          campaign_id: campaignId || undefined,
          industry: industry.trim(),
          geography: geography.trim(),
          target_service: targetService.trim(),
        }),
      });
      setSuccess(`Market Research Agent generated ${res.markets.length} ranked market opportunities.`);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Market research failed");
    } finally {
      setRunning(false);
    }
  };

  return (
    <div>
      <PageHeader
        stage="Stage 1 — Market Mapping & Intelligence"
        title="Market Intelligence"
        subtitle="Run the Market Research Agent to evaluate industries, sub-industries, geographies, and ranked opportunities."
      />
      {error && <AlertBanner type="error" message={error} />}
      {success && <AlertBanner type="success" message={success} />}

      <form onSubmit={runResearch} className="mb-6 rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600">Campaign</label>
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
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600">Industry *</label>
            <input
              required
              value={industry}
              onChange={(e) => setIndustry(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600">Geography *</label>
            <input
              required
              value={geography}
              onChange={(e) => setGeography(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600">Target Service</label>
            <input
              value={targetService}
              onChange={(e) => setTargetService(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
        </div>
        <div className="mt-4 flex justify-end">
          <button
            type="submit"
            disabled={running}
            className="inline-flex items-center gap-1.5 rounded-lg bg-marc-cyan px-4 py-2 text-sm font-semibold text-white hover:bg-sky-600 disabled:opacity-60"
          >
            <Sparkles className="h-4 w-4" />
            {running ? "Running Market Research Agent..." : "Run Market Research Agent"}
          </button>
        </div>
      </form>

      {loading ? (
        <LoadingState />
      ) : markets.length === 0 ? (
        <EmptyState
          title="No market research reports yet"
          description="Select an industry and geography above to generate a Ranked Market Opportunity Report."
        />
      ) : (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          {markets.map((m) => (
            <div key={m.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <span className="text-xs font-bold uppercase text-marc-magenta">Rank #{m.rank}</span>
                  <h3 className="text-base font-bold text-navy-900">
                    {m.sub_industry || m.industry}
                  </h3>
                  <div className="text-xs text-slate-500">
                    {m.industry} · {m.geography}
                  </div>
                </div>
                <div className="text-right">
                  <div className="text-2xl font-extrabold text-marc-cyan">{m.opportunity_score}</div>
                  <StatusBadge status={m.confidence_indicator} />
                </div>
              </div>
              <p className="mt-3 text-sm text-slate-700">{m.rationale}</p>
              <div className="mt-3 border-t border-slate-100 pt-2 text-xs text-slate-500">
                Captured: {new Date(m.research_timestamp).toLocaleString()}
                {m.research_sources?.[0] && (
                  <> · Source: {m.research_sources[0].title}</>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
