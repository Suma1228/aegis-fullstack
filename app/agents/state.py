from typing import Any, TypedDict

class AnalyticsState(TypedDict, total=False):
    # Raw input data (populated by AnalyticsDataCollector)
    volume_by_day: list[dict]
    volume_by_category: dict[str, int]
    total_period_complaints: int
    overall_compliance_rate: float
    breaches_by_team: dict[str, int]
    breaches_by_priority: dict[str, int]
    avg_resolution_hours_by_priority: dict[str, float]
    sla_breach_count: int
    total_resolved: int
    open_by_team: dict[str, int]
    critical_by_team: dict[str, int]
    resolved_by_team: dict[str, int]
    avg_resolution_hours_by_team: dict[str, float]
    sentiment_distribution: dict[str, int]
    negative_by_category: dict[str, int]
    negative_by_priority: dict[str, int]
    avg_sentiment_score: float

    # Agent outputs
    trend_output: dict[str, Any]
    sla_output: dict[str, Any]
    workload_output: dict[str, Any]
    sentiment_output: dict[str, Any]
    executive_output: dict[str, Any]

    # Error tracking
    errors: list[str]

