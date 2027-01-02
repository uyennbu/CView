"""Router for Job Postings, Search, Moderation, and Catalogs."""

from typing import Any, Optional
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import bearer_scheme, get_optional_token_payload, require_roles
from app.middlewares import set_activity_log
from app.schemas.jobs import (
    CertificateCatalogItem,
    DomainCatalogItem,
    JobModerationRequest,
    JobModerationResponse,
    JobPostCreateRequest,
    JobPostResponse,
    JobSearchResponse,
    RecruiterJobListResponse,
    SkillCatalogItem,
)
from app.services import job_service

router = APIRouter(prefix="/jobs", tags=["Jobs (Tìm việc, Đăng bài & Kiểm duyệt)"])


@router.get("/catalogs/skills", response_model=list[SkillCatalogItem])
def get_skills_catalog(
    category: Optional[str] = Query(None, description="Lọc theo nhóm kỹ năng"),
    db: Session = Depends(get_db),
):
    """Lấy danh mục chuẩn hóa các kỹ năng (Hard skill, Soft skill, Ngoại ngữ...)."""
    return job_service.get_skills_catalog(db, category=category)


@router.get("/catalogs/certificates", response_model=list[CertificateCatalogItem])
def get_certificates_catalog(
    category: Optional[str] = Query(None, description="Lọc theo phân loại chứng chỉ"),
    db: Session = Depends(get_db),
):
    """Lấy danh mục chuẩn hóa các chứng chỉ nghề nghiệp và ngoại ngữ."""
    return job_service.get_certificates_catalog(db, category=category)


@router.get("/catalogs/domains", response_model=list[DomainCatalogItem])
def get_domains_catalog(db: Session = Depends(get_db)):
    """Lấy danh mục chuẩn hóa các lĩnh vực ngành nghề chuyên môn."""
    return job_service.get_domains_catalog(db)


@router.get("/search", response_model=JobSearchResponse)
def search_jobs(
    keyword: Optional[str] = Query(None, description="Từ khóa tìm kiếm (tiêu đề, vị trí, công ty...)"),
    city: Optional[str] = Query(None, description="Tỉnh/Thành phố làm việc"),
    domain_id: Optional[int] = Query(None, description="ID lĩnh vực ngành nghề"),
    job_type: Optional[str] = Query(
        None,
        pattern=r"^(FULL_TIME|PART_TIME|INTERNSHIP|CONTRACT|FREELANCE)$",
        description="Hình thức làm việc: FULL_TIME, PART_TIME, INTERNSHIP, CONTRACT, FREELANCE",
    ),
    workplace_type: Optional[str] = Query(
        None,
        pattern=r"^(ON_SITE|HYBRID|REMOTE)$",
        description="Môi trường làm việc: ON_SITE, HYBRID, REMOTE",
    ),
    salary_min: Optional[int] = Query(None, ge=0, description="Mức lương tối thiểu (VND)"),
    salary_max: Optional[int] = Query(None, ge=0, description="Mức lương tối đa (VND)"),
    page: int = Query(1, ge=1, description="Số trang hiển thị"),
    limit: int = Query(20, ge=1, le=100, description="Số lượng tin mỗi trang"),
    token_payload: Optional[dict] = Depends(get_optional_token_payload),
    db: Session = Depends(get_db),
):
    """Tìm kiếm việc làm theo từ khóa và các bộ lọc, tự động lưu lịch sử tìm kiếm vào search_history đối với ứng viên."""
    account_id = None
    if token_payload and token_payload.get("sub"):
        try:
            account_id = uuid.UUID(token_payload.get("sub"))
        except ValueError:
            account_id = None

    return job_service.search_jobs(
        db=db,
        keyword=keyword,
        city=city,
        domain_id=domain_id,
        job_type=job_type,
        workplace_type=workplace_type,
        salary_min=salary_min,
        salary_max=salary_max,
        page=page,
        limit=limit,
        current_account_id=account_id,
    )


@router.get("/my-jobs", response_model=RecruiterJobListResponse)
def get_my_job_posts(
    approval_status: Optional[str] = Query(
        None,
        pattern=r"^(PENDING|APPROVED|REJECTED|EXPIRED|CLOSED)$",
        description="Lọc theo trạng thái kiểm duyệt: 'PENDING', 'APPROVED', 'REJECTED', 'EXPIRED', 'CLOSED'",
    ),
    page: int = Query(1, ge=1, description="Số trang hiển thị"),
    limit: int = Query(20, ge=1, le=100, description="Số lượng tin mỗi trang"),
    token_payload: dict = Depends(require_roles("RECRUITER", "ADMIN")),
    db: Session = Depends(get_db),
):
    """Xem danh sách bài tuyển dụng đã đăng của Nhà tuyển dụng kèm trạng thái duyệt ('PENDING', 'APPROVED', 'REJECTED')."""
    account_id = uuid.UUID(token_payload.get("sub"))
    return job_service.get_recruiter_jobs(
        db=db,
        account_id=account_id,
        approval_status=approval_status,
        page=page,
        limit=limit,
    )


