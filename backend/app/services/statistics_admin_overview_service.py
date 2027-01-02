"""Business logic and SQL queries for Admin statistics & management."""

import csv
from datetime import date, datetime, timedelta
import io
from typing import Optional
from uuid import UUID
from xml.sax.saxutils import escape as xml_escape
import zipfile

from fastapi import HTTPException
from fastapi.responses import Response
from sqlalchemy import text
from sqlalchemy.orm import Session


def _resolve_date_range(
    start_date: Optional[date],
    end_date: Optional[date],
) -> tuple[datetime, datetime]:
    end_dt = datetime.combine(end_date or date.today(), datetime.max.time())
    start_dt = datetime.combine(start_date or (end_dt.date() - timedelta(days=30)), datetime.min.time())
    return start_dt, end_dt


def admin_moderation_statistics(
    db: Session,
    days: Optional[int] = 30,
    sla_hours: int = 24,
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


def admin_statistics(
    db: Session,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    only_overdue: bool = False,
    queue_limit: int = 5,
    sla_hours: int = 24,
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

    companies_count = db.execute(
        text("SELECT COUNT(*) FROM companies")
    ).scalar() or 0

    prev_start_dt = start_dt - (end_dt - start_dt)

    # 3. CV Analysis & Matching Quality
    analysis_row = db.execute(
        text("""
            SELECT
                COUNT(*) FILTER (WHERE created_at BETWEEN :start_dt AND :end_dt) AS total_analyses,
                COUNT(*) FILTER (WHERE created_at >= :prev_start_dt AND created_at < :start_dt) AS prev_total_analyses
            FROM cv_analyses
            WHERE created_at >= :prev_start_dt
        """),
        {"start_dt": start_dt, "end_dt": end_dt, "prev_start_dt": prev_start_dt},
    ).mappings().one()

    search_row = db.execute(
        text("""
            SELECT
                COUNT(*) FILTER (WHERE created_at BETWEEN :start_dt AND :end_dt) AS total_searches,
                COUNT(*) FILTER (WHERE created_at >= :prev_start_dt AND created_at < :start_dt) AS prev_total_searches
            FROM activity_logs
            WHERE action_type = 'SEARCH_JOB'
              AND created_at >= :prev_start_dt
        """),
        {"start_dt": start_dt, "end_dt": end_dt, "prev_start_dt": prev_start_dt},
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
                          AND jsonb_typeof(mr.missing_skills) = 'array'
                          AND EXISTS (
                              SELECT 1
                              FROM jsonb_array_elements(mr.missing_skills) elem
                              WHERE (
                                  jsonb_typeof(elem) = 'object'
                                  AND (elem->>'skill_id') ~ '^[0-9]+$'
                                  AND (elem->>'skill_id')::INT = js.skill_id
                              ) OR (
                                  jsonb_typeof(elem) = 'string'
                                  AND LOWER(TRIM(elem #>> '{}')) = LOWER(TRIM(s.skill_name))
                              )
                          )
                    ) AS missing_pairs
                FROM matched_results mr
                JOIN job_skills js ON js.job_post_id = mr.job_post_id
                JOIN skills s ON s.skill_id = js.skill_id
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
                    "companies_count": int(companies_count),
                },
                "cv_analysis_30d": {
                    "total_analyses": int(analysis_row["total_analyses"] or 0),
                    "prev_total_analyses": int(analysis_row["prev_total_analyses"] or 0),
                    "diff": int(analysis_row["total_analyses"] or 0) - int(analysis_row["prev_total_analyses"] or 0),
                    "change_pct": (
                        round(
                            (int(analysis_row["total_analyses"] or 0) - int(analysis_row["prev_total_analyses"] or 0))
                            * 100.0
                            / int(analysis_row["prev_total_analyses"] or 0),
                            1,
                        )
                        if int(analysis_row["prev_total_analyses"] or 0) > 0
                        else (100.0 if int(analysis_row["total_analyses"] or 0) > 0 else 0.0)
                    ),
                    "total_matched_pairs": total_pairs,
                    "avg_overall_score": float(match_row["avg_score"] or 0.0),
                },
                "job_searches_30d": {
                    "total_searches": int(search_row["total_searches"] or 0),
                    "prev_total_searches": int(search_row["prev_total_searches"] or 0),
                    "diff": int(search_row["total_searches"] or 0) - int(search_row["prev_total_searches"] or 0),
                    "change_pct": (
                        round(
                            (int(search_row["total_searches"] or 0) - int(search_row["prev_total_searches"] or 0))
                            * 100.0
                            / int(search_row["prev_total_searches"] or 0),
                            1,
                        )
                        if int(search_row["prev_total_searches"] or 0) > 0
                        else (100.0 if int(search_row["total_searches"] or 0) > 0 else 0.0)
                    ),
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


def admin_growth_statistics(
    db: Session,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    granularity: str = 'week',
    company_sort_by: str = 'job_posts',
    top_companies_limit: int = 5,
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


def admin_ai_matching_statistics(
    db: Session,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    domain_id: Optional[int] = None,
    top_skills_limit: int = 5,
    requirement_type: str = 'MANDATORY',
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
                      AND jsonb_typeof(mr.missing_skills) = 'array'
                      AND EXISTS (
                          SELECT 1
                          FROM jsonb_array_elements(mr.missing_skills) elem
                          WHERE (
                              jsonb_typeof(elem) = 'object'
                              AND (elem->>'skill_id') ~ '^[0-9]+$'
                              AND (elem->>'skill_id')::INT = s.skill_id
                          ) OR (
                              jsonb_typeof(elem) = 'string'
                              AND LOWER(TRIM(elem #>> '{{}}')) = LOWER(TRIM(s.skill_name))
                          )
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


def admin_candidate_behavior_statistics(
    db: Session,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    search_window_days: int = 30,
    top_keywords_limit: int = 5,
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


def admin_get_job_notification_history(
    db: Session,
    is_read: Optional[bool] = None,
    limit: int = 20,
    offset: int = 0,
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


def admin_quick_view_job_post(
    job_post_id: UUID,
    db: Session,
):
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


def admin_approve_job_post(
    job_post_id: UUID,
    db: Session,
    admin_account_id: Optional[UUID] = None,
):
    """Phê duyệt tin tuyển dụng (APPROVED), ghi nhận approved_by và sinh thông báo cho ứng viên/nhà tuyển dụng."""
    from app.services import job_service

    if admin_account_id is not None:
        job_service.moderate_job_post(
            db=db,
            job_id=job_post_id,
            admin_account_id=admin_account_id,
            approval_status="APPROVED",
        )
        return {
            "job_post_id": str(job_post_id),
            "approval_status": "APPROVED",
            "message": "Đã phê duyệt bài đăng tuyển dụng thành công.",
        }

    # Fallback nếu gọi nội bộ không truyền admin_account_id
    row = db.execute(
        text("""
            UPDATE job_posts jp
            SET approval_status = 'APPROVED',
                approved_at = NOW(),
                rejection_reason = NULL
            FROM recruiter_profiles rp
            WHERE jp.job_post_id = :job_post_id
              AND jp.recruiter_id = rp.recruiter_id
            RETURNING jp.job_post_id, jp.title, rp.account_id AS recruiter_account_id, COALESCE(rp.notify_job_approval, TRUE) AS notify_job_approval
        """),
        {"job_post_id": str(job_post_id)},
    ).mappings().first()

    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy bài đăng tuyển dụng.")

    if row["notify_job_approval"]:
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


def admin_reject_job_post(
    job_post_id: UUID,
    rejection_reason: str,
    db: Session,
    admin_account_id: Optional[UUID] = None,
):
    """Từ chối tin tuyển dụng (REJECTED) kèm lý do, ghi nhận approved_by/approved_at và gửi thông báo cho Recruiter."""
    from app.services import job_service

    if admin_account_id is not None:
        job_service.moderate_job_post(
            db=db,
            job_id=job_post_id,
            admin_account_id=admin_account_id,
            approval_status="REJECTED",
            rejection_reason=rejection_reason,
        )
        return {
            "job_post_id": str(job_post_id),
            "approval_status": "REJECTED",
            "rejection_reason": rejection_reason,
            "message": "Đã từ chối bài đăng tuyển dụng.",
        }

    row = db.execute(
        text("""
            UPDATE job_posts jp
            SET approval_status = 'REJECTED',
                approved_at = NOW(),
                rejection_reason = :rejection_reason
            FROM recruiter_profiles rp
            WHERE jp.job_post_id = :job_post_id
              AND jp.recruiter_id = rp.recruiter_id
            RETURNING jp.job_post_id, jp.title, rp.account_id AS recruiter_account_id, COALESCE(rp.notify_job_approval, TRUE) AS notify_job_approval
        """),
        {"job_post_id": str(job_post_id), "rejection_reason": rejection_reason},
    ).mappings().first()

    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy bài đăng tuyển dụng.")

    if row["notify_job_approval"]:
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


def admin_security_overview(
    db: Session,
):
    """Thống kê an ninh, phiên đăng nhập, IP bất thường và nhật ký sự cố hệ thống."""
    active_sessions = db.execute(
        text("SELECT COUNT(*) FROM sessions WHERE is_revoked = FALSE AND expires_at > NOW()")
    ).scalar() or 0

    auth_row = db.execute(
        text("""
            SELECT
                COUNT(*) FILTER (WHERE event_type = 'LOGIN_SUCCESS') AS ok_cnt,
                COUNT(*) FILTER (WHERE event_type = 'LOGIN_FAILED') AS fail_cnt,
                COUNT(*) FILTER (WHERE event_type = 'LOGIN_FAILED' AND failure_reason = 'ACCOUNT_LOCKED') AS lock_cnt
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

    lat_timeline_rows = db.execute(
        text("""
            SELECT
                TO_CHAR(DATE(created_at AT TIME ZONE 'Asia/Ho_Chi_Minh'), 'DD/MM') AS day_label,
                DATE(created_at AT TIME ZONE 'Asia/Ho_Chi_Minh') AS day_date,
                COALESCE(ROUND(AVG(execution_time_ms)), 0) AS avg_ms
            FROM cv_analyses
            WHERE created_at >= NOW() - INTERVAL '30 days'
              AND execution_time_ms IS NOT NULL
            GROUP BY day_date, day_label
            ORDER BY day_date ASC
            LIMIT 14
        """)
    ).mappings().all()

    endpoint_lat_rows = db.execute(
        text("""
            SELECT
                UPPER(COALESCE(details->>'method', 'GET')) AS method,
                REGEXP_REPLACE(
                    COALESCE(details->>'path', ''),
                    '[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}',
                    '{id}',
                    'g'
                ) AS path,
                COALESCE(ROUND(AVG((details->>'duration_ms')::NUMERIC)), 0) AS avg_ms
            FROM activity_logs
            WHERE created_at >= NOW() - INTERVAL '30 days'
              AND details ? 'duration_ms'
              AND details->>'duration_ms' ~ '^[0-9]+(\\.[0-9]+)?$'
              AND COALESCE(details->>'path', '') <> ''
            GROUP BY method, path
            ORDER BY avg_ms DESC
        """)
    ).mappings().all()

    endpoint_latencies = [
        {
            "method": r["method"],
            "path": r["path"],
            "ms": int(r["avg_ms"] or 0),
        }
        for r in endpoint_lat_rows
    ]
    if not any(item["path"] == "/api/v1/resumes/analyze" for item in endpoint_latencies):
        endpoint_latencies.append(
            {"method": "POST", "path": "/api/v1/resumes/analyze", "ms": int(lat_row["avg_ms"] or 0)}
        )
    endpoint_latencies.sort(key=lambda item: item["ms"], reverse=True)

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
            LIMIT 200
        """)
    ).mappings().all()

    activity_rows = db.execute(
        text("""
            SELECT
                al.activity_id,
                al.action_type,
                al.target_entity,
                al.target_id,
                al.details,
                TO_CHAR(al.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh', 'HH24:MI') AS time_str,
                TO_CHAR(al.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh', 'DD/MM/YYYY') AS date_str,
                a.username,
                a.email
            FROM activity_logs al
            LEFT JOIN sessions s ON s.session_id = al.sessions_id
            LEFT JOIN accounts a ON a.account_id = s.account_id
            ORDER BY al.created_at DESC
            LIMIT 200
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
            "timeline": [
                {"time": r["day_label"], "ms": int(r["avg_ms"] or 0)}
                for r in lat_timeline_rows
            ],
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
        "endpointLatencies": endpoint_latencies,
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
        "activityLogs": [
            {
                "id": str(r["activity_id"]),
                "time": r["time_str"],
                "date": r["date_str"],
                "username": r["username"] or r["email"] or "Hệ thống",
                "actionType": r["action_type"],
                "targetEntity": r["target_entity"],
                "targetId": r["target_id"] or "—",
                "method": (r["details"] or {}).get("method", "—") if isinstance(r["details"], dict) else "—",
                "path": (r["details"] or {}).get("path", "—") if isinstance(r["details"], dict) else "—",
                "statusCode": (r["details"] or {}).get("status_code") if isinstance(r["details"], dict) else None,
                "durationMs": (r["details"] or {}).get("duration_ms") if isinstance(r["details"], dict) else None,
            }
            for r in activity_rows
        ],
    }


def admin_get_system_error_detail(
    error_id: int,
    db: Session,
):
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


def _flatten_report_rows(data: object, prefix: str = "") -> list[tuple[str, str, str]]:
    """Chuyển cấu trúc dict/list báo cáo thành các dòng (Nhóm, Chỉ số, Giá trị)."""
    rows: list[tuple[str, str, str]] = []
    if isinstance(data, dict):
        for k, v in data.items():
            if isinstance(v, (dict, list)):
                sub_prefix = f"{prefix}.{k}" if prefix else str(k)
                rows.extend(_flatten_report_rows(v, sub_prefix))
            else:
                rows.append((prefix or "summary", str(k), "" if v is None else str(v)))
    elif isinstance(data, list):
        for idx, item in enumerate(data, start=1):
            if isinstance(item, dict):
                rows.append((f"{prefix}[{idx}]", " | ".join(f"{ik}: {iv}" for ik, iv in item.items()), ""))
            else:
                rows.append((prefix or "list", f"#{idx}", str(item)))
    return rows


def _sanitize_csv_cell(value: str) -> str:
    """Chống CSV/Excel Formula Injection bằng cách thêm dấu nháy đơn trước ký tự công thức."""
    if value and value[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


def _rows_to_csv_bytes(rows: list[tuple[str, str, str]]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Nhóm dữ liệu", "Chỉ số", "Giá trị"])
    writer.writerows(
        (_sanitize_csv_cell(g), _sanitize_csv_cell(k), _sanitize_csv_cell(v))
        for g, k, v in rows
    )
    return buf.getvalue().encode("utf-8-sig")


def _rows_to_xlsx_bytes(rows: list[tuple[str, str, str]], sheet_name: str = "Report") -> bytes:
    """Tạo file .xlsx chuẩn OOXML bằng stdlib zipfile (không cần openpyxl)."""
    all_rows = [("Nhóm dữ liệu", "Chỉ số", "Giá trị"), *rows]
    row_xml_parts: list[str] = []
    for r_idx, row in enumerate(all_rows, start=1):
        cells = []
        for c_idx, val in enumerate(row):
            col_letter = chr(ord("A") + c_idx)
            safe_text = xml_escape(str(val))
            cells.append(f'<c r="{col_letter}{r_idx}" t="inlineStr"><is><t>{safe_text}</t></is></c>')
        row_xml_parts.append(f'<row r="{r_idx}">{"".join(cells)}</row>')

    sheet_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<sheetData>{"".join(row_xml_parts)}</sheetData>'
        "</worksheet>"
    )
    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<sheets><sheet name="{xml_escape(sheet_name[:31])}" sheetId="1" r:id="rId1"/></sheets>'
        "</workbook>"
    )
    content_types_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        "</Types>"
    )
    rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        "</Relationships>"
    )
    wb_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
        "</Relationships>"
    )

    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml)
        zf.writestr("_rels/.rels", rels_xml)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels_xml)
        zf.writestr("xl/worksheets/sheet1.xml", sheet_xml)
    return out.getvalue()


def _rows_to_pdf_bytes(title: str, rows: list[tuple[str, str, str]]) -> bytes:
    """Tạo file PDF báo cáo bằng PyMuPDF."""
    import pymupdf

    doc = pymupdf.open()
    page = doc.new_page()
    y = 48
    page.insert_text((40, y), title, fontsize=14)
    y += 24
    for group, metric, val in rows:
        if y > 780:
            page = doc.new_page()
            y = 48
        line = f"[{group}] {metric}: {val}" if val else f"[{group}] {metric}"
        page.insert_text((40, y), line[:110], fontsize=9)
        y += 14
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def admin_export_statistics_report(
    db: Session,
    section: str = "overview",
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    export_format: str = "xlsx",
) -> Response:
    """Xuất báo cáo tổng hợp số liệu thống kê Admin theo khoảng thời gian chọn (CSV / XLSX / PDF)."""
    section_fetchers = {
        "overview": admin_statistics,
        "ai-matching": admin_ai_matching_statistics,
        "candidate-behavior": admin_candidate_behavior_statistics,
        "growth": admin_growth_statistics,
    }
    fetcher = section_fetchers.get(section, admin_statistics)
    report_data = fetcher(db=db, start_date=start_date, end_date=end_date)
    rows = _flatten_report_rows(report_data)

    date_tag = (end_date or date.today()).isoformat()
    filename = f"cview_{section}_{date_tag}.{export_format}"
    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}

    if export_format == "csv":
        return Response(
            content=_rows_to_csv_bytes(rows),
            media_type="text/csv; charset=utf-8",
            headers=headers,
        )
    if export_format == "pdf":
        return Response(
            content=_rows_to_pdf_bytes(f"CView Admin Report - {section} ({date_tag})", rows),
            media_type="application/pdf",
            headers=headers,
        )
    return Response(
        content=_rows_to_xlsx_bytes(rows, sheet_name=section),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers=headers,
    )

