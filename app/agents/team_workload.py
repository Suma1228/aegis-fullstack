"""
Team Workload Agent

Analyzes complaint distribution across teams and identifies
overload/underload situations for rebalancing recommendations.
"""

from __future__ import annotations
from typing import Any
from app.agents.llm_provider import LLMProvider

SYSTEM_PROMPT = """You are an insurance operations workload balancing expert.
Given complaint distribution across teams, assess:
1. Which team is most overloaded
2. Which team has the most capacity
3. Whether rebalancing is needed (YES/NO/MONITOR)
4. A specific rebalancing action if needed (1 sentence)

Respond ONLY with a JSON object, no markdown:
{
  "most_overloaded_team": "<team name>",
  "most_available_team": "<team name>",
  "rebalancing_needed": "<YES|NO|MONITOR>",
  "rebalancing_action": "<1 sentence or 'No action required'>",
  "workload_health": "<BALANCED|IMBALANCED|CRITICAL>"
}"""


async def run_team_workload_agent(
    open_by_team: dict[str, int],             # {"Claims Operations Team": 34, ...}
    critical_by_team: dict[str, int],          # {"Claims Operations Team": 5, ...}
    resolved_by_team: dict[str, int],          # {"Claims Operations Team": 20, ...}
    avg_resolution_hours_by_team: dict[str, float],
    llm: LLMProvider,
) -> dict[str, Any]:
    """
    Analyzes team workload distribution.

    Returns:
        {
            "most_overloaded_team": str,
            "most_available_team": str,
            "rebalancing_needed": str,
            "rebalancing_action": str,
            "workload_health": str,
            "open_by_team": dict,
            "critical_by_team": dict,
            "resolved_by_team": dict,
            "avg_resolution_hours_by_team": dict,
            "total_open": int,
            "team_load_scores": dict,
        }
    """
    total_open = sum(open_by_team.values())

    # Compute weighted load score: open * 1.0 + critical * 2.0
    team_load_scores = {
        team: open_by_team.get(team, 0) + (critical_by_team.get(team, 0) * 2)
        for team in set(open_by_team) | set(critical_by_team)
    }

    open_summary = ", ".join(f"{t}: {c} open" for t, c in open_by_team.items())
    critical_summary = ", ".join(f"{t}: {c} critical" for t, c in critical_by_team.items())
    resolved_summary = ", ".join(f"{t}: {c} resolved" for t, c in resolved_by_team.items())
    resolution_summary = ", ".join(
        f"{t}: {h:.1f}h" for t, h in avg_resolution_hours_by_team.items()
    )

    user_prompt = (
        f"Total open complaints: {total_open}\n"
        f"Open by team: {open_summary}\n"
        f"Critical by team: {critical_summary}\n"
        f"Resolved (period): {resolved_summary}\n"
        f"Avg resolution time: {resolution_summary}"
    )

    try:
        result = await llm.complete_json(SYSTEM_PROMPT, user_prompt)
    except Exception:
        overloaded = max(team_load_scores, key=team_load_scores.get) if team_load_scores else "Unknown"
        available = min(team_load_scores, key=team_load_scores.get) if team_load_scores else "Unknown"
        result = {
            "most_overloaded_team": overloaded,
            "most_available_team": available,
            "rebalancing_needed": "MONITOR",
            "rebalancing_action": f"Consider shifting non-critical complaints from {overloaded} to {available}.",
            "workload_health": _infer_workload_health(team_load_scores),
        }

    return {
        **result,
        "open_by_team": open_by_team,
        "critical_by_team": critical_by_team,
        "resolved_by_team": resolved_by_team,
        "avg_resolution_hours_by_team": avg_resolution_hours_by_team,
        "total_open": total_open,
        "team_load_scores": team_load_scores,
    }


def _infer_workload_health(scores: dict[str, float]) -> str:
    if not scores:
        return "BALANCED"
    values = list(scores.values())
    if not values:
        return "BALANCED"
    max_v, min_v = max(values), min(values)
    if min_v == 0:
        ratio = float("inf")
    else:
        ratio = max_v / min_v
    if ratio > 5:
        return "CRITICAL"
    if ratio > 2.5:
        return "IMBALANCED"
    return "BALANCED"