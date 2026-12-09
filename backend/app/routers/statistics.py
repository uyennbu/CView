from datetime import date, datetime
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Body, Query, status

router = APIRouter(prefix="/statistics", tags=["Statistics (Thống kê Ứng viên, Nhà tuyển dụng & Admin)"])


@router.get("/candidate")
def candidate_statistics():
    """Thống kê lịch sử sử dụng và kết quả matching trong trang Account Ứng viên."""
    return {"summary": {}}


@router.get("/recruiter")
def recruiter_statistics():
    """Thống kê độ phổ biến bài đăng, tiếp cận ứng viên và phân phối điểm matching trong UI Nhà tuyển dụng."""
    return {"summary": {}}


@router.get("/admin")
def admin_statistics():
    """Thống kê lịch sử hoạt động và tương tác toàn hệ thống cho Admin."""
    return {"summary": {}}


@router.get("/admin")
def admin_statistics(
    start_date: Optional[date] = Query(default=None, description="Ngày bắt đầu lọc thống kê (mặc định 30 ngày trước)"),
    end_date: Optional[date] = Query(default=None, description="Ngày kết thúc lọc thống kê (mặc định hôm nay)"),
    only_overdue: bool = Query(default=False, description="Chỉ lọc tin chờ duyệt quá hạn SLA (> 24h) trong hàng đợi ưu tiên"),
    queue_limit: int = Query(default=5, ge=1, le=100, description="Số bản ghi hiển thị ở Hàng đợi ưu tiên"),
    sla_hours: int = Query(default=24, ge=1, description="Ngưỡng giờ cảnh báo tin chờ duyệt quá hạn SLA"),
):
    """Thống kê lịch sử hoạt động và tương tác toàn hệ thống cho Admin (Trang Tổng quan Admin Console)."""
    return {
        "summary": {
            "sla_alert": {
                "overdue_pending_jobs": 0,  # COUNT job_posts WHERE approval_status = 'PENDING' AND created_at < NOW() - sla_hours
                "sla_threshold_hours": sla_hours,
            },
            "kpis": {
                "pending_jobs": {
                    "total": 0,        # COUNT job_posts WHERE approval_status = 'PENDING'
                    "overdue_24h": 0,  # COUNT job_posts WHERE approval_status = 'PENDING' AND created_at < NOW() - INTERVAL '24 hours'
                },
                "users": {
                    "total_active_accounts": 0,  # COUNT accounts WHERE status = 'ACTIVE'
                    "candidates_count": 0,       # COUNT accounts JOIN account_roles JOIN roles WHERE role_name = 'CANDIDATE'
                    "recruiters_count": 0,       # COUNT accounts JOIN account_roles JOIN roles WHERE role_name = 'RECRUITER'
                },
                "cv_analysis_30d": {
                    "total_analyses": 0,       # COUNT cv_analyses trong khoảng [start_date, end_date]
                    "total_matched_pairs": 0,  # COUNT matched_results trong khoảng [start_date, end_date]
                    "avg_overall_score": 0.0,  # AVG(overall_score) từ matched_results
                },
                "system_health_24h": {
                    "avg_matching_latency_ms": 0,  # AVG(execution_time_ms) từ cv_analyses trong 24h
                    "critical_errors_count": 0,    # COUNT system_error_logs WHERE severity = 'CRITICAL' trong 24h
                },
            },
            "priority_queue": {
                "total": 0,
                "overdue_count": 0,
                "items": [
                    # {
                    #     "job_post_id": "uuid",
                    #     "title": "Backend Engineer",
                    #     "company": {
                    #         "company_id": "uuid",
                    #         "name": "Nấp e-commerce",
                    #         "verification_status": "VERIFIED",
                    #         "is_tax_verified": True,
                    #     },
                    #     "salary_min": 32000000,
                    #     "salary_max": 45000000,
                    #     "is_salary_negotiable": False,
                    #     "created_at": "2026-12-08T10:15:00Z",
                    #     "waiting_minutes": 1646,
                    #     "is_sla_overdue": True,
                    # }
                ],
            },
            "matching_quality": {
                "total_pairs": 0,
                "avg_score": 0.0,
                "distribution": [
                    # {"bucket": "BELOW_50", "label": "< 50 - Kém", "percentage": 18.0, "count": 0},
                    # {"bucket": "FROM_50_TO_70", "label": "50 - 70 - Trung bình", "percentage": 28.0, "count": 0},
                    # {"bucket": "FROM_70_TO_85", "label": "70 - 85 - Khá", "percentage": 36.0, "count": 0},
                    # {"bucket": "ABOVE_85", "label": "> 85 - Rất phù hợp", "percentage": 18.0, "count": 0},
                ],
            },
            "account_growth": {
                "total_new_candidates": 0,
                "total_new_recruiters": 0,
                "period_resumes_uploaded": 0,  # COUNT resumes trong kỳ
                "period_new_job_posts": 0,     # COUNT job_posts trong kỳ
                "series": [
                    # {"date": "2026-11-27", "candidates": 390, "recruiters": 41}
                ],
            },
            "skill_gaps": [
                # {
                #     "skill_id": 12,
                #     "skill_name": "React",
                #     "mandatory_jobs_count": 820,  # COUNT job_skills WHERE requirement_type = 'MANDATORY'
                #     "missing_rate_pct": 42.0,     # % matched_results có skill_id nằm trong missing_skills
                # }
            ],
            "anomalous_logins_24h": [
                # {
                #     "ip_address": "185.220.101.34",
                #     "failed_attempts": 64,  # COUNT auth_logs WHERE event_type = 'LOGIN_FAILED' trong 24h
                #     "last_attempt_at": "2026-12-09T13:30:00Z",
                # }
            ],
            "recent_incidents_24h": {
                "summary": {
                    "critical": 0,
                    "error": 0,
                    "warning": 0,
                },
                "items": [
                    # {
                    #     "error_id": 9042,
                    #     "time": "13:24",
                    #     "service_name": "MATCHING_ENGINE",
                    #     "error_code": "MATCH_TIMEOUT",
                    #     "severity": "CRITICAL",
                    #     "created_at": "2026-12-09T13:24:11Z",
                    # }
                ],
            },
        }
    }


