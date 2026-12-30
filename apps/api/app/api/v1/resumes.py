from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.common import MessageResponse
from app.schemas.resumes import ResumeAnalysisOut, ResumeDetailOut, ResumeListResponse, ResumeOptimizeRequest, ResumeOptimizeResponse, ResumeOut, ResumeVersionCreate, ResumeVersionOut
from app.services import resume_service

router = APIRouter(prefix="/resumes", tags=["resumes"])


@router.get("", response_model=ResumeListResponse)
def list_resumes(page: int = Query(default=1, ge=1), page_size: int = Query(default=50, ge=1, le=200), db: Session = Depends(get_db)):
    items, total = resume_service.list_resumes(db, page=page, page_size=page_size)
    return ResumeListResponse(items=items, total=total, page=page, page_size=page_size, total_pages=(total + page_size - 1) // page_size)


@router.post("", response_model=ResumeOut, status_code=201)
def upload_resume(file: UploadFile = File(...), title: str | None = Form(default=None), profile_id: int | None = Form(default=None), db: Session = Depends(get_db)):
    return resume_service.upload_resume(db, file, title=title, profile_id=profile_id)


@router.get("/{resume_id}", response_model=ResumeDetailOut)
def get_resume(resume_id: int, db: Session = Depends(get_db)):
    return resume_service.get_resume(db, resume_id)


@router.get("/{resume_id}/versions/{version_id}", response_model=ResumeVersionOut)
def get_version(resume_id: int, version_id: int, db: Session = Depends(get_db)):
    return ResumeVersionOut.model_validate(resume_service.get_version(db, resume_id, version_id))


@router.post("/{resume_id}/versions", response_model=ResumeVersionOut, status_code=201)
def create_version(resume_id: int, payload: ResumeVersionCreate, db: Session = Depends(get_db)):
    return resume_service.create_version(db, resume_id, payload)


@router.post("/versions/{version_id}/approve", response_model=ResumeVersionOut)
def approve_version(version_id: int, db: Session = Depends(get_db)):
    return resume_service.approve_version(db, version_id)


@router.post("/{resume_id}/analyze", response_model=ResumeAnalysisOut)
def analyze_resume(resume_id: int, version_id: int | None = Query(default=None), db: Session = Depends(get_db)):
    return resume_service.analyze_resume(db, resume_id, version_id)


@router.post("/{resume_id}/optimize", response_model=ResumeOptimizeResponse)
def optimize_resume(resume_id: int, payload: ResumeOptimizeRequest, db: Session = Depends(get_db)):
    return resume_service.optimize_resume(db, resume_id, payload)


@router.get("/{resume_id}/export")
def export_resume(resume_id: int, version_id: int | None = Query(default=None), format: str = Query(default="pdf", pattern="^(pdf|docx|txt)$"), db: Session = Depends(get_db)):
    path = resume_service.export_resume(db, resume_id, version_id, format)
    media_types = {"pdf": "application/pdf", "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "txt": "text/plain"}
    return FileResponse(path=Path(path), media_type=media_types[format], filename=path.name)
