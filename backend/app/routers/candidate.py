"""Endpoints for Candidate Account page (GET/PUT /candidate/profile, GET /candidate/saved-jobs)."""

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import bearer_scheme, require_roles
from app.schemas.candidate import (
    CandidateProfileResponse,
    CandidateProfileUpdateRequest,
    SavedJobListResponse,
)
from app.services.candidate_service import (
    get_candidate_applications,
    get_candidate_applied_job_ids,
    get_candidate_profile,
    get_candidate_saved_jobs,
    update_candidate_profile,
)

router = APIRouter(prefix="/candidate", tags=["Candidate Profile (Hồ sơ Ứng viên)"])


@router.get(
    "/profile",
    response_model=CandidateProfileResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme)],
)
def get_my_candidate_profile(
    token_payload: dict = Depends(require_roles("CANDIDATE", "ADMIN")),
    db: Session = Depends(get_db),
):
    """Lấy thông tin tài khoản và hồ sơ cá nhân của Ứng viên (kèm thông tin địa chỉ cư trú)."""
    account_id = uuid.UUID(str(token_payload.get("sub")))
    return get_candidate_profile(db=db, account_id=account_id)


@router.put(
    "/profile",
    response_model=CandidateProfileResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme)],
)
def update_my_candidate_profile(
    payload: CandidateProfileUpdateRequest,
    token_payload: dict = Depends(require_roles("CANDIDATE", "ADMIN")),
    db: Session = Depends(get_db),
):
    """Cập nhật thông tin hồ sơ Ứng viên (candidate_profiles) và địa chỉ cư trú (addresses)."""
    account_id = uuid.UUID(str(token_payload.get("sub")))
    return update_candidate_profile(db=db, account_id=account_id, payload=payload)


@router.get(
    "/saved-jobs",
    response_model=SavedJobListResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme)],
)
def list_my_saved_jobs(
    page: int = Query(1, ge=1, description="Số trang hiện tại"),
    limit: int = Query(10, ge=1, le=100, description="Số bản ghi mỗi trang"),
    token_payload: dict = Depends(require_roles("CANDIDATE", "ADMIN")),
    db: Session = Depends(get_db),
):
    """Lấy danh sách việc làm đã lưu của Ứng viên (có phân trang)."""
    account_id = uuid.UUID(str(token_payload.get("sub")))
    return get_candidate_saved_jobs(db=db, account_id=account_id, page=page, limit=limit)


@router.get(
    "/applied-jobs",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme)],
)
def list_my_applied_jobs(
    token_payload: dict = Depends(require_roles("CANDIDATE", "ADMIN")),
    db: Session = Depends(get_db),
):
    """Lấy danh sách ID các việc làm mà Ứng viên đã ứng tuyển."""
    account_id = uuid.UUID(str(token_payload.get("sub")))
    return {"job_ids": get_candidate_applied_job_ids(db=db, account_id=account_id)}


@router.get(
    "/applications",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme)],
)
def list_my_applications(
    page: int = Query(1, ge=1, description="Số trang hiện tại"),
    limit: int = Query(20, ge=1, le=100, description="Số bản ghi mỗi trang"),
    token_payload: dict = Depends(require_roles("CANDIDATE", "ADMIN")),
    db: Session = Depends(get_db),
):
    """Lấy danh sách việc làm đã ứng tuyển kèm thông tin CV đã nộp."""
    account_id = uuid.UUID(str(token_payload.get("sub")))
    return get_candidate_applications(db=db, account_id=account_id, page=page, limit=limit)
