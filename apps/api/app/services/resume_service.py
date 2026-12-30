import re
import time
from pathlib import Path
from typing import Any

from fastapi import UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import NotFoundError, ValidationError
from app.models import Job, Resume, ResumeVersion, UserProfile
from app.plugins import get_registry
from app.plugins.resumes.document import DocumentResumeProcessor
from app.repositories import JobRepository, ProfileRepository, ResumeRepository
from app.schemas.resumes import ResumeAnalysisOut, ResumeDetailOut, ResumeOptimizeRequest, ResumeOptimizeResponse, ResumeOut, ResumeVersionCreate, ResumeVersionOut
from app.services import ai_service, matching_service
from app.utils import extract_skills, normalize_key, normalize_text, save_upload

EMAIL_RE = re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.IGNORECASE)
PHONE_RE = re.compile(r"(\+?\d[\d\s().-]{7,}\d)")
METRIC_RE = re.compile(r"(\d+%|\$\d|€\d|£\d| led | improved | increased | reduced | optimized )", re.IGNORECASE)


def _processor() -> DocumentResumeProcessor:
    plugin = get_registry().require("resumes.document")
    if not isinstance(plugin, DocumentResumeProcessor):
        raise ValidationError("Resume processor plugin is unavailable")
    return plugin


def _profile(db: Session) -> UserProfile | None:
    return ProfileRepository(db).get_profile()


def _resume_out(resume: Resume) -> ResumeOut:
    out = ResumeOut.model_validate(resume)
    out.version_count = len(resume.versions or [])
    return out


def _version_out(version: ResumeVersion) -> ResumeVersionOut:
    return ResumeVersionOut.model_validate(version)


def upload_resume(db: Session, file: UploadFile, title: str | None = None, profile_id: int | None = None) -> ResumeOut:
    settings = get_settings()
    dest = settings.resolved_upload_dir / "resumes"
    path, original_filename, _ = save_upload(file, dest, f"resume_{int(time.time())}", settings)
    file_type = path.suffix.lower().lstrip(".")
    text = _processor().extract_text(str(path), file_type)
    profile = ProfileRepository(db).get_profile() if profile_id is None else db.get(UserProfile, profile_id)
    resume = Resume(
        profile_id=profile.id if profile else None,
        title=normalize_text(title) or original_filename,
        original_filename=original_filename,
        file_path=str(path),
        file_type=file_type,
        status="active",
    )
    db.add(resume)
    db.flush()
    version = ResumeVersion(
        resume_id=resume.id,
        version_number=1,
        content=text,
        format=file_type,
        status="draft",
        changes_summary="Imported original document",
        ai_generated=False,
        approved=False,
    )
    db.add(version)
    db.commit()
    return _resume_out(ResumeRepository(db).get(resume.id))


def list_resumes(db: Session, *, page: int = 1, page_size: int = 50):
    repo = ResumeRepository(db)
    items, total = repo.list(offset=(page - 1) * page_size, limit=page_size)
    return [_resume_out(item) for item in items], total


def get_resume(db: Session, resume_id: int) -> ResumeDetailOut:
    resume = ResumeRepository(db).get(resume_id)
    if resume is None:
        raise NotFoundError("Resume not found")
    out = ResumeDetailOut.model_validate(resume)
    out.version_count = len(resume.versions or [])
    out.versions = [_version_out(version) for version in sorted(resume.versions, key=lambda v: v.version_number)]
    return out


def get_version(db: Session, resume_id: int, version_id: int) -> ResumeVersion:
    version = ResumeRepository(db).get_version(version_id)
    if version is None or version.resume_id != resume_id:
        raise NotFoundError("Resume version not found")
    return version


