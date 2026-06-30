"""
LLM Provider Abstraction Layer

This abstraction allows easy swapping between:
- MockProvider (used for development/demo/testing)
- QwenProvider (AMD GPU - future)
- LlamaProvider (AMD GPU - future)
- DeepSeekProvider (AMD GPU - future)

To add a new provider: subclass LLMProvider and implement `complete()`.
"""

from __future__ import annotations
import abc
import json
import re
import random
from app.core.config import settings


class LLMProvider(abc.ABC):

    @abc.abstractmethod
    async def complete(self, system_prompt: str, user_prompt: str) -> str:
        ...

    async def complete_json(self, system_prompt: str, user_prompt: str) -> dict:
        raw = await self.complete(system_prompt, user_prompt)
        cleaned = re.sub(r"```json\s*|\s*```", "", raw).strip()
        return json.loads(cleaned)


# ---------------------------------------------------------------------------
# Keyword lists
# ---------------------------------------------------------------------------

CLAIMS_KEYWORDS = ["claim", "claims", "accident", "damage", "repair", "hospital", "surgery",
                   "treatment", "reimbursement", "cashless", "pending claim", "settlement"]
SURVEYOR_KEYWORDS = ["surveyor", "survey", "assessment", "inspection", "property", "valuation",
                     "site visit", "assessor"]
BILLING_KEYWORDS = ["premium", "billing", "payment", "refund", "overcharged", "invoice",
                    "deduction", "emi", "auto-debit", "receipt", "amount deducted"]
FRAUD_KEYWORDS = ["fraud", "scam", "fake", "forged", "cheating", "stolen", "impersonation",
                  "misrepresentation", "unauthorized", "suspicious"]
POLICY_KEYWORDS = ["policy", "renewal", "cancel", "endorsement", "document", "certificate",
                   "coverage", "exclusion", "terms", "nominee", "maturity"]

HIGH_URGENCY_KEYWORDS = ["urgent", "immediately", "asap", "critical", "emergency",
                         "serious", "dangerous", "life-threatening", "hospitalised", "hospitalized"]
CRITICAL_KEYWORDS = ["death", "deceased", "fatal", "life", "catastrophic", "total loss", "fire",
                     "flood", "accident", "icu", "intensive care"]
NEGATIVE_KEYWORDS = ["angry", "frustrated", "terrible", "worst", "horrible", "disappointed",
                     "unacceptable", "pathetic", "useless", "disgusted", "fed up", "escalate",
                     "legal", "consumer court", "lawsuit"]
POSITIVE_KEYWORDS = ["thank", "good", "great", "excellent", "happy", "satisfied",
                     "resolved", "appreciate", "helpful"]


# ---------------------------------------------------------------------------
# Mock Provider
# ---------------------------------------------------------------------------

