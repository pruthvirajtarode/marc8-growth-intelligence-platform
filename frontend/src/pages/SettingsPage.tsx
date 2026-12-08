import React, { useEffect, useState } from "react";
import { Save, ShieldAlert, Trash2 } from "lucide-react";
import { apiRequest } from "../lib/api";
import { AlertBanner, LoadingState, PageHeader } from "../components/UiPrimitives";

interface SettingsData {
  workspace: {
    id: string;
    name: string;
    require_outreach_approval: boolean;
    data_retention_days: number;
    daily_outreach_limit: number;
  };
  suppression_list: Array<{ id: string; email: string; reason: string; created_at: string }>;
}

export const SettingsPage: React.FC = () => {
  const [data, setData] = useState<SettingsData | null>(null);
  const [name, setName] = useState("");
  const [retention, setRetention] = useState(365);
  const [dailyLimit, setDailyLimit] = useState(50);
  const [requireApproval, setRequireApproval] = useState(true);
  const [suppEmail, setSuppEmail] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    apiRequest<SettingsData>("/api/settings")
      .then((res) => {
        setData(res);
        setName(res.workspace.name);
        setRetention(res.workspace.data_retention_days);
        setDailyLimit(res.workspace.daily_outreach_limit);
        setRequireApproval(res.workspace.require_outreach_approval);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load settings"))
      .finally(() => setLoading(false));
  };

  useEffect(load, []);

  const saveSettings = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    try {
      await apiRequest("/api/settings", {
        method: "PATCH",
        body: JSON.stringify({
          name: name.trim(),
          data_retention_days: Number(retention),
          daily_outreach_limit: Number(dailyLimit),
          require_outreach_approval: requireApproval,
        }),
      });
      setSuccess("Workspace governance settings updated.");
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Update failed");
    }
  };

  const addSuppression = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!suppEmail.trim()) return;
    setError(null);
    try {
      await apiRequest("/api/settings/suppressions", {
        method: "POST",
        body: JSON.stringify({ email: suppEmail.trim(), reason: "manual_opt_out" }),
      });
      setSuppEmail("");
      setSuccess("Email added to workspace suppression list.");
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add suppression");
    }
  };

  const removeSuppression = async (id: string) => {
    setError(null);
    try {
      await apiRequest(`/api/settings/suppressions/${id}`, { method: "DELETE" });
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete suppression");
    }
  };

  return (
    <div>
      <PageHeader
        title="System Settings & Compliance Controls"
        subtitle="Configure outreach approval gates, sending quotas, data retention, and opt-out suppression lists."
      />
      {error && <AlertBanner type="error" message={error} />}
      {success && <AlertBanner type="success" message={success} />}

      {loading || !data ? (
        <LoadingState />
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <form onSubmit={saveSettings} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <h2 className="mb-4 text-sm font-bold uppercase tracking-wide text-navy-900">
              Workspace Governance
            </h2>
            <div className="space-y-4">
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600">Workspace Name</label>
                <input
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600">
                    Data Retention (Days)
                  </label>
                  <input
                    type="number"
                    min={30}
                    max={3650}
                    value={retention}
                    onChange={(e) => setRetention(Number(e.target.value))}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600">
                    Daily Outreach Limit
                  </label>
                  <input
                    type="number"
                    min={1}
                    max={5000}
                    value={dailyLimit}
                    onChange={(e) => setDailyLimit(Number(e.target.value))}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
              </div>
              <label className="flex items-center gap-2 text-sm text-slate-700">
                <input
                  type="checkbox"
                  checked={requireApproval}
                  onChange={(e) => setRequireApproval(e.target.checked)}
                />
                Require human approval before any outbound message is sent
              </label>
              <button
                type="submit"
                className="inline-flex items-center gap-1.5 rounded-lg bg-navy-900 px-4 py-2 text-sm font-semibold text-white hover:bg-navy-800"
              >
                <Save className="h-4 w-4" /> Save Settings
              </button>
            </div>
          </form>

          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="mb-4 flex items-center gap-2">
              <ShieldAlert className="h-4 w-4 text-marc-magenta" />
              <h2 className="text-sm font-bold uppercase tracking-wide text-navy-900">
                Suppression / Opt-Out List
              </h2>
            </div>
            <form onSubmit={addSuppression} className="mb-4 flex gap-2">
              <input
                required
                type="email"
                value={suppEmail}
                onChange={(e) => setSuppEmail(e.target.value)}
                placeholder="optout@domain.com"
                className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <button
                type="submit"
                className="rounded-lg bg-marc-magenta px-3.5 py-2 text-xs font-semibold text-white hover:bg-rose-700"
              >
                Suppress
              </button>
            </form>
            {data.suppression_list.length === 0 ? (
              <p className="text-xs text-slate-500">No suppressed email addresses yet.</p>
            ) : (
              <div className="space-y-2">
                {data.suppression_list.map((s) => (
                  <div key={s.id} className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2 text-xs">
                    <div>
                      <span className="font-semibold text-navy-900">{s.email}</span>
                      <span className="ml-2 text-slate-500">({s.reason})</span>
                    </div>
                    <button
                      onClick={() => removeSuppression(s.id)}
                      className="text-rose-600 hover:text-rose-800"
                      aria-label="Remove suppression"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
