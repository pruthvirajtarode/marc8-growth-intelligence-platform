import React, { useEffect, useState } from "react";
import { PlugZap } from "lucide-react";
import { apiRequest } from "../lib/api";
import { AlertBanner, LoadingState, PageHeader, StatusBadge } from "../components/UiPrimitives";

interface IntegrationItem {
  id: string;
  category: string;
  provider_name: string;
  status: string;
  is_enabled: boolean;
  config_metadata: { description?: string };
  last_check_message?: string;
}

export const IntegrationsPage: React.FC = () => {
  const [items, setItems] = useState<IntegrationItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    apiRequest<{ items: IntegrationItem[] }>("/api/integrations")
      .then((res) => setItems(res.items))
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load integrations"))
      .finally(() => setLoading(false));
  };

  useEffect(load, []);

  const toggleEnabled = async (item: IntegrationItem) => {
    setError(null);
    setSuccess(null);
    try {
      await apiRequest(`/api/integrations/${item.id}`, {
        method: "PATCH",
        body: JSON.stringify({ is_enabled: !item.is_enabled }),
      });
      setSuccess(`${item.provider_name} ${!item.is_enabled ? "enabled" : "disabled"}.`);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Update failed");
    }
  };

  const testConnection = async (id: string) => {
    setError(null);
    setSuccess(null);
    try {
      const updated = await apiRequest<IntegrationItem>(`/api/integrations/${id}/test`, { method: "POST" });
      setSuccess(`${updated.provider_name}: ${updated.last_check_message}`);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Test failed");
    }
  };

  return (
    <div>
      <PageHeader
        title="Integration Management"
        subtitle="Configure and verify external adapters for Search, Website Analysis, Contact Data, LLM, Email, CRM, and Calendar. Unconfigured providers honestly report Sandbox mode."
      />
      {error && <AlertBanner type="error" message={error} />}
      {success && <AlertBanner type="success" message={success} />}

      {loading ? (
        <LoadingState />
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {items.map((item) => (
            <div key={item.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <span className="text-[11px] font-bold uppercase tracking-wider text-marc-cyan">
                    {item.category.replace(/_/g, " ")}
                  </span>
                  <h3 className="text-base font-bold capitalize text-navy-900">
                    {item.provider_name.replace(/_/g, " ")}
                  </h3>
                  <p className="mt-0.5 text-xs text-slate-600">{item.config_metadata?.description}</p>
                </div>
                <StatusBadge status={item.status} />
              </div>

              {item.last_check_message && (
                <p className="mt-3 rounded-lg bg-slate-50 p-2.5 text-xs text-slate-600">
                  {item.last_check_message}
                </p>
              )}

              <div className="mt-4 flex items-center justify-between gap-2">
                <button
                  type="button"
                  onClick={() => toggleEnabled(item)}
                  className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                    item.is_enabled
                      ? "bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200 hover:bg-emerald-100"
                      : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                  }`}
                >
                  {item.is_enabled ? "Enabled" : "Disabled"}
                </button>
                <button
                  onClick={() => testConnection(item.id)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-navy-900 hover:bg-slate-50"
                >
                  <PlugZap className="h-3.5 w-3.5 text-marc-cyan" /> Test Connection
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
