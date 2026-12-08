import React, { useEffect, useState } from "react";
import { ExternalLink, Plus, SearchCheck } from "lucide-react";
import { apiRequest } from "../lib/api";
import { AlertBanner, EmptyState, LoadingState, PageHeader, StatusBadge } from "../components/UiPrimitives";

interface Campaign {
  id: string;
  name: string;
}
interface Company {
  id: string;
  name: string;
  domain: string;
  website_url: string;
  industry?: string;
  geography?: string;
  technologies: string[];
  verification_status: string;
  latest_audit_score?: number;
  recommended_service?: string;
}
interface CompanyAudit {
  id: string;
  company_id: string;
  company_name?: string;
  recommended_service: string;
  executive_summary: string;
  overall_score: number;
  confidence_indicator: string;
  challenges: string[];
  opportunities: string[];
  evidence_links: Array<{ agent: string; url: string; captured_at: string; verification_status: string }>;
  created_at: string;
}

export const CompaniesPage: React.FC = () => {
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [companies, setCompanies] = useState<Company[]>([]);
  const [audits, setAudits] = useState<CompanyAudit[]>([]);
  const [loading, setLoading] = useState(true);
  const [analyzingId, setAnalyzingId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [campaignId, setCampaignId] = useState("");
  const [name, setName] = useState("");
  const [websiteUrl, setWebsiteUrl] = useState("");
  const [industry, setIndustry] = useState("B2B SaaS");
  const [geography, setGeography] = useState("North America");

  const load = () => {
    setLoading(true);
    Promise.all([
      apiRequest<{ items: Campaign[] }>("/api/campaigns"),
      apiRequest<{ items: Company[] }>("/api/companies"),
      apiRequest<{ items: CompanyAudit[] }>("/api/research/audits"),
    ])
      .then(([cRes, coRes, aRes]) => {
        setCampaigns(cRes.items);
        setCompanies(coRes.items);
        setAudits(aRes.items);
        if (!campaignId && cRes.items.length > 0) setCampaignId(cRes.items[0].id);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load company intelligence"))
      .finally(() => setLoading(false));
  };

  useEffect(load, []);

  const addCompany = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    try {
      const res = await apiRequest<{ deduplicated: boolean; company: Company }>("/api/companies", {
        method: "POST",
        body: JSON.stringify({
          campaign_id: campaignId || undefined,
          name: name.trim(),
          website_url: websiteUrl.trim(),
          industry: industry.trim(),
          geography: geography.trim(),
        }),
      });
      setName("");
      setWebsiteUrl("");
      setSuccess(
        res.deduplicated
          ? `Company domain already existed; deduplicated to "${res.company.name}".`
          : `Added company "${res.company.name}".`
      );
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add company");
    }
  };

  const runResearch = async (company: Company) => {
    setError(null);
    setSuccess(null);
    setAnalyzingId(company.id);
    try {
      await apiRequest("/api/research/analyze", {
        method: "POST",
        body: JSON.stringify({
          company_id: company.id,
          campaign_id: campaignId || undefined,
        }),
      });
      setSuccess(`Stage 3 5-Agent Research Suite completed for ${company.name}.`);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Research failed");
    } finally {
      setAnalyzingId(null);
    }
  };

  return (
    <div>
      <PageHeader
        stage="Stage 3 — Research, Recognition & Opportunity Detection"
        title="Company Intelligence"
        subtitle="Inspect public websites with Website, SEO, Competitor, Growth Signal, and Opportunity Analyst agents."
      />
      {error && <AlertBanner type="error" message={error} />}
      {success && <AlertBanner type="success" message={success} />}

      <form onSubmit={addCompany} className="mb-6 rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="mb-3 text-xs font-bold uppercase tracking-wide text-navy-900">Add Target Company</h2>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-5">
          <select
            value={campaignId}
            onChange={(e) => setCampaignId(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">No Campaign</option>
            {campaigns.map((c) => (
              <option key={c.id} value={c.id}>{c.name}</option>
            ))}
          </select>
          <input
            required
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Company Name *"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            required
            value={websiteUrl}
            onChange={(e) => setWebsiteUrl(e.target.value)}
            placeholder="https://company.com *"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            value={industry}
            onChange={(e) => setIndustry(e.target.value)}
            placeholder="Industry"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <button
            type="submit"
            className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-navy-900 px-4 py-2 text-sm font-semibold text-white hover:bg-navy-800"
          >
            <Plus className="h-4 w-4" /> Add Company
          </button>
        </div>
      </form>

      {loading ? (
        <LoadingState />
      ) : companies.length === 0 ? (
        <EmptyState
          title="No companies discovered yet"
          description="Add a target company above and run the 5-agent Stage 3 Research Suite."
        />
      ) : (
        <>
          <div className="mb-6 overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">Company</th>
                  <th className="px-4 py-3">Industry / Geo</th>
                  <th className="px-4 py-3">Verification</th>
                  <th className="px-4 py-3">Audit Score</th>
                  <th className="px-4 py-3">Recommended Service</th>
                  <th className="px-4 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {companies.map((c) => (
                  <tr key={c.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3">
                      <div className="font-semibold text-navy-900">{c.name}</div>
                      <a
                        href={c.website_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 text-xs text-marc-cyan hover:underline"
                      >
                        {c.domain} <ExternalLink className="h-3 w-3" />
                      </a>
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-600">
                      {c.industry || "—"} / {c.geography || "—"}
                    </td>
                    <td className="px-4 py-3"><StatusBadge status={c.verification_status} /></td>
                    <td className="px-4 py-3 font-semibold text-navy-900">
                      {c.latest_audit_score != null ? `${c.latest_audit_score}/100` : "Not audited"}
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-700">{c.recommended_service || "—"}</td>
                    <td className="px-4 py-3 text-right">
                      <button
                        onClick={() => runResearch(c)}
                        disabled={analyzingId === c.id}
                        className="inline-flex items-center gap-1.5 rounded-lg bg-marc-cyan px-3 py-1.5 text-xs font-semibold text-white hover:bg-sky-600 disabled:opacity-60"
                      >
                        <SearchCheck className="h-3.5 w-3.5" />
                        {analyzingId === c.id ? "Researching..." : "Run Research"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {audits.length > 0 && (
            <div className="space-y-4">
              <h2 className="text-base font-bold text-navy-900">Prospect Intelligence Reports</h2>
              {audits.map((a) => (
                <div key={a.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <h3 className="text-base font-bold text-navy-900">{a.company_name}</h3>
                      <div className="text-xs font-semibold text-marc-magenta">
                        Recommended: {a.recommended_service}
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-bold text-navy-900">Score: {a.overall_score}/100</span>
                      <StatusBadge status={a.confidence_indicator} />
                    </div>
                  </div>
                  <p className="mt-2 text-sm text-slate-700">{a.executive_summary}</p>
                  <div className="mt-3 grid grid-cols-1 gap-4 md:grid-cols-2">
                    <div>
                      <h4 className="text-xs font-bold uppercase text-rose-700">Observed Gaps / Challenges</h4>
                      <ul className="mt-1 list-disc space-y-1 pl-4 text-xs text-slate-600">
                        {a.challenges.map((ch, idx) => <li key={idx}>{ch}</li>)}
                      </ul>
                    </div>
                    <div>
                      <h4 className="text-xs font-bold uppercase text-emerald-700">Evidence & Provenance</h4>
                      <ul className="mt-1 space-y-1 text-xs text-slate-600">
                        {a.evidence_links.map((ev, idx) => (
                          <li key={idx}>
                            {ev.url} · <span className="font-medium">{ev.verification_status}</span> ·{" "}
                            {new Date(ev.captured_at).toLocaleString()}
                          </li>
                        ))}
                      </ul>
                    </div>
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
