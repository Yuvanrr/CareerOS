from collections import Counter, defaultdict
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Application, ApplicationActivity, FollowUp, Interview, Job, JobMatch, UserPreference
from app.schemas.analytics import AnalyticsOverview, OverviewMetrics, Recommendation

ACTIVE_APPLICATION_STATUSES = {"applied", "assessment", "interview", "offer", "rejected"}
POSITIVE_STATUSES = {"interview", "offer"}


def _count(db: Session, model, *criteria) -> int:
    stmt = select(func.count(model.id))
    if criteria:
        stmt = stmt.where(*criteria)
    return int(db.scalar(stmt) or 0)


def overview(db: Session) -> AnalyticsOverview:
    total_jobs = _count(db, Job)
    matching_jobs = _count(db, JobMatch, JobMatch.overall_score >= 60)
    high_priority_jobs = _count(db, JobMatch, JobMatch.overall_score >= 80)
    submitted = _count(db, Application, Application.status.in_(ACTIVE_APPLICATION_STATUSES))
    interviews_received = _count(db, Interview) + _count(db, Application, Application.status.in_({"interview", "offer"}))
    rejections = _count(db, Application, Application.status == "rejected")
    pending = _count(db, Application, Application.status.in_({"interested", "shortlisted", "preparing", "applied", "assessment"}))
    positive = _count(db, Application, Application.status.in_(POSITIVE_STATUSES))
    success_rate = round((positive / submitted) * 100, 2) if submitted else 0.0
    upcoming_followups = _count(db, FollowUp, FollowUp.status == "pending", FollowUp.due_at >= datetime.now())

    gap_counter = Counter()
    for match in db.scalars(select(JobMatch).where(JobMatch.overall_score >= 50)).all():
        for skill in match.missing_required_skills or []:
            gap_counter[skill] += 1
    skill_gaps = [skill for skill, _ in gap_counter.most_common(10)]

    metrics = OverviewMetrics(
        total_jobs=total_jobs,
        matching_jobs=matching_jobs,
        high_priority_jobs=high_priority_jobs,
        applications_submitted=submitted,
        interviews_received=interviews_received,
        rejections=rejections,
        pending_applications=pending,
        success_rate=success_rate,
        upcoming_followups=upcoming_followups,
        skill_gaps=skill_gaps,
    )

    recent = []
    activities = db.scalars(select(ApplicationActivity).order_by(ApplicationActivity.created_at.desc()).limit(10)).all()
    for activity in activities:
        recent.append({"type": "application_activity", "message": activity.message, "created_at": activity.created_at.isoformat() if activity.created_at else None})
    jobs = db.scalars(select(Job).order_by(Job.date_discovered.desc()).limit(5)).all()
    for job in jobs:
        recent.append({"type": "job_discovered", "message": f"Discovered {job.title} at {job.company_name}", "created_at": job.date_discovered.isoformat() if job.date_discovered else None})
    recent = sorted(recent, key=lambda item: item.get("created_at") or "", reverse=True)[:10]

    recommendations = _recommendations(db)
    return AnalyticsOverview(metrics=metrics, recent_activity=recent, recommendations=recommendations)


def _recommendations(db: Session) -> list[Recommendation]:
    recommendations: list[Recommendation] = []
    submitted = list(db.scalars(select(Application).where(Application.status.in_(ACTIVE_APPLICATION_STATUSES))).all())
    if len(submitted) >= 3:
        by_role = defaultdict(lambda: {"submitted": 0, "positive": 0})
        for app in submitted:
            role = app.title.split()[0].lower() if app.title else "unknown"
            by_role[role]["submitted"] += 1
            if app.status in POSITIVE_STATUSES:
                by_role[role]["positive"] += 1
        best = sorted(by_role.items(), key=lambda item: item[1]["positive"] / max(item[1]["submitted"], 1), reverse=True)
        if best and best[0][1]["positive"] > 0:
            role, stats = best[0]
            recommendations.append(Recommendation(
                id=f"role:{role}",
                title=f"Prioritize {role} roles",
                rationale=f"{role} applications have the highest observed positive-response rate ({stats['positive']}/{stats['submitted']}).",
                evidence={"role": role, **stats},
                confidence=min(0.8, 0.4 + (stats["submitted"] * 0.1)),
            ))
    gap_counter = Counter()
    for match in db.scalars(select(JobMatch).where(JobMatch.overall_score >= 50)).all():
        for skill in match.missing_required_skills or []:
            gap_counter[skill] += 1
    if gap_counter:
        skill, count = gap_counter.most_common(1)[0]
        recommendations.append(Recommendation(
            id=f"skill:{skill}",
            title=f"Address recurring skill gap: {skill}",
            rationale=f"{skill} is missing from {count} high-potential job matches.",
            evidence={"skill": skill, "match_count": count},
            confidence=min(0.75, 0.35 + count * 0.1),
        ))
    pending_followups = _count(db, FollowUp, FollowUp.status == "pending")
    if pending_followups:
        recommendations.append(Recommendation(
            id="followups",
            title="Clear pending follow-ups",
            rationale=f"{pending_followups} follow-up(s) are pending; timely follow-ups can improve response rates.",
            evidence={"pending_followups": pending_followups},
            confidence=0.7,
        ))
    dismissed_ids = set()
    pref = db.scalars(select(UserPreference).where(UserPreference.key == "analytics_dismissed")).first()
    if pref and isinstance(pref.value, dict):
        dismissed_ids = set(pref.value.get("recommendation_ids", []))
    for recommendation in recommendations:
        recommendation.dismissed = recommendation.id in dismissed_ids
    return recommendations[:5]
