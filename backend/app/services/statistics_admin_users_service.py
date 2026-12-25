"""Business logic and SQL queries for Admin statistics & management."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session


def _escape_like(value: str) -> str:
    """Escape các ký tự đặc biệt của LIKE/ILIKE để tránh wildcard injection (OWASP) và khớp sai dấu '_'."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _try_parse_uuid(value: str) -> Optional[str]:
    """Trả về chuỗi UUID chuẩn hóa nếu value là UUID hợp lệ (tối ưu tra cứu qua PK index)."""
    try:
        return str(UUID(value))
    except (ValueError, AttributeError):
        return None


def _parse_iso_dt(value: Optional[str]) -> Optional[datetime]:
    """Chuyển chuỗi timestamp ISO-8601 từ JSONB PostgreSQL về đối tượng datetime của Python."""
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    return datetime.fromisoformat(value)


def admin_list_candidates(
    db: Session,
    search: Optional[str] = None,
    account_status: str = "ALL",
    cv_filter: str = "ALL",
    sort_by: str = "newest",
    limit: int = 20,
    offset: int = 0,
):
    """Lấy KPI tổng quan và danh sách quản lý thông tin ứng viên cho trang Admin (/admin/candidates)."""
    order_map = {
        "newest": "fc.joined_at DESC",
        "oldest": "fc.joined_at ASC",
        "last_active": "last_active_at DESC NULLS LAST",
        "most_analyses": "analyzed_cv_count DESC, fc.joined_at DESC",
    }
    if sort_by not in order_map:
        raise HTTPException(status_code=400, detail="Tham số sắp xếp không hợp lệ.")

    # Tối ưu KPI: bỏ COUNT(DISTINCT) vì candidate_id là PK và join accounts 1:1 qua UNIQUE FK;
    # bỏ JOIN resumes thừa vì cv_analyses.resume_id là FK NOT NULL tham chiếu resumes.
    kpi_row = db.execute(
        text("""
            SELECT
                COUNT(*) AS total_candidates,
                COUNT(*) FILTER (WHERE a.status = 'ACTIVE') AS active_candidates,
                COUNT(*) FILTER (WHERE a.status = 'SUSPENDED') AS locked_candidates,
                (SELECT COUNT(*) FROM cv_analyses) AS total_cv_analyses
            FROM candidate_profiles cp
            JOIN accounts a ON a.account_id = cp.account_id
        """)
    ).mappings().one()

    conditions = ["1=1"]
    params: dict = {"limit": limit, "offset": offset}
    has_filters = False

    if search and search.strip():
        has_filters = True
        raw_search = search.strip()
        kw_uuid = _try_parse_uuid(raw_search)
        if kw_uuid:
            conditions.append(
                "(cp.candidate_id = CAST(:kw_uuid AS UUID) OR a.account_id = CAST(:kw_uuid AS UUID))"
            )
            params["kw_uuid"] = kw_uuid
        else:
            conditions.append(r"""
                (
                    cp.full_name ILIKE :kw ESCAPE '\'
                    OR a.email ILIKE :kw ESCAPE '\'
                    OR a.username ILIKE :kw ESCAPE '\'
                    OR CAST(cp.candidate_id AS TEXT) ILIKE :kw ESCAPE '\'
                    OR CAST(a.account_id AS TEXT) ILIKE :kw ESCAPE '\'
                )
            """)
            params["kw"] = f"%{_escape_like(raw_search)}%"

    if account_status == "LOCKED":
        has_filters = True
        conditions.append("a.status = 'SUSPENDED'")
    elif account_status != "ALL":
        has_filters = True
        conditions.append("a.status = :acc_status")
        params["acc_status"] = account_status

    # Dùng semi-join / anti-join (EXISTS / NOT EXISTS) thay cho GROUP BY toàn bảng resumes & cv_analyses
    if cv_filter == "HAS_CV":
        has_filters = True
        conditions.append(
            "EXISTS (SELECT 1 FROM resumes r WHERE r.candidate_id = cp.candidate_id)"
        )
    elif cv_filter == "NO_CV":
        has_filters = True
        conditions.append(
            "NOT EXISTS (SELECT 1 FROM resumes r WHERE r.candidate_id = cp.candidate_id)"
        )
    elif cv_filter == "ANALYZED":
        has_filters = True
        conditions.append("""
            EXISTS (
                SELECT 1
                FROM resumes r
                JOIN cv_analyses ca ON ca.resume_id = r.resume_id
                WHERE r.candidate_id = cp.candidate_id
            )
        """)

    where_clause = " AND ".join(conditions)
    total_count_expr = "COUNT(*) OVER() AS _total_count" if has_filters else "NULL::BIGINT AS _total_count"

    # Phân trang trước (page_rows) rồi mới tổng hợp thống kê phụ 1 lần duy nhất CHỈ cho các dòng trên trang hiện tại
    # (tránh vừa quét toàn bảng trước LIMIT, vừa tránh lặp N lần Seq Scan khi các cột FK chưa có index).
    # Riêng sort_by='last_active' hoặc 'most_analyses' mới tổng hợp cột sort trước LIMIT trên tập đã lọc.
    filtered_cte = f"""
        filtered_candidates AS (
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
                cp.current_job_title,
                cp.years_of_experience,
                cp.education_level,
                cp.address_id
            FROM candidate_profiles cp
            JOIN accounts a ON a.account_id = cp.account_id
            WHERE {where_clause}
        )
    """

    page_cv_cte = """
        page_cv_stat AS (
            SELECT
                r.candidate_id,
                COUNT(*) AS resumes_count,
                COALESCE(SUM(ca_agg.cnt), 0) AS analyzed_cv_count
            FROM resumes r
            LEFT JOIN (
                SELECT ca.resume_id, COUNT(*) AS cnt
                FROM cv_analyses ca
                JOIN resumes r2 ON r2.resume_id = ca.resume_id
                WHERE r2.candidate_id IN (SELECT candidate_id FROM page_rows)
                GROUP BY ca.resume_id
            ) ca_agg ON ca_agg.resume_id = r.resume_id
            WHERE r.candidate_id IN (SELECT candidate_id FROM page_rows)
            GROUP BY r.candidate_id
        )
    """
    page_saved_cte = """
        page_saved_stat AS (
            SELECT
                sj.candidate_id,
                COUNT(*) AS saved_jobs_count
            FROM saved_jobs sj
            WHERE sj.candidate_id IN (SELECT candidate_id FROM page_rows)
            GROUP BY sj.candidate_id
        )
    """
    page_activity_cte = """
        page_activity_stat AS (
            SELECT
                s.account_id,
                MAX(al.created_at) AS last_activity_at
            FROM sessions s
            JOIN activity_logs al ON al.sessions_id = s.session_id
            WHERE s.account_id IN (SELECT account_id FROM page_rows)
            GROUP BY s.account_id
        )
    """

    if sort_by == "last_active":
        data_sql = f"""
            WITH {filtered_cte},
            activity_stat AS (
                SELECT
                    s.account_id,
                    MAX(al.created_at) AS last_activity_at
                FROM sessions s
                JOIN activity_logs al ON al.sessions_id = s.session_id
                WHERE s.account_id IN (SELECT account_id FROM filtered_candidates)
                GROUP BY s.account_id
            ),
            page_rows AS (
                SELECT
                    fc.*,
                    COALESCE(act.last_activity_at, fc.last_login_at, fc.joined_at) AS last_active_at,
                    {total_count_expr},
                    ROW_NUMBER() OVER (
                        ORDER BY
                            COALESCE(act.last_activity_at, fc.last_login_at, fc.joined_at) DESC NULLS LAST,
                            fc.candidate_id ASC
                    ) AS _ord
                FROM filtered_candidates fc
                LEFT JOIN activity_stat act ON act.account_id = fc.account_id
                ORDER BY last_active_at DESC NULLS LAST, fc.candidate_id ASC
                LIMIT :limit OFFSET :offset
            ),
            {page_cv_cte},
            {page_saved_cte}
            SELECT
                p.candidate_id,
                p.account_id,
                p.username,
                p.full_name,
                p.email,
                p.phone_number,
                p.raw_status,
                p.last_login_at,
                p.joined_at,
                COALESCE(NULLIF(TRIM(p.current_job_title), ''), 'Không xác định') AS target_position,
                p.years_of_experience,
                p.education_level,
                COALESCE(NULLIF(TRIM(addr.city), ''), 'Không xác định') AS city,
                COALESCE(cv_stat.resumes_count, 0) AS resumes_count,
                COALESCE(cv_stat.analyzed_cv_count, 0) AS analyzed_cv_count,
                COALESCE(saved_stat.saved_jobs_count, 0) AS saved_jobs_count,
                p.last_active_at,
                p._total_count
            FROM page_rows p
            LEFT JOIN addresses addr ON addr.address_id = p.address_id
            LEFT JOIN page_cv_stat cv_stat ON cv_stat.candidate_id = p.candidate_id
            LEFT JOIN page_saved_stat saved_stat ON saved_stat.candidate_id = p.candidate_id
            ORDER BY p._ord
        """
    elif sort_by == "most_analyses":
        data_sql = f"""
            WITH {filtered_cte},
            cv_stat AS (
                SELECT
                    r.candidate_id,
                    COUNT(*) AS resumes_count,
                    COALESCE(SUM(ca_agg.cnt), 0) AS analyzed_cv_count
                FROM resumes r
                LEFT JOIN (
                    SELECT resume_id, COUNT(*) AS cnt
                    FROM cv_analyses
                    GROUP BY resume_id
                ) ca_agg ON ca_agg.resume_id = r.resume_id
                WHERE r.candidate_id IN (SELECT candidate_id FROM filtered_candidates)
                GROUP BY r.candidate_id
            ),
            page_rows AS (
                SELECT
                    fc.*,
                    COALESCE(cv.resumes_count, 0) AS resumes_count,
                    COALESCE(cv.analyzed_cv_count, 0) AS analyzed_cv_count,
                    {total_count_expr},
                    ROW_NUMBER() OVER (
                        ORDER BY
                            COALESCE(cv.analyzed_cv_count, 0) DESC,
                            fc.joined_at DESC,
                            fc.candidate_id ASC
                    ) AS _ord
                FROM filtered_candidates fc
                LEFT JOIN cv_stat cv ON cv.candidate_id = fc.candidate_id
                ORDER BY analyzed_cv_count DESC, fc.joined_at DESC, fc.candidate_id ASC
                LIMIT :limit OFFSET :offset
            ),
            {page_saved_cte},
            {page_activity_cte}
            SELECT
                p.candidate_id,
                p.account_id,
                p.username,
                p.full_name,
                p.email,
                p.phone_number,
                p.raw_status,
                p.last_login_at,
                p.joined_at,
                COALESCE(NULLIF(TRIM(p.current_job_title), ''), 'Không xác định') AS target_position,
                p.years_of_experience,
                p.education_level,
                COALESCE(NULLIF(TRIM(addr.city), ''), 'Không xác định') AS city,
                p.resumes_count,
                p.analyzed_cv_count,
                COALESCE(saved_stat.saved_jobs_count, 0) AS saved_jobs_count,
                COALESCE(activity_stat.last_activity_at, p.last_login_at, p.joined_at) AS last_active_at,
                p._total_count
            FROM page_rows p
            LEFT JOIN addresses addr ON addr.address_id = p.address_id
            LEFT JOIN page_saved_stat saved_stat ON saved_stat.candidate_id = p.candidate_id
            LEFT JOIN page_activity_stat activity_stat ON activity_stat.account_id = p.account_id
            ORDER BY p._ord
        """
    else:
        order_clause = order_map[sort_by]
        data_sql = f"""
            WITH {filtered_cte},
            page_rows AS (
                SELECT
                    fc.*,
                    {total_count_expr},
                    ROW_NUMBER() OVER (ORDER BY {order_clause}, fc.candidate_id ASC) AS _ord
                FROM filtered_candidates fc
                ORDER BY {order_clause}, fc.candidate_id ASC
                LIMIT :limit OFFSET :offset
            ),
            {page_cv_cte},
            {page_saved_cte},
            {page_activity_cte}
            SELECT
                p.candidate_id,
                p.account_id,
                p.username,
                p.full_name,
                p.email,
                p.phone_number,
                p.raw_status,
                p.last_login_at,
                p.joined_at,
                COALESCE(NULLIF(TRIM(p.current_job_title), ''), 'Không xác định') AS target_position,
                p.years_of_experience,
                p.education_level,
                COALESCE(NULLIF(TRIM(addr.city), ''), 'Không xác định') AS city,
                COALESCE(cv_stat.resumes_count, 0) AS resumes_count,
                COALESCE(cv_stat.analyzed_cv_count, 0) AS analyzed_cv_count,
                COALESCE(saved_stat.saved_jobs_count, 0) AS saved_jobs_count,
                COALESCE(activity_stat.last_activity_at, p.last_login_at, p.joined_at) AS last_active_at,
                p._total_count
            FROM page_rows p
            LEFT JOIN addresses addr ON addr.address_id = p.address_id
            LEFT JOIN page_cv_stat cv_stat ON cv_stat.candidate_id = p.candidate_id
            LEFT JOIN page_saved_stat saved_stat ON saved_stat.candidate_id = p.candidate_id
            LEFT JOIN page_activity_stat activity_stat ON activity_stat.account_id = p.account_id
            ORDER BY p._ord
        """

    rows = db.execute(text(data_sql), params).mappings().all()

    if not has_filters:
        total_filtered = int(kpi_row["total_candidates"] or 0)
    elif rows:
        total_filtered = int(rows[0]["_total_count"] or 0)
    elif offset == 0 and limit > 0:
        total_filtered = 0
    else:
        # Chỉ chạy COUNT(*) fallback khi trang vượt quá tổng số bản ghi (rows rỗng & offset > 0)
        total_filtered = db.execute(
            text(f"""
                SELECT COUNT(*)
                FROM candidate_profiles cp
                JOIN accounts a ON a.account_id = cp.account_id
                WHERE {where_clause}
            """),
            params,
        ).scalar() or 0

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
    """Xem chi tiết hồ sơ ứng viên (nút 'Xem hồ sơ'): gộp 6 truy vấn thành 1 round-trip duy nhất."""
    row = db.execute(
        text("""
            WITH profile AS (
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
            ),
            candidate_resumes_raw AS (
                SELECT
                    r.resume_id,
                    r.title,
                    r.file_name,
                    r.file_url,
                    r.file_size_bytes,
                    r.created_at
                FROM resumes r
                WHERE r.candidate_id = (SELECT candidate_id FROM profile)
            ),
            candidate_resume_analysis_counts AS (
                SELECT ca.resume_id, COUNT(*) AS cnt
                FROM cv_analyses ca
                WHERE ca.resume_id IN (SELECT resume_id FROM candidate_resumes_raw)
                GROUP BY ca.resume_id
            ),
            candidate_resumes AS (
                SELECT
                    r.resume_id,
                    r.title,
                    r.file_name,
                    r.file_url,
                    r.file_size_bytes,
                    r.created_at,
                    COALESCE(c.cnt, 0) AS analyses_count
                FROM candidate_resumes_raw r
                LEFT JOIN candidate_resume_analysis_counts c ON c.resume_id = r.resume_id
            )
            SELECT
                p.*,
                COALESCE(resumes_agg.items, '[]'::jsonb) AS resumes_json,
                COALESCE(skills_agg.items, '[]'::jsonb) AS extracted_skills_json,
                COALESCE(analyses_agg.items, '[]'::jsonb) AS cv_analyses_json,
                COALESCE(saved_agg.items, '[]'::jsonb) AS saved_jobs_json,
                COALESCE(apps_agg.items, '[]'::jsonb) AS applications_json
            FROM profile p
            LEFT JOIN LATERAL (
                SELECT jsonb_agg(sub.item ORDER BY sub.ord) AS items
                FROM (
                    SELECT
                        ROW_NUMBER() OVER (ORDER BY cr.created_at DESC) AS ord,
                        jsonb_build_object(
                            'resume_id', cr.resume_id,
                            'title', cr.title,
                            'file_name', cr.file_name,
                            'file_url', cr.file_url,
                            'file_size_bytes', cr.file_size_bytes,
                            'created_at', cr.created_at,
                            'analyses_count', cr.analyses_count
                        ) AS item
                    FROM candidate_resumes cr
                    ORDER BY cr.created_at DESC
                ) sub
            ) resumes_agg ON TRUE
            LEFT JOIN LATERAL (
                SELECT jsonb_agg(sub.item ORDER BY sub.ord) AS items
                FROM (
                    SELECT
                        ROW_NUMBER() OVER (
                            ORDER BY rs.confidence_score DESC, rs.years_experience DESC NULLS LAST
                        ) AS ord,
                        jsonb_build_object(
                            'resume_id', rs.resume_id,
                            'resume_title', cr.title,
                            'skill_id', s.skill_id,
                            'skill_name', s.skill_name,
                            'category', s.category,
                            'years_experience', rs.years_experience,
                            'proficiency_level', rs.proficiency_level,
                            'confidence_score', rs.confidence_score
                        ) AS item
                    FROM resume_skills rs
                    JOIN candidate_resumes cr ON cr.resume_id = rs.resume_id
                    JOIN skills s ON s.skill_id = rs.skill_id
                    ORDER BY rs.confidence_score DESC, rs.years_experience DESC NULLS LAST
                ) sub
            ) skills_agg ON TRUE
            LEFT JOIN LATERAL (
                SELECT jsonb_agg(sub.item ORDER BY sub.ord) AS items
                FROM (
                    SELECT
                        ROW_NUMBER() OVER (ORDER BY ca.created_at DESC) AS ord,
                        jsonb_build_object(
                            'analysis_id', ca.analysis_id,
                            'resume_id', ca.resume_id,
                            'resume_title', cr.title,
                            'target_city', ca.target_city,
                            'target_domain', d.domain_name,
                            'target_job_type', ca.target_job_type,
                            'target_workplace_type', ca.target_workplace_type,
                            'target_min_salary', ca.target_min_salary,
                            'target_experience_years', ca.target_experience_years,
                            'target_job_level', ca.target_job_level,
                            'status', ca.status,
                            'total_jobs_scanned', ca.total_jobs_scanned,
                            'matched_jobs_count', ca.matched_jobs_count,
                            'execution_time_ms', ca.execution_time_ms,
                            'created_at', ca.created_at
                        ) AS item
                    FROM cv_analyses ca
                    JOIN candidate_resumes cr ON cr.resume_id = ca.resume_id
                    LEFT JOIN domains d ON d.domain_id = ca.target_domain_id
                    ORDER BY ca.created_at DESC
                    LIMIT 20
                ) sub
            ) analyses_agg ON TRUE
            LEFT JOIN LATERAL (
                SELECT jsonb_agg(sub.item ORDER BY sub.ord) AS items
                FROM (
                    SELECT
                        ROW_NUMBER() OVER (ORDER BY sj.created_at DESC) AS ord,
                        jsonb_build_object(
                            'job_post_id', sj.job_post_id,
                            'job_title', jp.title,
                            'company_name', c.name,
                            'notes', sj.notes,
                            'saved_at', sj.created_at
                        ) AS item
                    FROM saved_jobs sj
                    JOIN job_posts jp ON jp.job_post_id = sj.job_post_id
                    JOIN companies c ON c.company_id = jp.company_id
                    WHERE sj.candidate_id = p.candidate_id
                    ORDER BY sj.created_at DESC
                    LIMIT 20
                ) sub
            ) saved_agg ON TRUE
            LEFT JOIN LATERAL (
                SELECT jsonb_agg(sub.item ORDER BY sub.ord) AS items
                FROM (
                    SELECT
                        ROW_NUMBER() OVER (ORDER BY ja.applied_at DESC) AS ord,
                        jsonb_build_object(
                            'application_id', ja.application_id,
                            'status', ja.status,
                            'applied_at', ja.applied_at,
                            'resume_id', ja.resume_id,
                            'resume_title', r.title,
                            'job_post_id', jp.job_post_id,
                            'job_title', jp.title,
                            'company_name', c.name
                        ) AS item
                    FROM job_applications ja
                    JOIN job_posts jp ON jp.job_post_id = ja.job_post_id
                    JOIN companies c ON c.company_id = jp.company_id
                    JOIN resumes r ON r.resume_id = ja.resume_id
                    WHERE ja.candidate_id = p.candidate_id
                    ORDER BY ja.applied_at DESC
                    LIMIT 20
                ) sub
            ) apps_agg ON TRUE
        """),
        {"candidate_id": str(candidate_id)},
    ).mappings().first()

    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ ứng viên.")

    profile_keys = (
        "candidate_id",
        "account_id",
        "username",
        "full_name",
        "email",
        "phone_number",
        "date_of_birth",
        "gender",
        "current_job_title",
        "years_of_experience",
        "education_level",
        "raw_status",
        "last_login_at",
        "joined_at",
        "address_id",
        "street_address",
        "ward",
        "city",
        "country",
    )
    raw_status = row["raw_status"]
    ui_status = "LOCKED" if raw_status == "SUSPENDED" else raw_status

    profile_data = {k: row[k] for k in profile_keys}
    profile_data.update(
        {
            "account_id": str(row["account_id"]),
            "candidate_id": str(row["candidate_id"]),
            "address_id": str(row["address_id"]) if row["address_id"] else None,
            "years_of_experience": float(row["years_of_experience"] or 0.0),
            "status": ui_status,
        }
    )

    resumes = [
        {
            **r,
            "resume_id": str(r["resume_id"]),
            "created_at": _parse_iso_dt(r["created_at"]),
            "analyses_count": int(r["analyses_count"] or 0),
        }
        for r in (row["resumes_json"] or [])
    ]
    extracted_skills = [
        {
            **s,
            "resume_id": str(s["resume_id"]),
            "years_experience": float(s["years_experience"]) if s["years_experience"] is not None else None,
            "confidence_score": float(s["confidence_score"]),
        }
        for s in (row["extracted_skills_json"] or [])
    ]
    analyses = [
        {
            **ca,
            "analysis_id": str(ca["analysis_id"]),
            "resume_id": str(ca["resume_id"]),
            "target_experience_years": float(ca["target_experience_years"])
            if ca["target_experience_years"] is not None
            else None,
            "created_at": _parse_iso_dt(ca["created_at"]),
        }
        for ca in (row["cv_analyses_json"] or [])
    ]
    saved_jobs = [
        {
            **sj,
            "job_post_id": str(sj["job_post_id"]),
            "saved_at": _parse_iso_dt(sj["saved_at"]),
        }
        for sj in (row["saved_jobs_json"] or [])
    ]
    applications = [
        {
            **app,
            "application_id": str(app["application_id"]),
            "job_post_id": str(app["job_post_id"]),
            "resume_id": str(app["resume_id"]),
            "applied_at": _parse_iso_dt(app["applied_at"]),
        }
        for app in (row["applications_json"] or [])
    ]

    return {
        "candidate_id": str(candidate_id),
        "profile": profile_data,
        "resumes": resumes,
        "extracted_skills": extracted_skills,
        "cv_analyses": analyses,
        "saved_jobs": saved_jobs,
        "recent_applications": applications,
    }


