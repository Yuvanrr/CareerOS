from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import Job, JobMatch, Skill, UserProfile
from app.utils.text import jaccard_similarity, normalize_key, tokenize

LEVEL_ORDER = {
    "intern": 0,
    "junior": 1,
    "mid": 2,
    "senior": 3,
    "lead": 4,
    "executive": 5,
}


def _profile_or_none(db: Session) -> UserProfile | None:
    return db.scalars(select(UserProfile).order_by(UserProfile.id)).first()


def _weights(db: Session) -> dict[str, float]:
    settings = get_settings()
    weights = {"skill": 0.45, "eligibility": 0.25, "suitability": 0.30}
    try:
        from app.models import UserPreference

        pref = db.scalars(select(UserPreference).where(UserPreference.key == "matching_weights")).first()
        if pref and isinstance(pref.value, dict):
            weights.update({k: float(v) for k, v in pref.value.items() if k in weights})
    except Exception:
        pass
    return weights


def _skill_names(profile: UserProfile, *, verified_only: bool = False) -> set[str]:
    names = set()
    for skill in profile.skills:
        if verified_only and not skill.verified:
            continue
        names.add(normalize_key(skill.name))
    return {name for name in names if name}


def _job_skill_map(job: Job) -> tuple[dict[str, float], dict[str, float]]:
    required: dict[str, float] = {}
    preferred: dict[str, float] = {}
    for link in job.skill_links:
        key = normalize_key(link.skill_name)
        if not key:
            continue
        target = required if link.requirement == "required" else preferred
        target[key] = max(target.get(key, 0.0), float(link.weight or 1.0))
    return required, preferred


def _score_skills(profile_skills: set[str], required: dict[str, float], preferred: dict[str, float]) -> tuple[float, list[str], list[str], list[str], list[str]]:
    matched_required = [skill for skill in required if skill in profile_skills]
    missing_required = [skill for skill in required if skill not in profile_skills]
    matched_preferred = [skill for skill in preferred if skill in profile_skills]
    missing_preferred = [skill for skill in preferred if skill not in profile_skills]

    required_total = sum(required.values()) or 0.0
    preferred_total = sum(preferred.values()) or 0.0
    required_score = (sum(required[skill] for skill in matched_required) / required_total) if required_total else 0.65
    preferred_score = (sum(preferred[skill] for skill in matched_preferred) / preferred_total) if preferred_total else 0.5
    if not required and not preferred:
        skill_score = 0.55
    else:
        skill_score = (0.75 * required_score) + (0.25 * preferred_score) if required_total else preferred_score
    return skill_score, matched_required + matched_preferred, missing_required, missing_preferred, []


def _score_eligibility(profile: UserProfile | None, job: Job) -> tuple[float, list[str]]:
    if profile is None:
        return 0.5, ["No career profile available; eligibility could not be fully assessed"]
    score = 1.0
    concerns: list[str] = []
    profile_level = normalize_key(profile.experience_level or "")
    job_level = normalize_key(job.experience_level or "")
    if job_level and profile_level:
        job_rank = LEVEL_ORDER.get(job_level, 2)
        profile_rank = LEVEL_ORDER.get(profile_level, 2)
        if profile_rank + 1 < job_rank:
            score -= 0.25
            concerns.append(f"Job appears aimed at {job.experience_level} level while profile is {profile.experience_level}")
        elif profile_rank > job_rank + 1:
            score -= 0.05
            concerns.append("Role may be below the user's apparent experience level")
    if job.closing_date and job.closing_date.isoformat() < "2000-01-01":
        concerns.append("Closing date appears invalid")
    if job.salary_min and profile.salary_max and job.salary_min > profile.salary_max * 1.25:
        score -= 0.1
        concerns.append("Salary range may exceed stated expectations")
    return max(0.0, min(1.0, score)), concerns


