import React, { useEffect, useState } from "react";
import { CalendarCheck, CheckCircle2 } from "lucide-react";
import { apiRequest } from "../lib/api";
import { AlertBanner, EmptyState, LoadingState, PageHeader, StatusBadge } from "../components/UiPrimitives";

interface Lead {
  id: string;
  contact_name?: string;
  company_name?: string;
}
interface Meeting {
  id: string;
  title: string;
  company_name?: string;
  contact_name?: string;
  scheduled_start: string;
  calendar_provider: string;
  status: string;
  provider_confirmed: boolean;
  meeting_link?: string;
}
interface Slot {
  start: string;
  end: string;
  timezone: string;
}

export const MeetingsPage: React.FC = () => {
  const [leads, setLeads] = useState<Lead[]>([]);
  const [meetings, setMeetings] = useState<Meeting[]>([]);
  const [slots, setSlots] = useState<Slot[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [leadId, setLeadId] = useState("");
  const [title, setTitle] = useState("Discovery & Growth Audit Walkthrough");
  const [selectedSlot, setSelectedSlot] = useState("");

  const load = () => {
    setLoading(true);
    Promise.all([
      apiRequest<{ items: Lead[] }>("/api/leads"),
      apiRequest<{ items: Meeting[] }>("/api/meetings"),
      apiRequest<{ slots: Slot[] }>("/api/meetings/availability"),
    ])
      .then(([lRes, mRes, sRes]) => {
        setLeads(lRes.items);
        setMeetings(mRes.items);
        setSlots(sRes.slots);
        if (!leadId && lRes.items.length > 0) setLeadId(lRes.items[0].id);
        if (!selectedSlot && sRes.slots.length > 0) setSelectedSlot(sRes.slots[0].start);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load meetings"))
      .finally(() => setLoading(false));
  };

  useEffect(load, []);

  const schedule = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!leadId || !selectedSlot) return;
    setError(null);
    setSuccess(null);
    try {
      await apiRequest("/api/meetings", {
        method: "POST",
        body: JSON.stringify({
          lead_id: leadId,
          title: title.trim(),
          scheduled_start: selectedSlot,
          duration_minutes: 30,
        }),
      });
      setSuccess("Meeting scheduled (status: pending_confirmation until confirmed by calendar provider).");
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to schedule meeting");
    }
  };

  const confirmMeeting = async (id: string) => {
    setError(null);
    try {
      await apiRequest(`/api/meetings/${id}/confirm`, {
        method: "POST",
        body: JSON.stringify({ meeting_link: "https://meet.marc8.local/confirmed-demo" }),
      });
      setSuccess("Meeting marked confirmed after provider confirmation.");
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Confirmation failed");
    }
  };

  return (
    <div>
      <PageHeader
        stage="Stage 7a — Booking & Calendar Scheduling"
        title="Meeting Management"
        subtitle="Schedule prospect demos against calendar availability. Meetings are only marked confirmed after calendar provider confirmation."
      />
      {error && <AlertBanner type="error" message={error} />}
      {success && <AlertBanner type="success" message={success} />}

      <form onSubmit={schedule} className="mb-6 rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="grid grid-cols-1 gap-3 md:grid-cols-4">
          <select
            value={leadId}
            onChange={(e) => setLeadId(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Select Lead</option>
            {leads.map((l) => (
              <option key={l.id} value={l.id}>{l.contact_name} @ {l.company_name}</option>
            ))}
          </select>
          <input
            required
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Meeting Title"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <select
            value={selectedSlot}
            onChange={(e) => setSelectedSlot(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            {slots.map((s) => (
              <option key={s.start} value={s.start}>
                {new Date(s.start).toUTCString()}
              </option>
            ))}
          </select>
          <button
            type="submit"
            className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-navy-900 px-4 py-2 text-sm font-semibold text-white hover:bg-navy-800"
          >
            <CalendarCheck className="h-4 w-4" /> Schedule Meeting
          </button>
        </div>
      </form>

      {loading ? (
        <LoadingState />
      ) : meetings.length === 0 ? (
        <EmptyState title="No meetings scheduled yet" description="Book a discovery slot above for a warm lead." />
      ) : (
        <div className="space-y-3">
          {meetings.map((m) => (
            <div key={m.id} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div>
                <h3 className="text-base font-bold text-navy-900">{m.title}</h3>
                <div className="text-xs text-slate-600">
                  {m.contact_name} @ {m.company_name} · {new Date(m.scheduled_start).toLocaleString()} · Provider: {m.calendar_provider}
                </div>
              </div>
              <div className="flex items-center gap-2">
                <StatusBadge status={m.status} />
                {!m.provider_confirmed && (
                  <button
                    onClick={() => confirmMeeting(m.id)}
                    className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" /> Record Provider Confirmation
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
