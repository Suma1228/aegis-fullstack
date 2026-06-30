import { createFileRoute } from "@tanstack/react-router";
import { AppShell } from "@/components/layout/AppShell";
import { GlassPanel } from "@/components/ui-ext/GlassPanel";
import {
  Sparkles, Brain, Radar, ShieldCheck, Users,
  MessageCircle, AlertTriangle, CheckCircle2,
  RefreshCw, Info, TrendingUp, Search,
} from "lucide-react";
import { useEffect, useState } from "react";
import api from "@/lib/api/client";

export const Route = createFileRoute("/ops/insights")({
  head: () => ({ meta: [{ title: "AI Insights — Aegis Ops" }] }),
  component: OpsInsights,
});

// ── helpers ───────────────────────────────────────────────────────────────────

function OpsStatusBadge({ status }: { status: string }) {
  const cfg: Record<string, { label: string; cls: string; dot: string }> = {
    GREEN: { label: "Healthy",  cls: "bg-success/10 text-success ring-success/30",             dot: "bg-success" },
    AMBER: { label: "At Risk",  cls: "bg-warning/10 text-warning ring-warning/30",             dot: "bg-warning animate-pulse" },
    RED:   { label: "Critical", cls: "bg-destructive/10 text-destructive ring-destructive/30", dot: "bg-destructive animate-pulse" },
  };
  const c = cfg[status] ?? cfg.AMBER;
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold ring-1 ${c.cls}`}>
      <span className={`h-2 w-2 rounded-full ${c.dot}`} />
      {c.label}
    </span>
  );
}

function SentimentBadge({ sentiment }: { sentiment: string }) {
  const cfg: Record<string, { label: string; cls: string }> = {
    POSITIVE: { label: "Positive", cls: "bg-success/10 text-success ring-success/30" },
    NEUTRAL:  { label: "Neutral",  cls: "bg-blue-500/10 text-blue-400 ring-blue-500/30" },
    NEGATIVE: { label: "Negative", cls: "bg-destructive/10 text-destructive ring-destructive/30" },
    ALARMING: { label: "Alarming", cls: "bg-destructive/20 text-destructive ring-destructive/50" },
  };
  const c = cfg[sentiment?.toUpperCase()] ?? cfg.NEUTRAL;
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-1 text-xs font-medium ring-1 ${c.cls}`}>
      {c.label}
    </span>
  );
}

function SlaRiskBadge({ risk }: { risk: string }) {
  const cfg: Record<string, { label: string; cls: string }> = {
    LOW:    { label: "Low Risk",    cls: "bg-success/10 text-success ring-success/30" },
    MEDIUM: { label: "Medium Risk", cls: "bg-warning/10 text-warning ring-warning/30" },
    HIGH:   { label: "High Risk",   cls: "bg-destructive/10 text-destructive ring-destructive/30" },
  };
  const c = cfg[risk?.toUpperCase()] ?? cfg.LOW;
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-1 text-xs font-medium ring-1 ${c.cls}`}>
      {c.label}
    </span>
  );
}

function HealthBadge({ health }: { health: string }) {
  const map: Record<string, string> = {
    HEALTHY:    "bg-success/10 text-success ring-success/30",
    AT_RISK:    "bg-warning/10 text-warning ring-warning/30",
    CRITICAL:   "bg-destructive/10 text-destructive ring-destructive/30",
    BALANCED:   "bg-success/10 text-success ring-success/30",
    IMBALANCED: "bg-warning/10 text-warning ring-warning/30",
  };
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-1 text-xs font-medium ring-1 ${map[health?.toUpperCase()] ?? map.AT_RISK}`}>
      {health ?? "—"}
    </span>
  );
}

function InfoRow({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-col gap-1">
      <span className="text-xs font-medium uppercase tracking-wide text-muted-foreground">{label}</span>
      <div className="text-sm text-foreground">{children}</div>
    </div>
  );
}

function AgentPanel({ icon: Icon, title, children }: { icon: any; title: string; children: React.ReactNode }) {
  return (
    <GlassPanel className="p-5 space-y-4">
      <div className="flex items-center gap-2">
        <div className="grid h-8 w-8 place-items-center rounded-lg bg-primary/10 ring-1 ring-primary/30">
          <Icon className="h-4 w-4 text-primary" />
        </div>
        <h3 className="font-semibold text-foreground">{title}</h3>
      </div>
      <div className="space-y-3">{children}</div>
    </GlassPanel>
  );
}

