import math
from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import Job, JobMatch, UserProfile
from app.utils.text import canonical_skill, jaccard_similarity, normalize_key, tokenize

LEVEL_ORDER = {
    "intern": 0,
    "junior": 1,
    "mid": 2,
    "senior": 3,
    "lead": 4,
    "executive": 5,
}

DEFAULT_WEIGHTS = {"skill": 0.45, "eligibility": 0.25, "suitability": 0.30}
UNVERIFIED_SKILL_CREDIT = 0.7


def validate_matching_weights(value: Any) -> dict[str, float]:
    source = value if isinstance(value, dict) else {}
    if "weights" in source and isinstance(source["weights"], dict):
        source = source["weights"]
    cleaned: dict[str, float] = {}
    for key in DEFAULT_WEIGHTS:
        raw = source.get(key, DEFAULT_WEIGHTS[key])
        try:
            weight = float(raw)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"matching weight '{key}' must be a number") from exc
        if not math.isfinite(weight) or weight < 0:
            raise ValueError(f"matching weight '{key}' must be finite and non-negative")
        cleaned[key] = weight
    if sum(cleaned.values()) <= 0:
        raise ValueError("matching weights must not all be zero")
    total = sum(cleaned.values())
    return {key: weight / total for key, weight in cleaned.items()}


def _profile_or_none(db: Session) -> UserProfile | None:
    return db.scalars(select(UserProfile).order_by(UserProfile.id)).first()


def _weights(db: Session) -> dict[str, float]:
    try:
        from app.models import UserPreference

        pref = db.scalars(select(UserPreference).where(UserPreference.key == "matching_weights")).first()
        if pref:
            return validate_matching_weights(pref.value)
    except Exception:
        pass
    return dict(DEFAULT_WEIGHTS)


def _skill_evidence(profile: UserProfile | None) -> dict[str, bool]:
    evidence: dict[str, bool] = {}
    if profile is None:
        return evidence
    for skill in profile.skills:
        key = canonical_skill(skill.name)
        if not key:
            continue
        evidence[key] = evidence.get(key, False) or bool(skill.verified)
    return evidence


def _job_skill_map(job: Job) -> tuple[dict[str, float], dict[str, float]]:
    required: dict[str, float] = {}
    preferred: dict[str, float] = {}
    for link in job.skill_links:
        key = canonical_skill(link.skill_name)
        if not key:
            continue
        target = required if link.requirement == "required" else preferred
        target[key] = max(target.get(key, 0.0), float(link.weight or 1.0))
    return required, preferred


