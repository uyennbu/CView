"""Endpoints for Candidate Account page (GET/PUT /candidate/profile)."""

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import bearer_scheme, require_roles
from app.models.business import CandidateProfile
from app.schemas.candidate import (
    CandidateProfileResponse,
    CandidateProfileUpdateRequest,
    SavedJobItemResponse,
    SavedJobListResponse,
)
from app.services.candidate_service import get_candidate_profile, update_candidate_profile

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
    candidate = (
        db.query(CandidateProfile)
        .filter(CandidateProfile.account_id == account_id)
        .first()
    )
    if candidate is None:
        return SavedJobListResponse(items=[], total=0, page=page, limit=limit, total_pages=0)

    total = int(
        db.execute(
            text("SELECT COUNT(*) FROM saved_jobs WHERE candidate_id = :candidate_id"),
            {"candidate_id": str(candidate.candidate_id)},
        ).scalar()
        or 0
    )

    rows = db.execute(
        text("""
            SELECT
                jp.job_post_id,
                jp.title,
                jp.position,
                c.name AS company_name,
                a.city,
                jp.job_type,
                jp.workplace_type,
                jp.salary_min,
                jp.salary_max,
                jp.is_salary_negotiable,
                sj.created_at AS saved_at
            FROM saved_jobs sj
            JOIN job_posts jp ON sj.job_post_id = jp.job_post_id
            JOIN companies c ON jp.company_id = c.company_id
            LEFT JOIN addresses a ON jp.address_id = a.address_id
            WHERE sj.candidate_id = :candidate_id
            ORDER BY sj.created_at DESC
            LIMIT :limit OFFSET :offset
        """),
        {
            "candidate_id": str(candidate.candidate_id),
            "limit": limit,
            "offset": (page - 1) * limit,
        },
    ).mappings().all()

    total_pages = (total + limit - 1) // limit if total > 0 else 0
    items = [
        SavedJobItemResponse(
            job_post_id=r["job_post_id"],
            title=r["title"],
            position=r["position"],
            company_name=r["company_name"],
            city=r["city"],
            job_type=r["job_type"],
            workplace_type=r["workplace_type"],
            salary_min=r["salary_min"],
            salary_max=r["salary_max"],
            is_salary_negotiable=r["is_salary_negotiable"],
            saved_at=r["saved_at"],
        )
        for r in rows
    ]
    return SavedJobListResponse(
        items=items,
        total=total,
        page=page,
        limit=limit,
        total_pages=total_pages,
    )