def admin_lock_candidate_account(
    candidate_id: UUID,
    db: Session,
    reason: Optional[str] = None,
):
    """Khóa tài khoản ứng viên (gộp UPDATE account + thu hồi session + INSERT thông báo trong 1 CTE atomic)."""
    msg = "Tài khoản ứng viên của bạn đã bị tạm khóa bởi quản trị viên."
    if reason and reason.strip():
        msg += f" Lý do: {reason.strip()}"

    row = db.execute(
        text("""
            WITH updated_account AS (
                UPDATE accounts a
                SET status = 'SUSPENDED'
                FROM candidate_profiles cp
                WHERE cp.candidate_id = :candidate_id
                  AND cp.account_id = a.account_id
                RETURNING a.account_id, cp.full_name
            ),
            revoked_sessions AS (
                UPDATE sessions s
                SET is_revoked = TRUE
                FROM updated_account ua
                WHERE s.account_id = ua.account_id
                  AND s.is_revoked = FALSE
            ),
            inserted_notification AS (
                INSERT INTO other_notifications (account_id, notification_type, title, message)
                SELECT ua.account_id, 'ACCOUNT_SECURITY', :title, :message
                FROM updated_account ua
            )
            SELECT account_id, full_name
            FROM updated_account
        """),
        {
            "candidate_id": str(candidate_id),
            "title": "Tài khoản bị tạm khóa",
            "message": msg,
        },
    ).mappings().first()

    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy tài khoản ứng viên.")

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
    """Mở khóa tài khoản ứng viên (gộp UPDATE account + thu hồi session + INSERT thông báo trong 1 CTE atomic)."""
    row = db.execute(
        text("""
            WITH updated_account AS (
                UPDATE accounts a
                SET status = 'ACTIVE'
                FROM candidate_profiles cp
                WHERE cp.candidate_id = :candidate_id
                  AND cp.account_id = a.account_id
                RETURNING a.account_id, cp.full_name
            ),
            revoked_sessions AS (
                UPDATE sessions s
                SET is_revoked = TRUE
                FROM updated_account ua
                WHERE s.account_id = ua.account_id
                  AND s.is_revoked = FALSE
            ),
            inserted_notification AS (
                INSERT INTO other_notifications (account_id, notification_type, title, message)
                SELECT ua.account_id, 'ACCOUNT_SECURITY', :title, :message
                FROM updated_account ua
            )
            SELECT account_id, full_name
            FROM updated_account
        """),
        {
            "candidate_id": str(candidate_id),
            "title": "Tài khoản đã được mở khóa",
            "message": "Tài khoản ứng viên của bạn đã được mở khóa và hoạt động bình thường trở lại.",
        },
    ).mappings().first()

    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy tài khoản ứng viên.")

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
    verification_status: str = "ALL",
    account_status: str = "ALL",
    sort_by: str = "pending_verification_first",
    limit: int = 20,
    offset: int = 0,
):
    """Lấy KPI tổng quan và danh sách nhà tuyển dụng & doanh nghiệp cho trang Admin (/admin/recruiters)."""
    order_map = {
        "pending_verification_first": """
            CASE fr.verification_status
                WHEN 'PENDING' THEN 1
                WHEN 'UNVERIFIED' THEN 2
                WHEN 'REJECTED' THEN 3
                WHEN 'VERIFIED' THEN 4
                ELSE 5
            END ASC,
            fr.company_created_at DESC,
            fr.recruiter_id ASC
        """,
        "newest": "fr.recruiter_created_at DESC, fr.recruiter_id ASC",
        "oldest": "fr.recruiter_created_at ASC, fr.recruiter_id ASC",
        "most_jobs": "approved_jobs_count DESC, total_jobs_count DESC, fr.recruiter_created_at DESC, fr.recruiter_id ASC",
    }
    if sort_by not in order_map:
        raise HTTPException(status_code=400, detail="Tham số sắp xếp không hợp lệ.")

    # Bỏ COUNT(DISTINCT) vì recruiter_id là PK và join companies/accounts N:1 qua PK
    kpi_row = db.execute(
        text("""
            SELECT
                COUNT(*) AS total_recruiters,
                COUNT(*) FILTER (WHERE c.verification_status = 'VERIFIED') AS verified_tax_count,
                COUNT(*) FILTER (WHERE c.verification_status = 'PENDING') AS pending_tax_count,
                COUNT(*) FILTER (WHERE a.status = 'SUSPENDED') AS locked_accounts_count
            FROM recruiter_profiles rp
            JOIN companies c ON c.company_id = rp.company_id
            JOIN accounts a ON a.account_id = rp.account_id
        """)
    ).mappings().one()

    conditions = ["1=1"]
    params: dict = {"limit": limit, "offset": offset}
    has_filters = False

    if search and search.strip():
        has_filters = True
        raw_search = search.strip()
        conditions.append(r"""
            (
                c.name ILIKE :kw ESCAPE '\'
                OR c.tax_code ILIKE :kw ESCAPE '\'
                OR rp.full_name ILIKE :kw ESCAPE '\'
                OR rp.work_email ILIKE :kw ESCAPE '\'
                OR a.email ILIKE :kw ESCAPE '\'
            )
        """)
        params["kw"] = f"%{_escape_like(raw_search)}%"

    if verification_status != "ALL":
        has_filters = True
        conditions.append("c.verification_status = :ver_status")
        params["ver_status"] = verification_status

    if account_status == "LOCKED":
        has_filters = True
        conditions.append("a.status = 'SUSPENDED'")
    elif account_status != "ALL":
        has_filters = True
        conditions.append("a.status = :acc_status")
        params["acc_status"] = account_status

    where_clause = " AND ".join(conditions)
    total_count_expr = "COUNT(*) OVER() AS _total_count" if has_filters else "NULL::BIGINT AS _total_count"

    filtered_cte = f"""
        filtered_recruiters AS (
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
                c.address_id
            FROM recruiter_profiles rp
            JOIN companies c ON c.company_id = rp.company_id
            JOIN accounts a ON a.account_id = rp.account_id
            WHERE {where_clause}
        )
    """

    if sort_by == "most_jobs":
        data_sql = f"""
            WITH {filtered_cte},
            job_stat AS (
                SELECT
                    jp.recruiter_id,
                    COUNT(*) AS total_jobs_count,
                    COUNT(*) FILTER (WHERE jp.approval_status = 'APPROVED') AS approved_jobs_count,
                    COUNT(*) FILTER (WHERE jp.approval_status = 'PENDING') AS pending_jobs_count,
                    COUNT(*) FILTER (WHERE jp.approval_status = 'REJECTED') AS rejected_jobs_count
                FROM job_posts jp
                WHERE jp.recruiter_id IN (SELECT recruiter_id FROM filtered_recruiters)
                GROUP BY jp.recruiter_id
            ),
            page_rows AS (
                SELECT
                    fr.*,
                    COALESCE(js.total_jobs_count, 0) AS total_jobs_count,
                    COALESCE(js.approved_jobs_count, 0) AS approved_jobs_count,
                    COALESCE(js.pending_jobs_count, 0) AS pending_jobs_count,
                    COALESCE(js.rejected_jobs_count, 0) AS rejected_jobs_count,
                    {total_count_expr},
                    ROW_NUMBER() OVER (
                        ORDER BY
                            COALESCE(js.approved_jobs_count, 0) DESC,
                            COALESCE(js.total_jobs_count, 0) DESC,
                            fr.recruiter_created_at DESC,
                            fr.recruiter_id ASC
                    ) AS _ord
                FROM filtered_recruiters fr
                LEFT JOIN job_stat js ON js.recruiter_id = fr.recruiter_id
                ORDER BY approved_jobs_count DESC, total_jobs_count DESC, fr.recruiter_created_at DESC, fr.recruiter_id ASC
                LIMIT :limit OFFSET :offset
            )
            SELECT
                p.recruiter_id,
                p.account_id,
                p.recruiter_name,
                p.recruiter_job_title,
                p.work_email,
                p.recruiter_phone,
                p.recruiter_created_at,
                p.raw_account_status,
                p.last_login_at,
                p.company_id,
                p.company_name,
                p.tax_code,
                p.website,
                p.logo_url,
                p.industry,
                p.verification_status,
                p.company_created_at,
                COALESCE(NULLIF(TRIM(addr.city), ''), 'Không xác định') AS city,
                p.total_jobs_count,
                p.approved_jobs_count,
                p.pending_jobs_count,
                p.rejected_jobs_count,
                p._total_count
            FROM page_rows p
            LEFT JOIN addresses addr ON addr.address_id = p.address_id
            ORDER BY p._ord
        """
    else:
        order_clause = order_map[sort_by]
        data_sql = f"""
            WITH {filtered_cte},
            page_rows AS (
                SELECT
                    fr.*,
                    {total_count_expr},
                    ROW_NUMBER() OVER (ORDER BY {order_clause}) AS _ord
                FROM filtered_recruiters fr
                ORDER BY {order_clause}
                LIMIT :limit OFFSET :offset
            ),
            page_job_stat AS (
                SELECT
                    jp.recruiter_id,
                    COUNT(*) AS total_jobs_count,
                    COUNT(*) FILTER (WHERE jp.approval_status = 'APPROVED') AS approved_jobs_count,
                    COUNT(*) FILTER (WHERE jp.approval_status = 'PENDING') AS pending_jobs_count,
                    COUNT(*) FILTER (WHERE jp.approval_status = 'REJECTED') AS rejected_jobs_count
                FROM job_posts jp
                WHERE jp.recruiter_id IN (SELECT recruiter_id FROM page_rows)
                GROUP BY jp.recruiter_id
            )
            SELECT
                p.recruiter_id,
                p.account_id,
                p.recruiter_name,
                p.recruiter_job_title,
                p.work_email,
                p.recruiter_phone,
                p.recruiter_created_at,
                p.raw_account_status,
                p.last_login_at,
                p.company_id,
                p.company_name,
                p.tax_code,
                p.website,
                p.logo_url,
                p.industry,
                p.verification_status,
                p.company_created_at,
                COALESCE(NULLIF(TRIM(addr.city), ''), 'Không xác định') AS city,
                COALESCE(js.total_jobs_count, 0) AS total_jobs_count,
                COALESCE(js.approved_jobs_count, 0) AS approved_jobs_count,
                COALESCE(js.pending_jobs_count, 0) AS pending_jobs_count,
                COALESCE(js.rejected_jobs_count, 0) AS rejected_jobs_count,
                p._total_count
            FROM page_rows p
            LEFT JOIN addresses addr ON addr.address_id = p.address_id
            LEFT JOIN page_job_stat js ON js.recruiter_id = p.recruiter_id
            ORDER BY p._ord
        """

    rows = db.execute(text(data_sql), params).mappings().all()

    if not has_filters:
        total_filtered = int(kpi_row["total_recruiters"] or 0)
    elif rows:
        total_filtered = int(rows[0]["_total_count"] or 0)
    elif offset == 0 and limit > 0:
        total_filtered = 0
    else:
        total_filtered = db.execute(
            text(f"""
                SELECT COUNT(*)
                FROM recruiter_profiles rp
                JOIN companies c ON c.company_id = rp.company_id
                JOIN accounts a ON a.account_id = rp.account_id
                WHERE {where_clause}
            """),
            params,
        ).scalar() or 0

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
    """Xem chi tiết nhà tuyển dụng & doanh nghiệp: gộp thông tin và 30 tin tuyển dụng mới nhất thành 1 round-trip."""
    row = db.execute(
        text("""
            WITH rec AS (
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
            )
            SELECT
                rec.*,
                COALESCE(jp_agg.items, '[]'::jsonb) AS job_posts_json
            FROM rec
            LEFT JOIN LATERAL (
                SELECT jsonb_agg(sub.item ORDER BY sub.ord) AS items
                FROM (
                    SELECT
                        ROW_NUMBER() OVER (ORDER BY jp.created_at DESC) AS ord,
                        jsonb_build_object(
                            'job_post_id', jp.job_post_id,
                            'title', jp.title,
                            'position', jp.position,
                            'job_type', jp.job_type,
                            'workplace_type', jp.workplace_type,
                            'salary_min', jp.salary_min,
                            'salary_max', jp.salary_max,
                            'is_salary_negotiable', jp.is_salary_negotiable,
                            'approval_status', jp.approval_status,
                            'rejection_reason', jp.rejection_reason,
                            'deadline', jp.deadline,
                            'created_at', jp.created_at,
                            'applications_count', (
                                SELECT COUNT(*)
                                FROM job_applications ja
                                WHERE ja.job_post_id = jp.job_post_id
                            )
                        ) AS item
                    FROM job_posts jp
                    WHERE jp.recruiter_id = rec.recruiter_id
                    ORDER BY jp.created_at DESC
                    LIMIT 30
                ) sub
            ) jp_agg ON TRUE
        """),
        {"recruiter_id": str(recruiter_id)},
    ).mappings().first()

    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ nhà tuyển dụng.")

    raw_acc = row["raw_account_status"]
    ui_acc = "LOCKED" if raw_acc == "SUSPENDED" else raw_acc

    job_posts = [
        {
            **jp,
            "job_post_id": str(jp["job_post_id"]),
            "deadline": _parse_iso_dt(jp["deadline"]),
            "created_at": _parse_iso_dt(jp["created_at"]),
            "applications_count": int(jp["applications_count"] or 0),
        }
        for jp in (row["job_posts_json"] or [])
    ]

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
        "job_posts": job_posts,
    }


