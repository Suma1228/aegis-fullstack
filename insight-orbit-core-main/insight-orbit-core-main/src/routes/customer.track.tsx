import { createFileRoute } from "@tanstack/react-router";
import { AppShell } from "@/components/layout/AppShell";
import { GlassPanel } from "@/components/ui-ext/GlassPanel";
import { EmptyState } from "@/components/ui-ext/EmptyState";
import { Search, Radar } from "lucide-react";
import { useState } from "react";
import api from "@/lib/api/client";
import { StatusBadge, type ComplaintStatus } from "@/components/ui-ext/StatusBadge";
import { PriorityIndicator, type Priority } from "@/components/ui-ext/PriorityIndicator";

export const Route = createFileRoute("/customer/track")({
  head: () => ({ meta: [{ title: "Track Complaint — Aegis" }] }),
  component: TrackComplaint,
});

function InfoRow({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-col gap-1">
      <span className="text-xs font-medium text-muted-foreground uppercase tracking-wide">{label}</span>
      <div className="text-sm text-foreground">{children}</div>
    </div>
  );
}

function TrackComplaint() {
  const [complaintId, setComplaintId] = useState("");
  const [complaint, setComplaint] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleTrack = async () => {
    if (!complaintId.trim()) return;
    try {
      setLoading(true);
      setError("");
      setComplaint(null);
      const res = await api.get(`/api/complaints/${complaintId.trim()}`);
      setComplaint(res.data);
    } catch (err: any) {
      setError(err?.response?.data?.detail ?? "Complaint not found");
    } finally {
      setLoading(false);
    }
  };

  return (
    <AppShell
      role="customer"
      title="Track Complaint"
      subtitle="Enter your complaint reference number to see the current status and timeline."
    >
      {/* ── search bar ── */}
      <GlassPanel className="p-6">
        <form
          onSubmit={(e) => { e.preventDefault(); handleTrack(); }}
          className="flex flex-col gap-3 sm:flex-row sm:items-center"
        >
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
            <input
              type="text"
              value={complaintId}
              onChange={(e) => setComplaintId(e.target.value)}
              placeholder="Enter Complaint UUID"
              className="w-full rounded-xl border border-border bg-input/40 py-3 pl-10 pr-3 font-mono text-sm text-foreground placeholder:text-muted-foreground focus:border-primary/60 focus:outline-none focus:ring-2 focus:ring-primary/30"
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-primary px-5 py-3 text-sm font-medium text-primary-foreground transition hover:opacity-90"
          >
            <Radar className="h-4 w-4" />
            {loading ? "Tracking..." : "Track"}
          </button>
        </form>
      </GlassPanel>

      {/* ── error ── */}
      {error && (
        <GlassPanel className="mt-6 p-4">
          <p className="text-sm text-destructive">{error}</p>
        </GlassPanel>
      )}

      {/* ── complaint details ── */}
      {complaint && (
        <GlassPanel className="mt-6 p-6">
          <h3 className="text-base font-semibold text-foreground mb-4">Complaint Details</h3>
          <div className="grid gap-4 sm:grid-cols-2">
            <InfoRow label="Reference">{complaint.complaint_number}</InfoRow>
            <InfoRow label="Policy">{complaint.policy_number ?? "—"}</InfoRow>
            <InfoRow label="Title">
              <span className="font-medium">{complaint.title}</span>
            </InfoRow>
            <InfoRow label="Description">
              <span className="text-muted-foreground">{complaint.description}</span>
            </InfoRow>
            <InfoRow label="Status">
              <StatusBadge status={String(complaint.status ?? "new").toLowerCase() as ComplaintStatus} />
            </InfoRow>
            <InfoRow label="Priority">
              <PriorityIndicator priority={String(complaint.priority ?? "medium").toLowerCase() as Priority} />
            </InfoRow>
            <InfoRow label="Assigned Team">
              {complaint.assigned_team?.name ?? "Unassigned"}
            </InfoRow>
            <InfoRow label="SLA Due">
              {complaint.sla_due_at ? new Date(complaint.sla_due_at).toLocaleString() : "—"}
            </InfoRow>
            <InfoRow label="Raised">
              {complaint.created_at ? new Date(complaint.created_at).toLocaleString() : "—"}
            </InfoRow>
            <InfoRow label="Last Updated">
              {complaint.updated_at ? new Date(complaint.updated_at).toLocaleString() : "—"}
            </InfoRow>
          </div>
        </GlassPanel>
      )}

      {/* ── empty state ── */}
      {!complaint && !error && (
        <div className="mt-6">
          <GlassPanel>
            <EmptyState
              icon={Radar}
              title="Awaiting tracking input"
              description="Enter your complaint ID above to see its current status and updates."
            />
          </GlassPanel>
        </div>
      )}
    </AppShell>
  );
}