"""Router for Admin Dashboard Statistics, Moderation, Users & Security Management."""

from datetime import date
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Body, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import bearer_scheme, require_roles
from app.schemas.statistics import AdminSecurityOverviewResponse
from app.services import (
    statistics_admin_overview_service as admin_overview_svc,
    statistics_admin_users_service as admin_users_svc,
)

router = APIRouter(
    prefix="/statistics",
    tags=["Admin Statistics & Management (Thống kê & Quản trị Admin)"],
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)


@router.get(
    "/admin/moderation",
)
def admin_moderation_statistics(
    days: Optional[int] = Query(
        default=30,
        ge=1,
        le=3650,
        description="Số ngày gần nhất cho thống kê duyệt/từ chối (bỏ trống để lấy toàn thời gian)",
    ),
    sla_hours: int = Query(default=24, ge=1, le=8760, description="Ngưỡng giờ cảnh báo quá hạn SLA"),
    db: Session = Depends(get_db),
):
    """Thống kê hàng đợi kiểm duyệt, tỷ lệ duyệt/từ chối và top lý do từ chối cho trang Admin Moderation."""
    return admin_overview_svc.admin_moderation_statistics(
        db=db, days=days, sla_hours=sla_hours
    )


@router.get(
    "/admin",
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_statistics(
    start_date: Optional[date] = Query(default=None, description="Ngày bắt đầu lọc thống kê (mặc định 30 ngày trước)"),
    end_date: Optional[date] = Query(default=None, description="Ngày kết thúc lọc thống kê (mặc định hôm nay)"),
    only_overdue: bool = Query(default=False, description="Chỉ lọc tin chờ duyệt quá hạn SLA (> 24h) trong hàng đợi ưu tiên"),
    queue_limit: int = Query(default=5, ge=1, le=100, description="Số bản ghi hiển thị ở Hàng đợi ưu tiên"),
    sla_hours: int = Query(default=24, ge=1, le=8760, description="Ngưỡng giờ cảnh báo tin chờ duyệt quá hạn SLA"),
    db: Session = Depends(get_db),
):
    """Thống kê lịch sử hoạt động và tương tác toàn hệ thống cho Admin (Trang Tổng quan Admin Console)."""
    return admin_overview_svc.admin_statistics(
        db=db,
        start_date=start_date,
        end_date=end_date,
        only_overdue=only_overdue,
        queue_limit=queue_limit,
        sla_hours=sla_hours,
    )


@router.get(
    "/admin/growth",
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_growth_statistics(
    start_date: Optional[date] = Query(default=None, description="Ngày bắt đầu lọc thống kê (mặc định 30 ngày trước)"),
    end_date: Optional[date] = Query(default=None, description="Ngày kết thúc lọc thống kê (mặc định hôm nay)"),
    granularity: str = Query(default="week", pattern="^(day|week|month)$", description="Đơn vị thời gian (day | week | month)"),
    company_sort_by: str = Query(default="job_posts", pattern="^(job_posts|applications)$", description="Sắp xếp doanh nghiệp"),
    top_companies_limit: int = Query(default=5, ge=1, le=50),
    db: Session = Depends(get_db),
):
    """Thống kê chi tiết tăng trưởng người dùng, doanh nghiệp đăng bài và bảng xếp hạng công ty tích cực."""
    return admin_overview_svc.admin_growth_statistics(
        db=db,
        start_date=start_date,
        end_date=end_date,
        granularity=granularity,
        company_sort_by=company_sort_by,
        top_companies_limit=top_companies_limit,
    )


@router.get(
    "/admin/ai-matching",
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_ai_matching_statistics(
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    domain_id: Optional[int] = Query(default=None),
    top_skills_limit: int = Query(default=5, ge=1, le=50),
    requirement_type: str = Query(default="MANDATORY", pattern="^(MANDATORY|PREFERRED|ALL)$"),
    db: Session = Depends(get_db),
):
    """Thống kê hiệu năng AI Matching, phân phối điểm số, kỹ năng thiếu hụt và điểm trung bình theo ngành."""
    return admin_overview_svc.admin_ai_matching_statistics(
        db=db,
        start_date=start_date,
        end_date=end_date,
        domain_id=domain_id,
        top_skills_limit=top_skills_limit,
        requirement_type=requirement_type,
    )


@router.get(
    "/admin/candidate-behavior",
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_candidate_behavior_statistics(
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    search_window_days: int = Query(default=30, ge=1, le=3650),
    top_keywords_limit: int = Query(default=5, ge=1, le=20),
    db: Session = Depends(get_db),
):
    """Thống kê hành vi ứng viên: KPI tương tác, phễu từ tìm kiếm đến ứng tuyển, tỷ lệ đọc gợi ý tự động và xu hướng tìm kiếm."""
    return admin_overview_svc.admin_candidate_behavior_statistics(
        db=db,
        start_date=start_date,
        end_date=end_date,
        search_window_days=search_window_days,
        top_keywords_limit=top_keywords_limit,
    )


@router.get(
    "/admin/job-notifications",
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_get_job_notification_history(
    is_read: Optional[bool] = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    """Xem chi tiết danh sách lịch sử thông báo gợi ý việc làm tự động từ bảng job_notifications."""
    return admin_overview_svc.admin_get_job_notification_history(
        db=db, is_read=is_read, limit=limit, offset=offset
    )


@router.get(
    "/admin/priority-queue/{job_post_id}/quick-view",
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_quick_view_job_post(job_post_id: UUID, db: Session = Depends(get_db)):
    """Xem nhanh chi tiết nội dung JD, thông tin công ty, kỹ năng và chứng chỉ yêu cầu trước khi duyệt."""
    return admin_overview_svc.admin_quick_view_job_post(db=db, job_post_id=job_post_id)


@router.patch(
    "/admin/priority-queue/{job_post_id}/approve",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme)],
)
def admin_approve_job_post(
    job_post_id: UUID,
    background_tasks: BackgroundTasks,
    token_payload: dict = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    """Phê duyệt tin tuyển dụng (APPROVED) và gửi thông báo vào other_notifications."""
    admin_account_id = UUID(str(token_payload.get("sub")))
    res = admin_overview_svc.admin_approve_job_post(
        db=db, job_post_id=job_post_id, admin_account_id=admin_account_id
    )
    from app.services.notification_service import dispatch_job_alert_emails

    background_tasks.add_task(dispatch_job_alert_emails, job_post_id)
    return res


@router.patch(
    "/admin/priority-queue/{job_post_id}/reject",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme)],
)
def admin_reject_job_post(
    job_post_id: UUID,
    rejection_reason: str = Body(..., embed=True, min_length=5, max_length=1000, description="Lý do từ chối duyệt tin"),
    token_payload: dict = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    """Từ chối tin tuyển dụng (REJECTED) kèm lý do và gửi thông báo cho Recruiter."""
    admin_account_id = UUID(str(token_payload.get("sub")))
    return admin_overview_svc.admin_reject_job_post(
        db=db,
        job_post_id=job_post_id,
        rejection_reason=rejection_reason,
        admin_account_id=admin_account_id,
    )


@router.get(
    "/admin/security",
    response_model=AdminSecurityOverviewResponse,
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_security_overview(db: Session = Depends(get_db)):
    """Thống kê an ninh, phiên đăng nhập, IP bất thường và nhật ký sự cố hệ thống."""
    return admin_overview_svc.admin_security_overview(db=db)


@router.get(
    "/admin/system-errors/{error_id}",
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_get_system_error_detail(error_id: int, db: Session = Depends(get_db)):
    """Xem chi tiết thông báo lỗi và stack_trace từ bảng system_error_logs."""
    return admin_overview_svc.admin_get_system_error_detail(db=db, error_id=error_id)


@router.get(
    "/admin/export",
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_export_statistics_report(
    section: str = Query(default="overview", pattern="^(overview|ai-matching|candidate-behavior|growth)$"),
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    export_format: str = Query(default="xlsx", pattern="^(xlsx|pdf|csv)$"),
    db: Session = Depends(get_db),
):
    """Xuất báo cáo tổng hợp số liệu thống kê Admin theo khoảng thời gian chọn."""
    return admin_overview_svc.admin_export_statistics_report(
        db=db,
        section=section,
        start_date=start_date,
        end_date=end_date,
        export_format=export_format,
    )


@router.get(
    "/admin/candidates",
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_list_candidates(
    search: Optional[str] = Query(
        default=None,
        description="Tìm theo tên ứng viên, email, username hoặc mã UV (candidate_id / account_id)",
    ),
    account_status: str = Query(
        default="ALL",
        pattern="^(ALL|ACTIVE|LOCKED|PENDING|DELETED)$",
        description="Lọc trạng thái tài khoản: ALL, ACTIVE, LOCKED (SUSPENDED), PENDING, DELETED",
    ),
    cv_filter: str = Query(
        default="ALL",
        pattern="^(ALL|HAS_CV|NO_CV|ANALYZED)$",
        description="Lọc hồ sơ CV: ALL (Tất cả), HAS_CV (Đã tải CV), NO_CV (Chưa có CV), ANALYZED (Đã phân tích AI)",
    ),
    sort_by: str = Query(
        default="newest",
        pattern="^(newest|oldest|last_active|most_analyses)$",
        description="Sắp xếp: newest, oldest, last_active, most_analyses",
    ),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    """Lấy KPI tổng quan và danh sách quản lý thông tin ứng viên cho trang Admin (/admin/candidates)."""
    return admin_users_svc.admin_list_candidates(
        db=db,
        search=search,
        account_status=account_status,
        cv_filter=cv_filter,
        sort_by=sort_by,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/admin/candidates/analytics",
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_candidates_analytics(
    period: str = Query(default="14d", pattern="^(14d|30d|all)$"),
    top_k: int = Query(default=10, ge=1, le=30),
    db: Session = Depends(get_db),
):
    """Thống kê phân tích sâu về ứng viên cho trang Admin (/admin/candidates)."""
    return admin_users_svc.admin_candidates_analytics(db=db, period=period, top_k=top_k)


@router.get(
    "/admin/candidates/{candidate_id}",
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_get_candidate_detail(candidate_id: UUID, db: Session = Depends(get_db)):
    """Xem chi tiết hồ sơ ứng viên (nút 'Xem hồ sơ'): thông tin cá nhân, CV, kỹ năng trích xuất (resume_skills), lịch sử phân tích AI, việc làm đã lưu và đơn ứng tuyển."""
    return admin_users_svc.admin_get_candidate_detail(db=db, candidate_id=candidate_id)


@router.patch(
    "/admin/candidates/{candidate_id}/lock",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_lock_candidate_account(
    candidate_id: UUID,
    reason: Optional[str] = Body(default=None, embed=True, max_length=1000, description="Lý do khóa tài khoản ứng viên"),
    db: Session = Depends(get_db),
):
    """Khóa tài khoản ứng viên (nút 'Khóa' -> cập nhật accounts.status = 'SUSPENDED' và gửi thông báo vào other_notifications)."""
    return admin_users_svc.admin_lock_candidate_account(
        db=db, candidate_id=candidate_id, reason=reason
    )


@router.patch(
    "/admin/candidates/{candidate_id}/unlock",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_unlock_candidate_account(candidate_id: UUID, db: Session = Depends(get_db)):
    """Mở khóa tài khoản ứng viên (nút 'Mở khóa' -> cập nhật accounts.status = 'ACTIVE' và gửi thông báo vào other_notifications)."""
    return admin_users_svc.admin_unlock_candidate_account(db=db, candidate_id=candidate_id)


@router.get(
    "/admin/recruiters",
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_list_recruiters(
    search: Optional[str] = Query(
        default=None,
        description="Tìm theo tên công ty, mã số thuế (MST), tên người đại diện hoặc work_email",
    ),
    verification_status: str = Query(
        default="ALL",
        pattern="^(ALL|UNVERIFIED|PENDING|VERIFIED|REJECTED)$",
        description="Lọc xác thực MST: ALL, UNVERIFIED (Chưa xác thực), PENDING (Chờ xác thực), VERIFIED (Đã xác thực), REJECTED (Từ chối xác thực)",
    ),
    account_status: str = Query(
        default="ALL",
        pattern="^(ALL|ACTIVE|LOCKED|PENDING|DELETED)$",
        description="Lọc trạng thái tài khoản: ALL, ACTIVE (Đang hoạt động), LOCKED (Đã khóa / SUSPENDED), PENDING, DELETED",
    ),
    sort_by: str = Query(
        default="pending_verification_first",
        pattern="^(pending_verification_first|newest|oldest|most_jobs)$",
        description="Sắp xếp: pending_verification_first (Ưu tiên chờ duyệt MST), newest, oldest, most_jobs",
    ),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    """Lấy KPI tổng quan và danh sách nhà tuyển dụng & doanh nghiệp cho trang Admin (/admin/recruiters)."""
    return admin_users_svc.admin_list_recruiters(
        db=db,
        search=search,
        verification_status=verification_status,
        account_status=account_status,
        sort_by=sort_by,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/admin/recruiters/analytics",
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_recruiters_analytics(
    period: str = Query(default="14d", pattern="^(14d|30d|all)$"),
    ranking_period: str = Query(default="month", pattern="^(week|month|all)$"),
    skill_domain_id: Optional[int] = Query(default=None, ge=1),
    top_k: int = Query(default=10, ge=1, le=30),
    db: Session = Depends(get_db),
):
    """Thống kê phân tích sâu về nhà tuyển dụng, doanh nghiệp và tin tuyển dụng cho Admin (/admin/recruiters)."""
    return admin_users_svc.admin_recruiters_analytics(
        db=db,
        period=period,
        ranking_period=ranking_period,
        skill_domain_id=skill_domain_id,
        top_k=top_k,
    )


@router.get(
    "/admin/recruiters/{recruiter_id}",
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_get_recruiter_detail(recruiter_id: UUID, db: Session = Depends(get_db)):
    """Xem chi tiết nhà tuyển dụng & doanh nghiệp (nút 'Xem chi tiết'): thông tin pháp nhân, địa chỉ trụ sở, người đại diện và danh sách tin tuyển dụng."""
    return admin_users_svc.admin_get_recruiter_detail(db=db, recruiter_id=recruiter_id)


@router.patch(
    "/admin/companies/{company_id}/verify-tax",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_verify_company_tax_code(company_id: UUID, db: Session = Depends(get_db)):
    """Phê duyệt xác thực mã số thuế doanh nghiệp (nút 'Duyệt MST' -> cập nhật companies.verification_status = 'VERIFIED' và gửi thông báo cho Recruiter)."""
    return admin_users_svc.admin_verify_company_tax_code(db=db, company_id=company_id)


@router.patch(
    "/admin/companies/{company_id}/reject-tax",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_reject_company_tax_code(
    company_id: UUID,
    reason: Optional[str] = Body(default=None, embed=True, max_length=1000, description="Lý do từ chối xác thực MST"),
    db: Session = Depends(get_db),
):
    """Từ chối xác thực mã số thuế doanh nghiệp (cập nhật companies.verification_status = 'REJECTED' và gửi thông báo)."""
    return admin_users_svc.admin_reject_company_tax_code(
        db=db, company_id=company_id, reason=reason
    )


@router.patch(
    "/admin/recruiters/{recruiter_id}/lock",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_lock_recruiter_account(
    recruiter_id: UUID,
    reason: Optional[str] = Body(default=None, embed=True, max_length=1000, description="Lý do khóa tài khoản nhà tuyển dụng"),
    db: Session = Depends(get_db),
):
    """Khóa tài khoản nhà tuyển dụng (nút 'Khóa' -> cập nhật accounts.status = 'SUSPENDED' và gửi thông báo)."""
    return admin_users_svc.admin_lock_recruiter_account(
        db=db, recruiter_id=recruiter_id, reason=reason
    )


@router.patch(
    "/admin/recruiters/{recruiter_id}/unlock",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_unlock_recruiter_account(recruiter_id: UUID, db: Session = Depends(get_db)):
    """Mở khóa tài khoản nhà tuyển dụng (nút 'Mở khóa' -> cập nhật accounts.status = 'ACTIVE' và gửi thông báo)."""
    return admin_users_svc.admin_unlock_recruiter_account(db=db, recruiter_id=recruiter_id)
