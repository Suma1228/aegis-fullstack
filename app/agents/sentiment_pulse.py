from __future__ import annotations
from typing import Any
from app.agents.llm_provider import LLMProvider

SYSTEM_PROMPT = """You are an insurance customer sentiment analyst.
Given complaint text and sentiment distribution data, assess:
1. Overall sentiment pulse (POSITIVE, NEUTRAL, NEGATIVE, ALARMING)
2. Negative rate percentage
3. Churn risk level (LOW, MEDIUM, HIGH)
4. The main driver of negative sentiment (1 sentence)
5. Recommended intervention (1 sentence)

Respond ONLY with a JSON object, no markdown:
{
  "overall_sentiment": "<POSITIVE|NEUTRAL|NEGATIVE|ALARMING>",
  "negative_rate": <float 0-100>,
  "churn_risk": "<LOW|MEDIUM|HIGH>",
  "negative_sentiment_driver": "<1 sentence>",
  "intervention_recommendation": "<1 sentence>"
}"""


async def run_sentiment_pulse_agent(
    sentiment_distribution: dict[str, int],
    negative_by_category: dict[str, int],
    negative_by_priority: dict[str, int],
    avg_sentiment_score: float,
    llm: LLMProvider = None,
    complaint_text: str = "",
) -> dict[str, Any]:

    total = sum(sentiment_distribution.values()) or 1
    negative = sentiment_distribution.get("NEGATIVE", 0)
    negative_rate = round((negative / total) * 100, 2)

    dist_summary = ", ".join(f"{k}: {v}" for k, v in sentiment_distribution.items())
    neg_cat_summary = ", ".join(f"{k}: {v}" for k, v in negative_by_category.items())

    user_prompt = (
        f"Complaint text: {complaint_text}\n"
        f"Sentiment distribution: {dist_summary or 'No historical data'}\n"
        f"Negative by category: {neg_cat_summary or 'None'}\n"
        f"Avg sentiment score: {avg_sentiment_score}\n"
        f"Calculated negative rate: {negative_rate}%"
    )

    try:
        result = await llm.complete_json(SYSTEM_PROMPT, user_prompt)
    except Exception:
        if avg_sentiment_score < -0.3 or negative_rate > 40:
            pulse, risk = "NEGATIVE", "HIGH"
        elif avg_sentiment_score < 0 or negative_rate > 20:
            pulse, risk = "NEUTRAL", "MEDIUM"
        else:
            pulse, risk = "POSITIVE", "LOW"
        result = {
            "overall_sentiment": pulse,
            "negative_rate": negative_rate,
            "churn_risk": risk,
            "negative_sentiment_driver": "Unable to determine.",
            "intervention_recommendation": "Monitor sentiment trends closely.",
        }

    return {
        **result,
        "sentiment_pulse": result.get("overall_sentiment", "NEUTRAL"),
        "negative_rate": result.get("negative_rate", negative_rate),
        "churn_risk_level": result.get("churn_risk", "LOW"),
        "negative_by_category": negative_by_category,
        "negative_by_priority": negative_by_priority,
    }