def _score_skills(profile_evidence: dict[str, bool], required: dict[str, float], preferred: dict[str, float]) -> tuple[float, list[str], list[str], list[str], list[str], list[str]]:
    matched_required = [skill for skill in required if skill in profile_evidence]
    missing_required = [skill for skill in required if skill not in profile_evidence]
    matched_preferred = [skill for skill in preferred if skill in profile_evidence]
    missing_preferred = [skill for skill in preferred if skill not in profile_evidence]
    unverified_matches = [skill for skill in matched_required + matched_preferred if not profile_evidence.get(skill, False)]

    required_total = sum(required.values()) or 0.0
    preferred_total = sum(preferred.values()) or 0.0

    def credit(skill: str) -> float:
        return 1.0 if profile_evidence.get(skill, False) else UNVERIFIED_SKILL_CREDIT

    required_score = (sum(required[skill] * credit(skill) for skill in matched_required) / required_total) if required_total else 0.65
    preferred_score = (sum(preferred[skill] * credit(skill) for skill in matched_preferred) / preferred_total) if preferred_total else 0.5
    if not required and not preferred:
        skill_score = 0.55
    elif required_total:
        skill_score = (0.75 * required_score) + (0.25 * preferred_score)
    else:
        skill_score = preferred_score
    return skill_score, matched_required + matched_preferred, missing_required, missing_preferred, unverified_matches, []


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
    if job.closing_date and job.closing_date < date.today():
        concerns.append("Application deadline has passed")
    if profile.years_experience is not None and job_level in {"senior", "lead", "executive"} and profile.years_experience < 2:
        score -= 0.1
        concerns.append("Job level may require more experience than the profile indicates")
    if job.salary_min is not None and profile.salary_max is not None and job.salary_min > profile.salary_max * 1.25:
        score -= 0.15
        concerns.append("Salary range may exceed stated expectations")
    elif job.salary_max is not None and profile.salary_min is not None and job.salary_max < profile.salary_min * 0.8:
        score -= 0.05
        concerns.append("Salary range may be below stated expectations")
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
        preferred_keys = {normalize_key(loc) for loc in profile.preferred_locations}
        location_score = 1.0 if any(key and (key in job_loc or job_loc in key or ("remote" in key and "remote" in job_loc)) for key in preferred_keys) else 0.35

    employment_score = 0.8
    if profile.employment_preferences and job.employment_type:
        job_employment = normalize_key(job.employment_type)
        preferred_employment = {normalize_key(item) for item in profile.employment_preferences}
        employment_score = 1.0 if job_employment in preferred_employment else 0.45

    score = (0.5 * role_score) + (0.3 * location_score) + (0.2 * employment_score)
    job_title_tokens = tokenize(job.title)
    required, preferred = _job_skill_map(job)
    job_skill_tokens = set(required) | set(preferred)
    relevant_experience = []
    for exp in profile.experiences:
        haystack = tokenize(f"{exp.title} {exp.description or ''}")
        if job_title_tokens & haystack or job_skill_tokens & {canonical_skill(token) for token in haystack}:
            relevant_experience.append(exp.title)
        if len(relevant_experience) >= 5:
            break
    relevant_projects = []
    for proj in profile.projects:
        tech = {canonical_skill(item) for item in (proj.technologies or [])}
        desc = tokenize(proj.description or proj.name)
        if tech & job_skill_tokens or job_title_tokens & desc:
            relevant_projects.append(proj.name)
        if len(relevant_projects) >= 5:
            break
    recommendations = []
    if role_score < 0.2:
        recommendations.append("Consider whether this role aligns with your target roles")
    if location_score < 0.5:
        recommendations.append("Verify location and relocation preferences before applying")
    if not job.description:
        recommendations.append("Job description is incomplete; compatibility confidence is limited")
    return max(0.0, min(1.0, score)), relevant_experience[:5], relevant_projects[:5], recommendations


def score_job(db: Session, job: Job, profile: UserProfile | None = None) -> JobMatch:
    profile = profile if profile is not None else _profile_or_none(db)
    profile_evidence = _skill_evidence(profile)
    required, preferred = _job_skill_map(job)
    skill_score, matched, missing_required, missing_preferred, unverified_matches, _ = _score_skills(profile_evidence, required, preferred)
    eligibility_score, concerns = _score_eligibility(profile, job)
    suitability_score, relevant_experience, relevant_projects, recommendations = _score_suitability(profile, job)
    weights = _weights(db)
    total_weight = sum(weights.values()) or 1.0
    overall = ((weights["skill"] * skill_score) + (weights["eligibility"] * eligibility_score) + (weights["suitability"] * suitability_score)) / total_weight
    profile_complete = bool(profile and (profile.full_name or profile.summary or profile.skills or profile.experiences))
    job_complete = bool(job.description and (required or preferred))
    confidence = 0.9 if profile_complete and job_complete else 0.65 if profile_complete or job_complete else 0.4
    if unverified_matches:
        confidence = min(confidence, 0.75)
        concerns.append("Some matched skills are self-reported and not verified")
        recommendations.append("Verify matched skills before relying on this score")

    if profile is not None:
        profile_match = db.scalars(select(JobMatch).where(JobMatch.job_id == job.id, JobMatch.profile_id == profile.id)).first()
        stale_matches = db.scalars(select(JobMatch).where(JobMatch.job_id == job.id, JobMatch.profile_id.is_(None))).all()
        for stale in stale_matches:
            if profile_match is None:
                stale.profile_id = profile.id
                profile_match = stale
            else:
                db.delete(stale)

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
        f"Matched {len(matched)} skills; missing {len(missing_required)} required and {len(missing_preferred)} preferred skills. "
        "This is a heuristic estimate, not a hiring decision."
    )
    match.scoring_version = "deterministic-v2"
    db.flush()
    return match


def score_all(db: Session) -> int:
    jobs = db.scalars(select(Job)).all()
    profile = _profile_or_none(db)
    for job in jobs:
        score_job(db, job, profile)
    db.commit()
    return len(jobs)
