import uuid
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db  # đổi đúng module get_db của CView
#from app.models.minio import Resume  # đổi đúng model SQLAlchemy ánh xạ bảng resumes
from app.models.business import Resume
from app.services.storage_service import (
    build_pdf_key,
    delete_pdf_from_minio,
    generate_download_url,
    upload_pdf_to_minio,
)

MAX_RESUME_BYTES = 10 * 1024 * 1024  # khớp chk_resumes_file_size

router = APIRouter(prefix="/pdfs", tags=["pdfs"])


@router.post("", status_code=201)
async def upload_pdf(
    candidate_id: uuid.UUID = Form(...),
    title: str | None = Form(default=None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if file.content_type not in ("application/pdf", "application/octet-stream"):
        raise HTTPException(status_code=400, detail="Chỉ chấp nhận file PDF")

    data = await file.read()
    if not (0 < len(data) <= MAX_RESUME_BYTES):
        raise HTTPException(status_code=400, detail="File PDF phải lớn hơn 0 và tối đa 10MB")
    if not data.startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="Nội dung không phải PDF hợp lệ")

    resume_id = uuid.uuid4()
    object_key = build_pdf_key(resume_id)
    original_name = (file.filename or f"{resume_id}.pdf")[:255]
    doc_title = (title or original_name.rsplit(".", 1)[0] or "CV")[:150]

    upload_pdf_to_minio(object_key, data, original_name)

    try:
        row = Resume(
            resume_id=resume_id,
            candidate_id=candidate_id,
            title=doc_title,
            file_name=original_name,
            file_url=object_key,
            file_size_bytes=len(data),
        )
        db.add(row)
        db.commit()
        db.refresh(row)
    except Exception:
        db.rollback()
        delete_pdf_from_minio(object_key)
        raise

    return {
        "resume_id": row.resume_id,
        "candidate_id": row.candidate_id,
        "title": row.title,
        "file_name": row.file_name,
        "file_size_bytes": row.file_size_bytes,
        "created_at": row.created_at,
    }


@router.get("/{resume_id}/download")
def download_pdf(resume_id: uuid.UUID, db: Session = Depends(get_db)):
    row = db.query(Resume).filter(Resume.resume_id == resume_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy CV")

    url = generate_download_url(row.file_url, row.file_name)
    return RedirectResponse(url=url, status_code=307)