class MockProvider(LLMProvider):

    async def complete(self, system_prompt: str, user_prompt: str) -> str:
        task = system_prompt.lower()
        text = user_prompt.lower()

        if "trend analyst" in task or "trend direction" in task:
            return self._mock_trend(text)
        elif "sla compliance" in task or "compliance health" in task:
            return self._mock_sla(text)
        elif "workload balancing" in task or "most overloaded" in task:
            return self._mock_workload(text)
        elif "operations status" in task or "chief operations" in task:
            return self._mock_executive(text)
        elif "sentiment pulse" in task or "overall_sentiment" in task or "churn risk" in task:
            return self._mock_sentiment_pulse(text)
        elif "classify" in task and "category" in task:
            return self._classify(text)
        elif "priority" in task:
            return self._prioritize(text)
        elif "route" in task or "routing" in task:
            return self._route(text)
        elif "sentiment" in task:
            return self._sentiment(text)
        elif "sla" in task or "risk" in task:
            return self._sla_risk(text)
        elif "supervisor" in task or "summary" in task:
            return self._supervisor(text)
        else:
            return json.dumps({"result": "ok"})

    # ── analytics mocks ──────────────────────────────────────────────────────

    def _mock_sentiment_pulse(self, text: str) -> str:
        neg_score = sum(1 for kw in NEGATIVE_KEYWORDS if kw in text)
        crit_score = sum(1 for kw in CRITICAL_KEYWORDS if kw in text)
        pos_score = sum(1 for kw in POSITIVE_KEYWORDS if kw in text)

        if crit_score >= 2 or neg_score >= 3:
            pulse, risk, rate = "ALARMING", "HIGH", 85.0
        elif neg_score >= 1 or crit_score >= 1:
            pulse, risk, rate = "NEGATIVE", "HIGH", 65.0
        elif pos_score > neg_score:
            pulse, risk, rate = "POSITIVE", "LOW", 5.0
        else:
            pulse, risk, rate = "NEUTRAL", "MEDIUM", 25.0

        return json.dumps({
            "overall_sentiment": pulse,
            "negative_rate": rate,
            "churn_risk": risk,
            "negative_sentiment_driver": "Customer expressed urgency and distress regarding unresolved complaint.",
            "intervention_recommendation": "Assign a senior handler and initiate proactive outreach within 4 hours.",
        })

    def _mock_trend(self, text: str) -> str:
        if "rising" in text:
            direction = "RISING"
        elif "falling" in text or "declining" in text:
            direction = "FALLING"
        elif any(w in text for w in ["spike", "volatile", "fluctuat"]):
            direction = "VOLATILE"
        else:
            direction = "STABLE"

        dominant = "CLAIMS"
        for cat in ["CLAIMS", "BILLING", "FRAUD", "SURVEYOR", "POLICY_ADMIN"]:
            if cat.lower() in text:
                dominant = cat
                break

        return json.dumps({
            "trend_direction": direction,
            "peak_period": "Recent 7 days",
            "trend_summary": f"Complaint volume is {direction.lower()} with {dominant} as the dominant category.",
            "recommendation": "Monitor daily volumes and escalate if the upward trend continues beyond 10%.",
        })

    def _mock_sla(self, text: str) -> str:
        if any(kw in text for kw in CRITICAL_KEYWORDS) or "breach" in text:
            health = "CRITICAL"
        elif "at_risk" in text or any(kw in text for kw in HIGH_URGENCY_KEYWORDS):
            health = "AT_RISK"
        else:
            health = "HEALTHY"

        return json.dumps({
            "compliance_health": health,
            "weakest_area": "Claims Operations Team",
            "root_cause_hypothesis": "High complaint volume in claims category is straining resolution capacity.",
            "immediate_action": "Prioritise critical and high-priority complaints and assign additional staff to the claims team.",
        })

    def _mock_workload(self, text: str) -> str:
        if any(kw in text for kw in CRITICAL_KEYWORDS):
            health = "CRITICAL"
            rebalance = "YES"
        elif "imbalanced" in text or "overload" in text or any(kw in text for kw in HIGH_URGENCY_KEYWORDS):
            health = "IMBALANCED"
            rebalance = "YES"
        else:
            health = "BALANCED"
            rebalance = "NO"

        return json.dumps({
            "most_overloaded_team": "Claims Operations Team",
            "most_available_team": "Billing & Premium Team",
            "rebalancing_needed": rebalance,
            "rebalancing_action": "Shift non-critical open complaints from Claims Operations to Billing & Premium Team.",
            "workload_health": health,
        })

    def _mock_executive(self, text: str) -> str:
        if any(kw in text for kw in CRITICAL_KEYWORDS) or "critical" in text or "alarming" in text:
            status = "RED"
        elif "at_risk" in text or "imbalanced" in text or "rising" in text or "negative" in text or any(kw in text for kw in HIGH_URGENCY_KEYWORDS):
            status = "AMBER"
        else:
            status = "GREEN"

        return json.dumps({
            "operations_status": status,
            "top_priority_actions": [
                "Review and resolve all SLA-breached complaints within 24 hours.",
                "Rebalance workload between claims and billing teams.",
                "Initiate outreach to customers with negative sentiment scores.",
            ],
            "key_risk": "Sustained complaint volume increase may breach SLA targets if staffing is not adjusted.",
            "positive_highlight": "Resolution rate remains stable with no critical escalations in the past 48 hours.",
        })

    # ── complaint classification mocks ───────────────────────────────────────

    def _classify(self, text: str) -> str:
        scores = {
            "CLAIMS": sum(1 for kw in CLAIMS_KEYWORDS if kw in text),
            "SURVEYOR": sum(1 for kw in SURVEYOR_KEYWORDS if kw in text),
            "BILLING": sum(1 for kw in BILLING_KEYWORDS if kw in text),
            "FRAUD": sum(1 for kw in FRAUD_KEYWORDS if kw in text),
            "POLICY_ADMIN": sum(1 for kw in POLICY_KEYWORDS if kw in text),
        }
        best = max(scores, key=scores.get)
        best_score = scores[best]
        if best_score == 0:
            best = "OTHER"
            confidence = round(random.uniform(0.55, 0.70), 2)
        else:
            confidence = min(0.95, round(0.65 + (best_score * 0.08) + random.uniform(0, 0.05), 2))
        return json.dumps({"category": best, "confidence": confidence})

    def _prioritize(self, text: str) -> str:
        if any(kw in text for kw in CRITICAL_KEYWORDS):
            priority = "CRITICAL"
        elif any(kw in text for kw in HIGH_URGENCY_KEYWORDS):
            priority = "HIGH"
        elif any(kw in text for kw in NEGATIVE_KEYWORDS):
            priority = "HIGH"
        elif len(text) > 400:
            priority = "MEDIUM"
        else:
            priority = "LOW"
        return json.dumps({"priority": priority})

    def _route(self, text: str) -> str:
        category_map = {
            "CLAIMS": "Claims Operations Team",
            "SURVEYOR": "Property Assessment Team",
            "POLICY_ADMIN": "Policy Administration Team",
            "BILLING": "Billing & Premium Team",
            "FRAUD": "Special Investigation Unit",
            "OTHER": "Claims Operations Team",
        }
        for cat, team in category_map.items():
            if cat.lower() in text:
                return json.dumps({"assigned_team": team, "team_type": cat})
        return json.dumps({"assigned_team": "Claims Operations Team", "team_type": "CLAIMS"})

    def _sentiment(self, text: str) -> str:
        neg_score = sum(1 for kw in NEGATIVE_KEYWORDS if kw in text)
        crit_score = sum(1 for kw in CRITICAL_KEYWORDS if kw in text)
        pos_score = sum(1 for kw in POSITIVE_KEYWORDS if kw in text)
        if neg_score > pos_score or crit_score >= 1:
            sentiment = "NEGATIVE"
        elif pos_score > neg_score:
            sentiment = "POSITIVE"
        else:
            sentiment = "NEUTRAL"
        return json.dumps({"sentiment": sentiment})

    def _sla_risk(self, text: str) -> str:
        if any(kw in text for kw in CRITICAL_KEYWORDS) or "4 hour" in text:
            risk = "HIGH"
        elif any(kw in text for kw in HIGH_URGENCY_KEYWORDS) or "critical" in text or "24 hour" in text:
            risk = "HIGH"
        elif any(kw in text for kw in NEGATIVE_KEYWORDS) or "medium" in text or "48 hour" in text:
            risk = "MEDIUM"
        else:
            risk = "LOW"
        return json.dumps({"sla_risk": risk})

    def _supervisor(self, text: str) -> str:
        reason = "Complaint analyzed and classified based on content and severity indicators."
        suggested = "Review complaint details and take appropriate action within SLA timeline."
        return json.dumps({"reason": reason, "suggested_action": suggested})