@router.get("/admin/priority-queue/{job_post_id}/quick-view")
def admin_quick_view_job_post(job_post_id: UUID):
    """Xem nhanh chi tiết nội dung JD, thông tin công ty, kỹ năng và chứng chỉ yêu cầu trước khi duyệt."""
    return {
        "job_post_id": str(job_post_id),
        "detail": {},
    }


@router.patch("/admin/priority-queue/{job_post_id}/approve", status_code=status.HTTP_200_OK)
def admin_approve_job_post(job_post_id: UUID):
    """Phê duyệt tin tuyển dụng (APPROVED), gửi thông báo vào other_notifications và ghi activity_logs."""
    return {
        "job_post_id": str(job_post_id),
        "approval_status": "APPROVED",
        "message": "Đã phê duyệt bài đăng tuyển dụng thành công.",
    }


@router.patch("/admin/priority-queue/{job_post_id}/reject", status_code=status.HTTP_200_OK)
def admin_reject_job_post(
    job_post_id: UUID,
    rejection_reason: str = Body(..., embed=True, min_length=5, max_length=1000, description="Lý do từ chối duyệt tin"),
):
    """Từ chối tin tuyển dụng (REJECTED) kèm lý do và gửi thông báo cho Recruiter."""
    return {
        "job_post_id": str(job_post_id),
        "approval_status": "REJECTED",
        "rejection_reason": rejection_reason,
        "message": "Đã từ chối bài đăng tuyển dụng.",
    }


@router.get("/admin/system-errors/{error_id}")
def admin_get_system_error_detail(error_id: int):
    """Xem chi tiết thông báo lỗi và stack_trace từ bảng system_error_logs."""
    return {
        "error_id": error_id,
        "service_name": "",
        "severity": "ERROR",
        "error_code": "",
        "message": "",
        "stack_trace": None,
        "created_at": datetime.utcnow().isoformat(),
    }


@router.get("/admin/export")
def admin_export_statistics_report(
    start_date: Optional[date] = Query(default=None, description="Ngày bắt đầu báo cáo"),
    end_date: Optional[date] = Query(default=None, description="Ngày kết thúc báo cáo"),
    export_format: str = Query(default="xlsx", pattern="^(xlsx|pdf|csv)$", description="Định dạng file xuất"),
):
    """Xuất báo cáo tổng hợp số liệu thống kê Admin theo khoảng thời gian chọn."""
    return {"status": "ready", "format": export_format}

