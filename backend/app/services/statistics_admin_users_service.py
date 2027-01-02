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
    """Phê duyệt xác thực mã số thuế doanh nghiệp (yêu cầu doanh nghiệp đã nhập đủ mã số thuế)."""
    existing = db.execute(
        text("SELECT company_id, name, tax_code FROM companies WHERE company_id = :company_id"),
        {"company_id": str(company_id)},
    ).mappings().first()

    if not existing:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin doanh nghiệp.")
    if not existing["tax_code"] or not str(existing["tax_code"]).strip():
        raise HTTPException(
            status_code=400,
            detail="Doanh nghiệp chưa cập nhật đầy đủ mã số thuế nên chưa thể duyệt xác thực.",
        )

    comp = db.execute(
        text("""
            UPDATE companies
            SET verification_status = 'VERIFIED'
            WHERE company_id = :company_id
            RETURNING company_id, name, tax_code
        """),
        {"company_id": str(company_id)},
    ).mappings().first()

    recruiter_accounts = db.execute(
        text("""
            SELECT account_id FROM recruiter_profiles
            WHERE company_id = :company_id
              AND COALESCE(notify_company_verification, TRUE) IS TRUE
        """),
        {"company_id": str(company_id)},
    ).mappings().all()

    for rec in recruiter_accounts:
        db.execute(
            text("""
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
        text("""
            SELECT account_id FROM recruiter_profiles
            WHERE company_id = :company_id
              AND COALESCE(notify_company_verification, TRUE) IS TRUE
        """),
        {"company_id": str(company_id)},
    ).mappings().all()

    msg = f"Yêu cầu xác thực mã số thuế ({comp['tax_code']}) của {comp['name']} đã bị từ chối."
    if reason and reason.strip():
        msg += f" Lý do: {reason.strip()}"

    for rec in recruiter_accounts:
        db.execute(
            text("""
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


def admin_candidates_analytics(
    db: Session,
    period: str = "14d",
    top_k: int = 10,
) -> dict:
    """Thống kê phân tích sâu về ứng viên cho Admin (tài khoản mới, phân tích CV, điểm match, tìm kiếm, phân bổ & kỹ năng)."""
    normalized_period = period if period in ("14d", "30d", "all") else "14d"
    safe_top_k = max(1, min(30, int(top_k or 10)))

    if normalized_period == "14d":
        acc_filter = "AND a.created_at >= NOW() - INTERVAL '14 days'"
        ca_filter = "WHERE created_at >= NOW() - INTERVAL '14 days'"
        search_filter = "AND created_at >= NOW() - INTERVAL '14 days'"
    elif normalized_period == "30d":
        acc_filter = "AND a.created_at >= NOW() - INTERVAL '30 days'"
        ca_filter = "WHERE created_at >= NOW() - INTERVAL '30 days'"
        search_filter = "AND created_at >= NOW() - INTERVAL '30 days'"
    else:
        acc_filter = ""
        ca_filter = ""
        search_filter = ""

    acc_rows = db.execute(
        text(
            f"""
            SELECT DATE(a.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh') AS d,
                   COUNT(DISTINCT a.account_id) AS cnt
            FROM accounts a
            JOIN account_roles ar ON ar.account_id = a.account_id
            JOIN roles r ON r.role_id = ar.role_id
            WHERE r.role_name = 'CANDIDATE'
              {acc_filter}
            GROUP BY d
            ORDER BY d ASC
            """
        )
    ).mappings().all()

    ca_rows = db.execute(
        text(
            f"""
            SELECT DATE(created_at AT TIME ZONE 'Asia/Ho_Chi_Minh') AS d,
                   COUNT(*) AS cnt
            FROM cv_analyses
            {ca_filter}
            GROUP BY d
            ORDER BY d ASC
            """
        )
    ).mappings().all()

    search_rows = db.execute(
        text(
            f"""
            SELECT DATE(created_at AT TIME ZONE 'Asia/Ho_Chi_Minh') AS d,
                   COUNT(*) AS cnt
            FROM activity_logs
            WHERE action_type = 'SEARCH_JOB'
              {search_filter}
            GROUP BY d
            ORDER BY d ASC
            """
        )
    ).mappings().all()

    today = date.today()
    if normalized_period == "14d":
        start_date = today - timedelta(days=13)
    elif normalized_period == "30d":
        start_date = today - timedelta(days=29)
    else:
        candidates_dates = [today - timedelta(days=13)]
        for r in (acc_rows, ca_rows, search_rows):
            if r and r[0]["d"]:
                candidates_dates.append(r[0]["d"])
        start_date = min(candidates_dates)
        if start_date > today:
            start_date = today

    total_days = (today - start_date).days + 1
    day_keys = [start_date + timedelta(days=i) for i in range(total_days)]

    acc_map = {r["d"]: int(r["cnt"] or 0) for r in acc_rows}
    ca_map = {r["d"]: int(r["cnt"] or 0) for r in ca_rows}
    search_map = {r["d"]: int(r["cnt"] or 0) for r in search_rows}

    match_row = db.execute(
        text(
            """
            SELECT
                COUNT(*) AS total_pairs,
                COALESCE(ROUND(AVG(overall_score), 1), 0.0) AS avg_score,
                COUNT(*) FILTER (WHERE overall_score < 50) AS below_50,
                COUNT(*) FILTER (WHERE overall_score >= 50 AND overall_score < 70) AS from_50_to_70,
                COUNT(*) FILTER (WHERE overall_score >= 70 AND overall_score <= 85) AS from_70_to_85,
                COUNT(*) FILTER (WHERE overall_score > 85) AS above_85
            FROM matched_results
            """
        )
    ).mappings().one()
    total_pairs = int(match_row["total_pairs"] or 0)
    match_score_distribution = [
        {
            "bucket": "BELOW_50",
            "label": "< 50",
            "count": int(match_row["below_50"] or 0),
            "percentage": round((match_row["below_50"] or 0) * 100.0 / total_pairs, 1) if total_pairs else 0.0,
        },
        {
            "bucket": "FROM_50_TO_70",
            "label": "50 - 70",
            "count": int(match_row["from_50_to_70"] or 0),
            "percentage": round((match_row["from_50_to_70"] or 0) * 100.0 / total_pairs, 1) if total_pairs else 0.0,
        },
        {
            "bucket": "FROM_70_TO_85",
            "label": "70 - 85",
            "count": int(match_row["from_70_to_85"] or 0),
            "percentage": round((match_row["from_70_to_85"] or 0) * 100.0 / total_pairs, 1) if total_pairs else 0.0,
        },
        {
            "bucket": "ABOVE_85",
            "label": "> 85",
            "count": int(match_row["above_85"] or 0),
            "percentage": round((match_row["above_85"] or 0) * 100.0 / total_pairs, 1) if total_pairs else 0.0,
        },
    ]

    exp_row = db.execute(
        text(
            """
            SELECT
                COUNT(*) FILTER (WHERE years_of_experience < 1) AS under_1,
                COUNT(*) FILTER (WHERE years_of_experience >= 1 AND years_of_experience < 3) AS y_1_3,
                COUNT(*) FILTER (WHERE years_of_experience >= 3 AND years_of_experience < 5) AS y_3_5,
                COUNT(*) FILTER (WHERE years_of_experience >= 5) AS over_5
            FROM candidate_profiles
            """
        )
    ).mappings().one()
    experience_distribution = [
        {"label": "Dưới 1 năm", "count": int(exp_row["under_1"] or 0)},
        {"label": "1 - 3 năm", "count": int(exp_row["y_1_3"] or 0)},
        {"label": "3 - 5 năm", "count": int(exp_row["y_3_5"] or 0)},
        {"label": "Trên 5 năm", "count": int(exp_row["over_5"] or 0)},
    ]

    edu_labels = {
        "HIGH_SCHOOL": "THPT",
        "ASSOCIATE": "Cao đẳng",
        "BACHELOR": "Đại học / Cử nhân",
        "MASTER": "Thạc sĩ",
        "DOCTORATE": "Tiến sĩ",
        "OTHER": "Khác",
    }
    edu_rows = db.execute(
        text(
            """
            SELECT education_level, COUNT(*) AS cnt
            FROM candidate_profiles
            GROUP BY education_level
            ORDER BY cnt DESC
            """
        )
    ).mappings().all()
    education_distribution = [
        {
            "code": r["education_level"],
            "label": edu_labels.get(r["education_level"], r["education_level"]),
            "count": int(r["cnt"] or 0),
        }
        for r in edu_rows
    ]

    loc_rows = db.execute(
        text(
            """
            SELECT COALESCE(NULLIF(TRIM(addr.city), ''), 'Chưa cập nhật') AS city_label,
                   COUNT(*) AS cnt
            FROM candidate_profiles cp
            LEFT JOIN addresses addr ON addr.address_id = cp.address_id
            GROUP BY city_label
            ORDER BY cnt DESC, city_label ASC
            LIMIT 10
            """
        )
    ).mappings().all()
    location_distribution = [
        {"label": r["city_label"], "count": int(r["cnt"] or 0)}
        for r in loc_rows
    ]

    prof_rows = db.execute(
        text(
            """
            SELECT COALESCE(NULLIF(TRIM(current_job_title), ''), 'Chưa cập nhật') AS profession,
                   COUNT(*) AS cnt
            FROM candidate_profiles
            GROUP BY profession
            ORDER BY cnt DESC, profession ASC
            LIMIT 10
            """
        )
    ).mappings().all()
    profession_distribution = [
        {"label": r["profession"], "count": int(r["cnt"] or 0)}
        for r in prof_rows
    ]

    skill_rows = db.execute(
        text(
            """
            WITH all_cand_skills AS (
                SELECT cp.candidate_id,
                       TRIM(skill_elem) AS raw_skill
                FROM candidate_profiles cp,
                     jsonb_array_elements_text(
                         CASE
                             WHEN cp.skills IS NOT NULL AND jsonb_typeof(cp.skills) = 'array'
                             THEN cp.skills
                             ELSE '[]'::jsonb
                         END
                     ) AS skill_elem
                WHERE TRIM(skill_elem) <> ''
                UNION
                SELECT r.candidate_id,
                       TRIM(s.skill_name) AS raw_skill
                FROM resume_skills rs
                JOIN resumes r ON r.resume_id = rs.resume_id
                JOIN skills s ON s.skill_id = rs.skill_id
                WHERE TRIM(s.skill_name) <> ''
            ),
            dedup AS (
                SELECT DISTINCT candidate_id,
                       LOWER(raw_skill) AS norm_skill,
                       MIN(raw_skill) OVER (PARTITION BY LOWER(raw_skill)) AS display_name
                FROM all_cand_skills
            )
            SELECT display_name AS skill_name,
                   COUNT(DISTINCT candidate_id) AS candidates_count
            FROM dedup
            GROUP BY norm_skill, display_name
            ORDER BY candidates_count DESC, display_name ASC
            LIMIT :top_k
            """
        ),
        {"top_k": safe_top_k},
    ).mappings().all()
    top_skills = [
        {"skill_name": r["skill_name"], "candidates_count": int(r["candidates_count"] or 0)}
        for r in skill_rows
    ]

    return {
        "period": normalized_period,
        "top_k": safe_top_k,
        "new_accounts_by_date": [
            {"date": d.isoformat(), "label": d.strftime("%d/%m"), "count": acc_map.get(d, 0)}
            for d in day_keys
        ],
        "cv_analyses_by_date": [
            {"date": d.isoformat(), "label": d.strftime("%d/%m"), "count": ca_map.get(d, 0)}
            for d in day_keys
        ],
        "job_searches_by_date": [
            {"date": d.isoformat(), "label": d.strftime("%d/%m"), "count": search_map.get(d, 0)}
            for d in day_keys
        ],
        "match_score_distribution": match_score_distribution,
        "avg_match_score": float(match_row["avg_score"] or 0.0),
        "total_match_pairs": total_pairs,
        "experience_distribution": experience_distribution,
        "education_distribution": education_distribution,
        "location_distribution": location_distribution,
        "profession_distribution": profession_distribution,
        "top_skills": top_skills,
    }


def admin_recruiters_analytics(
    db: Session,
    period: str = "14d",
    ranking_period: str = "month",
    skill_domain_id: Optional[int] = None,
    top_k: int = 10,
) -> dict:
    """Thống kê phân tích sâu về nhà tuyển dụng, doanh nghiệp và tin tuyển dụng cho Admin."""
    normalized_period = period if period in ("14d", "30d", "all") else "14d"
    normalized_rank = ranking_period if ranking_period in ("week", "month", "all") else "month"
    safe_top_k = max(1, min(30, int(top_k or 10)))

    job_sum_row = db.execute(
        text(
            """
            SELECT
                COUNT(*) AS total_jobs,
                COUNT(*) FILTER (WHERE approval_status = 'APPROVED' AND deadline >= NOW()) AS active_jobs,
                COUNT(*) FILTER (WHERE approval_status = 'APPROVED') AS approved_jobs,
                COUNT(*) FILTER (WHERE approval_status = 'PENDING') AS pending_jobs
            FROM job_posts
            """
        )
    ).mappings().one()

    if normalized_period == "14d":
        job_date_filter = "WHERE created_at >= NOW() - INTERVAL '14 days'"
    elif normalized_period == "30d":
        job_date_filter = "WHERE created_at >= NOW() - INTERVAL '30 days'"
    else:
        job_date_filter = ""

    job_date_rows = db.execute(
        text(
            f"""
            SELECT DATE(created_at AT TIME ZONE 'Asia/Ho_Chi_Minh') AS d,
                   COUNT(*) AS cnt
            FROM job_posts
            {job_date_filter}
            GROUP BY d
            ORDER BY d ASC
            """
        )
    ).mappings().all()

    today = date.today()
    if normalized_period == "14d":
        start_date = today - timedelta(days=13)
    elif normalized_period == "30d":
        start_date = today - timedelta(days=29)
    else:
        start_date = job_date_rows[0]["d"] if job_date_rows and job_date_rows[0]["d"] else (today - timedelta(days=13))
        if start_date > today:
            start_date = today
    total_days = (today - start_date).days + 1
    day_keys = [start_date + timedelta(days=i) for i in range(total_days)]
    job_date_map = {r["d"]: int(r["cnt"] or 0) for r in job_date_rows}

    # Reach per job post & histogram
    reach_rows = db.execute(
        text(
            """
            WITH job_reach AS (
                SELECT jp.job_post_id,
                       COUNT(al.activity_id) AS reach_cnt
                FROM job_posts jp
                LEFT JOIN activity_logs al
                  ON al.target_entity = 'JOB_POST'
                 AND al.target_id = CAST(jp.job_post_id AS VARCHAR)
                 AND al.action_type IN ('VIEW_JOB', 'SAVE_JOB', 'APPLY_JOB')
                GROUP BY jp.job_post_id
            )
            SELECT
                COALESCE(ROUND(AVG(reach_cnt), 1), 0.0) AS avg_reach,
                COALESCE(SUM(reach_cnt), 0) AS total_reach,
                COUNT(*) FILTER (WHERE reach_cnt = 0) AS b0,
                COUNT(*) FILTER (WHERE reach_cnt >= 1 AND reach_cnt <= 10) AS b1_10,
                COUNT(*) FILTER (WHERE reach_cnt >= 11 AND reach_cnt <= 50) AS b11_50,
                COUNT(*) FILTER (WHERE reach_cnt >= 51 AND reach_cnt <= 100) AS b51_100,
                COUNT(*) FILTER (WHERE reach_cnt > 100) AS b_over_100
            FROM job_reach
            """
        )
    ).mappings().one()

    reach_histogram = [
        {"label": "0 lượt", "count": int(reach_rows["b0"] or 0)},
        {"label": "1 - 10", "count": int(reach_rows["b1_10"] or 0)},
        {"label": "11 - 50", "count": int(reach_rows["b11_50"] or 0)},
        {"label": "51 - 100", "count": int(reach_rows["b51_100"] or 0)},
        {"label": "> 100", "count": int(reach_rows["b_over_100"] or 0)},
    ]

    # Company distributions
    comp_loc_rows = db.execute(
        text(
            """
            SELECT COALESCE(NULLIF(TRIM(addr.city), ''), 'Chưa cập nhật') AS label,
                   COUNT(*) AS cnt
            FROM companies c
            LEFT JOIN addresses addr ON addr.address_id = c.address_id
            GROUP BY label
            ORDER BY cnt DESC, label ASC
            LIMIT 10
            """
        )
    ).mappings().all()

    comp_ind_rows = db.execute(
        text(
            """
            SELECT COALESCE(NULLIF(TRIM(industry), ''), 'Chưa cập nhật') AS label,
                   COUNT(*) AS cnt
            FROM companies
            GROUP BY label
            ORDER BY cnt DESC, label ASC
            LIMIT 10
            """
        )
    ).mappings().all()

    job_dom_rows = db.execute(
        text(
            """
            SELECT d.domain_id,
                   d.domain_name AS label,
                   COUNT(DISTINCT jd.job_post_id) AS cnt
            FROM domains d
            LEFT JOIN job_domains jd ON jd.domain_id = d.domain_id
            GROUP BY d.domain_id, d.domain_name
            ORDER BY cnt DESC, d.domain_name ASC
            """
        )
    ).mappings().all()

    # Reach ranking filter
    if normalized_rank == "week":
        rank_time_cond = "AND al.created_at >= NOW() - INTERVAL '7 days'"
    elif normalized_rank == "month":
        rank_time_cond = "AND al.created_at >= NOW() - INTERVAL '30 days'"
    else:
        rank_time_cond = ""

    comp_rank_rows = db.execute(
        text(
            f"""
            SELECT c.company_id,
                   c.name,
                   COUNT(DISTINCT jp.job_post_id) AS jobs_count,
                   COUNT(al.activity_id) AS reach_count
            FROM companies c
            LEFT JOIN job_posts jp ON jp.company_id = c.company_id
            LEFT JOIN activity_logs al
              ON al.target_entity = 'JOB_POST'
             AND al.target_id = CAST(jp.job_post_id AS VARCHAR)
             AND al.action_type IN ('VIEW_JOB', 'SAVE_JOB', 'APPLY_JOB')
             {rank_time_cond}
            GROUP BY c.company_id, c.name
            ORDER BY reach_count DESC, jobs_count DESC, c.name ASC
            """
        )
    ).mappings().all()

    dom_rank_rows = db.execute(
        text(
            f"""
            SELECT d.domain_id,
                   d.domain_name,
                   COUNT(DISTINCT jp.job_post_id) AS jobs_count,
                   COUNT(al.activity_id) AS reach_count
            FROM domains d
            LEFT JOIN job_domains jd ON jd.domain_id = d.domain_id
            LEFT JOIN job_posts jp ON jp.job_post_id = jd.job_post_id
            LEFT JOIN activity_logs al
              ON al.target_entity = 'JOB_POST'
             AND al.target_id = CAST(jp.job_post_id AS VARCHAR)
             AND al.action_type IN ('VIEW_JOB', 'SAVE_JOB', 'APPLY_JOB')
             {rank_time_cond}
            GROUP BY d.domain_id, d.domain_name
            ORDER BY reach_count DESC, jobs_count DESC, d.domain_name ASC
            """
        )
    ).mappings().all()

    # Top job skills (overall or by domain)
    if skill_domain_id is not None:
        skill_rows = db.execute(
            text(
                """
                SELECT s.skill_name,
                       COUNT(DISTINCT js.job_post_id) AS jobs_count
                FROM job_skills js
                JOIN skills s ON s.skill_id = js.skill_id
                JOIN job_domains jd ON jd.job_post_id = js.job_post_id
                WHERE jd.domain_id = :domain_id
                GROUP BY s.skill_id, s.skill_name
                ORDER BY jobs_count DESC, s.skill_name ASC
                LIMIT :top_k
                """
            ),
            {"domain_id": skill_domain_id, "top_k": safe_top_k},
        ).mappings().all()
    else:
        skill_rows = db.execute(
            text(
                """
                SELECT s.skill_name,
                       COUNT(DISTINCT js.job_post_id) AS jobs_count
                FROM job_skills js
                JOIN skills s ON s.skill_id = js.skill_id
                GROUP BY s.skill_id, s.skill_name
                ORDER BY jobs_count DESC, s.skill_name ASC
                LIMIT :top_k
                """
            ),
            {"top_k": safe_top_k},
        ).mappings().all()

    # Job distributions: experience, workplace, job_type, salary
    exp_row = db.execute(
        text(
            """
            SELECT
                COUNT(*) FILTER (WHERE experience_years_min = 0) AS y0,
                COUNT(*) FILTER (WHERE experience_years_min > 0 AND experience_years_min <= 2) AS y1_2,
                COUNT(*) FILTER (WHERE experience_years_min > 2 AND experience_years_min <= 5) AS y3_5,
                COUNT(*) FILTER (WHERE experience_years_min > 5) AS y_over_5
            FROM job_posts
            """
        )
    ).mappings().one()
    job_experience_distribution = [
        {"label": "Không yêu cầu (0 năm)", "count": int(exp_row["y0"] or 0)},
        {"label": "1 - 2 năm", "count": int(exp_row["y1_2"] or 0)},
        {"label": "3 - 5 năm", "count": int(exp_row["y3_5"] or 0)},
        {"label": "Trên 5 năm", "count": int(exp_row["y_over_5"] or 0)},
    ]

    workplace_labels = {
        "ONSITE": "Tại văn phòng",
        "REMOTE": "Từ xa",
        "HYBRID": "Linh hoạt",
    }
    wp_rows = db.execute(
        text("SELECT workplace_type, COUNT(*) AS cnt FROM job_posts GROUP BY workplace_type ORDER BY cnt DESC")
    ).mappings().all()
    job_workplace_distribution = [
        {"label": workplace_labels.get(r["workplace_type"], r["workplace_type"]), "count": int(r["cnt"] or 0)}
        for r in wp_rows
    ]

    job_type_labels = {
        "FULL_TIME": "Toàn thời gian",
        "PART_TIME": "Bán thời gian",
        "INTERNSHIP": "Thực tập",
        "CONTRACT": "Hợp đồng",
        "FREELANCE": "Tự do",
    }
    jt_rows = db.execute(
        text("SELECT job_type, COUNT(*) AS cnt FROM job_posts GROUP BY job_type ORDER BY cnt DESC")
    ).mappings().all()
    job_type_distribution = [
        {"label": job_type_labels.get(r["job_type"], r["job_type"]), "count": int(r["cnt"] or 0)}
        for r in jt_rows
    ]

    sal_row = db.execute(
        text(
            """
            SELECT
                COUNT(*) FILTER (WHERE is_salary_negotiable IS TRUE OR (salary_min IS NULL AND salary_max IS NULL)) AS negotiable,
                COUNT(*) FILTER (WHERE is_salary_negotiable IS FALSE AND COALESCE(salary_max, salary_min) < 10000000) AS under_10m,
                COUNT(*) FILTER (WHERE is_salary_negotiable IS FALSE AND COALESCE(salary_max, salary_min) >= 10000000 AND COALESCE(salary_max, salary_min) <= 20000000) AS m_10_20,
                COUNT(*) FILTER (WHERE is_salary_negotiable IS FALSE AND COALESCE(salary_max, salary_min) > 20000000 AND COALESCE(salary_max, salary_min) <= 35000000) AS m_20_35,
                COUNT(*) FILTER (WHERE is_salary_negotiable IS FALSE AND COALESCE(salary_max, salary_min) > 35000000) AS over_35m
            FROM job_posts
            """
        )
    ).mappings().one()
    job_salary_distribution = [
        {"label": "Thỏa thuận", "count": int(sal_row["negotiable"] or 0)},
        {"label": "Dưới 10 triệu", "count": int(sal_row["under_10m"] or 0)},
        {"label": "10 - 20 triệu", "count": int(sal_row["m_10_20"] or 0)},
        {"label": "20 - 35 triệu", "count": int(sal_row["m_20_35"] or 0)},
        {"label": "Trên 35 triệu", "count": int(sal_row["over_35m"] or 0)},
    ]

    return {
        "period": normalized_period,
        "ranking_period": normalized_rank,
        "skill_domain_id": skill_domain_id,
        "top_k": safe_top_k,
        "job_summary": {
            "total_jobs": int(job_sum_row["total_jobs"] or 0),
            "active_jobs": int(job_sum_row["active_jobs"] or 0),
            "approved_jobs": int(job_sum_row["approved_jobs"] or 0),
            "pending_jobs": int(job_sum_row["pending_jobs"] or 0),
        },
        "jobs_by_date": [
            {"date": d.isoformat(), "label": d.strftime("%d/%m"), "count": job_date_map.get(d, 0)}
            for d in day_keys
        ],
        "reach_summary": {
            "avg_reach": float(reach_rows["avg_reach"] or 0.0),
            "total_reach": int(reach_rows["total_reach"] or 0),
            "histogram": reach_histogram,
        },
        "company_location_distribution": [
            {"label": r["label"], "count": int(r["cnt"] or 0)} for r in comp_loc_rows
        ],
        "company_industry_distribution": [
            {"label": r["label"], "count": int(r["cnt"] or 0)} for r in comp_ind_rows
        ],
        "job_domain_distribution": [
            {"domain_id": r["domain_id"], "label": r["label"], "count": int(r["cnt"] or 0)}
            for r in job_dom_rows
            if int(r["cnt"] or 0) > 0
        ],
        "company_reach_ranking": [
            {
                "company_id": str(r["company_id"]),
                "name": r["name"],
                "jobs_count": int(r["jobs_count"] or 0),
                "reach_count": int(r["reach_count"] or 0),
            }
            for r in comp_rank_rows
        ],
        "domain_reach_ranking": [
            {
                "domain_id": r["domain_id"],
                "domain_name": r["domain_name"],
                "jobs_count": int(r["jobs_count"] or 0),
                "reach_count": int(r["reach_count"] or 0),
            }
            for r in dom_rank_rows
        ],
        "domains": [
            {"domain_id": r["domain_id"], "domain_name": r["label"]}
            for r in job_dom_rows
        ],
        "top_job_skills": [
            {"skill_name": r["skill_name"], "jobs_count": int(r["jobs_count"] or 0)}
            for r in skill_rows
        ],
        "job_experience_distribution": job_experience_distribution,
        "job_workplace_distribution": job_workplace_distribution,
        "job_type_distribution": job_type_distribution,
        "job_salary_distribution": job_salary_distribution,
    }

