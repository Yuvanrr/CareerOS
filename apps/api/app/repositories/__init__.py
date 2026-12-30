from app.repositories.applications import ApplicationRepository
from app.repositories.base import BaseRepository
from app.repositories.companies import CompanyRepository
from app.repositories.jobs import JobRepository
from app.repositories.profile import ProfileRepository
from app.repositories.resumes import ResumeRepository
from app.repositories.settings import SettingsRepository

__all__ = [
    "ApplicationRepository",
    "BaseRepository",
    "CompanyRepository",
    "JobRepository",
    "ProfileRepository",
    "ResumeRepository",
    "SettingsRepository",
]
