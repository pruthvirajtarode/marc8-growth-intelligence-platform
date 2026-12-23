import React from "react";
import { AlertCircle, CheckCircle2, Loader2 } from "lucide-react";

export const PageHeader: React.FC<{
  title: string;
  subtitle?: string;
  stage?: string;
  actions?: React.ReactNode;
}> = ({ title, subtitle, stage, actions }) => (
  <div className="mb-6 flex flex-col gap-3 border-b border-slate-200/80 pb-5 sm:flex-row sm:items-end sm:justify-between">
    <div>
      {stage && (
        <div className="mb-1.5 inline-flex items-center gap-1.5 rounded-md border border-marc-cyan/20 bg-marc-cyan/[0.06] px-2 py-0.5 text-[11px] font-semibold tracking-wide text-marc-cyan">
          <span className="h-1.5 w-1.5 rounded-full bg-marc-cyan" />
          {stage}
        </div>
      )}
      <h1 className="font-display text-2xl font-bold tracking-tight text-slate-900">{title}</h1>
      {subtitle && <p className="mt-1 text-[13.5px] leading-relaxed text-slate-500">{subtitle}</p>}
    </div>
    {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
  </div>
);

export const StatusBadge: React.FC<{ status: string }> = ({ status }) => {
  const s = (status || "").toLowerCase();
  let cls = "bg-slate-100 text-slate-700 ring-1 ring-slate-200/80";
  let dot = "bg-slate-400";
  if (["active", "completed", "approved", "confirmed", "verified", "verified_live_http", "configured", "positive_interest", "qualified", "closed_won", "synced_live", "sent_live"].includes(s)) {
    cls = "bg-emerald-50/80 text-emerald-700 ring-1 ring-emerald-200/80";
    dot = "bg-emerald-500";
  } else if (["pending_approval", "pending_confirmation", "running", "sandbox", "sent_sandbox", "synced_sandbox", "warm", "awaiting_approval", "paused", "objection", "unverified"].includes(s)) {
    cls = "bg-amber-50/80 text-amber-800 ring-1 ring-amber-200/80";
    dot = "bg-amber-500";
  } else if (["failed", "rejected", "negative", "suppressed", "disqualified", "error", "closed_lost", "closed_negative"].includes(s)) {
    cls = "bg-rose-50/80 text-rose-700 ring-1 ring-rose-200/80";
    dot = "bg-rose-500";
  } else if (["contacted", "meeting_booked", "handoff", "handed_off", "open"].includes(s)) {
    cls = "bg-sky-50/80 text-sky-700 ring-1 ring-sky-200/80";
    dot = "bg-sky-500";
  }
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[11px] font-semibold capitalize ${cls}`}>
      <span className={`h-1.5 w-1.5 rounded-full ${dot}`} />
      {s.replace(/_/g, " ")}
    </span>
  );
};

export const AlertBanner: React.FC<{ type: "error" | "success"; message: string }> = ({ type, message }) => (
  <div
    role="alert"
    className={`mb-4 flex items-start gap-2.5 rounded-lg border p-3 text-sm ${
      type === "error"
        ? "border-rose-200 bg-rose-50 text-rose-800"
        : "border-emerald-200 bg-emerald-50 text-emerald-800"
    }`}
  >
    {type === "error" ? (
      <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
    ) : (
      <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
    )}
    <span>{message}</span>
  </div>
);

export const LoadingState: React.FC<{ label?: string }> = ({ label = "Loading..." }) => (
  <div className="flex items-center justify-center gap-2 py-12 text-sm text-slate-500">
    <Loader2 className="h-5 w-5 animate-spin text-marc-cyan" />
    <span>{label}</span>
  </div>
);

export const EmptyState: React.FC<{ title: string; description: string; action?: React.ReactNode }> = ({
  title,
  description,
  action,
}) => (
  <div className="rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center">
    <h3 className="text-base font-semibold text-navy-900">{title}</h3>
    <p className="mx-auto mt-1 max-w-md text-sm text-slate-500">{description}</p>
    {action && <div className="mt-4">{action}</div>}
  </div>
);
