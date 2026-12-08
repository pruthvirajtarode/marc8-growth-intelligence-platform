import React, { useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { apiRequest } from "../lib/api";
import { AlertBanner, EmptyState, LoadingState, PageHeader, StatusBadge } from "../components/UiPrimitives";

interface AgentRun {
  id: string;
  stage_number: number;
  agent_name: string;
  status: string;
  duration_ms: number;
  prompt_tokens: number;
  completion_tokens: number;
  estimated_cost_usd: number;
  provider_mode: string;
  error_message?: string;
  created_at: string;
}

interface AgentRunDetail extends AgentRun {
  input_payload?: Record<string, unknown>;
  output_payload?: Record<string, unknown>;
  logs: Array<{ id: string; level: string; message: string; logged_at: string }>;
}

export const AgentsPage: React.FC = () => {
  const [runs, setRuns] = useState<AgentRun[]>([]);
  const [selected, setSelected] = useState<AgentRunDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    apiRequest<{ items: AgentRun[] }>("/api/agents/runs")
      .then((res) => setRuns(res.items))
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load agent runs"))
      .finally(() => setLoading(false));
  };

  useEffect(load, []);

  const inspectRun = async (id: string) => {
    try {
      const detail = await apiRequest<AgentRunDetail>(`/api/agents/runs/${id}`);
      setSelected(detail);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to inspect trace");
    }
  };

  return (
    <div>
      <PageHeader
        title="AI Agent Monitoring & Traceability"
        subtitle="Inspect every orchestrator execution ID, timing, token usage, cost, provider mode, and structured log trace."
        actions={
          <button
            onClick={load}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw className="h-3.5 w-3.5" /> Refresh
          </button>
        }
      />
      {error && <AlertBanner type="error" message={error} />}

      {loading ? (
        <LoadingState />
      ) : runs.length === 0 ? (
        <EmptyState
          title="No agent runs recorded yet"
          description="Execute any M.A.R.C.8 stage to inspect persistent orchestrator traces here."
        />
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm lg:col-span-2">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 bg-slate-50 uppercase text-slate-500">
                <tr>
                  <th className="px-3 py-3">Stage / Agent</th>
                  <th className="px-3 py-3">Status</th>
                  <th className="px-3 py-3">Mode</th>
                  <th className="px-3 py-3">Duration</th>
                  <th className="px-3 py-3">Tokens / Cost</th>
                  <th className="px-3 py-3 text-right">Trace</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {runs.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-50">
                    <td className="px-3 py-2.5">
                      <div className="font-semibold text-navy-900">
                        S{r.stage_number} · {r.agent_name}
                      </div>
                      <div className="text-[11px] text-slate-400">{r.id.slice(0, 8)}…</div>
                    </td>
                    <td className="px-3 py-2.5"><StatusBadge status={r.status} /></td>
                    <td className="px-3 py-2.5"><StatusBadge status={r.provider_mode} /></td>
                    <td className="px-3 py-2.5">{r.duration_ms}ms</td>
                    <td className="px-3 py-2.5">
                      {r.prompt_tokens + r.completion_tokens} tok / ${r.estimated_cost_usd.toFixed(4)}
                    </td>
                    <td className="px-3 py-2.5 text-right">
                      <button
                        onClick={() => inspectRun(r.id)}
                        className="font-semibold text-marc-cyan hover:underline"
                      >
                        Inspect
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <h2 className="mb-3 text-sm font-bold text-navy-900">Execution Trace Inspector</h2>
            {!selected ? (
              <p className="text-xs text-slate-500">Select an agent run to inspect its logs and status.</p>
            ) : (
              <div className="space-y-3 text-xs">
                <div>
                  <div className="font-bold text-navy-900">{selected.agent_name}</div>
                  <div className="text-slate-500">Run ID: {selected.id}</div>
                </div>
                {selected.error_message && (
                  <div className="rounded-lg bg-rose-50 p-2 text-rose-800">{selected.error_message}</div>
                )}
                <div className="space-y-1.5">
                  <div className="font-semibold uppercase text-slate-500">Structured Logs</div>
                  {selected.logs.map((l) => (
                    <div key={l.id} className="rounded bg-slate-50 p-2">
                      <span className="font-bold text-navy-900">[{l.level}]</span> {l.message}
                    </div>
                  ))}
                </div>
                {selected.input_payload && (
                  <details className="rounded-lg border border-slate-200 p-2">
                    <summary className="cursor-pointer font-semibold text-navy-900">Input Payload (JSON)</summary>
                    <pre className="mt-2 max-h-40 overflow-auto rounded bg-slate-50 p-2 text-[11px]">
                      {JSON.stringify(selected.input_payload, null, 2)}
                    </pre>
                  </details>
                )}
                {selected.output_payload && (
                  <details className="rounded-lg border border-slate-200 p-2">
                    <summary className="cursor-pointer font-semibold text-navy-900">Output Payload (JSON)</summary>
                    <pre className="mt-2 max-h-48 overflow-auto rounded bg-slate-50 p-2 text-[11px]">
                      {JSON.stringify(selected.output_payload, null, 2)}
                    </pre>
                  </details>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
