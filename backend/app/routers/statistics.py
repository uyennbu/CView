
from datetime import date, datetime, timedelta
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Body, Depends, HTTPException, Query, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import get_db  # Đổi đường dẫn import nếu file get_db nằm ở app.db.session
from app.core.dependencies import bearer_scheme, require_roles
from app.schemas.statistics import AdminSecurityOverviewResponse

router = APIRouter(
    prefix="/statistics",
    tags=["Statistics (Thống kê Ứng viên, Nhà tuyển dụng & Admin)"],
)


def _resolve_date_range(start_date: Optional[date], end_date: Optional[date]) -> tuple[datetime, datetime]:
    end_dt = datetime.combine(end_date or date.today(), datetime.max.time())
    start_dt = datetime.combine(start_date or (end_dt.date() - timedelta(days=30)), datetime.min.time())
    return start_dt, end_dt


@router.get(
    "/candidate",
    dependencies=[Depends(bearer_scheme), Depends(require_roles("CANDIDATE", "ADMIN"))],
)
def candidate_statistics(db: Session = Depends(get_db)):
    """Thống kê lịch sử sử dụng và kết quả matching trong trang Account Ứng viên."""
    return {"summary": {}}


@router.get("/recruiter", dependencies=[Depends(bearer_scheme)])
def recruiter_statistics(
    token_payload: dict = Depends(require_roles("RECRUITER", "ADMIN")),
    db: Session = Depends(get_db),
):
    """Thống kê lượt tiếp cận bài đăng theo ngày/tuần/tháng cho Nhà tuyển dụng."""
    account_id = str(token_payload.get("sub"))
    recruiter_row = db.execute(
        text("SELECT recruiter_id FROM recruiter_profiles WHERE account_id = :account_id"),
        {"account_id": account_id},
    ).mappings().first()

    today = date.today()
    day_keys = [today - timedelta(days=offset) for offset in range(6, -1, -1)]
    prev_day_start = today - timedelta(days=13)
    prev_day_end = today - timedelta(days=7)

    current_week_start = today - timedelta(days=today.weekday())
    week_starts = [current_week_start - timedelta(weeks=offset) for offset in range(6, -1, -1)]

    month_keys = []
    cur_y, cur_m = today.year, today.month
    for _ in range(6):
        month_keys.append((cur_y, cur_m))
        cur_m -= 1
        if cur_m == 0:
            cur_m = 12
            cur_y -= 1
    month_keys.reverse()

    day_counts = {d: 0 for d in day_keys}
    prev_7d_total = 0
    week_counts = {w: 0 for w in week_starts}
    month_counts = {m: 0 for m in month_keys}

    if recruiter_row:
        recruiter_id = str(recruiter_row["recruiter_id"])
        rows = db.execute(
            text("""
                SELECT
                    DATE(al.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh') AS log_date,
                    COUNT(*) AS cnt
                FROM activity_logs al
                JOIN job_posts jp
                  ON al.target_entity = 'JOB_POST'
                 AND al.target_id = CAST(jp.job_post_id AS VARCHAR)
                WHERE jp.recruiter_id = :recruiter_id
                  AND al.action_type IN ('VIEW_JOB', 'SAVE_JOB', 'APPLY_JOB')
                  AND al.created_at >= NOW() - INTERVAL '190 days'
                GROUP BY log_date
            """),
            {"recruiter_id": recruiter_id},
        ).mappings().all()

        for row in rows:
            log_d = row["log_date"]
            cnt = int(row["cnt"] or 0)
            if log_d in day_counts:
                day_counts[log_d] += cnt
            if prev_day_start <= log_d <= prev_day_end:
                prev_7d_total += cnt
            w_start = log_d - timedelta(days=log_d.weekday())
            if w_start in week_counts:
                week_counts[w_start] += cnt
            ym = (log_d.year, log_d.month)
            if ym in month_counts:
                month_counts[ym] += cnt

    day_total = sum(day_counts.values())
    if prev_7d_total > 0:
        day_growth = round((day_total - prev_7d_total) * 100.0 / prev_7d_total, 1)
    else:
        day_growth = 100.0 if day_total > 0 else 0.0

    week_total = sum(week_counts.values())
    month_total = sum(month_counts.values())

    return {
        "summary": {
            "reach": {
                "Ngày": {
                    "total": day_total,
                    "growth_pct": day_growth,
                    "range_label": f"{day_keys[0].strftime('%d/%m')} – {day_keys[-1].strftime('%d/%m/%Y')}",
                    "dates": [d.strftime("%d/%m") for d in day_keys],
                    "values": [day_counts[d] for d in day_keys],
                },
                "Tuần": {
                    "total": week_total,
                    "growth_pct": 0.0,
                    "range_label": f"{week_starts[0].strftime('%d/%m')} – {today.strftime('%d/%m/%Y')}",
                    "dates": [f"Tuần {w.strftime('%d/%m')}" for w in week_starts],
                    "values": [week_counts[w] for w in week_starts],
                },
                "Tháng": {
                    "total": month_total,
                    "growth_pct": 0.0,
                    "range_label": f"Tháng {month_keys[0][1]}/{month_keys[0][0]} – {month_keys[-1][1]}/{month_keys[-1][0]}",
                    "dates": [f"T{m}/{y % 100:02d}" for (y, m) in month_keys],
                    "values": [month_counts[ym] for ym in month_keys],
                },
            }
        }
    }


