import React, { useEffect, useMemo, useRef, useState } from "react";
import {
  CheckCircle2,
  Download,
  ExternalLink,
  Plus,
  Save,
  Search,
  ShieldCheck,
  Trash2,
  Upload,
} from "lucide-react";
import { apiRequest } from "../lib/api";
import { AlertBanner, EmptyState, LoadingState, PageHeader, StatusBadge } from "../components/UiPrimitives";

interface LeadRow {
  id: string;
  campaign_id: string;
  campaign_name?: string;
  company_id: string;
  company_name?: string;
  company_domain?: string;
  company_website?: string;
  contact_id: string;
  contact_name?: string;
  contact_title?: string;
  contact_email?: string;
  contact_phone?: string;
  contact_linkedin?: string;
  source_url?: string;
  status: string;
  score: number;
  icp_match_percentage: number;
  qualification_rationale: string;
  source: string;
  verification_status: string;
  created_at: string;
}

interface CampaignOption {
  id: string;
  name: string;
}

interface VerificationProof {
  leadName: string;
  email: string;
  provider: string;
  mode: string;
  verification_status: string;
  hunter_status?: string;
  score?: number;
  mx_records?: boolean;
  smtp_check?: boolean;
  accept_all?: boolean;
  sources?: Array<{ domain?: string; uri?: string; extracted_on?: string }>;
  error?: string;
}

const LEAD_STATUSES = [
  "new",
  "qualified",
  "contacted",
  "warm",
  "meeting_booked",
  "handoff",
  "closed_won",
  "disqualified",
];

function csvEscape(val: unknown): string {
  const s = String(val ?? "");
  if (s.includes(",") || s.includes('"') || s.includes("\n")) {
    return `"${s.replace(/"/g, '""')}"`;
  }
  return s;
}

function parseCsvLine(line: string): string[] {
  const res: string[] = [];
  let cur = "";
  let inQuotes = false;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (ch === '"') {
      if (inQuotes && line[i + 1] === '"') {
        cur += '"';
        i++;
      } else {
        inQuotes = !inQuotes;
      }
    } else if (ch === "," && !inQuotes) {
      res.push(cur.trim());
      cur = "";
    } else {
      cur += ch;
    }
  }
  res.push(cur.trim());
  return res;
}

