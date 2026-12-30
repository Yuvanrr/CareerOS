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
from app.schemas.ai import AICompleteRequest
from app.schemas.resumes import ResumeAnalysisOut, ResumeDetailOut, ResumeOptimizeRequest, ResumeOptimizeResponse, ResumeOut, ResumeTailoringPlan, ResumeVersionCreate, ResumeVersionOut
from app.services import ai_service, matching_service
from app.utils import canonical_skill, contains_skill, extract_skills, normalize_key, normalize_text, save_upload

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
    try:
        file_type = path.suffix.lower().lstrip(".")
        text = _processor().extract_text(str(path), file_type)
        profile = ProfileRepository(db).get_profile() if profile_id is None else db.get(UserProfile, profile_id)
        if profile_id is not None and profile is None:
            raise NotFoundError("Profile not found")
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
    except Exception:
        db.rollback()
        path.unlink(missing_ok=True)
        raise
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
    if not text.strip() or (resume.file_type == "pdf" and len(text.strip()) < 80):
        issues.append("No meaningful extractable text was found; OCR is not supported for scanned PDFs")
        recommendations.append("Upload a text-based PDF/DOCX/TXT resume or paste the content manually")

    profile_skill_names: dict[str, str] = {}
    for skill in profile.skills if profile else []:
        if skill.name:
            profile_skill_names.setdefault(normalize_key(skill.name), skill.name)
    profile_skills = list(profile_skill_names.values())
    matched_keywords = [skill for skill in profile_skills if contains_skill(text, skill)]
    missing_keywords = [skill for skill in profile_skills if not contains_skill(text, skill)]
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


def _profile_fact_lines(profile: UserProfile | None) -> list[str]:
    if profile is None:
        return ["No career profile is available."]
    lines = [
        f"Name: {profile.full_name or 'Not provided'}",
        f"Headline: {profile.headline or 'Not provided'}",
        f"Location: {profile.location or 'Not provided'}",
        f"Summary: {profile.summary or 'Not provided'}",
        f"Experience level: {profile.experience_level or 'Not provided'}",
        f"Years of experience: {profile.years_experience if profile.years_experience is not None else 'Not provided'}",
        f"Target roles: {', '.join(profile.target_roles or []) or 'Not provided'}",
        f"Preferred locations: {', '.join(profile.preferred_locations or []) or 'Not provided'}",
        f"Employment preferences: {', '.join(profile.employment_preferences or []) or 'Not provided'}",
        f"Relocation: {profile.relocation or 'Not provided'}",
        f"Career objective: {profile.career_objective or 'Not provided'}",
        f"Salary expectation: {profile.salary_min or ''}-{profile.salary_max or ''} {profile.salary_currency or ''}".strip(),
    ]
    for edu in profile.education or []:
        lines.append(f"Education: {edu.degree or ''} {edu.field or ''} at {edu.institution} ({edu.start_date or ''}-{edu.end_date or ''}) verified={edu.verified}")
    for exp in profile.experiences or []:
        lines.append(
            f"Experience: {exp.title} at {exp.company} ({exp.start_date or ''}-{exp.end_date or 'present' if exp.is_current else exp.end_date or ''}) "
            f"verified={exp.verified}. {exp.description or ''} Achievements: {'; '.join(exp.achievements or [])}"
        )
    for proj in profile.projects or []:
        lines.append(f"Project: {proj.name}. {proj.description or ''} Technologies: {', '.join(proj.technologies or [])} verified={proj.verified}")
    for skill in profile.skills or []:
        lines.append(f"Skill: {skill.name} proficiency={skill.proficiency or 'Not provided'} years={skill.years if skill.years is not None else 'Not provided'} verified={skill.verified}")
    for cert in profile.certifications or []:
        lines.append(f"Certification: {cert.name} issuer={cert.issuer or 'Not provided'} verified={cert.verified}")
    return lines


