"""
Analytics Data Collector

Queries the database and assembles the AnalyticsState input for the 5-agent pipeline.
Keeps all SQL out of the agents themselves so agents stay pure/testable.
"""

from __future__ import annotations
from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, case
from sqlalchemy.orm import selectinload

from app.models.complaint import Complaint, ComplaintStatus, ComplaintPriority
from app.models.ai_analysis import AIAnalysis, SentimentType
from app.models.team import Team
from app.agents.state import AnalyticsState


async def collect_analytics_data(
    db: AsyncSession,
    days: int = 30,
) -> AnalyticsState:
    """
    Collects all metrics needed by the 5-agent analytics pipeline.

    Args:
        db: Async SQLAlchemy session
        days: Lookback window in days (default: 30)

    Returns:
        AnalyticsState dict ready to pass to run_analytics_workflow()
    """
    since = datetime.now(timezone.utc) - timedelta(days=days)

    # -----------------------------------------------------------------------
    # 1. Trend data: volume by day and by category
    # -----------------------------------------------------------------------
    daily_rows = await db.execute(
        select(
            func.date(Complaint.created_at).label("date"),
            func.count(Complaint.id).label("count"),
        )
        .where(Complaint.created_at >= since)
        .group_by(func.date(Complaint.created_at))
        .order_by(func.date(Complaint.created_at))
    )
    volume_by_day = [
        {"date": str(row.date), "count": row.count}
        for row in daily_rows
    ]

    cat_rows = await db.execute(
        select(Complaint.category, func.count(Complaint.id).label("count"))
        .where(Complaint.created_at >= since)
        .group_by(Complaint.category)
    )
    volume_by_category = {
        str(row.category.value if row.category else "OTHER"): row.count
        for row in cat_rows
    }

    total_period_complaints = sum(volume_by_category.values())

    # -----------------------------------------------------------------------
    # 2. SLA performance data
    # -----------------------------------------------------------------------
    now = datetime.now(timezone.utc)

    # Resolved complaints with SLA info
    resolved_rows = await db.execute(
        select(Complaint)
        .where(
            and_(
                Complaint.status == ComplaintStatus.RESOLVED,
                Complaint.created_at >= since,
                Complaint.sla_due_at.isnot(None),
            )
        )
        .options(selectinload(Complaint.assigned_team))
    )
    resolved_complaints = list(resolved_rows.scalars().all())

    total_resolved = len(resolved_complaints)
    sla_breach_count = sum(
        1 for c in resolved_complaints
        if c.updated_at and c.sla_due_at and c.updated_at > c.sla_due_at
    )
    overall_compliance_rate = (
        round((total_resolved - sla_breach_count) / total_resolved, 3)
        if total_resolved > 0 else 1.0
    )

    breaches_by_team: dict[str, int] = {}
    breaches_by_priority: dict[str, int] = {}
    resolution_hours_by_priority: dict[str, list[float]] = {}
    for c in resolved_complaints:
        is_breach = c.updated_at and c.sla_due_at and c.updated_at > c.sla_due_at
        team_name = c.assigned_team.name if c.assigned_team else "Unassigned"
        priority_name = c.priority.value if c.priority else "MEDIUM"

        if is_breach:
            breaches_by_team[team_name] = breaches_by_team.get(team_name, 0) + 1
            breaches_by_priority[priority_name] = breaches_by_priority.get(priority_name, 0) + 1

        if c.created_at and c.updated_at:
            hours = (c.updated_at - c.created_at).total_seconds() / 3600
            resolution_hours_by_priority.setdefault(priority_name, []).append(hours)

    avg_resolution_hours_by_priority = {
        p: round(sum(hrs) / len(hrs), 1)
        for p, hrs in resolution_hours_by_priority.items()
    }

    # -----------------------------------------------------------------------
    # 3. Team workload data
    # -----------------------------------------------------------------------
    open_statuses = [
        ComplaintStatus.NEW,
        ComplaintStatus.UNDER_REVIEW,
        ComplaintStatus.IN_PROGRESS,
        ComplaintStatus.ESCALATED,
    ]

    open_rows = await db.execute(
        select(Complaint)
        .where(Complaint.status.in_(open_statuses))
        .options(selectinload(Complaint.assigned_team))
    )
    open_complaints = list(open_rows.scalars().all())

    open_by_team: dict[str, int] = {}
    critical_by_team: dict[str, int] = {}
    for c in open_complaints:
        name = c.assigned_team.name if c.assigned_team else "Unassigned"
        open_by_team[name] = open_by_team.get(name, 0) + 1
        if c.priority in (ComplaintPriority.CRITICAL, ComplaintPriority.HIGH):
            critical_by_team[name] = critical_by_team.get(name, 0) + 1

    resolved_by_team: dict[str, int] = {}
    res_hours_by_team: dict[str, list[float]] = {}
    for c in resolved_complaints:
        name = c.assigned_team.name if c.assigned_team else "Unassigned"
        resolved_by_team[name] = resolved_by_team.get(name, 0) + 1
        if c.created_at and c.updated_at:
            hours = (c.updated_at - c.created_at).total_seconds() / 3600
            res_hours_by_team.setdefault(name, []).append(hours)

    avg_resolution_hours_by_team = {
        t: round(sum(hrs) / len(hrs), 1)
        for t, hrs in res_hours_by_team.items()
    }

    # -----------------------------------------------------------------------
    # 4. Sentiment data
    # -----------------------------------------------------------------------
    sentiment_rows = await db.execute(
        select(AIAnalysis.sentiment, func.count(AIAnalysis.id).label("count"))
        .join(Complaint, AIAnalysis.complaint_id == Complaint.id)
        .where(Complaint.created_at >= since)
        .group_by(AIAnalysis.sentiment)
    )
    sentiment_distribution = {
        str(row.sentiment.value if row.sentiment else "NEUTRAL"): row.count
        for row in sentiment_rows
    }

    # Negative by category
    neg_cat_rows = await db.execute(
        select(Complaint.category, func.count(AIAnalysis.id).label("count"))
        .join(AIAnalysis, AIAnalysis.complaint_id == Complaint.id)
        .where(
            and_(
                Complaint.created_at >= since,
                AIAnalysis.sentiment == SentimentType.NEGATIVE,
            )
        )
        .group_by(Complaint.category)
    )
    negative_by_category = {
        str(row.category.value if row.category else "OTHER"): row.count
        for row in neg_cat_rows
    }

    # Negative by priority
    neg_pri_rows = await db.execute(
        select(Complaint.priority, func.count(AIAnalysis.id).label("count"))
        .join(AIAnalysis, AIAnalysis.complaint_id == Complaint.id)
        .where(
            and_(
                Complaint.created_at >= since,
                AIAnalysis.sentiment == SentimentType.NEGATIVE,
            )
        )
        .group_by(Complaint.priority)
    )
    negative_by_priority = {
        str(row.priority.value if row.priority else "MEDIUM"): row.count
        for row in neg_pri_rows
    }

    # Average sentiment score (-1 negative, 0 neutral, +1 positive)
    total_sentiments = sum(sentiment_distribution.values()) or 1
    sentiment_score_map = {"POSITIVE": 1.0, "NEUTRAL": 0.0, "NEGATIVE": -1.0}
    avg_sentiment_score = round(
        sum(
            sentiment_score_map.get(s, 0) * c
            for s, c in sentiment_distribution.items()
        ) / total_sentiments,
        3,
    )

    return AnalyticsState(
        # Trend
        volume_by_day=volume_by_day,
        volume_by_category=volume_by_category,
        total_period_complaints=total_period_complaints,
        # SLA
        overall_compliance_rate=overall_compliance_rate,
        breaches_by_team=breaches_by_team,
        breaches_by_priority=breaches_by_priority,
        avg_resolution_hours_by_priority=avg_resolution_hours_by_priority,
        sla_breach_count=sla_breach_count,
        total_resolved=total_resolved,
        # Workload
        open_by_team=open_by_team,
        critical_by_team=critical_by_team,
        resolved_by_team=resolved_by_team,
        avg_resolution_hours_by_team=avg_resolution_hours_by_team,
        # Sentiment
        sentiment_distribution=sentiment_distribution,
        negative_by_category=negative_by_category,
        negative_by_priority=negative_by_priority,
        avg_sentiment_score=avg_sentiment_score,
        # Init
        errors=[],
    )