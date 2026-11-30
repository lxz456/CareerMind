# CareerMind AI Resume API
from fastapi import APIRouter, Depends, UploadFile, File, Query
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.resume import ResumeUploadResponse, ResumeDetailResponse, ResumeListResponse
from app.services.resume_service import ResumeService
from app.utils.security import get_current_user_id

router = APIRouter(prefix="/api/v1/resume", tags=["Resume"])


@router.get('', response_model=ResumeListResponse)
async def list_resumes(limit: int = Query(10, ge=1, le=50), offset: int = Query(0, ge=0),
                       user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    return await ResumeService.list_resumes(db, user_id, limit, offset)


@router.get('/{resume_id}/download')
async def download_resume(resume_id: str, user_id: str = Depends(get_current_user_id),
                          db: AsyncSession = Depends(get_db)):
    path, name = await ResumeService.download_resume(db, user_id, resume_id)
    return FileResponse(path, filename=name, media_type='application/octet-stream')

@router.post("/upload", response_model=ResumeUploadResponse, status_code=201)
async def upload_resume(
    file: UploadFile = File(...),
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Upload a resume file and extract text for a later workflow analysis."""
    return await ResumeService.upload_and_extract(db, user_id, file)

@router.get("/{resume_id}", response_model=ResumeDetailResponse)
async def get_resume(
    resume_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Get resume analysis result by ID."""
    return await ResumeService.get_resume(db, user_id, resume_id)
