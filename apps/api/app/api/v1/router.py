from fastapi import APIRouter

from app.api.v1 import ai, analytics, applications, companies, jobs, plugins, profile, resumes, settings

api_router = APIRouter()
api_router.include_router(profile.router)
api_router.include_router(jobs.router)
api_router.include_router(resumes.router)
api_router.include_router(applications.router)
api_router.include_router(companies.router)
api_router.include_router(analytics.router)
api_router.include_router(ai.router)
api_router.include_router(plugins.router)
api_router.include_router(settings.router)
