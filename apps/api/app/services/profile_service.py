from sqlalchemy.orm import Session

from app.models import Certification, Education, Experience, Project, Skill, UserProfile
from app.repositories import ProfileRepository
from app.schemas.profile import ProfileIn, ProfileOut


MODEL_BY_FIELD = {
    "education": Education,
    "experiences": Experience,
    "projects": Project,
    "skills": Skill,
    "certifications": Certification,
}


def _unverified_count(profile: UserProfile) -> int:
    items = [*profile.education, *profile.experiences, *profile.projects, *profile.skills, *profile.certifications]
    return sum(1 for item in items if not item.verified)


def get_profile(db: Session) -> ProfileOut:
    repo = ProfileRepository(db)
    profile = repo.get_or_create()
    db.commit()
    out = ProfileOut.model_validate(profile)
    out.unverified_items = _unverified_count(profile)
    return out


def _replace_children(profile: UserProfile, field_name: str, items: list) -> None:
    model = MODEL_BY_FIELD[field_name]
    existing = getattr(profile, field_name)
    existing.clear()
    for item in items:
        existing.append(model(profile_id=profile.id, **item.model_dump()))


def upsert_profile(db: Session, payload: ProfileIn) -> ProfileOut:
    repo = ProfileRepository(db)
    profile = repo.get_or_create()
    scalar_data = payload.model_dump(exclude={"education", "experiences", "projects", "skills", "certifications"}, exclude_unset=True)
    for key, value in scalar_data.items():
        setattr(profile, key, value)

    fields_set = payload.model_fields_set
    for field_name in MODEL_BY_FIELD:
        if field_name in fields_set:
            _replace_children(profile, field_name, getattr(payload, field_name))

    db.commit()
    db.refresh(profile)
    out = ProfileOut.model_validate(profile)
    out.unverified_items = _unverified_count(profile)
    return out


def import_profile(db: Session, payload: ProfileIn, *, confirm: bool) -> ProfileOut:
    if not confirm:
        from app.core.exceptions import ValidationError

        raise ValidationError("AI-extracted profile data requires explicit confirmation before saving")
    for collection in [payload.education, payload.experiences, payload.projects, payload.skills, payload.certifications]:
        for item in collection:
            item.source = "ai"
            item.verified = False
    return upsert_profile(db, payload)
