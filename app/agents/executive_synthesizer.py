"""
Executive Synthesizer Agent

The final agent in the analytics pipeline. Consumes all 4 agent outputs
and synthesizes a concise executive briefing with top priorities and actions.
"""

from __future__ import annotations
from typing import Any
from app.agents.llm_provider import LLMProvider

SYSTEM_PROMPT = """You are a Chief Operations Officer receiving an AI-generated operations briefing.
Given a summary of trend, SLA, workload, and sentiment analysis, produce:
1. An overall operations status (GREEN, AMBER, RED)
2. Three top priority actions (ordered by urgency)
3. One key risk to watch (1 sentence)
4. One positive highlight (1 sentence)

Respond ONLY with a JSON object, no markdown:
{
  "operations_status": "<GREEN|AMBER|RED>",
  "top_priority_actions": [
    "<most urgent action>",
    "<second action>",
    "<third action>"
  ],
  "key_risk": "<1 sentence>",
  "positive_highlight": "<1 sentence>"
}"""


async def run_executive_synthesizer_agent(
    trend_output: dict[str, Any],
    sla_output: dict[str, Any],
    workload_output: dict[str, Any],
    sentiment_output: dict[str, Any],
    llm: LLMProvider,
) -> dict[str, Any]:
    """
    Synthesizes all 4 agent outputs into an executive briefing.

    Returns:
        {
            "operations_status": str,
            "top_priority_actions": list[str],
            "key_risk": str,
            "positive_highlight": str,
            "alert_flags": list[str],
            "analytics_summary": dict,
        }
    """
    user_prompt = (
        f"=== TREND ANALYSIS ===\n"
        f"Direction: {trend_output.get('trend_direction')}\n"
        f"Total period complaints: {trend_output.get('total_period_complaints')}\n"
        f"Dominant category: {trend_output.get('dominant_category')}\n"
        f"Summary: {trend_output.get('trend_summary')}\n"
        f"Recommendation: {trend_output.get('recommendation')}\n\n"
        f"=== SLA PERFORMANCE ===\n"
        f"Health: {sla_output.get('compliance_health')}\n"
        f"Compliance: {sla_output.get('compliance_percentage')}\n"
        f"Breach count: {sla_output.get('sla_breach_count')}\n"
        f"Weakest area: {sla_output.get('weakest_area')}\n"
        f"Immediate action: {sla_output.get('immediate_action')}\n\n"
        f"=== TEAM WORKLOAD ===\n"
        f"Workload health: {workload_output.get('workload_health')}\n"
        f"Most overloaded: {workload_output.get('most_overloaded_team')}\n"
        f"Total open: {workload_output.get('total_open')}\n"
        f"Rebalancing needed: {workload_output.get('rebalancing_needed')}\n"
        f"Action: {workload_output.get('rebalancing_action')}\n\n"
        f"=== SENTIMENT PULSE ===\n"
        f"Pulse: {sentiment_output.get('sentiment_pulse')}\n"
        f"Negative rate: {sentiment_output.get('negative_rate', 0):.1f}%\n"
        f"Churn risk: {sentiment_output.get('churn_risk_level')}\n"
        f"Driver: {sentiment_output.get('negative_sentiment_driver')}\n"
        f"Intervention: {sentiment_output.get('intervention_recommendation')}"
    )

    try:
        result = await llm.complete_json(SYSTEM_PROMPT, user_prompt)
    except Exception:
        status = _infer_ops_status(sla_output, sentiment_output, workload_output)
        result = {
            "operations_status": status,
            "top_priority_actions": [
                sla_output.get("immediate_action", "Review SLA compliance."),
                workload_output.get("rebalancing_action", "Review team workloads."),
                sentiment_output.get("intervention_recommendation", "Address negative sentiment."),
            ],
            "key_risk": (
                f"SLA compliance at {sla_output.get('compliance_percentage', 'N/A')} "
                f"with {sla_output.get('sla_breach_count', 0)} breaches poses escalation risk."
            ),
            "positive_highlight": (
                f"Trend direction is {trend_output.get('trend_direction', 'STABLE')} "
                f"with {trend_output.get('total_period_complaints', 0)} complaints managed this period."
            ),
        }

    # Build alert flags from sub-agent signals
    alert_flags = _build_alert_flags(trend_output, sla_output, workload_output, sentiment_output)

    return {
        **result,
        "alert_flags": alert_flags,
        "analytics_summary": {
            "trend": {
                "direction": trend_output.get("trend_direction"),
                "dominant_category": trend_output.get("dominant_category"),
                "total_complaints": trend_output.get("total_period_complaints"),
            },
            "sla": {
                "health": sla_output.get("compliance_health"),
                "compliance_pct": sla_output.get("compliance_percentage"),
                "breach_count": sla_output.get("sla_breach_count"),
            },
            "workload": {
                "health": workload_output.get("workload_health"),
                "overloaded_team": workload_output.get("most_overloaded_team"),
                "total_open": workload_output.get("total_open"),
            },
            "sentiment": {
                "pulse": sentiment_output.get("sentiment_pulse"),
                "negative_rate": sentiment_output.get("negative_rate"),
                "churn_risk": sentiment_output.get("churn_risk_level"),
            },
        },
    }


def _infer_ops_status(sla: dict, sentiment: dict, workload: dict) -> str:
    red_signals = [
        sla.get("compliance_health") == "CRITICAL",
        sentiment.get("sentiment_pulse") == "ALARMING",
        workload.get("workload_health") == "CRITICAL",
    ]
    amber_signals = [
        sla.get("compliance_health") == "AT_RISK",
        sentiment.get("churn_risk_level") == "HIGH",
        workload.get("workload_health") == "IMBALANCED",
        workload.get("rebalancing_needed") == "YES",
    ]
    if any(red_signals):
        return "RED"
    if sum(amber_signals) >= 2:
        return "AMBER"
    return "GREEN"


def _build_alert_flags(trend: dict, sla: dict, workload: dict, sentiment: dict) -> list[str]:
    flags = []
    if trend.get("trend_direction") == "RISING":
        flags.append(f"⚠️ Complaint volume is RISING — dominant category: {trend.get('dominant_category')}")
    if sla.get("compliance_health") in ("AT_RISK", "CRITICAL"):
        flags.append(f"🚨 SLA compliance {sla.get('compliance_percentage')} — {sla.get('sla_breach_count')} breaches")
    if workload.get("rebalancing_needed") == "YES":
        flags.append(f"⚡ Team rebalancing required — {workload.get('most_overloaded_team')} is overloaded")
    if sentiment.get("sentiment_pulse") in ("NEGATIVE", "ALARMING"):
        flags.append(f"😡 Negative customer sentiment detected — churn risk: {sentiment.get('churn_risk_level')}")
    return flags