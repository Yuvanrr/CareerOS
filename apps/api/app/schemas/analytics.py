from pydantic import BaseModel


class OverviewMetrics(BaseModel):
    total_jobs: int = 0
    matching_jobs: int = 0
    high_priority_jobs: int = 0
    applications_submitted: int = 0
    interviews_received: int = 0
    rejections: int = 0
    pending_applications: int = 0
    success_rate: float = 0.0
    upcoming_followups: int = 0
    skill_gaps: list[str] = []


class Recommendation(BaseModel):
    id: str
    title: str
    rationale: str
    evidence: dict
    confidence: float
    dismissed: bool = False


class AnalyticsOverview(BaseModel):
    metrics: OverviewMetrics
    recent_activity: list[dict]
    recommendations: list[Recommendation]