def _tailoring_evidence(job: Job, profile: UserProfile | None, resume_text: str) -> tuple[str, str, set[str]]:
    fact_lines = _profile_fact_lines(profile)
    fact_lines.append("ORIGINAL RESUME TEXT:")
    fact_lines.append(resume_text[:9000])
    fact_text = "\n".join(fact_lines)[:18000]
    job_lines = [
        f"Target job: {job.title} at {job.company_name}",
        f"Location: {job.location or 'Not provided'}",
        f"Employment type: {job.employment_type or 'Not provided'}",
        f"Experience level: {job.experience_level or 'Not provided'}",
        f"Salary: {job.salary_min or ''}-{job.salary_max or ''} {job.salary_currency or ''}".strip(),
        f"Description:\n{(job.description or '')[:5000]}",
        f"Responsibilities:\n" + "\n".join(f"- {item}" for item in (job.responsibilities or [])[:15]),
        f"Qualifications:\n" + "\n".join(f"- {item}" for item in (job.qualifications or [])[:15]),
        f"Required skills: {', '.join(link.skill_name for link in job.skill_links if link.requirement == 'required') or 'Not specified'}",
        f"Preferred skills: {', '.join(link.skill_name for link in job.skill_links if link.requirement == 'preferred') or 'Not specified'}",
    ]
    prompt = "\n\n".join([fact_text, "TARGET JOB:\n" + "\n".join(job_lines)])[:28000]
    allowed_skills = {canonical_skill(skill.name) for skill in (profile.skills if profile else []) if skill.name}
    allowed_skills.update(canonical_skill(skill) for skill in extract_skills(fact_text) if skill)
    allowed_skills.discard("")
    return prompt, fact_text, allowed_skills


def _draft_is_safe(draft: str, fact_text: str, allowed_skills: set[str]) -> bool:
    if not draft or len(draft) < 80 or len(draft) > 60000:
        return False
    draft_skills = {canonical_skill(skill) for skill in extract_skills(draft) if skill}
    allowed = {canonical_skill(skill) for skill in allowed_skills if skill}
    if not draft_skills.issubset(allowed):
        return False
    draft_emails = {email.lower() for email in EMAIL_RE.findall(draft)}
    fact_emails = {email.lower() for email in EMAIL_RE.findall(fact_text)}
    if draft_emails - fact_emails:
        return False
    return True


