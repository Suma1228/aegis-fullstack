"""
Trend Analyzer Agent

Analyzes complaint volume trends over time and detects anomalies/spikes.
"""

from __future__ import annotations
from typing import Any
from app.agents.llm_provider import LLMProvider

SYSTEM_PROMPT = """You are an insurance operations trend analyst.
Given complaint volume data over time, identify:
1. Key trend direction (RISING, FALLING, STABLE, VOLATILE)
2. The most notable pattern or anomaly
3. A brief actionable insight

Respond ONLY with a JSON object, no markdown:
{
  "trend_direction": "<RISING|FALLING|STABLE|VOLATILE>",
  "peak_period": "<period with highest volume>",
  "trend_summary": "<1 sentence summary>",
  "recommendation": "<1 sentence action>"
}"""


async def run_trend_analyzer_agent(
    volume_by_day: list[dict],
    volume_by_category: dict[str, int],
    total_period_complaints: int,
    llm: LLMProvider,
) -> dict[str, Any]:
    """
    Analyzes complaint trends over time.

    Args:
        volume_by_day: List of {"date": str, "count": int}
        volume_by_category: {"CLAIMS": 45, "BILLING": 12, ...}
        total_period_complaints: Total count for the period

    Returns:
        {
            "trend_direction": str,
            "peak_period": str,
            "trend_summary": str,
            "recommendation": str,
            "volume_by_day": list,
            "volume_by_category": dict,
            "dominant_category": str,
            "total_period_complaints": int,
        }
    """
    dominant_category = (
        max(volume_by_category, key=volume_by_category.get)
        if volume_by_category
        else "UNKNOWN"
    )

    # Build concise summary for LLM
    day_summary = ", ".join(
        f"{d['date']}: {d['count']}" for d in volume_by_day[-7:]  # Last 7 days
    )
    cat_summary = ", ".join(f"{k}: {v}" for k, v in volume_by_category.items())

    user_prompt = (
        f"Period total: {total_period_complaints} complaints\n"
        f"Daily volumes (recent): {day_summary}\n"
        f"By category: {cat_summary}\n"
        f"Dominant category: {dominant_category}"
    )

    try:
        result = await llm.complete_json(SYSTEM_PROMPT, user_prompt)
    except Exception:
        result = {
            "trend_direction": _infer_trend(volume_by_day),
            "peak_period": _find_peak(volume_by_day),
            "trend_summary": f"Complaint volume is {_infer_trend(volume_by_day).lower()} with {dominant_category} as the dominant category.",
            "recommendation": "Monitor volume daily and escalate if upward trend continues.",
        }

    return {
        **result,
        "volume_by_day": volume_by_day,
        "volume_by_category": volume_by_category,
        "dominant_category": dominant_category,
        "total_period_complaints": total_period_complaints,
    }


def _infer_trend(volume_by_day: list[dict]) -> str:
    if len(volume_by_day) < 3:
        return "STABLE"
    counts = [d["count"] for d in volume_by_day]
    first_half = sum(counts[: len(counts) // 2])
    second_half = sum(counts[len(counts) // 2 :])
    delta = second_half - first_half
    if abs(delta) < first_half * 0.1:
        return "STABLE"
    if delta > 0:
        return "RISING"
    return "FALLING"


def _find_peak(volume_by_day: list[dict]) -> str:
    if not volume_by_day:
        return "N/A"
    peak = max(volume_by_day, key=lambda d: d["count"])
    return peak["date"]