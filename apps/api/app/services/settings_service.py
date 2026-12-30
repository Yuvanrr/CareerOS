from datetime import datetime
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import get_settings as get_app_settings
from app.core.exceptions import ValidationError
from app.models import (
    AIAnalysis,
    Application,
    ApplicationActivity,
    Certification,
    Company,
    Education,
    Experience,
    FollowUp,
    Interview,
    Job,
    JobMatch,
    JobSkill,
    JobSource,
    PluginConfiguration,
    Project,
    Resume,
    ResumeVersion,
    Skill,
    UserPreference,
    UserProfile,
)
from app.repositories import SettingsRepository
from app.schemas.settings import DataExportOut, SettingsOut

DELETE_ORDER = [
    ApplicationActivity,
    Interview,
    FollowUp,
    Application,
    JobMatch,
    JobSkill,
    Job,
    ResumeVersion,
    Resume,
    Certification,
    Skill,
    Project,
    Experience,
    Education,
    UserProfile,
    Company,
    AIAnalysis,
    UserPreference,
    PluginConfiguration,
    JobSource,
]


def _column_rows(db: Session, model) -> list[dict[str, Any]]:
    rows = []
    for obj in db.scalars(select(model)).all():
        rows.append({column.name: getattr(obj, column.name) for column in model.__table__.columns})
    return rows


def get_settings(db: Session) -> SettingsOut:
    app_settings = get_app_settings()
    repo = SettingsRepository(db)
    prefs = {row.key: row.value for row in repo.list_preferences()}
    ai_row = repo.get_plugin_config("ai.ollama")
    ai = {
        "provider": "ollama",
        "enabled": ai_row.enabled if ai_row else app_settings.ollama_enabled,
        "config": ai_row.config if ai_row else {},
        "default_model": app_settings.ollama_model,
        "embedding_model": app_settings.ollama_embedding_model,
        "prompt_version": app_settings.ai_prompt_version,
    }
    storage = {"data_dir": str(app_settings.data_dir), "upload_dir": str(app_settings.resolved_upload_dir)}
    return SettingsOut(ai=ai, storage=storage, preferences=prefs)


def set_preference(db: Session, key: str, value: dict[str, Any]):
    if key == "matching_weights":
        from app.services.matching_service import validate_matching_weights

        value = {"weights": validate_matching_weights(value)}
    repo = SettingsRepository(db)
    row = repo.set_preference(key, value)
    repo.commit()
    return row


def export_data(db: Session) -> DataExportOut:
    return DataExportOut(
        exported_at=datetime.now(),
        profile=_column_rows(db, UserProfile),
        resumes=_column_rows(db, Resume) + _column_rows(db, ResumeVersion),
        jobs=_column_rows(db, Job) + _column_rows(db, JobSkill) + _column_rows(db, JobMatch),
        applications=_column_rows(db, Application) + _column_rows(db, ApplicationActivity) + _column_rows(db, Interview) + _column_rows(db, FollowUp),
        companies=_column_rows(db, Company),
        preferences={row.key: row.value for row in db.scalars(select(UserPreference)).all()},
    )


def delete_all_data(db: Session, *, confirm: bool) -> None:
    if not confirm:
        raise ValidationError("Data deletion requires confirm=true")
    for model in DELETE_ORDER:
        db.execute(delete(model))
    db.commit()