# ---------------------------------------------------------------------------
# Future AMD GPU Providers
# ---------------------------------------------------------------------------

class QwenProvider(LLMProvider):
    def __init__(self, base_url: str, model: str = "qwen2.5-72b-instruct"):
        self.base_url = base_url
        self.model = model

    async def complete(self, system_prompt: str, user_prompt: str) -> str:
        import httpx
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/v1/chat/completions",
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "temperature": 0.1,
                },
                timeout=30.0,
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]


class LlamaProvider(LLMProvider):
    def __init__(self, base_url: str, model: str = "llama-3.1-70b-instruct"):
        self.base_url = base_url
        self.model = model

    async def complete(self, system_prompt: str, user_prompt: str) -> str:
        import httpx
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/v1/chat/completions",
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "temperature": 0.1,
                },
                timeout=30.0,
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]


class DeepSeekProvider(LLMProvider):
    def __init__(self, base_url: str, api_key: str = "", model: str = "deepseek-chat"):
        self.base_url = base_url
        self.api_key = api_key
        self.model = model

    async def complete(self, system_prompt: str, user_prompt: str) -> str:
        import httpx
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/v1/chat/completions",
                headers=headers,
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "temperature": 0.1,
                },
                timeout=30.0,
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]


# ---------------------------------------------------------------------------
# Provider Factory
# ---------------------------------------------------------------------------

def get_llm_provider() -> LLMProvider:
    provider = settings.LLM_PROVIDER.lower()
    if provider == "mock":
        return MockProvider()
    elif provider == "qwen":
        import os
        return QwenProvider(base_url=os.environ.get("AMD_API_URL", "http://localhost:8080"))
    elif provider == "llama":
        import os
        return LlamaProvider(base_url=os.environ.get("AMD_API_URL", "http://localhost:8080"))
    elif provider == "deepseek":
        import os
        return DeepSeekProvider(
            base_url=os.environ.get("AMD_API_URL", "https://api.deepseek.com"),
            api_key=os.environ.get("DEEPSEEK_API_KEY", ""),
        )
    else:
        raise ValueError(f"Unknown LLM provider: {provider}. Valid: mock, qwen, llama, deepseek")