from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.models import Complaint, ComplaintStatus
from app.models.ai_analysis import AIAnalysis, SentimentType, SLARiskLevel
from app.agents.workflow import run_aegis_workflow
from app.agents.llm_provider import get_llm_provider
from app.agents.data_collector import collect_analytics_data


class ComplaintService:
    def __init__(self, db):
        self.db = db

    async def get_my_complaints(self, customer_id):
        result = await self.db.execute(
            select(Complaint)
            .where(Complaint.customer_id == customer_id)
            .options(selectinload(Complaint.ai_analysis), selectinload(Complaint.assigned_team))
            .order_by(Complaint.created_at.desc())
        )
        return result.scalars().all()

    async def get_complaint_by_id(self, complaint_id):
        result = await self.db.execute(
            select(Complaint)
            .where(Complaint.id == complaint_id)
            .options(selectinload(Complaint.ai_analysis), selectinload(Complaint.assigned_team))
        )
        return result.scalar_one_or_none()

    async def get_all_complaints(self):
        result = await self.db.execute(
            select(Complaint)
            .options(selectinload(Complaint.ai_analysis), selectinload(Complaint.assigned_team))
            .order_by(Complaint.created_at.desc())
        )
        return result.scalars().all()

    async def assign_complaint(self, complaint_id, team_id):
        complaint = await self.get_complaint_by_id(complaint_id)
        if not complaint:
            raise ValueError("Complaint not found")
        complaint.assigned_team_id = team_id
        complaint.updated_at = datetime.now(timezone.utc)
        await self.db.commit()
        await self.db.refresh(complaint)
        return complaint

    async def resolve_complaint(self, complaint_id):
        complaint = await self.get_complaint_by_id(complaint_id)
        if not complaint:
            raise ValueError("Complaint not found")
        complaint.status = ComplaintStatus.RESOLVED
        complaint.updated_at = datetime.now(timezone.utc)
        await self.db.commit()
        await self.db.refresh(complaint)
        return complaint

    async def get_dashboard_metrics(self):
        total = await self.db.scalar(select(func.count(Complaint.id)))
        open_count = await self.db.scalar(
            select(func.count(Complaint.id)).where(
                Complaint.status.in_([
                    ComplaintStatus.NEW,
                    ComplaintStatus.UNDER_REVIEW,
                    ComplaintStatus.IN_PROGRESS,
                    ComplaintStatus.ESCALATED,
                ])
            )
        )
        resolved = await self.db.scalar(
            select(func.count(Complaint.id)).where(Complaint.status == ComplaintStatus.RESOLVED)
        )
        return {"total": total or 0, "open": open_count or 0, "resolved": resolved or 0}

    async def submit_complaint(self, customer_id, policy_number, title, description):
        complaint = Complaint(
            id=uuid4(),
            complaint_number=f"CMP-{uuid4().hex[:8].upper()}",
            customer_id=customer_id,
            policy_number=policy_number,
            title=title,
            description=description,
            status=ComplaintStatus.UNDER_REVIEW,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )

        self.db.add(complaint)
        await self.db.flush()

        # Step 1: classify the complaint text first via LLM
        llm = get_llm_provider()
        complaint_text = f"{title} {description}"

        classify_result = await llm.complete_json(
            system_prompt="You must classify complaint into a category.",
            user_prompt=complaint_text,
        )
        priority_result = await llm.complete_json(
            system_prompt="You are a priority assessor.",
            user_prompt=complaint_text,
        )
        sentiment_result = await llm.complete_json(
            system_prompt="You are a sentiment analyser. Classify the sentiment.",
            user_prompt=complaint_text,
        )
        sla_result = await llm.complete_json(
            system_prompt="You are an SLA risk assessor.",
            user_prompt=complaint_text,
        )

        raw_category = classify_result.get("category", "CLAIMS").upper()
        raw_priority = priority_result.get("priority", "MEDIUM").upper()
        raw_sentiment = sentiment_result.get("sentiment", "NEUTRAL").upper()
        raw_sla_risk = sla_result.get("sla_risk", "LOW").upper()
        raw_confidence = classify_result.get("confidence", 0.0)

        # Step 2: pull real historical data from DB for agents 1-3
        # then merge in current complaint context for agents 4-5
        db_analytics = await collect_analytics_data(self.db, days=30)

        analytics_input = {
            # real population-level data from DB (agents 1, 2, 3)
            **db_analytics,
            # override sentiment fields with this complaint's context (agents 4, 5)
            "complaint_title": title,
            "complaint_description": description,
            "sentiment_distribution": {
                **db_analytics.get("sentiment_distribution", {}),
                raw_sentiment: db_analytics.get("sentiment_distribution", {}).get(raw_sentiment, 0) + 1,
            },
            "negative_by_category": {
                **db_analytics.get("negative_by_category", {}),
                **(
                    {raw_category: db_analytics.get("negative_by_category", {}).get(raw_category, 0) + 1}
                    if raw_sentiment == "NEGATIVE" else {}
                ),
            },
            "negative_by_priority": {
                **db_analytics.get("negative_by_priority", {}),
                **(
                    {raw_priority: db_analytics.get("negative_by_priority", {}).get(raw_priority, 0) + 1}
                    if raw_sentiment == "NEGATIVE" else {}
                ),
            },
            "avg_sentiment_score": (
                -1.0 if raw_sentiment == "NEGATIVE" else
                0.0 if raw_sentiment == "NEUTRAL" else
                1.0
            ),
        }

        # Step 3: run 5-agent workflow with real DB data
        ai_state = await run_aegis_workflow(analytics_input)

        exec_out = ai_state.get("executive_output", {})
        trend_out = ai_state.get("trend_output", {})
        sla_out = ai_state.get("sla_output", {})
        workload_out = ai_state.get("workload_output", {})
        sentiment_out = ai_state.get("sentiment_output", {})

        sentiment_enum = {
            "POSITIVE": SentimentType.POSITIVE,
            "NEGATIVE": SentimentType.NEGATIVE,
            "NEUTRAL": SentimentType.NEUTRAL,
        }.get(raw_sentiment, SentimentType.NEUTRAL)

        sla_enum = {
            "LOW": SLARiskLevel.LOW,
            "MEDIUM": SLARiskLevel.MEDIUM,
            "HIGH": SLARiskLevel.HIGH,
        }.get(raw_sla_risk, SLARiskLevel.LOW)

        ai_record = AIAnalysis(
            complaint_id=complaint.id,
            category=raw_category,
            priority=raw_priority,
            assigned_team="Unassigned",
            sentiment=sentiment_enum,
            sla_risk=sla_enum,
            confidence=raw_confidence,
            reason=exec_out.get("key_risk", "N/A"),
            suggested_action=(exec_out.get("top_priority_actions") or ["N/A"])[0],
            explainability={
                "operations_status": exec_out.get("operations_status", "AMBER"),
                "top_priority_actions": exec_out.get("top_priority_actions", []),
                "positive_highlight": exec_out.get("positive_highlight", ""),
                "key_risk": exec_out.get("key_risk", ""),
                "trend": {
                    "direction": trend_out.get("trend_direction", ""),
                    "summary": trend_out.get("trend_summary", ""),
                    "dominant_category": trend_out.get("dominant_category", raw_category),
                    "total_complaints": trend_out.get("total_period_complaints", 1),
                    "recommendation": trend_out.get("recommendation", ""),
                },
                "sla": {
                    "health": sla_out.get("compliance_health", ""),
                    "compliance_pct": sla_out.get("compliance_percentage", ""),
                    "breach_count": sla_out.get("sla_breach_count", 0),
                    "weakest_area": sla_out.get("weakest_area", ""),
                    "immediate_action": sla_out.get("immediate_action", ""),
                },
                "workload": {
                    "health": workload_out.get("workload_health", ""),
                    "overloaded_team": workload_out.get("most_overloaded_team", ""),
                    "available_team": workload_out.get("most_available_team", ""),
                    "total_open": workload_out.get("total_open", 0),
                    "rebalancing_action": workload_out.get("rebalancing_action", ""),
                },
                "sentiment": {
                    "pulse": sentiment_out.get("overall_sentiment", raw_sentiment),
                    "negative_rate": sentiment_out.get("negative_rate", 0),
                    "churn_risk": sentiment_out.get("churn_risk", sentiment_out.get("churn_risk_level", "")),
                    "driver": sentiment_out.get("negative_sentiment_driver", ""),
                },
            },
        )
        complaint.ai_analysis = ai_record

        await self.db.commit()

        result = await self.db.execute(
            select(Complaint)
            .where(Complaint.id == complaint.id)
            .options(
                selectinload(Complaint.ai_analysis),
                selectinload(Complaint.assigned_team),
            )
        )
        return result.scalar_one()