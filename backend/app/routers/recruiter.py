"""Endpoints for Recruiter Profile & Company (GET/PUT /recruiter/profile)."""

import unicodedata
from typing import Literal
from urllib.parse import quote
import uuid

from fastapi import APIRouter, Depends, Query, Response, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import bearer_scheme, require_roles
from app.schemas.recruiter import RecruiterProfileResponse, RecruiterProfileUpdateRequest
from app.services.recruiter_service import (
    get_recruiter_application_resume_file,
    get_recruiter_job_applications,
    get_recruiter_job_statistics,
    get_recruiter_profile,
    get_recruiter_statistics,
    set_application_potential,
    update_recruiter_profile,
)


class ApplicationPotentialRequest(BaseModel):
    is_potential: bool

router = APIRouter(prefix="/recruiter", tags=["Recruiter Profile & Company (Hồ sơ Nhà tuyển dụng)"])


@router.get(
    "/profile",
    response_model=RecruiterProfileResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme)],
)
def get_my_recruiter_profile(
    token_payload: dict = Depends(require_roles("RECRUITER", "ADMIN")),
    db: Session = Depends(get_db),
):
    """Lấy thông tin hồ sơ Nhà tuyển dụng, thông tin pháp nhân Công ty và địa chỉ trụ sở."""
    account_id = uuid.UUID(str(token_payload.get("sub")))
    return get_recruiter_profile(db=db, account_id=account_id)


@router.put(
    "/profile",
    response_model=RecruiterProfileResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme)],
)
def update_my_recruiter_profile(
    payload: RecruiterProfileUpdateRequest,
    token_payload: dict = Depends(require_roles("RECRUITER", "ADMIN")),
    db: Session = Depends(get_db),
):
    """Cập nhật thông tin hồ sơ Nhà tuyển dụng (recruiter_profiles), Công ty (companies) và địa chỉ (addresses)."""
    account_id = uuid.UUID(str(token_payload.get("sub")))
    return update_recruiter_profile(db=db, account_id=account_id, payload=payload)


@router.get(
    "/statistics",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme)],
)
def get_my_recruiter_statistics(
    token_payload: dict = Depends(require_roles("RECRUITER", "ADMIN")),
    db: Session = Depends(get_db),
):
    """Thống kê lượt tiếp cận bài đăng theo ngày/tuần/tháng cho Nhà tuyển dụng."""
    account_id = str(token_payload.get("sub"))
    return get_recruiter_statistics(db=db, account_id=account_id)


@router.get(
    "/jobs/{job_id}/statistics",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme)],
)
def get_my_recruiter_job_statistics(
    job_id: uuid.UUID,
    period: Literal["14d", "30d", "all"] = Query("14d"),
    token_payload: dict = Depends(require_roles("RECRUITER", "ADMIN")),
    db: Session = Depends(get_db),
):
    """Thống kê chi tiết cho một bài đăng tuyển dụng của Nhà tuyển dụng."""
    account_id = str(token_payload.get("sub"))
    is_admin = str(token_payload.get("role", "")).upper() == "ADMIN"
    return get_recruiter_job_statistics(
        db=db,
        account_id=account_id,
        job_id=job_id,
        is_admin=is_admin,
        period=period,
    )


@router.get(
    "/jobs/{job_id}/applications",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme)],
)
def get_my_recruiter_job_applications(
    job_id: uuid.UUID,
    token_payload: dict = Depends(require_roles("RECRUITER", "ADMIN")),
    db: Session = Depends(get_db),
):
    """Lấy danh sách ứng viên đã ứng tuyển vào bài đăng của Nhà tuyển dụng."""
    account_id = str(token_payload.get("sub"))
    is_admin = str(token_payload.get("role", "")).upper() == "ADMIN"
    return get_recruiter_job_applications(
        db=db,
        account_id=account_id,
        job_id=job_id,
        is_admin=is_admin,
    )


@router.get(
    "/applications/{application_id}/resume",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme)],
)
def download_application_resume(
    application_id: uuid.UUID,
    token_payload: dict = Depends(require_roles("RECRUITER", "ADMIN")),
    db: Session = Depends(get_db),
):
    """Tải hoặc xem file CV PDF đã nộp trong đơn ứng tuyển."""
    account_id = str(token_payload.get("sub"))
    is_admin = str(token_payload.get("role", "")).upper() == "ADMIN"
    file_bytes, filename = get_recruiter_application_resume_file(
        db=db,
        account_id=account_id,
        application_id=application_id,
        is_admin=is_admin,
    )
    raw_name = (filename or "CV.pdf").replace('"', "").replace("\n", "").replace("\r", "").strip() or "CV.pdf"
    ascii_name = unicodedata.normalize("NFKD", raw_name).encode("ascii", "ignore").decode("ascii").strip() or "CV.pdf"
    utf8_name = quote(raw_name)
    return Response(
        content=file_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"inline; filename=\"{ascii_name}\"; filename*=UTF-8''{utf8_name}"
        },
    )


@router.patch(
    "/applications/{application_id}/potential",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme)],
)
def toggle_application_potential(
    application_id: uuid.UUID,
    payload: ApplicationPotentialRequest,
    token_payload: dict = Depends(require_roles("RECRUITER", "ADMIN")),
    db: Session = Depends(get_db),
):
    """Đánh dấu hoặc bỏ đánh dấu CV tiềm năng cho hồ sơ ứng tuyển."""
    account_id = str(token_payload.get("sub"))
    is_admin = str(token_payload.get("role", "")).upper() == "ADMIN"
    return set_application_potential(
        db=db,
        account_id=account_id,
        application_id=application_id,
        is_potential=payload.is_potential,
        is_admin=is_admin,
    )