@router.get("/admin/growth")
def admin_growth_statistics(
    start_date: Optional[date] = Query(default=None, description="Ngày bắt đầu lọc thống kê (mặc định 30 ngày trước)"),
    end_date: Optional[date] = Query(default=None, description="Ngày kết thúc lọc thống kê (mặc định hôm nay)"),
    granularity: str = Query(
        default="week",
        pattern="^(day|week|month)$",
        description="Đơn vị thời gian cho biểu đồ Tăng trưởng tài khoản (tuần / tháng)",
    ),
    company_sort_by: str = Query(
        default="job_posts",
        pattern="^(job_posts|applications)$",
        description="Tiêu chí sắp xếp bảng Doanh nghiệp dẫn đầu ('theo số tin' | 'theo đơn ứng tuyển')",
    ),
    top_companies_limit: int = Query(default=5, ge=1, le=50, description="Số doanh nghiệp dẫn đầu hiển thị"),
):
    """Thống kê Tăng trưởng: KPI người dùng & doanh nghiệp, biểu đồ tăng trưởng tài khoản theo tuần/tháng, tỷ lệ Candidate/Recruiter, trạng thái tài khoản, doanh nghiệp dẫn đầu và bảng sản lượng theo tuần."""
    return {
        "summary": {
            "kpis": {
                "total_users": 0,            # Tổng ứng viên & NTD (VD: 24860)
                "new_accounts": 0,           # Tài khoản mới tạo trong kỳ (VD: 2480)
                "total_companies": 0,        # COUNT companies (VD: 1184)
                "verified_companies": 0,     # COUNT companies WHERE verification_status = 'VERIFIED' (VD: 932)
            },
            "account_growth": {
                "granularity": granularity,  # 'week' (tuần) hoặc 'month' (tháng)
                "total_new_candidates": 0,   # COUNT accounts vai trò CANDIDATE tạo mới trong kỳ (VD: 2232)
                "total_new_recruiters": 0,   # COUNT accounts vai trò RECRUITER tạo mới trong kỳ (VD: 248)
                "period_resumes_uploaded": 0,  # COUNT resumes trong kỳ (VD: 14860)
                "period_new_job_posts": 0,     # COUNT job_posts trong kỳ (VD: 580)
                "series": [
                    # {"period_label": "27/10", "period_start": "2026-10-27", "candidates": 390, "recruiters": 41}
                ],
            },
            "role_distribution": {
                "total_accounts": 0,         # Tổng tài khoản ứng viên & NTD (VD: 24860)
                "candidate": {
                    "count": 0,              # COUNT accounts vai trò CANDIDATE (VD: 22374)
                    "percentage": 0.0,       # VD: 90.0
                },
                "recruiter": {
                    "count": 0,              # COUNT accounts vai trò RECRUITER (VD: 2486)
                    "percentage": 0.0,       # VD: 10.0
                },
            },
            "account_statuses": {
                "total_accounts": 0,         # Cùng tập 24.860 ứng viên & NTD (lưu ý map trạng thái từ cột accounts.status)
                "items": [
                    # {"status": "ACTIVE", "count": 23200, "percentage": 93.3},
                    # {"status": "INACTIVE", "count": 960, "percentage": 3.9},   # Map từ status = 'PENDING' hoặc chưa kích hoạt
                    # {"status": "LOCKED", "count": 480, "percentage": 1.9},     # Map từ status = 'SUSPENDED'
                    # {"status": "BANNED", "count": 220, "percentage": 0.9},     # Map từ status = 'DELETED' hoặc khóa vĩnh viễn
                ],
            },
            "top_companies_30d": {
                "sort_by": company_sort_by,
                "items": [
                    # {
                    #     "rank": 1,
                    #     "company_id": "uuid",
                    #     "company_name": "Nếp Commerce",
                    #     "new_job_posts_count": 46,     # COUNT job_posts trong 30 ngày
                    #     "applications_count": 1240,    # COUNT job_applications JOIN job_posts trong 30 ngày
                    # }
                ],
            },
            "weekly_production": {
                "weeks": [
                    # {
                    #     "week_start": "2026-10-26",
                    #     "label": "26/10",
                    #     "new_candidates": 390,
                    #     "new_recruiters": 40,
                    #     "resumes_uploaded": 2300,
                    #     "new_job_posts": 84,
                    # }
                ],
                "totals_30d": {
                    "new_candidates": 0,     # VD: 2232
                    "new_recruiters": 0,     # VD: 248
                    "resumes_uploaded": 0,   # VD: 14860
                    "new_job_posts": 0,      # VD: 580
                },
            },
        }
    }