def admin_verify_company_tax_code(
    company_id: UUID,
    db: Session,
):
    """Phê duyệt xác thực MST doanh nghiệp (gộp UPDATE + batch INSERT thông báo trong 1 CTE, loại bỏ N+1)."""
    comp = db.execute(
        text("""
            WITH updated_company AS (
                UPDATE companies
                SET verification_status = 'VERIFIED'
                WHERE company_id = :company_id
                RETURNING company_id, name, tax_code
            ),
            inserted_notifications AS (
                INSERT INTO other_notifications (account_id, notification_type, title, message)
                SELECT
                    rp.account_id,
                    'SYSTEM_ANNOUNCEMENT',
                    :title,
                    'Hồ sơ pháp lý và mã số thuế (' || uc.tax_code || ') của ' || uc.name || ' đã được Admin xác thực hợp lệ.'
                FROM updated_company uc
                JOIN recruiter_profiles rp ON rp.company_id = uc.company_id
            )
            SELECT company_id, name, tax_code
            FROM updated_company
        """),
        {
            "company_id": str(company_id),
            "title": "Xác thực mã số thuế doanh nghiệp thành công",
        },
    ).mappings().first()

    if not comp:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin doanh nghiệp.")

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
    """Từ chối xác thực MST doanh nghiệp (gộp UPDATE + batch INSERT thông báo trong 1 CTE, loại bỏ N+1)."""
    reason_suffix = f" Lý do: {reason.strip()}" if reason and reason.strip() else ""

    comp = db.execute(
        text("""
            WITH updated_company AS (
                UPDATE companies
                SET verification_status = 'REJECTED'
                WHERE company_id = :company_id
                RETURNING company_id, name, tax_code
            ),
            inserted_notifications AS (
                INSERT INTO other_notifications (account_id, notification_type, title, message)
                SELECT
                    rp.account_id,
                    'SYSTEM_ANNOUNCEMENT',
                    :title,
                    'Yêu cầu xác thực mã số thuế (' || uc.tax_code || ') của ' || uc.name || ' đã bị từ chối.' || :reason_suffix
                FROM updated_company uc
                JOIN recruiter_profiles rp ON rp.company_id = uc.company_id
            )
            SELECT company_id, name, tax_code
            FROM updated_company
        """),
        {
            "company_id": str(company_id),
            "title": "Từ chối xác thực mã số thuế doanh nghiệp",
            "reason_suffix": reason_suffix,
        },
    ).mappings().first()

    if not comp:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin doanh nghiệp.")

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
    """Khóa tài khoản nhà tuyển dụng (gộp UPDATE account + thu hồi session + INSERT thông báo trong 1 CTE atomic)."""
    msg = "Tài khoản nhà tuyển dụng của bạn đã bị tạm khóa bởi quản trị viên."
    if reason and reason.strip():
        msg += f" Lý do: {reason.strip()}"

    row = db.execute(
        text("""
            WITH updated_account AS (
                UPDATE accounts a
                SET status = 'SUSPENDED'
                FROM recruiter_profiles rp
                WHERE rp.recruiter_id = :recruiter_id
                  AND rp.account_id = a.account_id
                RETURNING a.account_id, rp.full_name
            ),
            revoked_sessions AS (
                UPDATE sessions s
                SET is_revoked = TRUE
                FROM updated_account ua
                WHERE s.account_id = ua.account_id
                  AND s.is_revoked = FALSE
            ),
            inserted_notification AS (
                INSERT INTO other_notifications (account_id, notification_type, title, message)
                SELECT ua.account_id, 'ACCOUNT_SECURITY', :title, :message
                FROM updated_account ua
            )
            SELECT account_id, full_name
            FROM updated_account
        """),
        {
            "recruiter_id": str(recruiter_id),
            "title": "Tài khoản nhà tuyển dụng bị tạm khóa",
            "message": msg,
        },
    ).mappings().first()

    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy tài khoản nhà tuyển dụng.")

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
    """Mở khóa tài khoản nhà tuyển dụng (gộp UPDATE account + thu hồi session + INSERT thông báo trong 1 CTE atomic)."""
    row = db.execute(
        text("""
            WITH updated_account AS (
                UPDATE accounts a
                SET status = 'ACTIVE'
                FROM recruiter_profiles rp
                WHERE rp.recruiter_id = :recruiter_id
                  AND rp.account_id = a.account_id
                RETURNING a.account_id, rp.full_name
            ),
            revoked_sessions AS (
                UPDATE sessions s
                SET is_revoked = TRUE
                FROM updated_account ua
                WHERE s.account_id = ua.account_id
                  AND s.is_revoked = FALSE
            ),
            inserted_notification AS (
                INSERT INTO other_notifications (account_id, notification_type, title, message)
                SELECT ua.account_id, 'ACCOUNT_SECURITY', :title, :message
                FROM updated_account ua
            )
            SELECT account_id, full_name
            FROM updated_account
        """),
        {
            "recruiter_id": str(recruiter_id),
            "title": "Tài khoản nhà tuyển dụng đã được mở khóa",
            "message": "Tài khoản nhà tuyển dụng của bạn đã được mở khóa và hoạt động bình thường trở lại.",
        },
    ).mappings().first()

    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy tài khoản nhà tuyển dụng.")

    db.commit()

    return {
        "recruiter_id": str(recruiter_id),
        "account_id": str(row["account_id"]),
        "status": "ACTIVE",
        "raw_status": "ACTIVE",
        "message": f"Đã mở khóa tài khoản nhà tuyển dụng {row['full_name']}.",
    }
