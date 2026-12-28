import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Table2, UserCheck, UserPlus } from "lucide-react";
import { apiRequest } from "../lib/api";
import { AlertBanner, EmptyState, LoadingState, PageHeader, StatusBadge } from "../components/UiPrimitives";

interface Campaign {
  id: string;
  name: string;
}
interface Company {
  id: string;
  name: string;
}
interface Lead {
  id: string;
  company_name?: string;
  contact_name?: string;
  contact_title?: string;
  contact_email?: string;
  status: string;
  score: number;
  icp_match_percentage: number;
  qualification_rationale: string;
  verification_status: string;
  is_suppressed: boolean;
}

export const LeadsPage: React.FC = () => {
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [companies, setCompanies] = useState<Company[]>([]);
  const [leads, setLeads] = useState<Lead[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [campaignId, setCampaignId] = useState("");
  const [companyId, setCompanyId] = useState("");
  const [fullName, setFullName] = useState("");
  const [jobTitle, setJobTitle] = useState("VP of Marketing");
  const [email, setEmail] = useState("");
  const [running, setRunning] = useState(false);

  const load = () => {
    setLoading(true);
    Promise.all([
      apiRequest<{ items: Campaign[] }>("/api/campaigns"),
      apiRequest<{ items: Company[] }>("/api/companies"),
      apiRequest<{ items: Lead[] }>("/api/leads"),
    ])
      .then(([cRes, coRes, lRes]) => {
        setCampaigns(cRes.items);
        setCompanies(coRes.items);
        setLeads(lRes.items);
        if (!campaignId && cRes.items.length > 0) setCampaignId(cRes.items[0].id);
        if (!companyId && coRes.items.length > 0) setCompanyId(coRes.items[0].id);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load leads"))
      .finally(() => setLoading(false));
  };

  useEffect(load, []);

  const addContact = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    if (!companyId) {
      setError("Select a company first.");
      return;
    }
    try {
      await apiRequest("/api/contacts", {
        method: "POST",
        body: JSON.stringify({
          company_id: companyId,
          full_name: fullName.trim(),
          job_title: jobTitle.trim(),
          email: email.trim() || undefined,
          verification_status: "unverified",
        }),
      });
      setFullName("");
      setEmail("");
      setSuccess("Contact saved (marked unverified until verified by an approved provider).");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add contact");
    }
  };

  const runLeadDiscovery = async () => {
    if (!campaignId || !companyId) {
      setError("Select both a campaign and a company to run Stage 4 Lead Discovery.");
      return;
    }
    setError(null);
    setSuccess(null);
    setRunning(true);
    try {
      const res = await apiRequest<{ leads: Lead[] }>("/api/leads/discover", {
        method: "POST",
        body: JSON.stringify({ campaign_id: campaignId, company_id: companyId }),
      });
      setSuccess(`Lead Discovery Agent scored ${res.leads.length} lead(s).`);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Lead discovery failed");
    } finally {
      setRunning(false);
    }
  };

  return (
    <div>
      <PageHeader
        stage="Stage 4 — Contact Identification & Qualification"
        title="Lead Management"
        subtitle="Discover, deduplicate, and score decision-makers against your ICP with transparent qualification rationale."
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <Link
              to="/crm-sheet"
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-sm font-semibold text-navy-900 shadow-saas hover:bg-slate-50"
            >
              <Table2 className="h-4 w-4 text-marc-cyan" />
              Open CRM Excel Sheet
            </Link>
            <button
              onClick={runLeadDiscovery}
              disabled={running}
              className="inline-flex items-center gap-1.5 rounded-lg bg-marc-cyan px-4 py-2 text-sm font-semibold text-white hover:bg-sky-600 disabled:opacity-60"
            >
              <UserCheck className="h-4 w-4" />
              {running ? "Scoring Leads..." : "Run Lead Discovery & Scoring"}
            </button>
          </div>
        }
      />

      {error && <AlertBanner type="error" message={error} />}
      {success && <AlertBanner type="success" message={success} />}

      <form onSubmit={addContact} className="mb-6 rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="mb-3 text-xs font-bold uppercase tracking-wide text-navy-900">
          Target Context & Manual Decision-Maker Entry
        </h2>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-6">
          <select
            value={campaignId}
            onChange={(e) => setCampaignId(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Select Campaign</option>
            {campaigns.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <select
            value={companyId}
            onChange={(e) => setCompanyId(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Select Company</option>
            {companies.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <input
            required
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            placeholder="Contact Full Name"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            value={jobTitle}
            onChange={(e) => setJobTitle(e.target.value)}
            placeholder="Job Title"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="name@company.com"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <button
            type="submit"
            className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-navy-900 px-3 py-2 text-sm font-semibold text-white hover:bg-navy-800"
          >
            <UserPlus className="h-4 w-4" /> Add Contact
          </button>
        </div>
      </form>

      {loading ? (
        <LoadingState />
      ) : leads.length === 0 ? (
        <EmptyState
          title="No qualified leads yet"
          description="Select a campaign and company above, then click Run Lead Discovery & Scoring."
        />
      ) : (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Contact & Company</th>
                <th className="px-4 py-3">Email & Verification</th>
                <th className="px-4 py-3">Score / ICP Fit</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Qualification Rationale</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {leads.map((l) => (
                <tr key={l.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3">
                    <div className="font-semibold text-navy-900">{l.contact_name}</div>
                    <div className="text-xs text-slate-500">
                      {l.contact_title || "Decision Maker"} @ {l.company_name}
                    </div>
                  </td>
                  <td className="px-4 py-3 text-xs">
                    <div>{l.contact_email || "—"}</div>
                    <div className="mt-1"><StatusBadge status={l.verification_status} /></div>
                  </td>
                  <td className="px-4 py-3">
                    <div className="text-base font-bold text-marc-cyan">{l.score}</div>
                    <div className="text-xs text-slate-500">ICP: {l.icp_match_percentage}%</div>
                  </td>
                  <td className="px-4 py-3"><StatusBadge status={l.status} /></td>
                  <td className="max-w-md px-4 py-3 text-xs text-slate-600">
                    {l.qualification_rationale}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