def create_version(db: Session, resume_id: int, payload: ResumeVersionCreate) -> ResumeVersionOut:
    resume = ResumeRepository(db).get(resume_id)
    if resume is None:
        raise NotFoundError("Resume not found")
    if payload.source_job_id and db.get(Job, payload.source_job_id) is None:
        raise NotFoundError("Source job not found")
    next_number = (max((v.version_number for v in resume.versions), default=0)) + 1
    version = ResumeVersion(
        resume_id=resume.id,
        version_number=next_number,
        content=payload.content,
        format=payload.format,
        status="final" if payload.approve else "draft",
        source_job_id=payload.source_job_id,
        changes_summary=payload.changes_summary,
        ai_generated=False,
        approved=payload.approve,
    )
    db.add(version)
    db.commit()
    return _version_out(version)


def approve_version(db: Session, version_id: int) -> ResumeVersionOut:
    version = ResumeRepository(db).get_version(version_id)
    if version is None:
        raise NotFoundError("Resume version not found")
    version.approved = True
    version.status = "final"
    db.commit()
    return _version_out(version)


def _latest_version(resume: Resume, version_id: int | None = None) -> ResumeVersion:
    if version_id:
        version = next((v for v in resume.versions if v.id == version_id), None)
    else:
        version = max(resume.versions, key=lambda v: v.version_number, default=None)
    if version is None:
        raise NotFoundError("Resume version not found")
    return version


def analyze_resume(db: Session, resume_id: int, version_id: int | None = None) -> ResumeAnalysisOut:
    resume = ResumeRepository(db).get(resume_id)
    if resume is None:
        raise NotFoundError("Resume not found")
    version = _latest_version(resume, version_id)
    text = version.content or ""
    lower = text.lower()
    profile = _profile(db)

    issues: list[str] = []
    recommendations: list[str] = []
    if len(text) < 800:
        issues.append("Resume text is very short")
        recommendations.append("Add more detail to experience and projects")
    if not EMAIL_RE.search(text):
        issues.append("No email address detected")
        recommendations.append("Add a professional email address")
    if not PHONE_RE.search(text):
        issues.append("No phone number detected")
    section_hits = sum(1 for section in ["experience", "education", "skills", "projects"] if section in lower)
    if section_hits < 3:
        issues.append("Missing common resume sections")
        recommendations.append("Ensure Experience, Education, Skills, and Projects sections are present")
    if not METRIC_RE.search(text):
        issues.append("Few quantified achievements detected")
        recommendations.append("Add measurable outcomes where factual")

    profile_skills = [normalize_key(skill.name) for skill in (profile.skills if profile else []) if skill.name]
    profile_skills = [skill for skill in profile_skills if skill]
    matched_keywords = [skill for skill in profile_skills if skill in lower]
    missing_keywords = [skill for skill in profile_skills if skill not in lower]
    keyword_score = (len(matched_keywords) / len(profile_skills)) if profile_skills else 0.5

    ats_score = min(100.0, (min(len(text) / 3000, 1.0) * 30) + (section_hits * 10) + (10 if EMAIL_RE.search(text) else 0) + (5 if PHONE_RE.search(text) else 0) + (10 if METRIC_RE.search(text) else 0))
    completeness_score = min(100.0, (section_hits * 20) + (10 if EMAIL_RE.search(text) else 0) + (10 if profile and profile.summary else 0))
    overall_keyword_score = keyword_score * 100

    ai_summary = ai_service.summarize_text(db, text[:8000], "Summarize this resume's strengths and gaps in 5 bullets. Do not invent facts.")
    return ResumeAnalysisOut(
        resume_id=resume.id,
        version_id=version.id,
        ats_score=round(ats_score, 2),
        completeness_score=round(completeness_score, 2),
        keyword_score=round(overall_keyword_score, 2),
        issues=issues,
        recommendations=recommendations,
        missing_keywords=missing_keywords[:20],
        ai_summary=ai_summary,
        ai_available=ai_summary is not None,
    )


