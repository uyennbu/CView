"""Business logic and SQL queries for Admin statistics & management."""

from datetime import date, datetime, timedelta
from typing import Optional
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session


def admin_list_candidates(
    db: Session,
    search: Optional[str] = None,
    account_status: str = 'ALL',
    cv_filter: str = 'ALL',
    sort_by: str = 'newest',
    limit: int = 20,
    offset: int = 0,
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


def admin_get_candidate_detail(
    candidate_id: UUID,
    db: Session,
):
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


def admin_lock_candidate_account(
    candidate_id: UUID,
    db: Session,
    reason: Optional[str] = None,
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

    db.execute(
        text("""
            UPDATE sessions
            SET is_revoked = TRUE
            WHERE account_id = :account_id AND is_revoked = FALSE
        """),
        {"account_id": str(row["account_id"])},
    )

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


def admin_unlock_candidate_account(
    candidate_id: UUID,
    db: Session,
):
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
            UPDATE sessions
            SET is_revoked = TRUE
            WHERE account_id = :account_id AND is_revoked = FALSE
        """),
        {"account_id": str(row["account_id"])},
    )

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


def admin_list_recruiters(
    db: Session,
    search: Optional[str] = None,
    verification_status: str = 'ALL',
    account_status: str = 'ALL',
    sort_by: str = 'pending_verification_first',
    limit: int = 20,
    offset: int = 0,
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


def admin_get_recruiter_detail(
    recruiter_id: UUID,
    db: Session,
):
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


def admin_verify_company_tax_code(
    company_id: UUID,
    db: Session,
):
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


def admin_reject_company_tax_code(
    company_id: UUID,
    db: Session,
    reason: Optional[str] = None,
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


def admin_lock_recruiter_account(
    recruiter_id: UUID,
    db: Session,
    reason: Optional[str] = None,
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

    db.execute(
        text("""
            UPDATE sessions
            SET is_revoked = TRUE
            WHERE account_id = :account_id AND is_revoked = FALSE
        """),
        {"account_id": str(row["account_id"])},
    )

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


def admin_unlock_recruiter_account(
    recruiter_id: UUID,
    db: Session,
):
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
            UPDATE sessions
            SET is_revoked = TRUE
            WHERE account_id = :account_id AND is_revoked = FALSE
        """),
        {"account_id": str(row["account_id"])},
    )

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