// ── complaint ai analysis lookup ──────────────────────────────────────────────

function ComplaintAISearch() {
  const [refNumber, setRefNumber] = useState("");
  const [complaint, setComplaint] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSearch = async () => {
    if (!refNumber.trim()) return;
    try {
      setLoading(true);
      setError("");
      setComplaint(null);
      // search complaints list and find by complaint_number
      const res = await api.get(`/api/ops/complaints`);
      const found = res.data.find(
        (c: any) =>
          c.complaint_number?.toLowerCase() === refNumber.trim().toLowerCase() ||
          c.id === refNumber.trim()
      );
      if (!found) {
        setError("No complaint found with that reference number.");
        return;
      }
      // fetch full complaint with ai_analysis
      const detail = await api.get(`/api/ops/complaints/${found.id}`);
      setComplaint(detail.data);
    } catch (err: any) {
      setError(err?.response?.data?.detail ?? "Complaint not found.");
    } finally {
      setLoading(false);
    }
  };

  const ai = complaint?.ai_analysis;
  const explainability = ai?.explainability ?? {};

  return (
    <div className="space-y-4">
      {/* search bar */}
      <GlassPanel className="p-5">
        <h2 className="text-sm font-semibold text-foreground mb-3 flex items-center gap-2">
          <Brain className="h-4 w-4 text-primary" />
          Complaint AI Analysis
        </h2>
        <form
          onSubmit={(e) => { e.preventDefault(); handleSearch(); }}
          className="flex flex-col gap-3 sm:flex-row sm:items-center"
        >
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
            <input
              type="text"
              value={refNumber}
              onChange={(e) => setRefNumber(e.target.value)}
              placeholder="Enter complaint reference number (e.g. CMP-80B276C3)"
              className="w-full rounded-xl border border-border bg-input/40 py-2.5 pl-10 pr-3 text-sm text-foreground placeholder:text-muted-foreground focus:border-primary/60 focus:outline-none focus:ring-2 focus:ring-primary/30"
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground transition hover:opacity-90 disabled:opacity-50"
          >
            <Search className="h-4 w-4" />
            {loading ? "Searching..." : "Search"}
          </button>
        </form>
        {error && <p className="mt-3 text-sm text-destructive">{error}</p>}
      </GlassPanel>

      {/* complaint ai result */}
      {complaint && ai && (
        <GlassPanel className="p-5 space-y-4">
          {/* header */}
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs text-muted-foreground">
                {complaint.complaint_number} — {complaint.title}
              </p>
            </div>
            <OpsStatusBadge status={explainability.operations_status ?? "AMBER"} />
          </div>

          {/* triage row */}
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 rounded-xl border border-border/50 bg-background/20 p-4">
            <InfoRow label="Category">{ai.category ?? "—"}</InfoRow>
            <InfoRow label="Priority">{ai.priority ?? "—"}</InfoRow>
            <InfoRow label="Sentiment"><SentimentBadge sentiment={ai.sentiment} /></InfoRow>
            <InfoRow label="SLA Risk"><SlaRiskBadge risk={ai.sla_risk} /></InfoRow>
            <InfoRow label="Confidence">{ai.confidence != null ? `${(ai.confidence * 100).toFixed(0)}%` : "—"}</InfoRow>
            <InfoRow label="Assigned Team">{ai.assigned_team ?? "—"}</InfoRow>
          </div>

          {/* assessment + action */}
          {ai.reason && ai.reason !== "N/A" && (
            <div className="rounded-lg border border-border/50 bg-background/20 px-4 py-3">
              <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground mb-1">Assessment</p>
              <p className="text-sm text-foreground">{ai.reason}</p>
            </div>
          )}
          {ai.suggested_action && ai.suggested_action !== "N/A" && (
            <div className="flex items-start gap-2 rounded-lg bg-primary/5 border border-primary/20 px-3 py-2">
              <Info className="h-3.5 w-3.5 text-primary mt-0.5 shrink-0" />
              <span className="text-xs text-foreground">{ai.suggested_action}</span>
            </div>
          )}

          {/* agent sub-outputs from explainability */}
          {explainability.trend?.direction && (
            <div className="rounded-xl border border-border/50 bg-background/20 p-4 space-y-2">
              <p className="text-xs font-semibold text-foreground flex items-center gap-1.5">
                <TrendingUp className="h-3.5 w-3.5 text-primary" /> Trend at Submission
              </p>
              <div className="grid grid-cols-3 gap-3">
                <InfoRow label="Direction">{explainability.trend.direction}</InfoRow>
                <InfoRow label="Dominant">{explainability.trend.dominant_category}</InfoRow>
                <InfoRow label="Total">{explainability.trend.total_complaints}</InfoRow>
              </div>
            </div>
          )}

          {explainability.sla?.health && (
            <div className="rounded-xl border border-border/50 bg-background/20 p-4 space-y-2">
              <p className="text-xs font-semibold text-foreground flex items-center gap-1.5">
                <ShieldCheck className="h-3.5 w-3.5 text-primary" /> SLA at Submission
              </p>
              <div className="grid grid-cols-3 gap-3">
                <InfoRow label="Health"><HealthBadge health={explainability.sla.health} /></InfoRow>
                <InfoRow label="Compliance">{explainability.sla.compliance_pct || "—"}</InfoRow>
                <InfoRow label="Breaches">{explainability.sla.breach_count}</InfoRow>
              </div>
            </div>
          )}

          {explainability.sentiment?.pulse && (
            <div className="rounded-xl border border-border/50 bg-background/20 p-4 space-y-2">
              <p className="text-xs font-semibold text-foreground flex items-center gap-1.5">
                <MessageCircle className="h-3.5 w-3.5 text-primary" /> Sentiment at Submission
              </p>
              <div className="grid grid-cols-3 gap-3">
                <InfoRow label="Pulse"><SentimentBadge sentiment={explainability.sentiment.pulse} /></InfoRow>
                <InfoRow label="Negative Rate">
                  {explainability.sentiment.negative_rate != null ? `${explainability.sentiment.negative_rate}%` : "—"}
                </InfoRow>
                <InfoRow label="Churn Risk">{explainability.sentiment.churn_risk || "—"}</InfoRow>
              </div>
              {explainability.sentiment.driver && (
                <p className="text-xs text-muted-foreground pt-1">{explainability.sentiment.driver}</p>
              )}
            </div>
          )}

          {/* priority actions */}
          {explainability.top_priority_actions?.length > 0 && (
            <div className="rounded-xl border border-warning/30 bg-warning/5 p-4 space-y-2">
              <p className="text-xs font-semibold text-foreground flex items-center gap-1.5">
                <AlertTriangle className="h-3.5 w-3.5 text-warning" /> Priority Actions
              </p>
              <ul className="space-y-1.5">
                {explainability.top_priority_actions.map((action: string, i: number) => (
                  <li key={i} className="flex items-start gap-2 text-xs text-foreground">
                    <span className="mt-0.5 h-4 w-4 shrink-0 rounded-full bg-warning/20 text-warning text-[10px] font-bold grid place-items-center">
                      {i + 1}
                    </span>
                    {action}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {explainability.positive_highlight && (
            <div className="flex items-start gap-2 rounded-xl border border-success/30 bg-success/5 px-4 py-3">
              <CheckCircle2 className="h-3.5 w-3.5 text-success mt-0.5 shrink-0" />
              <span className="text-xs text-muted-foreground">{explainability.positive_highlight}</span>
            </div>
          )}
        </GlassPanel>
      )}

      {/* no analysis yet */}
      {complaint && !ai && (
        <GlassPanel className="p-5">
          <p className="text-sm text-muted-foreground">No AI analysis available for this complaint.</p>
        </GlassPanel>
      )}
    </div>
  );
}

// ── population analytics panel ────────────────────────────────────────────────

function PopulationAnalytics() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [days, setDays] = useState(30);

  const fetchInsights = async () => {
    try {
      setLoading(true);
      setError("");
      const res = await api.get(`/api/ops/analytics?days=${days}`);
      setData(res.data);
    } catch (err: any) {
      setError(err?.response?.data?.detail ?? "Failed to load analytics.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchInsights(); }, [days]);

  const trend     = data?.trend ?? {};
  const sla       = data?.sla ?? {};
  const workload  = data?.workload ?? {};
  const sentiment = data?.sentiment ?? {};

  return (
    <div className="space-y-4">
      {/* section header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <h2 className="text-sm font-semibold text-foreground flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-primary" />
            Population Analytics
          </h2>
          {data && <OpsStatusBadge status={data.operations_status ?? "AMBER"} />}
        </div>
        <div className="flex items-center gap-2">
          <select
            value={days}
            onChange={(e) => setDays(Number(e.target.value))}
            className="rounded-lg border border-border bg-background/40 px-3 py-1.5 text-xs text-foreground focus:outline-none focus:ring-1 focus:ring-primary/40"
          >
            <option value={7}>Last 7 days</option>
            <option value={30}>Last 30 days</option>
            <option value={90}>Last 90 days</option>
          </select>
          <button
            onClick={fetchInsights}
            disabled={loading}
            className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-background/40 px-3 py-1.5 text-xs text-foreground hover:bg-background/60 disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </button>
        </div>
      </div>

      {error && (
        <GlassPanel className="p-4">
          <p className="text-sm text-destructive">{error}</p>
        </GlassPanel>
      )}

      {loading && (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {[...Array(5)].map((_, i) => (
            <div key={i} className="h-44 rounded-2xl bg-muted/20 animate-pulse" />
          ))}
        </div>
      )}

      {data && !loading && (
        <div className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">

            {/* trend */}
            <AgentPanel icon={TrendingUp} title="Trend Analyzer">
              <div className="grid grid-cols-2 gap-3">
                <InfoRow label="Direction">{trend.trend_direction ?? "—"}</InfoRow>
                <InfoRow label="Dominant">{trend.dominant_category ?? "—"}</InfoRow>
                <InfoRow label="Total Complaints">{trend.total_period_complaints ?? "—"}</InfoRow>
                <InfoRow label="Peak Period">{trend.peak_period ?? "—"}</InfoRow>
              </div>
              {trend.trend_summary && (
                <p className="text-xs text-muted-foreground border-t border-border/40 pt-3">
                  {trend.trend_summary}
                </p>
              )}
              {trend.recommendation && (
                <div className="flex items-start gap-2 rounded-lg bg-primary/5 border border-primary/20 px-3 py-2">
                  <Info className="h-3.5 w-3.5 text-primary mt-0.5 shrink-0" />
                  <span className="text-xs text-foreground">{trend.recommendation}</span>
                </div>
              )}
            </AgentPanel>

            {/* sla */}
            <AgentPanel icon={ShieldCheck} title="SLA Performance">
              <div className="grid grid-cols-2 gap-3">
                <InfoRow label="Health"><HealthBadge health={sla.compliance_health ?? ""} /></InfoRow>
                <InfoRow label="Compliance">{sla.compliance_percentage ?? "—"}</InfoRow>
                <InfoRow label="Breach Count">{sla.sla_breach_count ?? "—"}</InfoRow>
                <InfoRow label="Weakest Area">{sla.weakest_area ?? "—"}</InfoRow>
              </div>
              {sla.root_cause_hypothesis && (
                <p className="text-xs text-muted-foreground border-t border-border/40 pt-3">
                  {sla.root_cause_hypothesis}
                </p>
              )}
              {sla.immediate_action && (
                <div className="flex items-start gap-2 rounded-lg bg-warning/5 border border-warning/20 px-3 py-2">
                  <AlertTriangle className="h-3.5 w-3.5 text-warning mt-0.5 shrink-0" />
                  <span className="text-xs text-foreground">{sla.immediate_action}</span>
                </div>
              )}
            </AgentPanel>

            {/* workload */}
            <AgentPanel icon={Users} title="Team Workload">
              <div className="grid grid-cols-2 gap-3">
                <InfoRow label="Health"><HealthBadge health={workload.workload_health ?? ""} /></InfoRow>
                <InfoRow label="Total Open">{workload.total_open ?? "—"}</InfoRow>
                <InfoRow label="Overloaded">{workload.most_overloaded_team ?? "—"}</InfoRow>
                <InfoRow label="Available">{workload.most_available_team ?? "—"}</InfoRow>
              </div>
              {workload.rebalancing_action && workload.rebalancing_needed === "YES" && (
                <div className="flex items-start gap-2 rounded-lg bg-warning/5 border border-warning/20 px-3 py-2">
                  <AlertTriangle className="h-3.5 w-3.5 text-warning mt-0.5 shrink-0" />
                  <span className="text-xs text-foreground">{workload.rebalancing_action}</span>
                </div>
              )}
            </AgentPanel>
          </div>

          <div className="grid gap-4 xl:grid-cols-2">

            {/* sentiment */}
            <AgentPanel icon={MessageCircle} title="Sentiment Pulse">
              <div className="grid grid-cols-3 gap-3">
                <InfoRow label="Pulse">
                  <SentimentBadge sentiment={sentiment.sentiment_pulse ?? sentiment.overall_sentiment ?? ""} />
                </InfoRow>
                <InfoRow label="Negative Rate">
                  {sentiment.negative_rate != null ? `${sentiment.negative_rate}%` : "—"}
                </InfoRow>
                <InfoRow label="Churn Risk">{sentiment.churn_risk_level ?? sentiment.churn_risk ?? "—"}</InfoRow>
              </div>
              {sentiment.negative_sentiment_driver && (
                <p className="text-xs text-muted-foreground border-t border-border/40 pt-3">
                  {sentiment.negative_sentiment_driver}
                </p>
              )}
              {sentiment.intervention_recommendation && (
                <div className="flex items-start gap-2 rounded-lg bg-primary/5 border border-primary/20 px-3 py-2">
                  <Info className="h-3.5 w-3.5 text-primary mt-0.5 shrink-0" />
                  <span className="text-xs text-foreground">{sentiment.intervention_recommendation}</span>
                </div>
              )}
            </AgentPanel>

            {/* executive */}
            <AgentPanel icon={Sparkles} title="Executive Synthesis">
              {data.alert_flags?.length > 0 && (
                <div className="space-y-2">
                  {data.alert_flags.map((flag: string, i: number) => (
                    <div key={i} className="flex items-start gap-2 rounded-lg bg-destructive/5 border border-destructive/20 px-3 py-2">
                      <span className="text-xs text-foreground">{flag}</span>
                    </div>
                  ))}
                </div>
              )}
              {data.top_priority_actions?.length > 0 && (
                <div>
                  <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground mb-2">Priority Actions</p>
                  <ul className="space-y-1.5">
                    {data.top_priority_actions.map((action: string, i: number) => (
                      <li key={i} className="flex items-start gap-2 text-xs text-foreground">
                        <span className="mt-0.5 h-4 w-4 shrink-0 rounded-full bg-primary/10 text-primary text-[10px] font-bold grid place-items-center">
                          {i + 1}
                        </span>
                        {action}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              {data.key_risk && (
                <div className="flex items-start gap-2 rounded-lg bg-destructive/5 border border-destructive/20 px-3 py-2">
                  <AlertTriangle className="h-3.5 w-3.5 text-destructive mt-0.5 shrink-0" />
                  <span className="text-xs text-foreground">{data.key_risk}</span>
                </div>
              )}
              {data.positive_highlight && (
                <div className="flex items-start gap-2 rounded-lg bg-success/5 border border-success/20 px-3 py-2">
                  <CheckCircle2 className="h-3.5 w-3.5 text-success mt-0.5 shrink-0" />
                  <span className="text-xs text-foreground">{data.positive_highlight}</span>
                </div>
              )}
            </AgentPanel>
          </div>
        </div>
      )}
    </div>
  );
}

// ── main component ────────────────────────────────────────────────────────────

function OpsInsights() {
  return (
    <AppShell
      role="ops"
      title="AI Insights"
      subtitle="Search a complaint for its AI analysis, or view population-level intelligence below."
    >
      <div className="space-y-8">
        <ComplaintAISearch />
        <div className="border-t border-border/40 pt-6">
          <PopulationAnalytics />
        </div>
      </div>
    </AppShell>
  );
}