def optimize_resume(db: Session, resume_id: int, payload: ResumeOptimizeRequest) -> ResumeOptimizeResponse:
    resume = ResumeRepository(db).get(resume_id)
    if resume is None:
        raise NotFoundError("Resume not found")
    job = JobRepository(db).get(payload.job_id)
    if job is None:
        raise NotFoundError("Job not found")
    base = _latest_version(resume, payload.base_version_id)
    text = base.content or ""
    lower = text.lower()
    required = [normalize_key(link.skill_name) for link in job.skill_links if link.requirement == "required"]
    preferred = [normalize_key(link.skill_name) for link in job.skill_links if link.requirement == "preferred"]
    profile = _profile(db)
    profile_skill_keys = {normalize_key(skill.name): skill for skill in (profile.skills if profile else [])}
    matched = [skill for skill in required + preferred if skill in lower]
    missing_required = [skill for skill in required if skill not in lower]
    missing_preferred = [skill for skill in preferred if skill not in lower]

    suggestions = []
    missing_information = []
    for skill in missing_required:
        if skill in profile_skill_keys:
            suggestions.append(f"Required skill '{skill}' exists in your profile; add a factual bullet showing where you used it")
        else:
            missing_information.append(f"Required skill '{skill}' is not evident in your profile or resume")
            suggestions.append(f"Address the '{skill}' gap honestly or de-emphasize unrelated claims")
    for skill in missing_preferred[:5]:
        if skill in lower:
            continue
        suggestions.append(f"Consider whether '{skill}' can be truthfully highlighted")
    if not EMAIL_RE.search(text):
        missing_information.append("Contact email is missing")
    if not METRIC_RE.search(text):
        suggestions.append("Add factual quantified achievements where available")

    preserved_facts = matched + [normalize_key(exp.title) for exp in (profile.experiences if profile else [])][:5]
    draft_version_id = None
    if payload.create_draft:
        notes = [
            f"Target role: {job.title} at {job.company_name}",
            f"Matched skills evident in resume: {', '.join(matched) or 'none detected'}",
            "Tailoring notes:",
            *[f"- {item}" for item in suggestions[:10]],
        ]
        draft_content = text.rstrip() + "\n\n## Tailoring Notes\n" + "\n".join(notes) + "\n"
        next_number = (max((v.version_number for v in resume.versions), default=0)) + 1
        version = ResumeVersion(
            resume_id=resume.id,
            version_number=next_number,
            content=draft_content,
            format=base.format,
            status="draft",
            source_job_id=job.id,
            changes_summary="; ".join(suggestions[:8]),
            ai_generated=False,
            approved=False,
        )
        db.add(version)
        db.flush()
        draft_version_id = version.id
    db.commit()
    return ResumeOptimizeResponse(
        resume_id=resume.id,
        job_id=job.id,
        draft_version_id=draft_version_id,
        suggestions=suggestions,
        missing_information=missing_information,
        preserved_facts=preserved_facts,
        requires_user_approval=True,
    )


def export_resume(db: Session, resume_id: int, version_id: int | None, format: str) -> Path:
    resume = ResumeRepository(db).get(resume_id)
    if resume is None:
        raise NotFoundError("Resume not found")
    version = _latest_version(resume, version_id)
    settings = get_settings()
    out_dir = settings.resolved_upload_dir / "exports"
    out_dir.mkdir(parents=True, exist_ok=True)
    safe_title = re.sub(r"[^A-Za-z0-9_-]+", "_", resume.title)[:60] or f"resume_{resume.id}"
    if format == "txt":
        path = out_dir / f"{safe_title}_v{version.version_number}.txt"
        path.write_text(version.content, encoding="utf-8")
        return path
    if format == "docx":
        from docx import Document

        path = out_dir / f"{safe_title}_v{version.version_number}.docx"
        document = Document()
        for line in version.content.splitlines():
            document.add_paragraph(line)
        document.save(str(path))
        return path
    if format == "pdf":
        from fpdf import FPDF

        path = out_dir / f"{safe_title}_v{version.version_number}.pdf"
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Helvetica", size=11)
        for line in version.content.splitlines():
            pdf.multi_cell(0, 6, line.encode("latin-1", "replace").decode("latin-1"))
        pdf.output(str(path))
        return path
    raise ValidationError("Unsupported export format")
