"""
SLA Performance Agent

Evaluates SLA compliance rates across teams and priority levels.
Identifies breach hotspots and at-risk complaints.
"""

from __future__ import annotations
from typing import Any
from app.agents.llm_provider import LLMProvider

SLA_HOURS_MAP = {
    "CRITICAL": 4,
    "HIGH": 24,
    "MEDIUM": 48,
    "LOW": 72,
}

SYSTEM_PROMPT = """You are an insurance SLA compliance analyst.
Given SLA performance data across teams and priorities, assess:
1. Overall compliance health (HEALTHY, AT_RISK, CRITICAL)
2. The weakest performing area
3. Root cause hypothesis (1 sentence)
4. Immediate recommended action (1 sentence)

Respond ONLY with a JSON object, no markdown:
{
  "compliance_health": "<HEALTHY|AT_RISK|CRITICAL>",
  "weakest_area": "<team or priority level>",
  "root_cause_hypothesis": "<1 sentence>",
  "immediate_action": "<1 sentence>"
}"""


async def run_sla_performance_agent(
    overall_compliance_rate: float,          # 0.0–1.0
    breaches_by_team: dict[str, int],        # {"Claims Operations Team": 5, ...}
    breaches_by_priority: dict[str, int],    # {"CRITICAL": 2, "HIGH": 8, ...}
    avg_resolution_hours_by_priority: dict[str, float],
    sla_breach_count: int,
    total_resolved: int,
    llm: LLMProvider,
) -> dict[str, Any]:
    """
    Evaluates SLA compliance across the operation.

    Returns:
        {
            "compliance_health": str,
            "weakest_area": str,
            "root_cause_hypothesis": str,
            "immediate_action": str,
            "overall_compliance_rate": float,
            "compliance_percentage": str,
            "breaches_by_team": dict,
            "breaches_by_priority": dict,
            "avg_resolution_hours_by_priority": dict,
            "sla_breach_count": int,
            "total_resolved": int,
        }
    """
    compliance_pct = round(overall_compliance_rate * 100, 1)

    team_breakdown = ", ".join(f"{t}: {b} breaches" for t, b in breaches_by_team.items())
    priority_breakdown = ", ".join(f"{p}: {b} breaches" for p, b in breaches_by_priority.items())
    resolution_breakdown = ", ".join(
        f"{p}: {h:.1f}h avg" for p, h in avg_resolution_hours_by_priority.items()
    )

    user_prompt = (
        f"Overall SLA compliance: {compliance_pct}%\n"
        f"Total resolved: {total_resolved}, Breaches: {sla_breach_count}\n"
        f"Breaches by team: {team_breakdown}\n"
        f"Breaches by priority: {priority_breakdown}\n"
        f"Avg resolution time: {resolution_breakdown}"
    )

    try:
        result = await llm.complete_json(SYSTEM_PROMPT, user_prompt)
    except Exception:
        health = _infer_health(compliance_pct)
        worst_team = (
            max(breaches_by_team, key=breaches_by_team.get)
            if breaches_by_team
            else "Unknown"
        )
        result = {
            "compliance_health": health,
            "weakest_area": worst_team,
            "root_cause_hypothesis": f"High breach concentration in {worst_team} suggests capacity or process issues.",
            "immediate_action": "Conduct immediate capacity review for the highest-breach team.",
        }

    return {
        **result,
        "overall_compliance_rate": overall_compliance_rate,
        "compliance_percentage": f"{compliance_pct}%",
        "breaches_by_team": breaches_by_team,
        "breaches_by_priority": breaches_by_priority,
        "avg_resolution_hours_by_priority": avg_resolution_hours_by_priority,
        "sla_breach_count": sla_breach_count,
        "total_resolved": total_resolved,
    }


def _infer_health(compliance_pct: float) -> str:
    if compliance_pct >= 90:
        return "HEALTHY"
    if compliance_pct >= 75:
        return "AT_RISK"
    return "CRITICAL"