@router.get("/admin/moderation", dependencies=[Depends(bearer_scheme)])
def admin_moderation_statistics(
    days: Optional[int] = Query(
        default=30,
        ge=1,
        le=3650,
        description="Số ngày gần nhất cho thống kê duyệt/từ chối (bỏ trống để lấy toàn thời gian)",
    ),
    sla_hours: int = Query(default=24, ge=1, description="Ngưỡng giờ cảnh báo quá hạn SLA"),
    _token_payload: dict = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    """Thống kê hàng đợi kiểm duyệt, tỷ lệ duyệt/từ chối và top lý do từ chối cho trang Admin Moderation."""
    pending_row = db.execute(
        text("""
            SELECT
                COUNT(*) AS pending_total,
                COUNT(*) FILTER (WHERE created_at < NOW() - (:sla_hours * INTERVAL '1 hour')) AS overdue_sla
            FROM job_posts
            WHERE approval_status = 'PENDING'
        """),
        {"sla_hours": sla_hours},
    ).mappings().one()

    cutoff_filter = ""
    params: dict = {}
    if days is not None:
        cutoff_filter = "AND COALESCE(approved_at, created_at) >= NOW() - (:days * INTERVAL '1 day')"
        params["days"] = days

    decision_row = db.execute(
        text(f"""
            SELECT
                COUNT(*) FILTER (WHERE approval_status = 'APPROVED') AS approved_count,
                COUNT(*) FILTER (WHERE approval_status = 'REJECTED') AS rejected_count
            FROM job_posts
            WHERE approval_status IN ('APPROVED', 'REJECTED')
              {cutoff_filter}
        """),
        params,
    ).mappings().one()

    approved_count = int(decision_row["approved_count"] or 0)
    rejected_count = int(decision_row["rejected_count"] or 0)
    total_decided = approved_count + rejected_count
    approved_pct = round(approved_count * 100.0 / total_decided, 1) if total_decided else 0.0
    rejected_pct = round(rejected_count * 100.0 / total_decided, 1) if total_decided else 0.0

    reason_rows = db.execute(
        text(f"""
            SELECT
                COALESCE(
                    NULLIF(SUBSTRING(rejection_reason FROM '^\\[([^\\]]+)\\]'), ''),
                    NULLIF(TRIM(rejection_reason), ''),
                    'Lý do khác'
                ) AS reason_label,
                COUNT(*) AS cnt
            FROM job_posts
            WHERE approval_status = 'REJECTED'
              {cutoff_filter}
            GROUP BY reason_label
            ORDER BY cnt DESC
            LIMIT 5
        """),
        params,
    ).mappings().all()

    return {
        "topCards": {
            "pending": int(pending_row["pending_total"] or 0),
            "overdueSla": int(pending_row["overdue_sla"] or 0),
            "approvedCount": approved_count,
            "rejectedCount": rejected_count,
        },
        "decisionSummary": {
            "total": total_decided,
            "approvedCount": approved_count,
            "approvedPercent": approved_pct,
            "rejectedCount": rejected_count,
            "rejectedPercent": rejected_pct,
        },
        "rejectReasons": [
            {
                "label": r["reason_label"],
                "count": int(r["cnt"] or 0),
                "percent": round(int(r["cnt"] or 0) * 100.0 / rejected_count, 1) if rejected_count else 0.0,
            }
            for r in reason_rows
        ],
    }


@router.get(
    "/admin",
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_statistics(
    start_date: Optional[date] = Query(default=None, description="Ngày bắt đầu lọc thống kê (mặc định 30 ngày trước)"),
    end_date: Optional[date] = Query(default=None, description="Ngày kết thúc lọc thống kê (mặc định hôm nay)"),
    only_overdue: bool = Query(default=False, description="Chỉ lọc tin chờ duyệt quá hạn SLA (> 24h) trong hàng đợi ưu tiên"),
    queue_limit: int = Query(default=5, ge=1, le=100, description="Số bản ghi hiển thị ở Hàng đợi ưu tiên"),
    sla_hours: int = Query(default=24, ge=1, description="Ngưỡng giờ cảnh báo tin chờ duyệt quá hạn SLA"),
    db: Session = Depends(get_db),
):
    """Thống kê lịch sử hoạt động và tương tác toàn hệ thống cho Admin (Trang Tổng quan Admin Console)."""
    start_dt, end_dt = _resolve_date_range(start_date, end_date)

    # 1. SLA & Pending jobs KPI
    pending_row = db.execute(
        text("""
            SELECT
                COUNT(*) AS total,
                COUNT(*) FILTER (WHERE created_at < NOW() - (:sla_hours * INTERVAL '1 hour')) AS overdue_24h
            FROM job_posts
            WHERE approval_status = 'PENDING'
        """),
        {"sla_hours": sla_hours},
    ).mappings().one()

    # 2. Users KPI
    users_row = db.execute(
        text("""
            SELECT
                COUNT(DISTINCT a.account_id) AS total_active_accounts,
                COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'CANDIDATE') AS candidates_count,
                COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'RECRUITER') AS recruiters_count
            FROM accounts a
            JOIN account_roles ar ON ar.account_id = a.account_id
            JOIN roles r ON r.role_id = ar.role_id
            WHERE a.status = 'ACTIVE'
              AND r.role_name IN ('CANDIDATE', 'RECRUITER')
        """)
    ).mappings().one()

    # 3. CV Analysis & Matching Quality
    analysis_row = db.execute(
        text("""
            SELECT
                COUNT(*) AS total_analyses
            FROM cv_analyses
            WHERE created_at BETWEEN :start_dt AND :end_dt
        """),
        {"start_dt": start_dt, "end_dt": end_dt},
    ).mappings().one()

    match_row = db.execute(
        text("""
            SELECT
                COUNT(*) AS total_pairs,
                COALESCE(ROUND(AVG(overall_score), 1), 0.0) AS avg_score,
                COUNT(*) FILTER (WHERE overall_score < 50) AS below_50,
                COUNT(*) FILTER (WHERE overall_score >= 50 AND overall_score < 70) AS from_50_to_70,
                COUNT(*) FILTER (WHERE overall_score >= 70 AND overall_score <= 85) AS from_70_to_85,
                COUNT(*) FILTER (WHERE overall_score > 85) AS above_85
            FROM matched_results
            WHERE created_at BETWEEN :start_dt AND :end_dt
        """),
        {"start_dt": start_dt, "end_dt": end_dt},
    ).mappings().one()

    total_pairs = int(match_row["total_pairs"] or 0)
    distribution = [
        {
            "bucket": "BELOW_50",
            "label": "< 50 - Kém",
            "count": int(match_row["below_50"] or 0),
            "percentage": round((match_row["below_50"] or 0) * 100.0 / total_pairs, 1) if total_pairs else 0.0,
        },
        {
            "bucket": "FROM_50_TO_70",
            "label": "50 - 70 - Trung bình",
            "count": int(match_row["from_50_to_70"] or 0),
            "percentage": round((match_row["from_50_to_70"] or 0) * 100.0 / total_pairs, 1) if total_pairs else 0.0,
        },
        {
            "bucket": "FROM_70_TO_85",
            "label": "70 - 85 - Khá",
            "count": int(match_row["from_70_to_85"] or 0),
            "percentage": round((match_row["from_70_to_85"] or 0) * 100.0 / total_pairs, 1) if total_pairs else 0.0,
        },
        {
            "bucket": "ABOVE_85",
            "label": "> 85 - Rất phù hợp",
            "count": int(match_row["above_85"] or 0),
            "percentage": round((match_row["above_85"] or 0) * 100.0 / total_pairs, 1) if total_pairs else 0.0,
        },
    ]

    # 4. System Health 24h
    latency_ms = db.execute(
        text("""
            SELECT COALESCE(ROUND(AVG(execution_time_ms)), 0)
            FROM cv_analyses
            WHERE created_at >= NOW() - INTERVAL '24 hours'
              AND execution_time_ms IS NOT NULL
        """)
    ).scalar()

    incident_summary_row = db.execute(
        text("""
            SELECT
                COUNT(*) FILTER (WHERE severity = 'CRITICAL') AS critical,
                COUNT(*) FILTER (WHERE severity = 'ERROR') AS error,
                COUNT(*) FILTER (WHERE severity = 'WARNING') AS warning
            FROM system_error_logs
            WHERE created_at >= NOW() - INTERVAL '24 hours'
        """)
    ).mappings().one()

    recent_incidents = db.execute(
        text("""
            SELECT
                error_id,
                TO_CHAR(created_at AT TIME ZONE 'Asia/Ho_Chi_Minh', 'HH24:MI') AS time,
                service_name,
                error_code,
                severity,
                created_at
            FROM system_error_logs
            WHERE created_at >= NOW() - INTERVAL '24 hours'
            ORDER BY created_at DESC
            LIMIT 5
        """)
    ).mappings().all()

    # 5. Priority Queue (Hàng đợi ưu tiên)
    overdue_filter = "AND jp.created_at < NOW() - (:sla_hours * INTERVAL '1 hour')" if only_overdue else ""
    queue_rows = db.execute(
        text(f"""
            SELECT
                jp.job_post_id,
                jp.title,
                jp.salary_min,
                jp.salary_max,
                jp.is_salary_negotiable,
                jp.created_at,
                EXTRACT(EPOCH FROM (NOW() - jp.created_at))::INT / 60 AS waiting_minutes,
                (jp.created_at < NOW() - (:sla_hours * INTERVAL '1 hour')) AS is_sla_overdue,
                c.company_id,
                c.name AS company_name,
                c.verification_status
            FROM job_posts jp
            JOIN companies c ON c.company_id = jp.company_id
            WHERE jp.approval_status = 'PENDING'
              {overdue_filter}
            ORDER BY jp.created_at ASC
            LIMIT :queue_limit
        """),
        {"sla_hours": sla_hours, "queue_limit": queue_limit},
    ).mappings().all()

    priority_items = [
        {
            "job_post_id": str(r["job_post_id"]),
            "title": r["title"],
            "company": {
                "company_id": str(r["company_id"]),
                "name": r["company_name"],
                "verification_status": r["verification_status"],
                "is_tax_verified": r["verification_status"] == "VERIFIED",
            },
            "salary_min": r["salary_min"],
            "salary_max": r["salary_max"],
            "is_salary_negotiable": r["is_salary_negotiable"],
            "created_at": r["created_at"].isoformat(),
            "waiting_minutes": r["waiting_minutes"],
            "is_sla_overdue": r["is_sla_overdue"],
        }
        for r in queue_rows
    ]

    # 6. Account Growth Series
    growth_rows = db.execute(
        text("""
            SELECT
                DATE(a.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh') AS reg_date,
                COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'CANDIDATE') AS candidates,
                COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'RECRUITER') AS recruiters
            FROM accounts a
            JOIN account_roles ar ON ar.account_id = a.account_id
            JOIN roles r ON r.role_id = ar.role_id
            WHERE a.created_at BETWEEN :start_dt AND :end_dt
              AND r.role_name IN ('CANDIDATE', 'RECRUITER')
            GROUP BY reg_date
            ORDER BY reg_date ASC
        """),
        {"start_dt": start_dt, "end_dt": end_dt},
    ).mappings().all()

    resumes_uploaded = db.execute(
        text("SELECT COUNT(*) FROM resumes WHERE created_at BETWEEN :start_dt AND :end_dt"),
        {"start_dt": start_dt, "end_dt": end_dt},
    ).scalar() or 0

    new_job_posts = db.execute(
        text("SELECT COUNT(*) FROM job_posts WHERE created_at BETWEEN :start_dt AND :end_dt"),
        {"start_dt": start_dt, "end_dt": end_dt},
    ).scalar() or 0

    # 7. Skill Gaps (Top 5)
    skill_gap_rows = db.execute(
        text("""
            WITH mandatory_counts AS (
                SELECT js.skill_id, s.skill_name, COUNT(DISTINCT js.job_post_id) AS mandatory_jobs_count
                FROM job_skills js
                JOIN skills s ON s.skill_id = js.skill_id
                WHERE js.requirement_type = 'MANDATORY'
                GROUP BY js.skill_id, s.skill_name
            ),
            pair_stats AS (
                SELECT
                    js.skill_id,
                    COUNT(*) AS required_pairs,
                    COUNT(*) FILTER (
                        WHERE mr.missing_skills IS NOT NULL
                          AND EXISTS (
                              SELECT 1
                              FROM jsonb_array_elements(mr.missing_skills) elem
                              WHERE (elem->>'skill_id')::INT = js.skill_id
                          )
                    ) AS missing_pairs
                FROM matched_results mr
                JOIN job_skills js ON js.job_post_id = mr.job_post_id
                WHERE mr.created_at BETWEEN :start_dt AND :end_dt
                  AND js.requirement_type = 'MANDATORY'
                GROUP BY js.skill_id
            )
            SELECT
                mc.skill_id,
                mc.skill_name,
                mc.mandatory_jobs_count,
                COALESCE(ROUND(ps.missing_pairs * 100.0 / NULLIF(ps.required_pairs, 0), 1), 0.0) AS missing_rate_pct
            FROM mandatory_counts mc
            LEFT JOIN pair_stats ps ON ps.skill_id = mc.skill_id
            ORDER BY mc.mandatory_jobs_count DESC
            LIMIT 5
        """),
        {"start_dt": start_dt, "end_dt": end_dt},
    ).mappings().all()

    # 8. Anomalous Logins 24h
    anomalous_rows = db.execute(
        text("""
            SELECT
                ip_address,
                COUNT(*) AS failed_attempts,
                MAX(created_at) AS last_attempt_at
            FROM auth_logs
            WHERE event_type = 'LOGIN_FAILED'
              AND created_at >= NOW() - INTERVAL '24 hours'
            GROUP BY ip_address
            HAVING COUNT(*) >= 5
            ORDER BY failed_attempts DESC
            LIMIT 5
        """)
    ).mappings().all()

    return {
        "summary": {
            "sla_alert": {
                "overdue_pending_jobs": int(pending_row["overdue_24h"] or 0),
                "sla_threshold_hours": sla_hours,
            },
            "kpis": {
                "pending_jobs": {
                    "total": int(pending_row["total"] or 0),
                    "overdue_24h": int(pending_row["overdue_24h"] or 0),
                },
                "users": {
                    "total_active_accounts": int(users_row["total_active_accounts"] or 0),
                    "candidates_count": int(users_row["candidates_count"] or 0),
                    "recruiters_count": int(users_row["recruiters_count"] or 0),
                },
                "cv_analysis_30d": {
                    "total_analyses": int(analysis_row["total_analyses"] or 0),
                    "total_matched_pairs": total_pairs,
                    "avg_overall_score": float(match_row["avg_score"] or 0.0),
                },
                "system_health_24h": {
                    "avg_matching_latency_ms": int(latency_ms or 0),
                    "critical_errors_count": int(incident_summary_row["critical"] or 0),
                },
            },
            "priority_queue": {
                "total": int(pending_row["total"] or 0),
                "overdue_count": int(pending_row["overdue_24h"] or 0),
                "items": priority_items,
            },
            "matching_quality": {
                "total_pairs": total_pairs,
                "avg_score": float(match_row["avg_score"] or 0.0),
                "distribution": distribution,
            },
            "account_growth": {
                "total_new_candidates": sum(int(r["candidates"]) for r in growth_rows),
                "total_new_recruiters": sum(int(r["recruiters"]) for r in growth_rows),
                "period_resumes_uploaded": int(resumes_uploaded),
                "period_new_job_posts": int(new_job_posts),
                "series": [
                    {
                        "date": r["reg_date"].isoformat(),
                        "candidates": int(r["candidates"]),
                        "recruiters": int(r["recruiters"]),
                    }
                    for r in growth_rows
                ],
            },
            "skill_gaps": [
                {
                    "skill_id": r["skill_id"],
                    "skill_name": r["skill_name"],
                    "mandatory_jobs_count": int(r["mandatory_jobs_count"]),
                    "missing_rate_pct": float(r["missing_rate_pct"]),
                }
                for r in skill_gap_rows
            ],
            "anomalous_logins_24h": [
                {
                    "ip_address": r["ip_address"],
                    "failed_attempts": int(r["failed_attempts"]),
                    "last_attempt_at": r["last_attempt_at"].isoformat(),
                }
                for r in anomalous_rows
            ],
            "recent_incidents_24h": {
                "summary": {
                    "critical": int(incident_summary_row["critical"] or 0),
                    "error": int(incident_summary_row["error"] or 0),
                    "warning": int(incident_summary_row["warning"] or 0),
                },
                "items": [
                    {
                        "error_id": r["error_id"],
                        "time": r["time"],
                        "service_name": r["service_name"],
                        "error_code": r["error_code"],
                        "severity": r["severity"],
                        "created_at": r["created_at"].isoformat(),
                    }
                    for r in recent_incidents
                ],
            },
        }
    }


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
    """Thống kê Tăng trưởng: KPI người dùng & doanh nghiệp, biểu đồ tăng trưởng, tỷ lệ vai trò, trạng thái tài khoản, doanh nghiệp dẫn đầu và sản lượng theo tuần."""
    start_dt, end_dt = _resolve_date_range(start_date, end_date)
    trunc_unit = {"day": "day", "week": "week", "month": "month"}[granularity]

    # 1. KPIs & Role distribution
    role_row = db.execute(
        text("""
            SELECT
                COUNT(DISTINCT a.account_id) AS total_users,
                COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'CANDIDATE') AS candidates,
                COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'RECRUITER') AS recruiters,
                COUNT(DISTINCT a.account_id) FILTER (WHERE a.created_at BETWEEN :start_dt AND :end_dt) AS new_accounts
            FROM accounts a
            JOIN account_roles ar ON ar.account_id = a.account_id
            JOIN roles r ON r.role_id = ar.role_id
            WHERE r.role_name IN ('CANDIDATE', 'RECRUITER')
        """),
        {"start_dt": start_dt, "end_dt": end_dt},
    ).mappings().one()

    company_row = db.execute(
        text("""
            SELECT
                COUNT(*) AS total_companies,
                COUNT(*) FILTER (WHERE verification_status = 'VERIFIED') AS verified_companies
            FROM companies
        """)
    ).mappings().one()

    total_users = int(role_row["total_users"] or 0)
    cand_count = int(role_row["candidates"] or 0)
    rec_count = int(role_row["recruiters"] or 0)

    # 2. Growth series
    series_rows = db.execute(
        text(f"""
            SELECT
                DATE_TRUNC('{trunc_unit}', a.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE AS period_start,
                COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'CANDIDATE') AS candidates,
                COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'RECRUITER') AS recruiters
            FROM accounts a
            JOIN account_roles ar ON ar.account_id = a.account_id
            JOIN roles r ON r.role_id = ar.role_id
            WHERE a.created_at BETWEEN :start_dt AND :end_dt
              AND r.role_name IN ('CANDIDATE', 'RECRUITER')
            GROUP BY period_start
            ORDER BY period_start ASC
        """),
        {"start_dt": start_dt, "end_dt": end_dt},
    ).mappings().all()

    resumes_uploaded = db.execute(
        text("SELECT COUNT(*) FROM resumes WHERE created_at BETWEEN :start_dt AND :end_dt"),
        {"start_dt": start_dt, "end_dt": end_dt},
    ).scalar() or 0

    new_job_posts = db.execute(
        text("SELECT COUNT(*) FROM job_posts WHERE created_at BETWEEN :start_dt AND :end_dt"),
        {"start_dt": start_dt, "end_dt": end_dt},
    ).scalar() or 0

    # 3. Account statuses
    status_rows = db.execute(
        text("""
            SELECT a.status, COUNT(DISTINCT a.account_id) AS cnt
            FROM accounts a
            JOIN account_roles ar ON ar.account_id = a.account_id
            JOIN roles r ON r.role_id = ar.role_id
            WHERE r.role_name IN ('CANDIDATE', 'RECRUITER')
            GROUP BY a.status
        """)
    ).mappings().all()

    # 4. Top companies in 30d
    order_col = "new_job_posts_count" if company_sort_by == "job_posts" else "applications_count"
    top_company_rows = db.execute(
        text(f"""
            SELECT
                c.company_id,
                c.name AS company_name,
                COUNT(DISTINCT jp.job_post_id) AS new_job_posts_count,
                COUNT(DISTINCT ja.application_id) AS applications_count
            FROM companies c
            LEFT JOIN job_posts jp
                ON jp.company_id = c.company_id
               AND jp.created_at BETWEEN :start_dt AND :end_dt
            LEFT JOIN job_applications ja
                ON ja.job_post_id = jp.job_post_id
               AND ja.applied_at BETWEEN :start_dt AND :end_dt
            GROUP BY c.company_id, c.name
            ORDER BY {order_col} DESC
            LIMIT :limit
        """),
        {"start_dt": start_dt, "end_dt": end_dt, "limit": top_companies_limit},
    ).mappings().all()

    # 5. Weekly production
    weekly_rows = db.execute(
        text("""
            WITH weeks AS (
                SELECT generate_series(
                    DATE_TRUNC('week', :start_dt AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE,
                    DATE_TRUNC('week', :end_dt AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE,
                    INTERVAL '1 week'
                )::DATE AS week_start
            )
            SELECT
                w.week_start,
                TO_CHAR(w.week_start, 'DD/MM') AS label,
                (
                    SELECT COUNT(DISTINCT a.account_id)
                    FROM accounts a
                    JOIN account_roles ar ON ar.account_id = a.account_id
                    JOIN roles r ON r.role_id = ar.role_id
                    WHERE r.role_name = 'CANDIDATE'
                      AND DATE_TRUNC('week', a.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE = w.week_start
                ) AS new_candidates,
                (
                    SELECT COUNT(DISTINCT a.account_id)
                    FROM accounts a
                    JOIN account_roles ar ON ar.account_id = a.account_id
                    JOIN roles r ON r.role_id = ar.role_id
                    WHERE r.role_name = 'RECRUITER'
                      AND DATE_TRUNC('week', a.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE = w.week_start
                ) AS new_recruiters,
                (
                    SELECT COUNT(*) FROM resumes res
                    WHERE DATE_TRUNC('week', res.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE = w.week_start
                ) AS resumes_uploaded,
                (
                    SELECT COUNT(*) FROM job_posts jp
                    WHERE DATE_TRUNC('week', jp.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE = w.week_start
                ) AS new_job_posts
            FROM weeks w
            ORDER BY w.week_start ASC
        """),
        {"start_dt": start_dt, "end_dt": end_dt},
    ).mappings().all()

    return {
        "summary": {
            "kpis": {
                "total_users": total_users,
                "new_accounts": int(role_row["new_accounts"] or 0),
                "total_companies": int(company_row["total_companies"] or 0),
                "verified_companies": int(company_row["verified_companies"] or 0),
            },
            "account_growth": {
                "granularity": granularity,
                "total_new_candidates": sum(int(r["candidates"]) for r in series_rows),
                "total_new_recruiters": sum(int(r["recruiters"]) for r in series_rows),
                "period_resumes_uploaded": int(resumes_uploaded),
                "period_new_job_posts": int(new_job_posts),
                "series": [
                    {
                        "period_label": r["period_start"].strftime("%d/%m"),
                        "period_start": r["period_start"].isoformat(),
                        "candidates": int(r["candidates"]),
                        "recruiters": int(r["recruiters"]),
                    }
                    for r in series_rows
                ],
            },
            "role_distribution": {
                "total_accounts": total_users,
                "candidate": {
                    "count": cand_count,
                    "percentage": round(cand_count * 100.0 / total_users, 1) if total_users else 0.0,
                },
                "recruiter": {
                    "count": rec_count,
                    "percentage": round(rec_count * 100.0 / total_users, 1) if total_users else 0.0,
                },
            },
            "account_statuses": {
                "total_accounts": total_users,
                "items": [
                    {
                        "status": r["status"],
                        "count": int(r["cnt"]),
                        "percentage": round(int(r["cnt"]) * 100.0 / total_users, 1) if total_users else 0.0,
                    }
                    for r in status_rows
                ],
            },
            "top_companies_30d": {
                "sort_by": company_sort_by,
                "items": [
                    {
                        "rank": idx + 1,
                        "company_id": str(r["company_id"]),
                        "company_name": r["company_name"],
                        "new_job_posts_count": int(r["new_job_posts_count"]),
                        "applications_count": int(r["applications_count"]),
                    }
                    for idx, r in enumerate(top_company_rows)
                ],
            },
            "weekly_production": {
                "weeks": [
                    {
                        "week_start": r["week_start"].isoformat(),
                        "label": r["label"],
                        "new_candidates": int(r["new_candidates"]),
                        "new_recruiters": int(r["new_recruiters"]),
                        "resumes_uploaded": int(r["resumes_uploaded"]),
                        "new_job_posts": int(r["new_job_posts"]),
                    }
                    for r in weekly_rows
                ],
                "totals_30d": {
                    "new_candidates": sum(int(r["new_candidates"]) for r in weekly_rows),
                    "new_recruiters": sum(int(r["new_recruiters"]) for r in weekly_rows),
                    "resumes_uploaded": sum(int(r["resumes_uploaded"]) for r in weekly_rows),
                    "new_job_posts": sum(int(r["new_job_posts"]) for r in weekly_rows),
                },
            },
        }
    }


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
    """Thống kê AI & Matching: KPI phân tích CV, phân phối chất lượng ghép cặp, 3 điểm thành phần và phân tích khoảng trống kỹ năng."""
    start_dt, end_dt = _resolve_date_range(start_date, end_date)

    total_analyses = db.execute(
        text("SELECT COUNT(*) FROM cv_analyses WHERE created_at BETWEEN :start_dt AND :end_dt"),
        {"start_dt": start_dt, "end_dt": end_dt},
    ).scalar() or 0

    total_resumes = db.execute(
        text("SELECT COUNT(*) FROM resumes WHERE created_at BETWEEN :start_dt AND :end_dt"),
        {"start_dt": start_dt, "end_dt": end_dt},
    ).scalar() or 0

    score_row = db.execute(
        text("""
            SELECT
                COUNT(*) AS total_pairs,
                COALESCE(ROUND(AVG(overall_score), 1), 0.0) AS avg_overall_score,
                COALESCE(ROUND(AVG(skill_score), 1), 0.0) AS avg_skill_score,
                COALESCE(ROUND(AVG(experience_score), 1), 0.0) AS avg_experience_score,
                COALESCE(ROUND(AVG(education_score), 1), 0.0) AS avg_education_score,
                COUNT(*) FILTER (WHERE overall_score < 50) AS below_50,
                COUNT(*) FILTER (WHERE overall_score >= 50 AND overall_score < 70) AS from_50_to_70,
                COUNT(*) FILTER (WHERE overall_score >= 70 AND overall_score <= 85) AS from_70_to_85,
                COUNT(*) FILTER (WHERE overall_score > 85) AS above_85
            FROM matched_results
            WHERE created_at BETWEEN :start_dt AND :end_dt
        """),
        {"start_dt": start_dt, "end_dt": end_dt},
    ).mappings().one()

    total_pairs = int(score_row["total_pairs"] or 0)
    distribution = [
        {
            "bucket": "BELOW_50",
            "label": "< 50 - Kém",
            "count": int(score_row["below_50"] or 0),
            "percentage": round((score_row["below_50"] or 0) * 100.0 / total_pairs, 1) if total_pairs else 0.0,
        },
        {
            "bucket": "FROM_50_TO_70",
            "label": "50 - 70 - Trung bình",
            "count": int(score_row["from_50_to_70"] or 0),
            "percentage": round((score_row["from_50_to_70"] or 0) * 100.0 / total_pairs, 1) if total_pairs else 0.0,
        },
        {
            "bucket": "FROM_70_TO_85",
            "label": "70 - 85 - Khá",
            "count": int(score_row["from_70_to_85"] or 0),
            "percentage": round((score_row["from_70_to_85"] or 0) * 100.0 / total_pairs, 1) if total_pairs else 0.0,
        },
        {
            "bucket": "ABOVE_85",
            "label": "> 85 - Rất phù hợp",
            "count": int(score_row["above_85"] or 0),
            "percentage": round((score_row["above_85"] or 0) * 100.0 / total_pairs, 1) if total_pairs else 0.0,
        },
    ]

    req_filter = "" if requirement_type == "ALL" else "AND js.requirement_type = :req_type"
    domain_filter = "AND jd.domain_id = :domain_id" if domain_id is not None else ""
    params = {
        "start_dt": start_dt,
        "end_dt": end_dt,
        "req_type": requirement_type,
        "domain_id": domain_id,
        "limit": top_skills_limit,
    }

    domain_gap_rows = db.execute(
        text(f"""
            SELECT
                s.skill_id,
                s.skill_name,
                d.domain_id,
                COALESCE(d.domain_name, 'Khác') AS domain_name,
                COUNT(DISTINCT js.job_post_id) AS mandatory_jobs_count,
                COUNT(mr.match_id) AS required_pairs_count,
                COUNT(mr.match_id) FILTER (
                    WHERE mr.missing_skills IS NOT NULL
                      AND EXISTS (
                          SELECT 1
                          FROM jsonb_array_elements(mr.missing_skills) elem
                          WHERE (elem->>'skill_id')::INT = s.skill_id
                      )
                ) AS missing_pairs_count
            FROM job_skills js
            JOIN skills s ON s.skill_id = js.skill_id
            LEFT JOIN job_domains jd ON jd.job_post_id = js.job_post_id
            LEFT JOIN domains d ON d.domain_id = jd.domain_id
            LEFT JOIN matched_results mr
                ON mr.job_post_id = js.job_post_id
               AND mr.created_at BETWEEN :start_dt AND :end_dt
            WHERE 1=1
              {req_filter}
              {domain_filter}
            GROUP BY s.skill_id, s.skill_name, d.domain_id, d.domain_name
            ORDER BY missing_pairs_count DESC, mandatory_jobs_count DESC
            LIMIT :limit
        """),
        params,
    ).mappings().all()

    skill_gaps_by_domain = [
        {
            "skill_id": r["skill_id"],
            "skill_name": r["skill_name"],
            "domain_id": r["domain_id"],
            "domain_name": r["domain_name"],
            "mandatory_jobs_count": int(r["mandatory_jobs_count"] or 0),
            "required_pairs_count": int(r["required_pairs_count"] or 0),
            "missing_pairs_count": int(r["missing_pairs_count"] or 0),
            "missing_rate_pct": round((r["missing_pairs_count"] or 0) * 100.0 / r["required_pairs_count"], 1)
            if (r["required_pairs_count"] or 0) > 0
            else 0.0,
        }
        for r in domain_gap_rows
    ]

    return {
        "summary": {
            "kpis": {
                "total_cv_analyses": int(total_analyses),
                "total_matched_pairs": total_pairs,
                "avg_overall_score": float(score_row["avg_overall_score"] or 0.0),
                "total_resumes_uploaded": int(total_resumes),
            },
            "matching_quality": {
                "total_pairs": total_pairs,
                "avg_score": float(score_row["avg_overall_score"] or 0.0),
                "distribution": distribution,
            },
            "score_components": {
                "total_pairs": total_pairs,
                "avg_skill_score": float(score_row["avg_skill_score"] or 0.0),
                "avg_experience_score": float(score_row["avg_experience_score"] or 0.0),
                "avg_education_score": float(score_row["avg_education_score"] or 0.0),
            },
            "skill_gaps": [
                {
                    "skill_id": item["skill_id"],
                    "skill_name": item["skill_name"],
                    "mandatory_jobs_count": item["mandatory_jobs_count"],
                    "missing_rate_pct": item["missing_rate_pct"],
                }
                for item in skill_gaps_by_domain
            ],
            "top_missing_skills": [
                {
                    "rank": idx + 1,
                    "skill_id": item["skill_id"],
                    "skill_name": item["skill_name"],
                    "domain_name": item["domain_name"],
                    "missing_pairs_count": item["missing_pairs_count"],
                }
                for idx, item in enumerate(skill_gaps_by_domain)
            ],
            "skill_gaps_by_domain": skill_gaps_by_domain,
        }
    }


@router.get(
    "/admin/candidate-behavior",
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_candidate_behavior_statistics(
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    search_window_days: int = Query(default=30),
    top_keywords_limit: int = Query(default=5, ge=1, le=20),
    db: Session = Depends(get_db),
):
    """Thống kê hành vi ứng viên: KPI tương tác, phễu từ tìm kiếm đến ứng tuyển, tỷ lệ đọc gợi ý tự động và xu hướng tìm kiếm."""
    start_dt, end_dt = _resolve_date_range(start_date, end_date)
    search_start_dt = datetime.utcnow() - timedelta(days=search_window_days)

    total_events = db.execute(
        text("SELECT COUNT(*) FROM activity_logs WHERE created_at BETWEEN :start_dt AND :end_dt"),
        {"start_dt": start_dt, "end_dt": end_dt},
    ).scalar() or 0

    total_searches = db.execute(
        text("SELECT COUNT(*) FROM search_history WHERE created_at BETWEEN :start_dt AND :end_dt"),
        {"start_dt": start_dt, "end_dt": end_dt},
    ).scalar() or 0

    # Funnel
    funnel_row = db.execute(
        text("""
            SELECT
                COUNT(DISTINCT s.account_id) FILTER (WHERE al.action_type = 'SEARCH_JOB') AS step1_search,
                COUNT(DISTINCT s.account_id) FILTER (WHERE al.action_type = 'VIEW_JOB') AS step2_view,
                COUNT(DISTINCT s.account_id) FILTER (WHERE al.action_type IN ('UPLOAD_RESUME', 'ANALYZE_CV')) AS step3_cv,
                COUNT(DISTINCT s.account_id) FILTER (WHERE al.action_type = 'SAVE_JOB') AS step4_save,
                COUNT(DISTINCT s.account_id) FILTER (WHERE al.action_type = 'APPLY_JOB') AS step5_apply
            FROM activity_logs al
            JOIN sessions s ON s.session_id = al.sessions_id
            WHERE al.created_at BETWEEN :start_dt AND :end_dt
              AND s.account_id IS NOT NULL
        """),
        {"start_dt": start_dt, "end_dt": end_dt},
    ).mappings().one()

    s1 = int(funnel_row["step1_search"] or 0)
    s2 = int(funnel_row["step2_view"] or 0)
    s3 = int(funnel_row["step3_cv"] or 0)
    s4 = int(funnel_row["step4_save"] or 0)
    s5 = int(funnel_row["step5_apply"] or 0)

    conversion_funnel = [
        {"step": 1, "code": "SEARCH_JOB", "label": "01 Tìm việc", "candidates_count": s1, "conversion_from_prev_pct": 100.0 if s1 else 0.0},
        {"step": 2, "code": "VIEW_JOB", "label": "02 Xem chi tiết công việc", "candidates_count": s2, "conversion_from_prev_pct": round(s2 * 100.0 / s1, 1) if s1 else 0.0},
        {"step": 3, "code": "UPLOAD_AND_ANALYZE_CV", "label": "03 Tải CV và phân tích", "candidates_count": s3, "conversion_from_prev_pct": round(s3 * 100.0 / s2, 1) if s2 else 0.0},
        {"step": 4, "code": "SAVE_JOB", "label": "04 Lưu tin tuyển dụng", "candidates_count": s4, "conversion_from_prev_pct": round(s4 * 100.0 / s3, 1) if s3 else 0.0},
        {"step": 5, "code": "APPLY_JOB", "label": "05 Nộp đơn ứng tuyển", "candidates_count": s5, "conversion_from_prev_pct": round(s5 * 100.0 / s4, 1) if s4 else 0.0},
    ]

    # Auto recommendations
    notif_row = db.execute(
        text("""
            SELECT
                COUNT(*) AS total_sent,
                COUNT(*) FILTER (WHERE is_read = TRUE) AS read_count,
                COUNT(*) FILTER (WHERE is_read = FALSE) AS unread_count
            FROM job_notifications
            WHERE created_at BETWEEN :start_dt AND :end_dt
        """),
        {"start_dt": start_dt, "end_dt": end_dt},
    ).mappings().one()

    total_sent = int(notif_row["total_sent"] or 0)
    read_count = int(notif_row["read_count"] or 0)
    unread_count = int(notif_row["unread_count"] or 0)
    read_rate = round(read_count * 100.0 / total_sent, 1) if total_sent else 0.0

    # Search insights
    win_searches = db.execute(
        text("SELECT COUNT(*) FROM search_history WHERE created_at >= :search_start_dt"),
        {"search_start_dt": search_start_dt},
    ).scalar() or 0

    kw_rows = db.execute(
        text("""
            SELECT TRIM(keyword) AS keyword, COUNT(*) AS search_count
            FROM search_history
            WHERE created_at >= :search_start_dt
              AND keyword IS NOT NULL AND TRIM(keyword) <> ''
            GROUP BY TRIM(keyword)
            ORDER BY search_count DESC
            LIMIT :limit
        """),
        {"search_start_dt": search_start_dt, "limit": top_keywords_limit},
    ).mappings().all()

    city_rows = db.execute(
        text("""
            SELECT COALESCE(NULLIF(TRIM(city), ''), 'Khác') AS city, COUNT(*) AS search_count
            FROM search_history
            WHERE created_at >= :search_start_dt
            GROUP BY 1
            ORDER BY search_count DESC
            LIMIT 5
        """),
        {"search_start_dt": search_start_dt},
    ).mappings().all()

    domain_rows = db.execute(
        text("""
            SELECT
                sh.domain_id,
                COALESCE(d.domain_name, 'Khác') AS domain_name,
                COUNT(*) AS search_count
            FROM search_history sh
            LEFT JOIN domains d ON d.domain_id = sh.domain_id
            WHERE sh.created_at >= :search_start_dt
            GROUP BY sh.domain_id, d.domain_name
            ORDER BY search_count DESC
            LIMIT 5
        """),
        {"search_start_dt": search_start_dt},
    ).mappings().all()

    sal_row = db.execute(
        text("""
            SELECT
                COUNT(*) FILTER (WHERE min_salary IS NOT NULL AND min_salary < 10000000) AS under_10m,
                COUNT(*) FILTER (WHERE min_salary >= 10000000 AND min_salary < 20000000) AS from_10m_to_20m,
                COUNT(*) FILTER (WHERE min_salary >= 20000000 AND min_salary < 30000000) AS from_20m_to_30m,
                COUNT(*) FILTER (WHERE min_salary >= 30000000) AS above_30m,
                COUNT(*) FILTER (WHERE min_salary IS NOT NULL) AS total_with_salary
            FROM search_history
            WHERE created_at >= :search_start_dt
        """),
        {"search_start_dt": search_start_dt},
    ).mappings().one()

    tot_sal = int(sal_row["total_with_salary"] or 0)
    min_salary_distribution = [
        {"bucket": "UNDER_10M", "label": "Dưới 10 triệu", "search_count": int(sal_row["under_10m"] or 0), "percentage": round((sal_row["under_10m"] or 0) * 100.0 / tot_sal, 1) if tot_sal else 0.0},
        {"bucket": "FROM_10M_TO_20M", "label": "10 đến dưới 20 triệu", "search_count": int(sal_row["from_10m_to_20m"] or 0), "percentage": round((sal_row["from_10m_to_20m"] or 0) * 100.0 / tot_sal, 1) if tot_sal else 0.0},
        {"bucket": "FROM_20M_TO_30M", "label": "20 đến dưới 30 triệu", "search_count": int(sal_row["from_20m_to_30m"] or 0), "percentage": round((sal_row["from_20m_to_30m"] or 0) * 100.0 / tot_sal, 1) if tot_sal else 0.0},
        {"bucket": "ABOVE_30M", "label": "Từ 30 triệu", "search_count": int(sal_row["above_30m"] or 0), "percentage": round((sal_row["above_30m"] or 0) * 100.0 / tot_sal, 1) if tot_sal else 0.0},
    ]

    return {
        "summary": {
            "kpis": {
                "total_activity_events": int(total_events),
                "total_searches": int(total_searches),
                "search_to_apply_rate_pct": round(s5 * 100.0 / s1, 1) if s1 else 0.0,
                "notification_read_rate_pct": read_rate,
            },
            "conversion_funnel": conversion_funnel,
            "auto_recommendations": {
                "total_sent": total_sent,
                "read_rate_pct": read_rate,
                "read_count": read_count,
                "unread_count": unread_count,
            },
            "search_insights": {
                "window_days": search_window_days,
                "total_searches_in_window": int(win_searches),
                "top_keywords": [{"keyword": r["keyword"], "search_count": int(r["search_count"])} for r in kw_rows],
                "top_cities": [
                    {
                        "city": r["city"],
                        "search_count": int(r["search_count"]),
                        "percentage": round(int(r["search_count"]) * 100.0 / win_searches, 1) if win_searches else 0.0,
                    }
                    for r in city_rows
                ],
                "top_domains": [
                    {
                        "domain_id": r["domain_id"],
                        "domain_name": r["domain_name"],
                        "search_count": int(r["search_count"]),
                        "percentage": round(int(r["search_count"]) * 100.0 / win_searches, 1) if win_searches else 0.0,
                    }
                    for r in domain_rows
                ],
                "min_salary_distribution": min_salary_distribution,
            },
        }
    }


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
    read_filter = "WHERE jn.is_read = :is_read" if is_read is not None else ""
    total = db.execute(
        text(f"SELECT COUNT(*) FROM job_notifications jn {read_filter}"),
        {"is_read": is_read},
    ).scalar() or 0

    rows = db.execute(
        text(f"""
            SELECT
                jn.notification_id,
                jn.candidate_id,
                cp.full_name AS candidate_name,
                jn.job_post_id,
                jp.title AS job_title,
                jn.title,
                jn.content,
                jn.is_read,
                jn.read_at,
                jn.created_at
            FROM job_notifications jn
            JOIN candidate_profiles cp ON cp.candidate_id = jn.candidate_id
            JOIN job_posts jp ON jp.job_post_id = jn.job_post_id
            {read_filter}
            ORDER BY jn.created_at DESC
            LIMIT :limit OFFSET :offset
        """),
        {"is_read": is_read, "limit": limit, "offset": offset},
    ).mappings().all()

    return {
        "total": int(total),
        "items": [dict(r) for r in rows],
    }


# ==============================================================================
# Sub-endpoints tương tác trực tiếp với Database
# ==============================================================================


@router.get(
    "/admin/priority-queue/{job_post_id}/quick-view",
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_quick_view_job_post(job_post_id: UUID, db: Session = Depends(get_db)):
    """Xem nhanh chi tiết nội dung JD, thông tin công ty, kỹ năng và chứng chỉ yêu cầu trước khi duyệt."""
    job = db.execute(
        text("""
            SELECT
                jp.job_post_id,
                jp.title,
                jp.position,
                jp.job_description,
                jp.requirements,
                jp.benefits,
                jp.job_type,
                jp.workplace_type,
                jp.salary_min,
                jp.salary_max,
                jp.is_salary_negotiable,
                jp.experience_years_min,
                jp.required_education,
                jp.approval_status,
                jp.rejection_reason,
                jp.deadline,
                jp.created_at,
                c.company_id,
                c.name AS company_name,
                c.tax_code,
                c.website,
                c.logo_url,
                c.industry,
                c.verification_status,
                rp.recruiter_id,
                rp.full_name AS recruiter_name,
                rp.job_title AS recruiter_job_title,
                rp.work_email AS recruiter_email,
                a.street_address,
                a.ward,
                a.city,
                a.country
            FROM job_posts jp
            JOIN companies c ON c.company_id = jp.company_id
            JOIN recruiter_profiles rp ON rp.recruiter_id = jp.recruiter_id
            LEFT JOIN addresses a ON a.address_id = jp.address_id
            WHERE jp.job_post_id = :job_post_id
        """),
        {"job_post_id": str(job_post_id)},
    ).mappings().first()

    if not job:
        raise HTTPException(status_code=404, detail="Không tìm thấy bài đăng tuyển dụng.")

    skills = db.execute(
        text("""
            SELECT s.skill_id, s.skill_name, s.category, js.requirement_type, js.min_years_experience
            FROM job_skills js
            JOIN skills s ON s.skill_id = js.skill_id
            WHERE js.job_post_id = :job_post_id
        """),
        {"job_post_id": str(job_post_id)},
    ).mappings().all()

    certificates = db.execute(
        text("""
            SELECT c.certificate_id, c.certificate_name, c.issuer, c.score, jc.is_mandatory
            FROM job_certificates jc
            JOIN certificates c ON c.certificate_id = jc.certificate_id
            WHERE jc.job_post_id = :job_post_id
        """),
        {"job_post_id": str(job_post_id)},
    ).mappings().all()

    domains = db.execute(
        text("""
            SELECT d.domain_id, d.domain_name
            FROM job_domains jd
            JOIN domains d ON d.domain_id = jd.domain_id
            WHERE jd.job_post_id = :job_post_id
        """),
        {"job_post_id": str(job_post_id)},
    ).mappings().all()

    return {
        "job_post_id": str(job_post_id),
        "detail": {
            **dict(job),
            "skills": [dict(s) for s in skills],
            "certificates": [dict(c) for c in certificates],
            "domains": [dict(d) for d in domains],
        },
    }


@router.patch(
    "/admin/priority-queue/{job_post_id}/approve",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_approve_job_post(job_post_id: UUID, db: Session = Depends(get_db)):
    """Phê duyệt tin tuyển dụng (APPROVED) và gửi thông báo vào other_notifications."""
    row = db.execute(
        text("""
            UPDATE job_posts jp
            SET approval_status = 'APPROVED',
                approved_at = NOW(),
                rejection_reason = NULL
            FROM recruiter_profiles rp
            WHERE jp.job_post_id = :job_post_id
              AND jp.recruiter_id = rp.recruiter_id
            RETURNING jp.job_post_id, jp.title, rp.account_id AS recruiter_account_id
        """),
        {"job_post_id": str(job_post_id)},
    ).mappings().first()

    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy bài đăng tuyển dụng.")

    db.execute(
        text("""
            INSERT INTO other_notifications (account_id, notification_type, title, message)
            VALUES (:account_id, 'JOB_APPROVAL_STATUS', :title, :message)
        """),
        {
            "account_id": str(row["recruiter_account_id"]),
            "title": "Tin tuyển dụng đã được phê duyệt",
            "message": f"Bài đăng '{row['title']}' đã được Admin phê duyệt và hiển thị công khai.",
        },
    )
    db.commit()

    return {
        "job_post_id": str(job_post_id),
        "approval_status": "APPROVED",
        "message": "Đã phê duyệt bài đăng tuyển dụng thành công.",
    }


@router.patch(
    "/admin/priority-queue/{job_post_id}/reject",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_reject_job_post(
    job_post_id: UUID,
    rejection_reason: str = Body(..., embed=True, min_length=5, max_length=1000, description="Lý do từ chối duyệt tin"),
    db: Session = Depends(get_db),
):
    """Từ chối tin tuyển dụng (REJECTED) kèm lý do và gửi thông báo cho Recruiter."""
    row = db.execute(
        text("""
            UPDATE job_posts jp
            SET approval_status = 'REJECTED',
                rejection_reason = :rejection_reason
            FROM recruiter_profiles rp
            WHERE jp.job_post_id = :job_post_id
              AND jp.recruiter_id = rp.recruiter_id
            RETURNING jp.job_post_id, jp.title, rp.account_id AS recruiter_account_id
        """),
        {"job_post_id": str(job_post_id), "rejection_reason": rejection_reason},
    ).mappings().first()

    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy bài đăng tuyển dụng.")

    db.execute(
        text("""
            INSERT INTO other_notifications (account_id, notification_type, title, message)
            VALUES (:account_id, 'JOB_APPROVAL_STATUS', :title, :message)
        """),
        {
            "account_id": str(row["recruiter_account_id"]),
            "title": "Tin tuyển dụng bị từ chối duyệt",
            "message": f"Bài đăng '{row['title']}' bị từ chối với lý do: {rejection_reason}",
        },
    )
    db.commit()

    return {
        "job_post_id": str(job_post_id),
        "approval_status": "REJECTED",
        "rejection_reason": rejection_reason,
        "message": "Đã từ chối bài đăng tuyển dụng.",
    }


@router.get(
    "/admin/security",
    response_model=AdminSecurityOverviewResponse,
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_security_overview(db: Session = Depends(get_db)):
    """Thống kê an ninh, phiên đăng nhập, IP bất thường và nhật ký sự cố hệ thống."""
    active_sessions = db.execute(
        text("SELECT COUNT(*) FROM sessions WHERE is_revoked = FALSE AND expires_at > NOW()")
    ).scalar() or 0

    auth_row = db.execute(
        text("""
            SELECT
                COUNT(*) FILTER (WHERE event_type = 'LOGIN_SUCCESS') AS ok_cnt,
                COUNT(*) FILTER (WHERE event_type = 'LOGIN_FAILED') AS fail_cnt,
                COUNT(*) FILTER (WHERE event_type = 'ACCOUNT_LOCKED') AS lock_cnt
            FROM auth_logs
            WHERE created_at >= NOW() - INTERVAL '30 days'
        """)
    ).mappings().one()
    ok_cnt = int(auth_row["ok_cnt"] or 0)
    fail_cnt = int(auth_row["fail_cnt"] or 0)
    lock_cnt = int(auth_row["lock_cnt"] or 0)
    total_auth = ok_cnt + fail_cnt + lock_cnt
    success_rate = round(ok_cnt * 100.0 / total_auth, 1) if total_auth else 100.0

    lat_row = db.execute(
        text("""
            SELECT
                COALESCE(ROUND(AVG(execution_time_ms)), 0) AS avg_ms,
                COALESCE(ROUND(PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY execution_time_ms)), 0) AS p95_ms
            FROM cv_analyses
            WHERE created_at >= NOW() - INTERVAL '30 days'
              AND execution_time_ms IS NOT NULL
        """)
    ).mappings().one()

    ip_rows = db.execute(
        text("""
            SELECT
                ip_address,
                COUNT(*) AS failed_attempts,
                MAX(created_at) AS last_attempt_at
            FROM auth_logs
            WHERE event_type = 'LOGIN_FAILED'
              AND created_at >= NOW() - INTERVAL '24 hours'
            GROUP BY ip_address
            HAVING COUNT(*) >= 3
            ORDER BY failed_attempts DESC
            LIMIT 10
        """)
    ).mappings().all()

    service_rows = db.execute(
        text("""
            SELECT
                service_name,
                COUNT(*) FILTER (WHERE severity = 'WARNING') AS warning_cnt,
                COUNT(*) FILTER (WHERE severity = 'ERROR') AS error_cnt,
                COUNT(*) FILTER (WHERE severity = 'CRITICAL') AS critical_cnt
            FROM system_error_logs
            WHERE created_at >= NOW() - INTERVAL '30 days'
            GROUP BY service_name
            ORDER BY critical_cnt DESC, error_cnt DESC
        """)
    ).mappings().all()

    incident_rows = db.execute(
        text("""
            SELECT
                error_id,
                service_name,
                severity,
                error_code,
                message,
                stack_trace,
                TO_CHAR(created_at AT TIME ZONE 'Asia/Ho_Chi_Minh', 'HH24:MI') AS time_str,
                TO_CHAR(created_at AT TIME ZONE 'Asia/Ho_Chi_Minh', 'DD/MM') AS date_str,
                created_at
            FROM system_error_logs
            ORDER BY created_at DESC
            LIMIT 30
        """)
    ).mappings().all()

    critical_count = sum(int(r["critical_cnt"] or 0) for r in service_rows)

    return {
        "topCards": {
            "activeSessions": int(active_sessions),
            "loginSuccessRate": success_rate,
            "avgLatencyMs": int(lat_row["avg_ms"] or 0),
            "criticalErrors": critical_count,
        },
        "sessionAndLogin": {
            "authenticatedCount": int(active_sessions),
            "anonymousCount": 0,
            "breakdown": [
                {
                    "type": "LOGIN_SUCCESS",
                    "label": "Đăng nhập thành công",
                    "count": ok_cnt,
                    "percent": round(ok_cnt * 100.0 / total_auth, 1) if total_auth else 0.0,
                    "color": "bg-cview-primary",
                },
                {
                    "type": "LOGIN_FAILED",
                    "label": "Đăng nhập thất bại",
                    "count": fail_cnt,
                    "percent": round(fail_cnt * 100.0 / total_auth, 1) if total_auth else 0.0,
                    "color": "bg-amber-500",
                },
                {
                    "type": "ACCOUNT_LOCKED",
                    "label": "Tài khoản bị khóa",
                    "count": lock_cnt,
                    "percent": round(lock_cnt * 100.0 / total_auth, 1) if total_auth else 0.0,
                    "color": "bg-cview-accent",
                },
            ],
        },
        "apiLatency": {
            "avgMs": int(lat_row["avg_ms"] or 0),
            "p95Ms": int(lat_row["p95_ms"] or 0),
            "timeline": [],
        },
        "suspiciousIps": [
            {
                "ip": r["ip_address"],
                "failedCount": int(r["failed_attempts"]),
                "lastAttempt": r["last_attempt_at"].strftime("%d/%m %H:%M") if r["last_attempt_at"] else "—",
                "blocked": False,
            }
            for r in ip_rows
        ],
        "endpointLatencies": [
            {"method": "POST", "path": "/api/v1/resumes/analyze", "ms": int(lat_row["avg_ms"] or 0)},
        ],
        "serviceErrors": [
            {
                "service": r["service_name"],
                "warning": int(r["warning_cnt"] or 0),
                "error": int(r["error_cnt"] or 0),
                "critical": int(r["critical_cnt"] or 0),
            }
            for r in service_rows
        ],
        "incidentLogs": [
            {
                "id": f"ERR-{r['error_id']}",
                "traceId": f"err-{r['error_id']}",
                "time": r["time_str"],
                "date": r["date_str"],
                "severity": r["severity"],
                "service": r["service_name"],
                "errorCode": r["error_code"],
                "message": r["message"],
                "resolved": False,
                "stackTrace": r["stack_trace"] or "",
            }
            for r in incident_rows
        ],
    }


@router.get(
    "/admin/system-errors/{error_id}",
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_get_system_error_detail(error_id: int, db: Session = Depends(get_db)):
    """Xem chi tiết thông báo lỗi và stack_trace từ bảng system_error_logs."""
    row = db.execute(
        text("""
            SELECT error_id, service_name, severity, error_code, message, stack_trace, created_at
            FROM system_error_logs
            WHERE error_id = :error_id
        """),
        {"error_id": error_id},
    ).mappings().first()

    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy bản ghi lỗi hệ thống.")

    return dict(row)


@router.get(
    "/admin/export",
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_export_statistics_report(
    section: str = Query(default="overview", pattern="^(overview|ai-matching|candidate-behavior|growth)$"),
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    export_format: str = Query(default="xlsx", pattern="^(xlsx|pdf|csv)$"),
):
    """Xuất báo cáo tổng hợp số liệu thống kê Admin theo khoảng thời gian chọn."""
    return {"status": "ready", "section": section, "format": export_format}


# ==============================================================================
# Quản lý thông tin Ứng viên (Trang /admin/candidates) — Chuẩn schema DESIGN_2.md
# ==============================================================================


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
    kpi_row = db.execute(
        text("""
            SELECT
                COUNT(DISTINCT cp.candidate_id) AS total_candidates,
                COUNT(DISTINCT cp.candidate_id) FILTER (WHERE a.status = 'ACTIVE') AS active_candidates,
                COUNT(DISTINCT cp.candidate_id) FILTER (WHERE a.status = 'SUSPENDED') AS locked_candidates,
                (
                    SELECT COUNT(*)
                    FROM cv_analyses ca
                    JOIN resumes r ON r.resume_id = ca.resume_id
                ) AS total_cv_analyses
            FROM candidate_profiles cp
            JOIN accounts a ON a.account_id = cp.account_id
        """)
    ).mappings().one()

    conditions = ["1=1"]
    params: dict = {"limit": limit, "offset": offset}

    if search and search.strip():
        conditions.append("""
            (
                cp.full_name ILIKE :kw
                OR a.email ILIKE :kw
                OR a.username ILIKE :kw
                OR CAST(cp.candidate_id AS TEXT) ILIKE :kw
                OR CAST(a.account_id AS TEXT) ILIKE :kw
            )
        """)
        params["kw"] = f"%{search.strip()}%"

    if account_status == "LOCKED":
        conditions.append("a.status = 'SUSPENDED'")
    elif account_status != "ALL":
        conditions.append("a.status = :acc_status")
        params["acc_status"] = account_status

    if cv_filter == "HAS_CV":
        conditions.append("COALESCE(cv_stat.resumes_count, 0) > 0")
    elif cv_filter == "NO_CV":
        conditions.append("COALESCE(cv_stat.resumes_count, 0) = 0")
    elif cv_filter == "ANALYZED":
        conditions.append("COALESCE(cv_stat.analyzed_cv_count, 0) > 0")

    where_clause = " AND ".join(conditions)

    order_map = {
        "newest": "a.created_at DESC",
        "oldest": "a.created_at ASC",
        "last_active": "last_active_at DESC NULLS LAST",
        "most_analyses": "analyzed_cv_count DESC, a.created_at DESC",
    }
    order_clause = order_map[sort_by]

    base_cte = """
        WITH cv_stat AS (
            SELECT
                r.candidate_id,
                COUNT(DISTINCT r.resume_id) AS resumes_count,
                COUNT(DISTINCT ca.analysis_id) AS analyzed_cv_count
            FROM resumes r
            LEFT JOIN cv_analyses ca ON ca.resume_id = r.resume_id
            GROUP BY r.candidate_id
        ),
        saved_stat AS (
            SELECT
                candidate_id,
                COUNT(*) AS saved_jobs_count
            FROM saved_jobs
            GROUP BY candidate_id
        ),
        activity_stat AS (
            SELECT
                s.account_id,
                MAX(al.created_at) AS last_activity_at
            FROM sessions s
            JOIN activity_logs al ON al.sessions_id = s.session_id
            WHERE s.account_id IS NOT NULL
            GROUP BY s.account_id
        )
    """

    total_filtered = db.execute(
        text(f"""
            {base_cte}
            SELECT COUNT(*)
            FROM candidate_profiles cp
            JOIN accounts a ON a.account_id = cp.account_id
            LEFT JOIN cv_stat ON cv_stat.candidate_id = cp.candidate_id
            WHERE {where_clause}
        """),
        params,
    ).scalar() or 0

    rows = db.execute(
        text(f"""
            {base_cte}
            SELECT
                cp.candidate_id,
                a.account_id,
                a.username,
                cp.full_name,
                a.email,
                a.phone_number,
                a.status AS raw_status,
                a.last_login_at,
                a.created_at AS joined_at,
                COALESCE(NULLIF(TRIM(cp.current_job_title), ''), 'Không xác định') AS target_position,
                cp.years_of_experience,
                cp.education_level,
                COALESCE(NULLIF(TRIM(addr.city), ''), 'Không xác định') AS city,
                COALESCE(cv_stat.resumes_count, 0) AS resumes_count,
                COALESCE(cv_stat.analyzed_cv_count, 0) AS analyzed_cv_count,
                COALESCE(saved_stat.saved_jobs_count, 0) AS saved_jobs_count,
                COALESCE(activity_stat.last_activity_at, a.last_login_at, a.created_at) AS last_active_at
            FROM candidate_profiles cp
            JOIN accounts a ON a.account_id = cp.account_id
            LEFT JOIN addresses addr ON addr.address_id = cp.address_id
            LEFT JOIN cv_stat ON cv_stat.candidate_id = cp.candidate_id
            LEFT JOIN saved_stat ON saved_stat.candidate_id = cp.candidate_id
            LEFT JOIN activity_stat ON activity_stat.account_id = a.account_id
            WHERE {where_clause}
            ORDER BY {order_clause}
            LIMIT :limit OFFSET :offset
        """),
        params,
    ).mappings().all()

    items = []
    for r in rows:
        raw_status = r["raw_status"]
        ui_status = "LOCKED" if raw_status == "SUSPENDED" else raw_status
        short_code = f"UV-{str(r['candidate_id']).split('-')[0][:4].upper()}"
        items.append(
            {
                "candidate_id": str(r["candidate_id"]),
                "account_id": str(r["account_id"]),
                "candidate_code": short_code,
                "username": r["username"],
                "full_name": r["full_name"],
                "email": r["email"],
                "phone_number": r["phone_number"],
                "target_position": r["target_position"],
                "years_of_experience": float(r["years_of_experience"] or 0.0),
                "education_level": r["education_level"],
                "city": r["city"],
                "activity": {
                    "resumes_count": int(r["resumes_count"]),
                    "analyzed_cv_count": int(r["analyzed_cv_count"]),
                    "saved_jobs_count": int(r["saved_jobs_count"]),
                },
                "last_active_at": r["last_active_at"].isoformat() if r["last_active_at"] else None,
                "joined_at": r["joined_at"].isoformat() if r["joined_at"] else None,
                "status": ui_status,
                "raw_status": raw_status,
            }
        )

    return {
        "kpis": {
            "total_candidates": int(kpi_row["total_candidates"] or 0),
            "active_candidates": int(kpi_row["active_candidates"] or 0),
            "total_cv_analyses": int(kpi_row["total_cv_analyses"] or 0),
            "locked_candidates": int(kpi_row["locked_candidates"] or 0),
        },
        "total": int(total_filtered),
        "items": items,
    }


@router.get(
    "/admin/candidates/{candidate_id}",
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_get_candidate_detail(candidate_id: UUID, db: Session = Depends(get_db)):
    """Xem chi tiết hồ sơ ứng viên (nút 'Xem hồ sơ'): thông tin cá nhân, CV, kỹ năng trích xuất (resume_skills), lịch sử phân tích AI, việc làm đã lưu và đơn ứng tuyển."""
    profile = db.execute(
        text("""
            SELECT
                cp.candidate_id,
                a.account_id,
                a.username,
                cp.full_name,
                a.email,
                a.phone_number,
                cp.date_of_birth,
                cp.gender,
                cp.current_job_title,
                cp.years_of_experience,
                cp.education_level,
                a.status AS raw_status,
                a.last_login_at,
                a.created_at AS joined_at,
                addr.address_id,
                addr.street_address,
                addr.ward,
                addr.city,
                addr.country
            FROM candidate_profiles cp
            JOIN accounts a ON a.account_id = cp.account_id
            LEFT JOIN addresses addr ON addr.address_id = cp.address_id
            WHERE cp.candidate_id = :candidate_id
        """),
        {"candidate_id": str(candidate_id)},
    ).mappings().first()

    if not profile:
        raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ ứng viên.")

    resumes = db.execute(
        text("""
            SELECT
                r.resume_id,
                r.title,
                r.file_name,
                r.file_url,
                r.file_size_bytes,
                r.created_at,
                COUNT(DISTINCT ca.analysis_id) AS analyses_count
            FROM resumes r
            LEFT JOIN cv_analyses ca ON ca.resume_id = r.resume_id
            WHERE r.candidate_id = :candidate_id
            GROUP BY r.resume_id
            ORDER BY r.created_at DESC
        """),
        {"candidate_id": str(candidate_id)},
    ).mappings().all()

    extracted_skills = db.execute(
        text("""
            SELECT
                rs.resume_id,
                r.title AS resume_title,
                s.skill_id,
                s.skill_name,
                s.category,
                rs.years_experience,
                rs.proficiency_level,
                rs.confidence_score
            FROM resume_skills rs
            JOIN resumes r ON r.resume_id = rs.resume_id
            JOIN skills s ON s.skill_id = rs.skill_id
            WHERE r.candidate_id = :candidate_id
            ORDER BY rs.confidence_score DESC, rs.years_experience DESC NULLS LAST
        """),
        {"candidate_id": str(candidate_id)},
    ).mappings().all()

    analyses = db.execute(
        text("""
            SELECT
                ca.analysis_id,
                ca.resume_id,
                r.title AS resume_title,
                ca.target_city,
                d.domain_name AS target_domain,
                ca.target_job_type,
                ca.target_workplace_type,
                ca.target_min_salary,
                ca.target_experience_years,
                ca.target_job_level,
                ca.status,
                ca.total_jobs_scanned,
                ca.matched_jobs_count,
                ca.execution_time_ms,
                ca.created_at
            FROM cv_analyses ca
            JOIN resumes r ON r.resume_id = ca.resume_id
            LEFT JOIN domains d ON d.domain_id = ca.target_domain_id
            WHERE r.candidate_id = :candidate_id
            ORDER BY ca.created_at DESC
            LIMIT 20
        """),
        {"candidate_id": str(candidate_id)},
    ).mappings().all()

    saved_jobs = db.execute(
        text("""
            SELECT
                sj.job_post_id,
                jp.title AS job_title,
                c.name AS company_name,
                sj.notes,
                sj.created_at AS saved_at
            FROM saved_jobs sj
            JOIN job_posts jp ON jp.job_post_id = sj.job_post_id
            JOIN companies c ON c.company_id = jp.company_id
            WHERE sj.candidate_id = :candidate_id
            ORDER BY sj.created_at DESC
            LIMIT 20
        """),
        {"candidate_id": str(candidate_id)},
    ).mappings().all()

    applications = db.execute(
        text("""
            SELECT
                ja.application_id,
                ja.status,
                ja.applied_at,
                ja.resume_id,
                r.title AS resume_title,
                jp.job_post_id,
                jp.title AS job_title,
                c.name AS company_name
            FROM job_applications ja
            JOIN job_posts jp ON jp.job_post_id = ja.job_post_id
            JOIN companies c ON c.company_id = jp.company_id
            JOIN resumes r ON r.resume_id = ja.resume_id
            WHERE ja.candidate_id = :candidate_id
            ORDER BY ja.applied_at DESC
            LIMIT 20
        """),
        {"candidate_id": str(candidate_id)},
    ).mappings().all()

    raw_status = profile["raw_status"]
    ui_status = "LOCKED" if raw_status == "SUSPENDED" else raw_status

    return {
        "candidate_id": str(candidate_id),
        "profile": {
            **dict(profile),
            "account_id": str(profile["account_id"]),
            "candidate_id": str(profile["candidate_id"]),
            "address_id": str(profile["address_id"]) if profile["address_id"] else None,
            "years_of_experience": float(profile["years_of_experience"] or 0.0),
            "status": ui_status,
        },
        "resumes": [{**dict(r), "resume_id": str(r["resume_id"])} for r in resumes],
        "extracted_skills": [
            {
                **dict(s),
                "resume_id": str(s["resume_id"]),
                "years_experience": float(s["years_experience"]) if s["years_experience"] is not None else None,
                "confidence_score": float(s["confidence_score"]),
            }
            for s in extracted_skills
        ],
        "cv_analyses": [
            {
                **dict(ca),
                "analysis_id": str(ca["analysis_id"]),
                "resume_id": str(ca["resume_id"]),
                "target_experience_years": float(ca["target_experience_years"])
                if ca["target_experience_years"] is not None
                else None,
            }
            for ca in analyses
        ],
        "saved_jobs": [
            {
                **dict(sj),
                "job_post_id": str(sj["job_post_id"]),
            }
            for sj in saved_jobs
        ],
        "recent_applications": [
            {
                **dict(app),
                "application_id": str(app["application_id"]),
                "job_post_id": str(app["job_post_id"]),
                "resume_id": str(app["resume_id"]),
            }
            for app in applications
        ],
    }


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
    row = db.execute(
        text("""
            UPDATE accounts a
            SET status = 'SUSPENDED'
            FROM candidate_profiles cp
            WHERE cp.candidate_id = :candidate_id
              AND cp.account_id = a.account_id
            RETURNING a.account_id, cp.full_name
        """),
        {"candidate_id": str(candidate_id)},
    ).mappings().first()

    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy tài khoản ứng viên.")

    msg = "Tài khoản ứng viên của bạn đã bị tạm khóa bởi quản trị viên."
    if reason and reason.strip():
        msg += f" Lý do: {reason.strip()}"

    db.execute(
            text("""
                SELECT setval(
                    pg_get_serial_sequence('other_notifications', 'notification_id'),
                    COALESCE((SELECT MAX(notification_id) FROM other_notifications), 0) + 1,
                    false
                );
                INSERT INTO other_notifications (account_id, notification_type, title, message)
                VALUES (:account_id, 'ACCOUNT_SECURITY', :title, :message);
            """),
            {
                "account_id": str(row["account_id"]),
                "title": "Tài khoản bị tạm khóa",
                "message": msg,
            },
        )
    db.commit()

    return {
        "candidate_id": str(candidate_id),
        "account_id": str(row["account_id"]),
        "status": "LOCKED",
        "raw_status": "SUSPENDED",
        "message": f"Đã khóa tài khoản ứng viên {row['full_name']}.",
    }


@router.patch(
    "/admin/candidates/{candidate_id}/unlock",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_unlock_candidate_account(candidate_id: UUID, db: Session = Depends(get_db)):
    """Mở khóa tài khoản ứng viên (nút 'Mở khóa' -> cập nhật accounts.status = 'ACTIVE' và gửi thông báo vào other_notifications)."""
    row = db.execute(
        text("""
            UPDATE accounts a
            SET status = 'ACTIVE'
            FROM candidate_profiles cp
            WHERE cp.candidate_id = :candidate_id
              AND cp.account_id = a.account_id
            RETURNING a.account_id, cp.full_name
        """),
        {"candidate_id": str(candidate_id)},
    ).mappings().first()

    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy tài khoản ứng viên.")

    db.execute(
        text("""
            INSERT INTO other_notifications (account_id, notification_type, title, message)
            VALUES (:account_id, 'ACCOUNT_SECURITY', :title, :message)
        """),
        {
            "account_id": str(row["account_id"]),
            "title": "Tài khoản đã được mở khóa",
            "message": "Tài khoản ứng viên của bạn đã được mở khóa và hoạt động bình thường trở lại.",
        },
    )
    db.commit()

    return {
        "candidate_id": str(candidate_id),
        "account_id": str(row["account_id"]),
        "status": "ACTIVE",
        "raw_status": "ACTIVE",
        "message": f"Đã mở khóa tài khoản ứng viên {row['full_name']}.",
    }


# ==============================================================================
# Quản lý nhà tuyển dụng & doanh nghiệp (Trang /admin/recruiters) — Chuẩn schema DESIGN.md
# ==============================================================================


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
    kpi_row = db.execute(
        text("""
            SELECT
                COUNT(DISTINCT rp.recruiter_id) AS total_recruiters,
                COUNT(DISTINCT rp.recruiter_id) FILTER (WHERE c.verification_status = 'VERIFIED') AS verified_tax_count,
                COUNT(DISTINCT rp.recruiter_id) FILTER (WHERE c.verification_status = 'PENDING') AS pending_tax_count,
                COUNT(DISTINCT rp.recruiter_id) FILTER (WHERE a.status = 'SUSPENDED') AS locked_accounts_count
            FROM recruiter_profiles rp
            JOIN companies c ON c.company_id = rp.company_id
            JOIN accounts a ON a.account_id = rp.account_id
        """)
    ).mappings().one()

    conditions = ["1=1"]
    params: dict = {"limit": limit, "offset": offset}

    if search and search.strip():
        conditions.append("""
            (
                c.name ILIKE :kw
                OR c.tax_code ILIKE :kw
                OR rp.full_name ILIKE :kw
                OR rp.work_email ILIKE :kw
                OR a.email ILIKE :kw
            )
        """)
        params["kw"] = f"%{search.strip()}%"

    if verification_status != "ALL":
        conditions.append("c.verification_status = :ver_status")
        params["ver_status"] = verification_status

    if account_status == "LOCKED":
        conditions.append("a.status = 'SUSPENDED'")
    elif account_status != "ALL":
        conditions.append("a.status = :acc_status")
        params["acc_status"] = account_status

    where_clause = " AND ".join(conditions)

    order_map = {
        "pending_verification_first": """
            CASE c.verification_status
                WHEN 'PENDING' THEN 1
                WHEN 'UNVERIFIED' THEN 2
                WHEN 'REJECTED' THEN 3
                WHEN 'VERIFIED' THEN 4
                ELSE 5
            END ASC,
            c.created_at DESC
        """,
        "newest": "rp.created_at DESC",
        "oldest": "rp.created_at ASC",
        "most_jobs": "approved_jobs_count DESC, total_jobs_count DESC, rp.created_at DESC",
    }
    order_clause = order_map[sort_by]

    base_cte = """
        WITH job_stat AS (
            SELECT
                recruiter_id,
                COUNT(*) AS total_jobs_count,
                COUNT(*) FILTER (WHERE approval_status = 'APPROVED') AS approved_jobs_count,
                COUNT(*) FILTER (WHERE approval_status = 'PENDING') AS pending_jobs_count,
                COUNT(*) FILTER (WHERE approval_status = 'REJECTED') AS rejected_jobs_count
            FROM job_posts
            GROUP BY recruiter_id
        )
    """

    total_filtered = db.execute(
        text(f"""
            {base_cte}
            SELECT COUNT(*)
            FROM recruiter_profiles rp
            JOIN companies c ON c.company_id = rp.company_id
            JOIN accounts a ON a.account_id = rp.account_id
            WHERE {where_clause}
        """),
        params,
    ).scalar() or 0

    rows = db.execute(
        text(f"""
            {base_cte}
            SELECT
                rp.recruiter_id,
                a.account_id,
                rp.full_name AS recruiter_name,
                rp.job_title AS recruiter_job_title,
                rp.work_email,
                rp.phone_number AS recruiter_phone,
                rp.created_at AS recruiter_created_at,
                a.status AS raw_account_status,
                a.last_login_at,
                c.company_id,
                c.name AS company_name,
                c.tax_code,
                c.website,
                c.logo_url,
                c.industry,
                c.verification_status,
                c.created_at AS company_created_at,
                COALESCE(NULLIF(TRIM(addr.city), ''), 'Không xác định') AS city,
                COALESCE(js.total_jobs_count, 0) AS total_jobs_count,
                COALESCE(js.approved_jobs_count, 0) AS approved_jobs_count,
                COALESCE(js.pending_jobs_count, 0) AS pending_jobs_count,
                COALESCE(js.rejected_jobs_count, 0) AS rejected_jobs_count
            FROM recruiter_profiles rp
            JOIN companies c ON c.company_id = rp.company_id
            JOIN accounts a ON a.account_id = rp.account_id
            LEFT JOIN addresses addr ON addr.address_id = c.address_id
            LEFT JOIN job_stat js ON js.recruiter_id = rp.recruiter_id
            WHERE {where_clause}
            ORDER BY {order_clause}
            LIMIT :limit OFFSET :offset
        """),
        params,
    ).mappings().all()

    items = []
    for r in rows:
        raw_acc = r["raw_account_status"]
        ui_acc = "LOCKED" if raw_acc == "SUSPENDED" else raw_acc
        items.append(
            {
                "recruiter_id": str(r["recruiter_id"]),
                "account_id": str(r["account_id"]),
                "company_id": str(r["company_id"]),
                "company": {
                    "company_id": str(r["company_id"]),
                    "name": r["company_name"],
                    "tax_code": r["tax_code"],
                    "website": r["website"],
                    "logo_url": r["logo_url"],
                    "industry": r["industry"],
                    "city": r["city"],
                    "verification_status": r["verification_status"],
                    "is_tax_verified": r["verification_status"] == "VERIFIED",
                },
                "representative": {
                    "recruiter_id": str(r["recruiter_id"]),
                    "full_name": r["recruiter_name"],
                    "job_title": r["recruiter_job_title"],
                    "work_email": r["work_email"],
                    "phone_number": r["recruiter_phone"],
                },
                "job_posts_summary": {
                    "total": int(r["total_jobs_count"]),
                    "approved": int(r["approved_jobs_count"]),
                    "pending": int(r["pending_jobs_count"]),
                    "rejected": int(r["rejected_jobs_count"]),
                },
                "account_status": ui_acc,
                "raw_account_status": raw_acc,
                "last_login_at": r["last_login_at"].isoformat() if r["last_login_at"] else None,
                "created_at": r["recruiter_created_at"].isoformat() if r["recruiter_created_at"] else None,
            }
        )

    return {
        "kpis": {
            "total_recruiters": int(kpi_row["total_recruiters"] or 0),
            "verified_tax_count": int(kpi_row["verified_tax_count"] or 0),
            "pending_tax_count": int(kpi_row["pending_tax_count"] or 0),
            "locked_accounts_count": int(kpi_row["locked_accounts_count"] or 0),
        },
        "total": int(total_filtered),
        "items": items,
    }


@router.get(
    "/admin/recruiters/{recruiter_id}",
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_get_recruiter_detail(recruiter_id: UUID, db: Session = Depends(get_db)):
    """Xem chi tiết nhà tuyển dụng & doanh nghiệp (nút 'Xem chi tiết'): thông tin pháp nhân, địa chỉ trụ sở, người đại diện và danh sách tin tuyển dụng."""
    row = db.execute(
        text("""
            SELECT
                rp.recruiter_id,
                a.account_id,
                a.username,
                a.email AS account_email,
                a.phone_number AS account_phone,
                a.status AS raw_account_status,
                a.last_login_at,
                a.created_at AS account_created_at,
                rp.full_name AS recruiter_name,
                rp.job_title AS recruiter_job_title,
                rp.work_email,
                rp.phone_number AS recruiter_phone,
                rp.created_at AS recruiter_created_at,
                c.company_id,
                c.name AS company_name,
                c.tax_code,
                c.website,
                c.logo_url,
                c.industry,
                c.verification_status,
                c.created_at AS company_created_at,
                addr.address_id,
                addr.street_address,
                addr.ward,
                addr.city,
                addr.country
            FROM recruiter_profiles rp
            JOIN companies c ON c.company_id = rp.company_id
            JOIN accounts a ON a.account_id = rp.account_id
            LEFT JOIN addresses addr ON addr.address_id = c.address_id
            WHERE rp.recruiter_id = :recruiter_id
        """),
        {"recruiter_id": str(recruiter_id)},
    ).mappings().first()

    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ nhà tuyển dụng.")

    job_posts = db.execute(
        text("""
            SELECT
                jp.job_post_id,
                jp.title,
                jp.position,
                jp.job_type,
                jp.workplace_type,
                jp.salary_min,
                jp.salary_max,
                jp.is_salary_negotiable,
                jp.approval_status,
                jp.rejection_reason,
                jp.deadline,
                jp.created_at,
                COUNT(DISTINCT ja.application_id) AS applications_count
            FROM job_posts jp
            LEFT JOIN job_applications ja ON ja.job_post_id = jp.job_post_id
            WHERE jp.recruiter_id = :recruiter_id
            GROUP BY jp.job_post_id
            ORDER BY jp.created_at DESC
            LIMIT 30
        """),
        {"recruiter_id": str(recruiter_id)},
    ).mappings().all()

    raw_acc = row["raw_account_status"]
    ui_acc = "LOCKED" if raw_acc == "SUSPENDED" else raw_acc

    return {
        "recruiter_id": str(recruiter_id),
        "company": {
            "company_id": str(row["company_id"]),
            "name": row["company_name"],
            "tax_code": row["tax_code"],
            "website": row["website"],
            "logo_url": row["logo_url"],
            "industry": row["industry"],
            "verification_status": row["verification_status"],
            "is_tax_verified": row["verification_status"] == "VERIFIED",
            "created_at": row["company_created_at"].isoformat() if row["company_created_at"] else None,
            "address": {
                "address_id": str(row["address_id"]) if row["address_id"] else None,
                "street_address": row["street_address"],
                "ward": row["ward"],
                "city": row["city"],
                "country": row["country"],
            },
        },
        "representative": {
            "recruiter_id": str(row["recruiter_id"]),
            "account_id": str(row["account_id"]),
            "username": row["username"],
            "full_name": row["recruiter_name"],
            "job_title": row["recruiter_job_title"],
            "work_email": row["work_email"],
            "phone_number": row["recruiter_phone"],
            "account_email": row["account_email"],
            "account_status": ui_acc,
            "raw_account_status": raw_acc,
            "last_login_at": row["last_login_at"].isoformat() if row["last_login_at"] else None,
            "created_at": row["recruiter_created_at"].isoformat() if row["recruiter_created_at"] else None,
        },
        "job_posts": [
            {
                **dict(jp),
                "job_post_id": str(jp["job_post_id"]),
                "applications_count": int(jp["applications_count"]),
            }
            for jp in job_posts
        ],
    }


@router.patch(
    "/admin/companies/{company_id}/verify-tax",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_verify_company_tax_code(company_id: UUID, db: Session = Depends(get_db)):
    """Phê duyệt xác thực mã số thuế doanh nghiệp (nút 'Duyệt MST' -> cập nhật companies.verification_status = 'VERIFIED' và gửi thông báo cho Recruiter)."""
    comp = db.execute(
        text("""
            UPDATE companies
            SET verification_status = 'VERIFIED'
            WHERE company_id = :company_id
            RETURNING company_id, name, tax_code
        """),
        {"company_id": str(company_id)},
    ).mappings().first()

    if not comp:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin doanh nghiệp.")

    recruiter_accounts = db.execute(
        text("SELECT account_id FROM recruiter_profiles WHERE company_id = :company_id"),
        {"company_id": str(company_id)},
    ).mappings().all()

    for rec in recruiter_accounts:
        db.execute(
            text("""
                SELECT setval(
                    pg_get_serial_sequence('other_notifications', 'notification_id'),
                    COALESCE((SELECT MAX(notification_id) FROM other_notifications), 0) + 1,
                    false
                );
                INSERT INTO other_notifications (account_id, notification_type, title, message)
                VALUES (:account_id, 'SYSTEM_ANNOUNCEMENT', :title, :message);
            """),
            {
                "account_id": str(rec["account_id"]),
                "title": "Xác thực mã số thuế doanh nghiệp thành công",
                "message": f"Hồ sơ pháp lý và mã số thuế ({comp['tax_code']}) của {comp['name']} đã được Admin xác thực hợp lệ.",
            },
        )

    db.commit()

    return {
        "company_id": str(company_id),
        "name": comp["name"],
        "tax_code": comp["tax_code"],
        "verification_status": "VERIFIED",
        "message": f"Đã duyệt xác thực mã số thuế cho doanh nghiệp {comp['name']}.",
    }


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
    comp = db.execute(
        text("""
            UPDATE companies
            SET verification_status = 'REJECTED'
            WHERE company_id = :company_id
            RETURNING company_id, name, tax_code
        """),
        {"company_id": str(company_id)},
    ).mappings().first()

    if not comp:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin doanh nghiệp.")

    recruiter_accounts = db.execute(
        text("SELECT account_id FROM recruiter_profiles WHERE company_id = :company_id"),
        {"company_id": str(company_id)},
    ).mappings().all()

    msg = f"Yêu cầu xác thực mã số thuế ({comp['tax_code']}) của {comp['name']} đã bị từ chối."
    if reason and reason.strip():
        msg += f" Lý do: {reason.strip()}"

    for rec in recruiter_accounts:
        db.execute(
            text("""
                SELECT setval(
                    pg_get_serial_sequence('other_notifications', 'notification_id'),
                    COALESCE((SELECT MAX(notification_id) FROM other_notifications), 0) + 1,
                    false
                );
                INSERT INTO other_notifications (account_id, notification_type, title, message)
                VALUES (:account_id, 'SYSTEM_ANNOUNCEMENT', :title, :message);
            """),
            {
                "account_id": str(rec["account_id"]),
                "title": "Từ chối xác thực mã số thuế doanh nghiệp",
                "message": msg,
            },
        )

    db.commit()

    return {
        "company_id": str(company_id),
        "name": comp["name"],
        "tax_code": comp["tax_code"],
        "verification_status": "REJECTED",
        "message": f"Đã từ chối xác thực mã số thuế của {comp['name']}.",
    }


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
    row = db.execute(
        text("""
            UPDATE accounts a
            SET status = 'SUSPENDED'
            FROM recruiter_profiles rp
            WHERE rp.recruiter_id = :recruiter_id
              AND rp.account_id = a.account_id
            RETURNING a.account_id, rp.full_name
        """),
        {"recruiter_id": str(recruiter_id)},
    ).mappings().first()

    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy tài khoản nhà tuyển dụng.")

    msg = "Tài khoản nhà tuyển dụng của bạn đã bị tạm khóa bởi quản trị viên."
    if reason and reason.strip():
        msg += f" Lý do: {reason.strip()}"

    db.execute(
        text("""
            SELECT setval(
                pg_get_serial_sequence('other_notifications', 'notification_id'),
                COALESCE((SELECT MAX(notification_id) FROM other_notifications), 0) + 1,
                false
            );
            INSERT INTO other_notifications (account_id, notification_type, title, message)
            VALUES (:account_id, 'ACCOUNT_SECURITY', :title, :message);
        """),
        {
            "account_id": str(row["account_id"]),
            "title": "Tài khoản nhà tuyển dụng bị tạm khóa",
            "message": msg,
        },
    )
    db.commit()

    return {
        "recruiter_id": str(recruiter_id),
        "account_id": str(row["account_id"]),
        "status": "LOCKED",
        "raw_status": "SUSPENDED",
        "message": f"Đã khóa tài khoản nhà tuyển dụng {row['full_name']}.",
    }


@router.patch(
    "/admin/recruiters/{recruiter_id}/unlock",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme), Depends(require_roles("ADMIN"))],
)
def admin_unlock_recruiter_account(recruiter_id: UUID, db: Session = Depends(get_db)):
    """Mở khóa tài khoản nhà tuyển dụng (nút 'Mở khóa' -> cập nhật accounts.status = 'ACTIVE' và gửi thông báo)."""
    row = db.execute(
        text("""
            UPDATE accounts a
            SET status = 'ACTIVE'
            FROM recruiter_profiles rp
            WHERE rp.recruiter_id = :recruiter_id
              AND rp.account_id = a.account_id
            RETURNING a.account_id, rp.full_name
        """),
        {"recruiter_id": str(recruiter_id)},
    ).mappings().first()

    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy tài khoản nhà tuyển dụng.")

    db.execute(
        text("""
            SELECT setval(
                pg_get_serial_sequence('other_notifications', 'notification_id'),
                COALESCE((SELECT MAX(notification_id) FROM other_notifications), 0) + 1,
                false
            );
            INSERT INTO other_notifications (account_id, notification_type, title, message)
            VALUES (:account_id, 'ACCOUNT_SECURITY', :title, :message);
        """),
        {
            "account_id": str(row["account_id"]),
            "title": "Tài khoản nhà tuyển dụng đã được mở khóa",
            "message": "Tài khoản nhà tuyển dụng của bạn đã được mở khóa và hoạt động bình thường trở lại.",
        },
    )
    db.commit()

    return {
        "recruiter_id": str(recruiter_id),
        "account_id": str(row["account_id"]),
        "status": "ACTIVE",
        "raw_status": "ACTIVE",
        "message": f"Đã mở khóa tài khoản nhà tuyển dụng {row['full_name']}.",
    }