export const CrmSheetPage: React.FC = () => {
  const [rows, setRows] = useState<LeadRow[]>([]);
  const [campaigns, setCampaigns] = useState<CampaignOption[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  // Filters
  const [search, setSearch] = useState("");
  const [campaignFilter, setCampaignFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [verifFilter, setVerifFilter] = useState("");

  // Inline edits keyed by lead.id
  const [edits, setEdits] = useState<Record<string, Partial<LeadRow>>>({});
  const [savingId, setSavingId] = useState<string | null>(null);
  const [verifyingId, setVerifyingId] = useState<string | null>(null);
  const [proof, setProof] = useState<VerificationProof | null>(null);

  // Add row bar
  const [showAddRow, setShowAddRow] = useState(false);
  const [newCampaignId, setNewCampaignId] = useState("");
  const [newCompany, setNewCompany] = useState("");
  const [newWebsite, setNewWebsite] = useState("");
  const [newName, setNewName] = useState("");
  const [newTitle, setNewTitle] = useState("");
  const [newEmail, setNewEmail] = useState("");
  const [newPhone, setNewPhone] = useState("");
  const [newNotes, setNewNotes] = useState("");
  const [adding, setAdding] = useState(false);

  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const load = () => {
    setLoading(true);
    Promise.all([
      apiRequest<{ items: LeadRow[] }>("/api/leads?limit=500"),
      apiRequest<{ items: CampaignOption[] }>("/api/campaigns"),
    ])
      .then(([lRes, cRes]) => {
        setRows(lRes.items);
        setCampaigns(cRes.items);
        if (!newCampaignId && cRes.items.length > 0) {
          setNewCampaignId(cRes.items[0].id);
        }
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load CRM Lead Sheet"))
      .finally(() => setLoading(false));
  };

  useEffect(load, []);

  const filteredRows = useMemo(() => {
    const q = search.trim().toLowerCase();
    return rows.filter((r) => {
      if (campaignFilter && r.campaign_id !== campaignFilter) return false;
      if (statusFilter && r.status !== statusFilter) return false;
      if (verifFilter && r.verification_status !== verifFilter) return false;
      if (!q) return true;
      return (
        (r.contact_name || "").toLowerCase().includes(q) ||
        (r.contact_title || "").toLowerCase().includes(q) ||
        (r.contact_email || "").toLowerCase().includes(q) ||
        (r.company_name || "").toLowerCase().includes(q) ||
        (r.company_domain || "").toLowerCase().includes(q) ||
        (r.qualification_rationale || "").toLowerCase().includes(q)
      );
    });
  }, [rows, search, campaignFilter, statusFilter, verifFilter]);

  const stats = useMemo(() => {
    const total = filteredRows.length;
    const verified = filteredRows.filter((r) => r.verification_status === "verified").length;
    const unverified = filteredRows.filter((r) => r.verification_status !== "verified").length;
    const qualified = filteredRows.filter((r) =>
      ["qualified", "warm", "meeting_booked", "handoff", "closed_won"].includes(r.status)
    ).length;
    return { total, verified, unverified, qualified };
  }, [filteredRows]);

  const setCell = (id: string, field: keyof LeadRow, value: string) => {
    setEdits((prev) => ({ ...prev, [id]: { ...prev[id], [field]: value } }));
  };

  const getCellVal = (row: LeadRow, field: keyof LeadRow): string => {
    const draft = edits[row.id];
    if (draft && field in draft) return String(draft[field] ?? "");
    return String(row[field] ?? "");
  };

  const isDirty = (id: string) => Boolean(edits[id] && Object.keys(edits[id]).length > 0);

  const saveRow = async (row: LeadRow) => {
    const patch = edits[row.id];
    if (!patch) return;
    setError(null);
    setSuccess(null);
    setSavingId(row.id);
    try {
      const updated = await apiRequest<LeadRow>(`/api/leads/${row.id}`, {
        method: "PATCH",
        body: JSON.stringify(patch),
      });
      setRows((prev) => prev.map((r) => (r.id === row.id ? updated : r)));
      setEdits((prev) => {
        const copy = { ...prev };
        delete copy[row.id];
        return copy;
      });
      setSuccess(`Saved changes for ${updated.contact_name || "lead"}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save row");
    } finally {
      setSavingId(null);
    }
  };

  const verifyEmail = async (row: LeadRow) => {
    if (!row.contact_email) {
      setError("Add an email address to this row before verifying.");
      return;
    }
    setError(null);
    setSuccess(null);
    setVerifyingId(row.id);
    try {
      const res = await apiRequest<{
        lead: LeadRow;
        verification: Omit<VerificationProof, "leadName">;
      }>(`/api/leads/${row.id}/verify`, { method: "POST" });
      setRows((prev) => prev.map((r) => (r.id === row.id ? res.lead : r)));
      setProof({
        leadName: res.lead.contact_name || row.contact_email,
        ...res.verification,
      });
      setSuccess(
        `Live verification complete for ${row.contact_email}: status = ${res.verification.verification_status.toUpperCase()}` +
          (res.verification.score !== undefined ? ` (Confidence: ${res.verification.score}/100)` : "")
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Live verification failed");
    } finally {
      setVerifyingId(null);
    }
  };

  const deleteRow = async (row: LeadRow) => {
    if (!window.confirm(`Remove "${row.contact_name || row.contact_email}" from the CRM Lead Sheet?`)) return;
    setError(null);
    try {
      await apiRequest(`/api/leads/${row.id}`, { method: "DELETE" });
      setRows((prev) => prev.filter((r) => r.id !== row.id));
      setSuccess("Lead row removed.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete lead");
    }
  };

  const addSingleRow = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newCampaignId) {
      setError("Select a campaign first.");
      return;
    }
    setError(null);
    setSuccess(null);
    setAdding(true);
    try {
      await apiRequest("/api/leads/import", {
        method: "POST",
        body: JSON.stringify({
          campaign_id: newCampaignId,
          rows: [
            {
              contact_name: newName.trim(),
              contact_title: newTitle.trim() || undefined,
              company_name: newCompany.trim(),
              company_website: newWebsite.trim() || undefined,
              contact_email: newEmail.trim() || undefined,
              contact_phone: newPhone.trim() || undefined,
              notes: newNotes.trim() || "Added manually in CRM Lead Sheet.",
            },
          ],
        }),
      });
      setNewCompany("");
      setNewWebsite("");
      setNewName("");
      setNewTitle("");
      setNewEmail("");
      setNewPhone("");
      setNewNotes("");
      setShowAddRow(false);
      setSuccess("New lead row added to CRM Sheet.");
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add row");
    } finally {
      setAdding(false);
    }
  };

  const exportToExcelCsv = () => {
    const headers = [
      "Contact Name",
      "Job Title",
      "Company",
      "Domain",
      "Email",
      "Phone",
      "Verification Status",
      "Lead Status",
      "Score",
      "ICP Match %",
      "Source Provider",
      "Campaign",
      "CRM Notes",
      "Created At",
    ];
    const lines = [
      headers.map(csvEscape).join(","),
      ...filteredRows.map((r) =>
        [
          r.contact_name,
          r.contact_title,
          r.company_name,
          r.company_domain,
          r.contact_email,
          r.contact_phone,
          r.verification_status,
          r.status,
          r.score,
          r.icp_match_percentage,
          r.source,
          r.campaign_name,
          r.qualification_rationale,
          r.created_at,
        ]
          .map(csvEscape)
          .join(",")
      ),
    ];
    // UTF-8 BOM so Microsoft Excel opens columns and symbols cleanly
    const blob = new Blob(["\uFEFF" + lines.join("\r\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `MARC8_CRM_Leads_${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
    URL.revokeObjectURL(url);
    setSuccess(`Exported ${filteredRows.length} lead(s) to Excel-compatible CSV.`);
  };

  const handleCsvImport = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const targetCampaign = campaignFilter || newCampaignId || campaigns[0]?.id;
    if (!targetCampaign) {
      setError("Create at least one campaign before importing leads.");
      return;
    }
    setError(null);
    setSuccess(null);
    try {
      const text = await file.text();
      const lines = text.split(/\r?\n/).filter((l) => l.trim().length > 0);
      if (lines.length < 2) {
        setError("CSV file must include a header row and at least one lead row.");
        return;
      }
      const hdr = parseCsvLine(lines[0]).map((h) => h.toLowerCase());
      const idx = (names: string[]) => hdr.findIndex((h) => names.some((n) => h.includes(n)));
      const iName = idx(["contact name", "full name", "name"]);
      const iTitle = idx(["title", "role", "position"]);
      const iComp = idx(["company"]);
      const iWeb = idx(["website", "domain", "url"]);
      const iEmail = idx(["email"]);
      const iPhone = idx(["phone", "mobile"]);
      const iNotes = idx(["note", "rationale"]);

      const parsedRows = lines
        .slice(1)
        .map((line) => {
          const cols = parseCsvLine(line);
          return {
            contact_name: (iName >= 0 ? cols[iName] : cols[0]) || "",
            contact_title: iTitle >= 0 ? cols[iTitle] : undefined,
            company_name: (iComp >= 0 ? cols[iComp] : cols[2]) || "Imported Prospect",
            company_website: iWeb >= 0 ? cols[iWeb] : undefined,
            contact_email: iEmail >= 0 ? cols[iEmail] : undefined,
            contact_phone: iPhone >= 0 ? cols[iPhone] : undefined,
            notes: iNotes >= 0 ? cols[iNotes] : "Imported from Excel/CSV.",
          };
        })
        .filter((r) => r.contact_name.trim().length > 0);

      if (parsedRows.length === 0) {
        setError("No valid rows found in CSV (requires a Name column).");
        return;
      }
      const res = await apiRequest<{ imported: number; total_submitted: number }>("/api/leads/import", {
        method: "POST",
        body: JSON.stringify({ campaign_id: targetCampaign, rows: parsedRows }),
      });
      setSuccess(`Imported ${res.imported} new lead(s) out of ${res.total_submitted} row(s).`);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "CSV import failed");
    } finally {
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  return (
    <div className="space-y-4">
      <PageHeader
        stage="CRM Spreadsheet Workspace"
        title="CRM Lead Sheet"
        subtitle="Manage, edit, cross-verify, import, and export all M.A.R.C.8 leads in an Excel-style spreadsheet connected live to Supabase."
        actions={
          <>
            <button
              type="button"
              onClick={() => setShowAddRow((v) => !v)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 shadow-saas hover:bg-slate-50"
            >
              <Plus className="h-3.5 w-3.5 text-marc-cyan" /> Add Row
            </button>
            <input
              ref={fileInputRef}
              type="file"
              accept=".csv,text/csv"
              onChange={handleCsvImport}
              className="hidden"
            />
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 shadow-saas hover:bg-slate-50"
            >
              <Upload className="h-3.5 w-3.5 text-slate-500" /> Import CSV
            </button>
            <button
              type="button"
              onClick={exportToExcelCsv}
              className="inline-flex items-center gap-1.5 rounded-lg bg-navy-900 px-3.5 py-2 text-xs font-semibold text-white shadow-saas hover:bg-navy-800"
            >
              <Download className="h-3.5 w-3.5" /> Export Excel (.csv)
            </button>
          </>
        }
      />

      {error && <AlertBanner type="error" message={error} />}
      {success && <AlertBanner type="success" message={success} />}

      {/* Live Verification Proof Banner */}
      {proof && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50/70 p-4 text-xs text-slate-800 shadow-saas">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2 font-semibold text-emerald-900">
              <CheckCircle2 className="h-4 w-4 text-emerald-600" />
              Live Verification Proof — {proof.leadName} ({proof.email})
            </div>
            <button
              type="button"
              onClick={() => setProof(null)}
              className="text-xs font-medium text-slate-500 hover:text-slate-800"
            >
              Dismiss
            </button>
          </div>
          <div className="mt-2 grid grid-cols-2 gap-2 sm:grid-cols-5">
            <div className="rounded-lg bg-white px-2.5 py-1.5 ring-1 ring-emerald-200/70">
              <span className="block text-[10px] uppercase text-slate-400">Result</span>
              <span className="font-bold uppercase text-emerald-800">{proof.hunter_status || proof.verification_status}</span>
            </div>
            <div className="rounded-lg bg-white px-2.5 py-1.5 ring-1 ring-emerald-200/70">
              <span className="block text-[10px] uppercase text-slate-400">Confidence</span>
              <span className="font-bold text-slate-900">{proof.score ?? "N/A"} / 100</span>
            </div>
            <div className="rounded-lg bg-white px-2.5 py-1.5 ring-1 ring-emerald-200/70">
              <span className="block text-[10px] uppercase text-slate-400">MX Records</span>
              <span className="font-bold text-slate-900">{proof.mx_records ? "Valid MX" : "Not Found"}</span>
            </div>
            <div className="rounded-lg bg-white px-2.5 py-1.5 ring-1 ring-emerald-200/70">
              <span className="block text-[10px] uppercase text-slate-400">SMTP Check</span>
              <span className="font-bold text-slate-900">{proof.smtp_check ? "Mailbox Exists" : "Unconfirmed"}</span>
            </div>
            <div className="rounded-lg bg-white px-2.5 py-1.5 ring-1 ring-emerald-200/70">
              <span className="block text-[10px] uppercase text-slate-400">Provider</span>
              <span className="font-bold text-slate-900">{proof.provider} ({proof.mode})</span>
            </div>
          </div>
          {proof.sources && proof.sources.length > 0 && (
            <div className="mt-2 flex flex-wrap items-center gap-2 text-[11px] text-slate-600">
              <span className="font-semibold text-slate-700">Public Web Sources:</span>
              {proof.sources.map((s, i) => (
                <a
                  key={i}
                  href={s.uri}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 rounded bg-white px-2 py-0.5 text-marc-cyan underline hover:text-navy-900"
                >
                  {s.domain || "Source"} <ExternalLink className="h-2.5 w-2.5" />
                </a>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Compact Sheet Summary Strip */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div className="rounded-xl border border-slate-200/80 bg-white px-4 py-3 shadow-saas">
          <div className="text-[11px] font-medium text-slate-500">Total Leads in Sheet</div>
          <div className="mt-0.5 font-display text-2xl font-bold text-slate-900 tabular-nums">{stats.total}</div>
        </div>
        <div className="rounded-xl border border-slate-200/80 bg-white px-4 py-3 shadow-saas">
          <div className="text-[11px] font-medium text-slate-500">Verified Emails</div>
          <div className="mt-0.5 font-display text-2xl font-bold text-emerald-600 tabular-nums">{stats.verified}</div>
        </div>
        <div className="rounded-xl border border-slate-200/80 bg-white px-4 py-3 shadow-saas">
          <div className="text-[11px] font-medium text-slate-500">Needs Verification</div>
          <div className="mt-0.5 font-display text-2xl font-bold text-amber-600 tabular-nums">{stats.unverified}</div>
        </div>
        <div className="rounded-xl border border-slate-200/80 bg-white px-4 py-3 shadow-saas">
          <div className="text-[11px] font-medium text-slate-500">Qualified / Active Pipeline</div>
          <div className="mt-0.5 font-display text-2xl font-bold text-marc-cyan tabular-nums">{stats.qualified}</div>
        </div>
      </div>

      {/* Add Row Inline Form */}
      {showAddRow && (
        <form onSubmit={addSingleRow} className="rounded-xl border border-slate-200 bg-white p-4 shadow-saas">
          <div className="mb-3 text-xs font-bold uppercase tracking-wide text-slate-700">
            Add New Lead Row to CRM Sheet
          </div>
          <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
            <select
              required
              value={newCampaignId}
              onChange={(e) => setNewCampaignId(e.target.value)}
              className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
            >
              <option value="">Select Campaign *</option>
              {campaigns.map((c) => (
                <option key={c.id} value={c.id}>{c.name}</option>
              ))}
            </select>
            <input
              required
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              placeholder="Contact Full Name *"
              className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
            />
            <input
              value={newTitle}
              onChange={(e) => setNewTitle(e.target.value)}
              placeholder="Job Title (e.g. VP Marketing)"
              className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
            />
            <input
              required
              value={newCompany}
              onChange={(e) => setNewCompany(e.target.value)}
              placeholder="Company Name *"
              className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
            />
            <input
              value={newWebsite}
              onChange={(e) => setNewWebsite(e.target.value)}
              placeholder="Company Website (optional)"
              className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
            />
            <input
              type="email"
              value={newEmail}
              onChange={(e) => setNewEmail(e.target.value)}
              placeholder="Business Email"
              className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
            />
            <input
              value={newPhone}
              onChange={(e) => setNewPhone(e.target.value)}
              placeholder="Phone Number"
              className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
            />
            <input
              value={newNotes}
              onChange={(e) => setNewNotes(e.target.value)}
              placeholder="CRM Notes"
              className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
            />
          </div>
          <div className="mt-3 flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setShowAddRow(false)}
              className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={adding}
              className="rounded-lg bg-marc-cyan px-4 py-1.5 text-xs font-semibold text-white hover:bg-sky-600 disabled:opacity-60"
            >
              {adding ? "Adding..." : "Save New Row"}
            </button>
          </div>
        </form>
      )}

      {/* Spreadsheet Filter Toolbar */}
      <div className="flex flex-wrap items-center gap-2.5 rounded-xl border border-slate-200/80 bg-white p-3 shadow-saas">
        <div className="relative min-w-[210px] flex-1">
          <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter by name, company, email, title, or notes..."
            className="w-full rounded-lg border border-slate-200 bg-slate-50/70 py-1.5 pl-8 pr-3 text-xs focus:bg-white"
          />
        </div>
        <select
          value={campaignFilter}
          onChange={(e) => setCampaignFilter(e.target.value)}
          className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-700"
        >
          <option value="">All Campaigns</option>
          {campaigns.map((c) => (
            <option key={c.id} value={c.id}>{c.name}</option>
          ))}
        </select>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-700"
        >
          <option value="">All Statuses</option>
          {LEAD_STATUSES.map((s) => (
            <option key={s} value={s}>{s.replace(/_/g, " ")}</option>
          ))}
        </select>
        <select
          value={verifFilter}
          onChange={(e) => setVerifFilter(e.target.value)}
          className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-700"
        >
          <option value="">All Verification</option>
          <option value="verified">Verified</option>
          <option value="unverified">Unverified</option>
          <option value="risky">Risky (Catch-All)</option>
          <option value="invalid">Invalid</option>
        </select>
      </div>

      {/* Excel-Style Spreadsheet Grid */}
      {loading ? (
        <LoadingState label="Loading CRM Lead Sheet..." />
      ) : filteredRows.length === 0 ? (
        <EmptyState
          title="No leads match your filters"
          description="Click Add Row, Import CSV, or run a Campaign Pipeline to populate the CRM Lead Sheet."
        />
      ) : (
        <div className="overflow-hidden rounded-xl border border-slate-200/90 bg-white shadow-saas">
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-100/90 text-[11px] font-semibold uppercase tracking-wider text-slate-600">
                  <th className="w-10 border-r border-slate-200 px-2.5 py-2.5 text-center">#</th>
                  <th className="min-w-[160px] border-r border-slate-200 px-3 py-2.5">Contact Name</th>
                  <th className="min-w-[150px] border-r border-slate-200 px-3 py-2.5">Job Title</th>
                  <th className="min-w-[155px] border-r border-slate-200 px-3 py-2.5">Company</th>
                  <th className="min-w-[200px] border-r border-slate-200 px-3 py-2.5">Email Address</th>
                  <th className="min-w-[125px] border-r border-slate-200 px-3 py-2.5">Phone</th>
                  <th className="min-w-[170px] border-r border-slate-200 px-3 py-2.5">Verification</th>
                  <th className="min-w-[130px] border-r border-slate-200 px-3 py-2.5">Cross-Verify</th>
                  <th className="min-w-[130px] border-r border-slate-200 px-3 py-2.5">CRM Status</th>
                  <th className="w-16 border-r border-slate-200 px-2.5 py-2.5 text-center">Score</th>
                  <th className="min-w-[100px] border-r border-slate-200 px-3 py-2.5">Source</th>
                  <th className="min-w-[220px] border-r border-slate-200 px-3 py-2.5">CRM Notes</th>
                  <th className="w-24 px-2.5 py-2.5 text-center">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200/80">
                {filteredRows.map((row, idx) => {
                  const dirty = isDirty(row.id);
                  const liQuery = encodeURIComponent(`${row.contact_name || ""} ${row.company_name || ""} site:linkedin.com/in`);
                  const googleQuery = encodeURIComponent(`"${row.contact_name || ""}" "${row.company_name || ""}"`);
                  return (
                    <tr
                      key={row.id}
                      className={`transition-colors ${dirty ? "bg-sky-50/40" : "hover:bg-slate-50/80"}`}
                    >
                      <td className="border-r border-slate-200 bg-slate-50/80 px-2.5 py-1.5 text-center font-mono text-[11px] text-slate-400">
                        {idx + 1}
                      </td>
                      <td className="border-r border-slate-200 p-1">
                        <input
                          value={getCellVal(row, "contact_name")}
                          onChange={(e) => setCell(row.id, "contact_name", e.target.value)}
                          className="w-full rounded border border-transparent bg-transparent px-2 py-1 font-medium text-slate-900 hover:border-slate-200 focus:border-marc-cyan focus:bg-white"
                        />
                      </td>
                      <td className="border-r border-slate-200 p-1">
                        <input
                          value={getCellVal(row, "contact_title")}
                          onChange={(e) => setCell(row.id, "contact_title", e.target.value)}
                          placeholder="—"
                          className="w-full rounded border border-transparent bg-transparent px-2 py-1 text-slate-700 hover:border-slate-200 focus:border-marc-cyan focus:bg-white"
                        />
                      </td>
                      <td className="border-r border-slate-200 px-3 py-1.5">
                        <div className="truncate font-semibold text-slate-900">{row.company_name || "—"}</div>
                        <div className="truncate font-mono text-[10.5px] text-slate-400">{row.company_domain || ""}</div>
                      </td>
                      <td className="border-r border-slate-200 p-1">
                        <input
                          value={getCellVal(row, "contact_email")}
                          onChange={(e) => setCell(row.id, "contact_email", e.target.value)}
                          placeholder="no-email"
                          className="w-full rounded border border-transparent bg-transparent px-2 py-1 font-mono text-[11.5px] text-slate-800 hover:border-slate-200 focus:border-marc-cyan focus:bg-white"
                        />
                      </td>
                      <td className="border-r border-slate-200 p-1">
                        <input
                          value={getCellVal(row, "contact_phone")}
                          onChange={(e) => setCell(row.id, "contact_phone", e.target.value)}
                          placeholder="+91..."
                          className="w-full rounded border border-transparent bg-transparent px-2 py-1 font-mono text-[11.5px] text-slate-700 hover:border-slate-200 focus:border-marc-cyan focus:bg-white"
                        />
                      </td>
                      <td className="border-r border-slate-200 px-2.5 py-1.5">
                        <div className="flex items-center justify-between gap-1.5">
                          <StatusBadge status={row.verification_status} />
                          <button
                            type="button"
                            onClick={() => verifyEmail(row)}
                            disabled={verifyingId === row.id || !row.contact_email}
                            title="Run live Hunter.io SMTP & MX email verification"
                            className="inline-flex items-center gap-1 rounded-md border border-slate-200 bg-white px-2 py-1 text-[10.5px] font-semibold text-navy-900 hover:border-marc-cyan hover:text-marc-cyan disabled:opacity-40"
                          >
                            <ShieldCheck className="h-3 w-3" />
                            {verifyingId === row.id ? "..." : "Verify"}
                          </button>
                        </div>
                      </td>
                      <td className="border-r border-slate-200 px-2.5 py-1.5">
                        <div className="flex items-center gap-1.5">
                          <a
                            href={row.contact_linkedin || `https://www.google.com/search?q=${liQuery}`}
                            target="_blank"
                            rel="noreferrer"
                            title="Cross-verify person on LinkedIn"
                            className="inline-flex items-center gap-0.5 rounded bg-sky-50 px-1.5 py-0.5 text-[10.5px] font-semibold text-sky-700 ring-1 ring-sky-200 hover:bg-sky-100"
                          >
                            LinkedIn <ExternalLink className="h-2.5 w-2.5" />
                          </a>
                          <a
                            href={`https://www.google.com/search?q=${googleQuery}`}
                            target="_blank"
                            rel="noreferrer"
                            title="Cross-verify person & company on Google"
                            className="inline-flex items-center gap-0.5 rounded bg-slate-100 px-1.5 py-0.5 text-[10.5px] font-semibold text-slate-700 hover:bg-slate-200"
                          >
                            Web <ExternalLink className="h-2.5 w-2.5" />
                          </a>
                        </div>
                      </td>
                      <td className="border-r border-slate-200 p-1">
                        <select
                          value={getCellVal(row, "status")}
                          onChange={(e) => setCell(row.id, "status", e.target.value)}
                          className="w-full rounded border border-transparent bg-transparent px-1.5 py-1 text-xs font-medium capitalize text-slate-800 hover:border-slate-200 focus:border-marc-cyan focus:bg-white"
                        >
                          {LEAD_STATUSES.map((s) => (
                            <option key={s} value={s}>{s.replace(/_/g, " ")}</option>
                          ))}
                        </select>
                      </td>
                      <td className="border-r border-slate-200 px-2.5 py-1.5 text-center font-mono font-bold text-slate-900">
                        {row.score}
                      </td>
                      <td className="border-r border-slate-200 px-2.5 py-1.5 font-mono text-[11px] text-slate-500">
                        {row.source}
                      </td>
                      <td className="border-r border-slate-200 p-1">
                        <input
                          value={getCellVal(row, "qualification_rationale")}
                          onChange={(e) => setCell(row.id, "qualification_rationale", e.target.value)}
                          className="w-full rounded border border-transparent bg-transparent px-2 py-1 text-slate-600 hover:border-slate-200 focus:border-marc-cyan focus:bg-white"
                        />
                      </td>
                      <td className="px-2 py-1.5 text-center">
                        <div className="flex items-center justify-center gap-1">
                          <button
                            type="button"
                            onClick={() => saveRow(row)}
                            disabled={!dirty || savingId === row.id}
                            title="Save row edits"
                            className={`rounded-md p-1.5 transition ${
                              dirty
                                ? "bg-marc-cyan text-white hover:bg-sky-600"
                                : "text-slate-300"
                            }`}
                          >
                            <Save className="h-3.5 w-3.5" />
                          </button>
                          <button
                            type="button"
                            onClick={() => deleteRow(row)}
                            title="Delete row"
                            className="rounded-md p-1.5 text-slate-400 transition hover:bg-rose-50 hover:text-rose-600"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
