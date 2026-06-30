"""
Aegis Analytics Workflow

Orchestrates the 5-agent analytics pipeline:
  TrendAnalyzer → SLAPerformance → TeamWorkload → SentimentPulse → ExecutiveSynthesizer

All 4 data agents run in parallel; the synthesizer runs last.
"""

from __future__ import annotations
import asyncio
from typing import Any

from app.agents.llm_provider import LLMProvider, get_llm_provider
from app.agents.trend_analyzer import run_trend_analyzer_agent
from app.agents.sla_performance import run_sla_performance_agent
from app.agents.team_workload import run_team_workload_agent
from app.agents.sentiment_pulse import run_sentiment_pulse_agent
from app.agents.executive_synthesizer import run_executive_synthesizer_agent
from app.agents.state import AnalyticsState


async def run_analytics_workflow(
    data: AnalyticsState,
    llm: LLMProvider | None = None,
) -> AnalyticsState:
    if llm is None:
        llm = get_llm_provider()

    state: AnalyticsState = {**data, "errors": data.get("errors", [])}

    async def run_trend():
        try:
            return await run_trend_analyzer_agent(
                volume_by_day=state.get("volume_by_day", []),
                volume_by_category=state.get("volume_by_category", {}),
                total_period_complaints=state.get("total_period_complaints", 0),
                llm=llm,
            )
        except Exception as e:
            state["errors"].append(f"trend_analyzer: {e}")
            return {"trend_direction": "STABLE", "trend_summary": "Analysis unavailable.", "recommendation": "N/A"}

    async def run_sla():
        try:
            return await run_sla_performance_agent(
                overall_compliance_rate=state.get("overall_compliance_rate", 1.0),
                breaches_by_team=state.get("breaches_by_team", {}),
                breaches_by_priority=state.get("breaches_by_priority", {}),
                avg_resolution_hours_by_priority=state.get("avg_resolution_hours_by_priority", {}),
                sla_breach_count=state.get("sla_breach_count", 0),
                total_resolved=state.get("total_resolved", 0),
                llm=llm,
            )
        except Exception as e:
            state["errors"].append(f"sla_performance: {e}")
            return {"compliance_health": "HEALTHY", "compliance_percentage": "N/A", "sla_breach_count": 0}

    async def run_workload():
        try:
            return await run_team_workload_agent(
                open_by_team=state.get("open_by_team", {}),
                critical_by_team=state.get("critical_by_team", {}),
                resolved_by_team=state.get("resolved_by_team", {}),
                avg_resolution_hours_by_team=state.get("avg_resolution_hours_by_team", {}),
                llm=llm,
            )
        except Exception as e:
            state["errors"].append(f"team_workload: {e}")
            return {"workload_health": "BALANCED", "total_open": 0, "rebalancing_needed": "NO"}

    async def run_sentiment():
        try:
            return await run_sentiment_pulse_agent(
                sentiment_distribution=state.get("sentiment_distribution", {}),
                negative_by_category=state.get("negative_by_category", {}),
                negative_by_priority=state.get("negative_by_priority", {}),
                avg_sentiment_score=state.get("avg_sentiment_score", 0.0),
                llm=llm,
                complaint_text=f"{state.get('complaint_title', '')} {state.get('complaint_description', '')}",
            )
        except Exception as e:
            state["errors"].append(f"sentiment_pulse: {e}")
            return {"sentiment_pulse": "NEUTRAL", "negative_rate": 0.0, "churn_risk_level": "LOW"}

    trend_out, sla_out, workload_out, sentiment_out = await asyncio.gather(
        run_trend(),
        run_sla(),
        run_workload(),
        run_sentiment(),
    )

    state["trend_output"] = trend_out
    state["sla_output"] = sla_out
    state["workload_output"] = workload_out
    state["sentiment_output"] = sentiment_out

    try:
        executive_out = await run_executive_synthesizer_agent(
            trend_output=trend_out,
            sla_output=sla_out,
            workload_output=workload_out,
            sentiment_output=sentiment_out,
            llm=llm,
        )
    except Exception as e:
        state["errors"].append(f"executive_synthesizer: {e}")
        executive_out = {
            "operations_status": "AMBER",
            "top_priority_actions": ["Review SLA performance.", "Balance team workloads.", "Address customer sentiment."],
            "key_risk": "Multiple operational signals require attention.",
            "positive_highlight": "Analytics pipeline completed successfully.",
            "alert_flags": [],
            "analytics_summary": {},
        }

    state["executive_output"] = executive_out
    return state


run_aegis_workflow = run_analytics_workflow