"""PDF resume validation, file storage, text extraction, and DB skill mapping."""

from decimal import Decimal
import io
from pathlib import Path
import re
from typing import Optional
import uuid

from fastapi import HTTPException, status
import pdfplumber
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.business import ResumeSkill, Skill
from app.services.cv_extractor import extract_cv_profile

MAX_PDF_SIZE_BYTES = settings.MAX_UPLOAD_SIZE_BYTES  # 10MB (10_485_760)
PDF_MAGIC_BYTES = b"%PDF-"


def validate_pdf_upload(file_name: Optional[str], file_bytes: bytes) -> str:
    """
    Kiểm tra tính hợp lệ của file CV tải lên (OWASP File Upload):
    - Tên file kết thúc bằng .pdf (loại bỏ path traversal).
    - Dung lượng > 0 và <= MAX_UPLOAD_SIZE_BYTES (10MB).
    - Magic bytes bắt đầu bằng %PDF-.
    """
    if not file_name or not file_name.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tên file không hợp lệ.",
        )

    safe_name = Path(file_name.strip()).name
    if not safe_name.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Chỉ chấp nhận định dạng file PDF (.pdf).",
        )

    file_size = len(file_bytes)
    if file_size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File PDF rỗng.",
        )
    if file_size > MAX_PDF_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Kích thước file vượt quá giới hạn tối đa {MAX_PDF_SIZE_BYTES // (1024 * 1024)}MB.",
        )

    if not file_bytes.startswith(PDF_MAGIC_BYTES):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Nội dung file không đúng định dạng PDF hợp lệ (%PDF-).",
        )

    return safe_name[:255]


def save_pdf_file(file_bytes: bytes) -> tuple[str, int]:
    """Lưu file PDF bằng tên UUID ngẫu nhiên vào UPLOAD_DIR để tránh path traversal."""
    upload_dir = Path(settings.UPLOAD_DIR).resolve()
    upload_dir.mkdir(parents=True, exist_ok=True)

    stored_filename = f"{uuid.uuid4()}.pdf"
    target_path = (upload_dir / stored_filename).resolve()
    if not target_path.is_relative_to(upload_dir):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Đường dẫn lưu file không hợp lệ.",
        )

    target_path.write_bytes(file_bytes)
    relative_url = f"/{settings.UPLOAD_DIR.strip('/')}/{stored_filename}"
    return relative_url, len(file_bytes)


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """
    Trích xuất toàn văn từ file PDF bằng PyMuPDF (hỗ trợ bố cục 2 cột)
    kết hợp fallback sang pdfplumber.
    """
    try:
        import pymupdf

        doc = pymupdf.open(stream=file_bytes, filetype="pdf")
        pages_text = []
        for page in doc:
            blocks = [b for b in page.get_text("blocks") if b[6] == 0]
            if not blocks:
                continue
            page_w = page.rect.width
            col_split = page_w * 0.45
            has_two_col = any(b[0] < col_split for b in blocks) and any(
                b[0] >= col_split for b in blocks
            )
            if has_two_col:
                blocks.sort(
                    key=lambda b: (0 if b[0] < col_split else 1, round(b[1] / 6), b[0])
                )
            else:
                blocks.sort(key=lambda b: (round(b[1] / 8), b[0]))
            raw_lines = [b[4].strip() for b in blocks if b[4].strip()]
            pages_text.append("\n".join(raw_lines))
        extracted = "\n\n".join(pages_text).strip()
        if extracted:
            return extracted
    except Exception:
        pass

    text_parts = []
    try:
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            for page in pdf.pages:
                txt = page.extract_text()
                if txt:
                    text_parts.append(txt)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Không thể đọc nội dung từ file PDF. Vui lòng kiểm tra lại file.",
        ) from exc

    return "\n".join(text_parts).strip()


def parse_resume_pdf(file_bytes: bytes) -> dict:
    """Trích xuất văn bản và phân tích thực thể CV chuẩn ATS từ PDF."""
    cv_text = extract_text_from_pdf(file_bytes)
    return extract_cv_profile(cv_text)


def _infer_proficiency(years_exp: float) -> str:
    if years_exp >= 5.0:
        return "EXPERT"
    if years_exp >= 3.0:
        return "ADVANCED"
    if years_exp >= 1.0:
        return "MEDIUM"
    return "BEGINNER"


def map_and_save_resume_skills(
    db: Session,
    resume_id: uuid.UUID,
    cv_text: str,
    extracted_skills: list[str],
    years_experience: float = 0.0,
) -> list[ResumeSkill]:
    """
    Ánh xạ kỹ năng trích xuất được với bảng skills trong PostgreSQL
    và tạo bản ghi ResumeSkill (chưa commit để caller kiểm soát transaction).
    """
    db_skills = db.query(Skill).all()
    if not db_skills:
        return []

    text_low = cv_text.lower()
    extracted_set = {s.lower().strip() for s in extracted_skills if s and s.strip()}
    proficiency = _infer_proficiency(years_experience)

    matched_records: list[ResumeSkill] = []
    seen_skill_ids: set[int] = set()

    for skill in db_skills:
        skill_low = skill.skill_name.lower().strip()
        if not skill_low or skill.skill_id in seen_skill_ids:
            continue

        confidence: Optional[Decimal] = None
        if skill_low in extracted_set:
            confidence = Decimal("0.950")
        elif len(skill_low) >= 2:
            pattern = r"(?<![A-Za-z0-9_])" + re.escape(skill_low) + r"(?![A-Za-z0-9_])"
            if re.search(pattern, text_low):
                confidence = Decimal("0.800")

        if confidence is not None:
            seen_skill_ids.add(skill.skill_id)
            record = ResumeSkill(
                resume_id=resume_id,
                skill_id=skill.skill_id,
                years_experience=Decimal(str(round(years_experience, 1)))
                if years_experience > 0
                else None,
                proficiency_level=proficiency,
                confidence_score=confidence,
            )
            db.add(record)
            matched_records.append(record)

    return matched_records