def optimize_resume(db: Session, resume_id: int, payload: ResumeOptimizeRequest) -> ResumeOptimizeResponse:
    resume = ResumeRepository(db).get(resume_id)
    if resume is None:
        raise NotFoundError("Resume not found")
    job = JobRepository(db).get(payload.job_id)
    if job is None:
        raise NotFoundError("Job not found")
    base = _latest_version(resume, payload.base_version_id)
    text = base.content or ""
    required = [link.skill_name for link in job.skill_links if link.requirement == "required"]
    preferred = [link.skill_name for link in job.skill_links if link.requirement == "preferred"]
    profile = _profile(db)
    profile_skill_keys = {canonical_skill(skill.name): skill for skill in (profile.skills if profile else [])}
    matched = [skill for skill in required + preferred if contains_skill(text, skill)]
    missing_required = [skill for skill in required if not contains_skill(text, skill)]
    missing_preferred = [skill for skill in preferred if not contains_skill(text, skill)]

    suggestions = []
    missing_information = []
    for skill in missing_required:
        if canonical_skill(skill) in profile_skill_keys:
            suggestions.append(f"Required skill '{skill}' exists in your profile; add a factual bullet showing where you used it")
        else:
            missing_information.append(f"Required skill '{skill}' is not evident in your profile or resume")
            suggestions.append(f"Address the '{skill}' gap honestly or de-emphasize unrelated claims")
    for skill in missing_preferred[:5]:
        if contains_skill(text, skill):
            continue
        suggestions.append(f"Consider whether '{skill}' can be truthfully highlighted")
    if not EMAIL_RE.search(text):
        missing_information.append("Contact email is missing")
    if not METRIC_RE.search(text):
        suggestions.append("Add factual quantified achievements where available")

    preserved_facts = matched + [exp.title for exp in (profile.experiences if profile else [])][:5]
    plan = None
    ai_available = False
    ai_changes: list[str] = []
    prompt, fact_text, allowed_skills = _tailoring_evidence(job, profile, text)
    try:
        plan, _ = ai_service.complete_structured(
            db,
            AICompleteRequest(
                prompt=prompt,
                system=(
                    "You are CareerOS Resume Tailoring Engine. Use only the provided candidate facts and job evidence. "
                    "Do not invent employers, dates, metrics, skills, certifications, or achievements. If a job requirement "
                    "is unsupported by the evidence, list it in missing_information instead of claiming it. Return JSON only."
                ),
                json_mode=True,
                temperature=0.2,
                timeout_seconds=60,
            ),
            ResumeTailoringPlan,
            analysis_type="resume_tailoring",
            subject_type="resume",
            subject_id=resume.id,
        )
        ai_available = True
        ai_changes = list(plan.change_explanations or [])
        for item in plan.suggested_sections or []:
            if item not in suggestions:
                suggestions.append(item)
        for item in plan.missing_information or []:
            if item not in missing_information:
                missing_information.append(item)
    except Exception:
        plan = None

    draft_version_id = None
    draft_ai_generated = False
    if payload.create_draft:
        draft_content: str | None = None
        changes_summary_items = suggestions[:8]
        if plan and plan.draft_resume and _draft_is_safe(plan.draft_resume, fact_text, allowed_skills):
            draft_content = plan.draft_resume.strip() + "\n"
            draft_ai_generated = True
            changes_summary_items = (ai_changes or suggestions)[:8]
        else:
            notes = [
                f"Target role: {job.title} at {job.company_name}",
                f"Matched skills evident in resume: {', '.join(matched) or 'none detected'}",
                "Tailoring notes:",
                *[f"- {item}" for item in suggestions[:10]],
            ]
            if plan:
                notes.append("AI tailoring plan:")
                notes.extend(f"- {item}" for item in (plan.suggested_sections or [])[:8])
                if plan.professional_summary:
                    notes.append(f"Suggested summary: {plan.professional_summary}")
            draft_content = text.rstrip() + "\n\n## Tailoring Notes\n" + "\n".join(notes) + "\n"
        next_number = (max((v.version_number for v in resume.versions), default=0)) + 1
        version = ResumeVersion(
            resume_id=resume.id,
            version_number=next_number,
            content=draft_content,
            format=base.format,
            status="draft",
            source_job_id=job.id,
            changes_summary="; ".join(changes_summary_items),
            ai_generated=draft_ai_generated,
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
        ai_available=ai_available,
        ai_changes=ai_changes,
        draft_ai_generated=draft_ai_generated,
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
    lines = version.content.splitlines()
    if format == "txt":
        path = out_dir / f"{safe_title}_v{version.version_number}.txt"
        path.write_text(version.content, encoding="utf-8")
        return path
    if format == "docx":
        from docx import Document

        path = out_dir / f"{safe_title}_v{version.version_number}.docx"
        document = Document()
        for line in lines:
            stripped = line.strip()
            if stripped.startswith("# "):
                document.add_heading(stripped[2:], level=0)
            elif stripped.startswith("## "):
                document.add_heading(stripped[3:], level=1)
            elif stripped.startswith("### "):
                document.add_heading(stripped[4:], level=2)
            elif stripped.startswith("- "):
                document.add_paragraph(stripped[2:], style="List Bullet")
            elif stripped:
                document.add_paragraph(stripped)
            else:
                document.add_paragraph()
        document.save(str(path))
        return path
    if format == "pdf":
        from fpdf import FPDF

        def latin1(value: str) -> str:
            return value.encode("latin-1", "replace").decode("latin-1")

        path = out_dir / f"{safe_title}_v{version.version_number}.pdf"
        pdf = FPDF()
        pdf.set_auto_page_break(True, margin=15)
        pdf.add_page()
        pdf.set_font("Helvetica", size=11)
        for raw_line in lines:
            line = raw_line.strip()
            if not line:
                pdf.ln(4)
                continue
            if line.startswith("# "):
                pdf.set_font("Helvetica", "B", 16)
                pdf.multi_cell(0, 8, latin1(line[2:]))
                pdf.ln(2)
            elif line.startswith("## "):
                pdf.set_font("Helvetica", "B", 13)
                pdf.multi_cell(0, 7, latin1(line[3:]))
                pdf.ln(1)
            elif line.startswith("### "):
                pdf.set_font("Helvetica", "B", 11)
                pdf.multi_cell(0, 6, latin1(line[4:]))
                pdf.ln(1)
            elif line.startswith("- "):
                pdf.set_font("Helvetica", "", 11)
                pdf.multi_cell(0, 6, latin1(f"• {line[2:]}"))
            else:
                pdf.set_font("Helvetica", "", 11)
                pdf.multi_cell(0, 6, latin1(line))
        pdf.set_font("Helvetica", "", 11)
        pdf.output(str(path))
        return path
    raise ValidationError("Unsupported export format")