def _score_suitability(profile: UserProfile | None, job: Job) -> tuple[float, list[str], list[str], list[str]]:
    if profile is None:
        return 0.5, [], [], ["Create a career profile to improve matching"]
    role_tokens = tokenize(" ".join(profile.target_roles or []))
    job_tokens = tokenize(f"{job.title} {job.description[:1000]}")
    role_score = jaccard_similarity(role_tokens, job_tokens)
    location_score = 0.7
    if profile.preferred_locations and job.location:
        job_loc = normalize_key(job.location)
        location_score = 1.0 if any(normalize_key(loc) in job_loc or job_loc in normalize_key(loc) for loc in profile.preferred_locations) else 0.35
    employment_score = 0.8
    if profile.employment_preferences and job.employment_type:
        employment_score = 1.0 if job.employment_type in profile.employment_preferences else 0.45
    score = (0.5 * role_score) + (0.3 * location_score) + (0.2 * employment_score)
    relevant_experience = [exp.title for exp in profile.experiences if normalize_key(exp.title) and any(token in normalize_key(job.title) for token in tokenize(exp.title))][:5]
    relevant_projects = [proj.name for proj in profile.projects if any(skill in normalize_key(proj.description or "") for skill in tokenize(job.title))][:5]
    recommendations = []
    if role_score < 0.2:
        recommendations.append("Consider whether this role aligns with your target roles")
    if location_score < 0.5:
        recommendations.append("Verify location and relocation preferences before applying")
    return max(0.0, min(1.0, score)), relevant_experience, relevant_projects, recommendations


def score_job(db: Session, job: Job, profile: UserProfile | None = None) -> JobMatch:
    profile = profile if profile is not None else _profile_or_none(db)
    profile_skills = _skill_names(profile) if profile else set()
    required, preferred = _job_skill_map(job)
    skill_score, matched, missing_required, missing_preferred, _ = _score_skills(profile_skills, required, preferred)
    eligibility_score, concerns = _score_eligibility(profile, job)
    suitability_score, relevant_experience, relevant_projects, recommendations = _score_suitability(profile, job)
    weights = _weights(db)
    total_weight = sum(weights.values()) or 1.0
    overall = ((weights["skill"] * skill_score) + (weights["eligibility"] * eligibility_score) + (weights["suitability"] * suitability_score)) / total_weight
    profile_complete = bool(profile and (profile.full_name or profile.summary or profile.skills or profile.experiences))
    job_complete = bool(job.description and (required or preferred))
    confidence = 0.9 if profile_complete and job_complete else 0.65 if profile_complete or job_complete else 0.4

    match = db.scalars(select(JobMatch).where(JobMatch.job_id == job.id, JobMatch.profile_id == (profile.id if profile else None))).first()
    if match is None:
        match = JobMatch(job_id=job.id, profile_id=profile.id if profile else None)
        db.add(match)
    match.overall_score = round(overall * 100, 2)
    match.skill_score = round(skill_score * 100, 2)
    match.eligibility_score = round(eligibility_score * 100, 2)
    match.suitability_score = round(suitability_score * 100, 2)
    match.confidence = round(confidence * 100, 2)
    match.matched_skills = matched
    match.missing_required_skills = missing_required
    match.missing_preferred_skills = missing_preferred
    match.relevant_experience = relevant_experience
    match.relevant_projects = relevant_projects
    match.concerns = concerns
    match.recommendations = recommendations
    match.explanation = (
        f"Overall {match.overall_score:.0f}/100: skill compatibility {match.skill_score:.0f}, "
        f"eligibility {match.eligibility_score:.0f}, suitability {match.suitability_score:.0f}. "
        f"Matched {len(matched)} skills; missing {len(missing_required)} required and {len(missing_preferred)} preferred skills."
    )
    match.scoring_version = "deterministic-v1"
    db.flush()
    return match


def score_all(db: Session) -> int:
    jobs = db.scalars(select(Job)).all()
    profile = _profile_or_none(db)
    for job in jobs:
        score_job(db, job, profile)
    db.commit()
    return len(jobs)