@router.get("/admin/ai-matching")
def admin_ai_matching_statistics(
    start_date: Optional[date] = Query(default=None, description="Ngày bắt đầu lọc thống kê (mặc định 30 ngày trước)"),
    end_date: Optional[date] = Query(default=None, description="Ngày kết thúc lọc thống kê (mặc định hôm nay)"),
    domain_id: Optional[int] = Query(default=None, description="Lọc theo lĩnh vực ngành nghề cho bảng 'Khoảng trống kỹ năng theo lĩnh vực'"),
    top_skills_limit: int = Query(default=5, ge=1, le=50, description="Số lượng kỹ năng hiển thị (mặc định Top 5)"),
    requirement_type: str = Query(default="MANDATORY", pattern="^(MANDATORY|PREFERRED|ALL)$", description="Tính chất yêu cầu kỹ năng (mặc định MANDATORY)"),
):
    """Thống kê AI & Matching: KPI phân tích CV, phân phối chất lượng ghép cặp, 3 điểm thành phần và phân tích khoảng trống kỹ năng."""
    return {
        "summary": {
            "kpis": {
                "total_cv_analyses": 0,
                "total_matched_pairs": 0,
                "avg_overall_score": 0.0,
                "total_resumes_uploaded": 0,
            },
            "matching_quality": {
                "total_pairs": 0,
                "avg_score": 0.0,
                "distribution": [],
            },
            "score_components": {
                "total_pairs": 0,
                "avg_skill_score": 0.0,
                "avg_experience_score": 0.0,
                "avg_education_score": 0.0,
            },
            "skill_gaps": [],
            "top_missing_skills": [],
            "skill_gaps_by_domain": [],
        }
    }

@router.get("/admin/job-notifications")
def admin_get_job_notification_history(
    is_read: Optional[bool] = Query(default=None, description="Lọc theo trạng thái đã đọc (true/false)"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    """Xem chi tiết danh sách lịch sử thông báo gợi ý việc làm tự động (nút 'Xem lịch sử thông báo ->' từ bảng job_notifications)."""
    return {
        "total": 0,
        "items": [],
    }

@router.get("/admin/candidate-behavior")
def admin_candidate_behavior_statistics(
    start_date: Optional[date] = Query(default=None, description="Ngày bắt đầu lọc chung trên thanh công cụ"),
    end_date: Optional[date] = Query(default=None, description="Ngày kết thúc lọc chung trên thanh công cụ"),
    search_window_days: int = Query(default=30, description="Bộ lọc riêng cho phần 'Ứng viên đang tìm kiếm điều gì?' (7 hoặc 30 ngày)"),
    top_keywords_limit: int = Query(default=5, ge=1, le=20, description="Số lượng từ khóa phổ biến nhất hiển thị"),
):
    """Thống kê hành vi ứng viên: KPI tương tác, phễu từ tìm kiếm đến ứng tuyển, tỷ lệ đọc gợi ý tự động và xu hướng tìm kiếm."""
    return {
        "summary": {
            "kpis": {
                "total_activity_events": 0,
                "total_searches": 0,
                "search_to_apply_rate_pct": 0.0,
                "notification_read_rate_pct": 0.0,
            },
            "conversion_funnel": [],
            "auto_recommendations": {
                "total_sent": 0,
                "read_rate_pct": 0.0,
                "read_count": 0,
                "unread_count": 0,
            },
            "search_insights": {
                "window_days": search_window_days,
                "total_searches_in_window": 0,
                "top_keywords": [],
                "top_cities": [],
                "top_domains": [],
                "min_salary_distribution": [],
            },
        }
    }