@router.post(
    "",
    response_model=JobPostResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_job_post(
    request: Request,
    payload: JobPostCreateRequest,
    token_payload: dict = Depends(require_roles("RECRUITER", "ADMIN")),
    db: Session = Depends(get_db),
):
    """Tạo mới tin tuyển dụng gắn kèm kỹ năng (MANDATORY/PREFERRED), chứng chỉ và lĩnh vực (yêu cầu quyền RECRUITER)."""
    account_id = uuid.UUID(token_payload.get("sub"))
    job_post_resp = job_service.create_job_post(db=db, account_id=account_id, payload=payload)

    set_activity_log(
        request,
        action_type="CREATE_JOB_POST",
        target_entity="JOB_POST",
        target_id=str(job_post_resp.job_id),
        details={
            "title": job_post_resp.title,
            "position": job_post_resp.position,
            "approval_status": job_post_resp.approval_status,
            "skills_count": len(job_post_resp.skills),
            "certificates_count": len(job_post_resp.certificates),
            "domains_count": len(job_post_resp.domains),
        },
    )
    return job_post_resp


@router.delete("/{job_id}", status_code=status.HTTP_200_OK)
def delete_job_post(
    job_id: uuid.UUID,
    request: Request,
    token_payload: dict = Depends(require_roles("RECRUITER", "ADMIN")),
    db: Session = Depends(get_db),
):
    """Xóa tin tuyển dụng thuộc sở hữu của nhà tuyển dụng (hoặc Admin)."""
    account_id = uuid.UUID(token_payload.get("sub"))
    roles = {str(r).upper() for r in (token_payload.get("roles") or [])}
    is_admin = "ADMIN" in roles or str(token_payload.get("role", "")).upper() == "ADMIN"

    result = job_service.delete_job_post(
        db=db,
        account_id=account_id,
        job_id=job_id,
        is_admin=is_admin,
    )
    set_activity_log(
        request,
        action_type="DELETE_JOB_POST",
        target_entity="JOB_POST",
        target_id=str(job_id),
        details={"job_id": str(job_id)},
    )
    return result


@router.get("/moderation/pending", response_model=RecruiterJobListResponse)
def get_pending_jobs_for_moderation(
    page: int = Query(1, ge=1, description="Số trang hiển thị"),
    limit: int = Query(20, ge=1, le=100, description="Số lượng tin mỗi trang"),
    token_payload: dict = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    """Lấy danh sách các tin tuyển dụng đang chờ kiểm duyệt (yêu cầu quyền ADMIN)."""
    return job_service.get_pending_jobs(db=db, page=page, limit=limit)


@router.patch("/{job_id}/moderation", response_model=JobModerationResponse)
def moderate_job(
    job_id: uuid.UUID,
    request: Request,
    payload: JobModerationRequest,
    background_tasks: BackgroundTasks,
    token_payload: dict = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    """Kiểm duyệt tin tuyển dụng (yêu cầu quyền ADMIN): Duyệt hoặc từ chối bài đăng, cập nhật approved_by, approved_at, rejection_reason và gửi thông báo."""
    admin_account_id = uuid.UUID(token_payload.get("sub"))
    status_val = payload.approval_status
    rejection_reason = payload.rejection_reason

    result = job_service.moderate_job_post(
        db=db,
        job_id=job_id,
        admin_account_id=admin_account_id,
        approval_status=status_val,
        rejection_reason=rejection_reason,
    )

    if status_val.upper() == "APPROVED":
        from app.services.notification_service import dispatch_job_alert_emails

        background_tasks.add_task(dispatch_job_alert_emails, job_id)

    action = "REJECT_JOB_POST" if status_val.upper() == "REJECTED" else "APPROVE_JOB_POST"
    set_activity_log(
        request,
        action_type=action,
        target_entity="JOB_POST",
        target_id=str(job_id),
        details={
            "approval_status": status_val,
            "rejection_reason": rejection_reason,
        },
    )
    return result


@router.get("/{job_id}", response_model=JobPostResponse)
def get_job_detail(
    job_id: uuid.UUID,
    token_payload: Optional[dict] = Depends(get_optional_token_payload),
    db: Session = Depends(get_db),
):
    """Xem chi tiết bài tuyển dụng (activity: VIEW_JOB)."""
    return job_service.get_job_detail(db, job_id, token_payload=token_payload)


@router.post("/{job_id}/save", status_code=status.HTTP_200_OK)
def save_job(
    job_id: uuid.UUID,
    token_payload: dict = Depends(require_roles("CANDIDATE")),
    db: Session = Depends(get_db),
):
    """Lưu việc làm yêu thích (activity: SAVE_JOB)."""
    account_id = uuid.UUID(token_payload.get("sub"))
    return job_service.save_job_for_candidate(db=db, account_id=account_id, job_id=job_id)


@router.delete("/{job_id}/save", status_code=status.HTTP_200_OK)
def unsave_job(
    job_id: uuid.UUID,
    token_payload: dict = Depends(require_roles("CANDIDATE")),
    db: Session = Depends(get_db),
):
    """Bỏ lưu việc làm yêu thích."""
    account_id = uuid.UUID(token_payload.get("sub"))
    return job_service.unsave_job_for_candidate(db=db, account_id=account_id, job_id=job_id)


@router.post("/{job_id}/apply", status_code=status.HTTP_201_CREATED)
def apply_job(
    job_id: uuid.UUID,
    resume_id: Optional[uuid.UUID] = Query(None, description="ID CV dùng để ứng tuyển (mặc định dùng CV mới nhất)"),
    token_payload: dict = Depends(require_roles("CANDIDATE")),
    db: Session = Depends(get_db),
):
    """Nộp đơn ứng tuyển việc làm (activity: APPLY_JOB)."""
    account_id = uuid.UUID(token_payload.get("sub"))
    return job_service.apply_job_for_candidate(
        db=db, account_id=account_id, job_id=job_id, resume_id=resume_id
    )
