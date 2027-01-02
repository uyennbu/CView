"""Business logic for Recruiter Profile and Company management."""

from datetime import date, timedelta
import logging
from typing import Optional
import uuid

from fastapi import HTTPException, status
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.business import Address, Company, RecruiterProfile
from app.models.system import Account
from app.schemas.candidate import AddressResponse
from app.schemas.recruiter import (
    CompanyResponse,
    RecruiterProfileResponse,
    RecruiterProfileUpdateRequest,
)

logger = logging.getLogger(__name__)


def get_recruiter_profile(db: Session, account_id: uuid.UUID) -> RecruiterProfileResponse:
    """Lấy chi tiết hồ sơ Nhà tuyển dụng, thông tin pháp nhân Doanh nghiệp và địa chỉ trụ sở."""
    account = db.get(Account, account_id)
    if not account:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy tài khoản người dùng.",
        )

    recruiter = db.scalar(
        select(RecruiterProfile).where(RecruiterProfile.account_id == account.account_id)
    )
    if not recruiter:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy thông tin hồ sơ nhà tuyển dụng của tài khoản này.",
        )

    company = db.get(Company, recruiter.company_id)
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy thông tin doanh nghiệp tương ứng.",
        )

    address: Optional[Address] = None
    if company.address_id:
        address = db.get(Address, company.address_id)

    return RecruiterProfileResponse(
        recruiter_id=recruiter.recruiter_id,
        account_id=account.account_id,
        username=account.username,
        account_email=account.email,
        full_name=recruiter.full_name,
        job_title=recruiter.job_title,
        work_email=recruiter.work_email,
        phone_number=recruiter.phone_number or account.phone_number,
        notify_job_approval=bool(getattr(recruiter, "notify_job_approval", True)),
        notify_company_verification=bool(getattr(recruiter, "notify_company_verification", True)),
        notify_new_applications=bool(getattr(recruiter, "notify_new_applications", True)),
        company=CompanyResponse(
            company_id=company.company_id,
            name=company.name,
            tax_code=company.tax_code,
            website=company.website,
            logo_url=company.logo_url,
            industry=company.industry,
            verification_status=company.verification_status,
            address=AddressResponse.model_validate(address) if address else None,
            created_at=company.created_at,
        ),
        created_at=recruiter.created_at,
    )


def update_recruiter_profile(
    db: Session, account_id: uuid.UUID, payload: RecruiterProfileUpdateRequest
) -> RecruiterProfileResponse:
    """Cập nhật thông tin nhà tuyển dụng (recruiter_profiles), công ty (companies) và địa chỉ (addresses) trong 1 transaction."""
    account = db.get(Account, account_id)
    if not account:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy tài khoản người dùng.",
        )

    recruiter = db.scalar(
        select(RecruiterProfile).where(RecruiterProfile.account_id == account.account_id)
    )
    if not recruiter:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy thông tin hồ sơ nhà tuyển dụng của tài khoản này.",
        )

    company = db.get(Company, recruiter.company_id)
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy thông tin doanh nghiệp tương ứng.",
        )

    address: Optional[Address] = db.get(Address, company.address_id) if company.address_id else None

    # 1. Cập nhật thông tin cá nhân nhà tuyển dụng
    if payload.full_name is not None:
        name_clean = payload.full_name.strip()
        if len(name_clean) < 2:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Họ và tên nhà tuyển dụng phải có ít nhất 2 ký tự.",
            )
        recruiter.full_name = name_clean

    if payload.job_title is not None:
        recruiter.job_title = payload.job_title.strip()

    if payload.work_email is not None:
        work_email_clean = payload.work_email.lower().strip()
        if work_email_clean != recruiter.work_email:
            conflict_work = db.scalar(
                select(RecruiterProfile).where(
                    RecruiterProfile.work_email == work_email_clean,
                    RecruiterProfile.recruiter_id != recruiter.recruiter_id,
                )
            )
            if conflict_work:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Email công vụ đã được sử dụng bởi một nhà tuyển dụng khác.",
                )
            recruiter.work_email = work_email_clean

    if payload.phone_number is not None:
        phone_clean = payload.phone_number.strip()
        recruiter.phone_number = phone_clean
        # Đồng bộ số điện thoại vào account nếu chưa bị trùng
        conflict_acc = db.scalar(
            select(Account).where(
                Account.phone_number == phone_clean,
                Account.account_id != account.account_id,
            )
        )
        if not conflict_acc:
            account.phone_number = phone_clean

    if payload.notify_job_approval is not None:
        recruiter.notify_job_approval = bool(payload.notify_job_approval)
    if payload.notify_company_verification is not None:
        recruiter.notify_company_verification = bool(payload.notify_company_verification)
    if payload.notify_new_applications is not None:
        recruiter.notify_new_applications = bool(payload.notify_new_applications)

    # 2. Cập nhật thông tin doanh nghiệp (companies)
    if payload.company is not None:
        comp_payload = payload.company

        if comp_payload.name is not None:
            cname = comp_payload.name.strip()
            if cname != company.name:
                conflict_cname = db.scalar(
                    select(Company).where(
                        Company.name == cname,
                        Company.company_id != company.company_id,
                    )
                )
                if conflict_cname:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="Tên doanh nghiệp đã tồn tại trên hệ thống.",
                    )
                company.name = cname
                company.verification_status = "PENDING"

        if comp_payload.tax_code is not None:
            tcode = comp_payload.tax_code.strip()
            if tcode != company.tax_code:
                conflict_tax = db.scalar(
                    select(Company).where(
                        Company.tax_code == tcode,
                        Company.company_id != company.company_id,
                    )
                )
                if conflict_tax:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="Mã số thuế này đã được đăng ký bởi doanh nghiệp khác.",
                    )
                company.tax_code = tcode
                company.verification_status = "PENDING"

        if comp_payload.website is not None:
            company.website = comp_payload.website.strip() if comp_payload.website else None

        if comp_payload.logo_url is not None:
            company.logo_url = comp_payload.logo_url.strip() if comp_payload.logo_url else None

        if comp_payload.industry is not None:
            company.industry = comp_payload.industry.strip()

        # 3. Cập nhật địa chỉ trụ sở công ty (addresses)
        if comp_payload.address is not None:
            addr_data = comp_payload.address
            if address:
                address.street_address = addr_data.street_address.strip()
                address.ward = addr_data.ward.strip() if addr_data.ward else None
                address.city = addr_data.city.strip()
                address.country = addr_data.country.strip() if addr_data.country else "Việt Nam"
            else:
                address = Address(
                    street_address=addr_data.street_address.strip(),
                    ward=addr_data.ward.strip() if addr_data.ward else None,
                    city=addr_data.city.strip(),
                    country=addr_data.country.strip() if addr_data.country else "Việt Nam",
                )
                db.add(address)
                db.flush()
                company.address_id = address.address_id

    try:
        db.commit()
        db.refresh(recruiter)
        db.refresh(company)
        db.refresh(account)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Thông tin cập nhật (email/mã số thuế/tên công ty) bị trùng lặp hoặc không hợp lệ.",
        ) from exc
    except Exception as exc:
        db.rollback()
        logger.error("Lỗi cập nhật hồ sơ nhà tuyển dụng: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Không thể cập nhật hồ sơ nhà tuyển dụng. Vui lòng thử lại sau.",
        ) from exc

    address_result = db.get(Address, company.address_id) if company.address_id else None

    return RecruiterProfileResponse(
        recruiter_id=recruiter.recruiter_id,
        account_id=account.account_id,
        username=account.username,
        account_email=account.email,
        full_name=recruiter.full_name,
        job_title=recruiter.job_title,
        work_email=recruiter.work_email,
        phone_number=recruiter.phone_number or account.phone_number,
        notify_job_approval=bool(getattr(recruiter, "notify_job_approval", True)),
        notify_company_verification=bool(getattr(recruiter, "notify_company_verification", True)),
        notify_new_applications=bool(getattr(recruiter, "notify_new_applications", True)),
        company=CompanyResponse(
            company_id=company.company_id,
            name=company.name,
            tax_code=company.tax_code,
            website=company.website,
            logo_url=company.logo_url,
            industry=company.industry,
            verification_status=company.verification_status,
            address=AddressResponse.model_validate(address_result) if address_result else None,
            created_at=company.created_at,
        ),
        created_at=recruiter.created_at,
    )


def get_recruiter_statistics(db: Session, account_id: str) -> dict:
    """Thống kê lượt tiếp cận bài đăng theo ngày/tuần/tháng cho Nhà tuyển dụng."""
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


def get_recruiter_job_statistics(
    db: Session,
    account_id: str,
    job_id: uuid.UUID,
    is_admin: bool = False,
    period: str = "14d",
) -> dict:
    """Thống kê chi tiết cho một bài đăng tuyển dụng (lượt xem, lưu, tìm kiếm, phân tích CV)."""
    job_row = db.execute(
        text(
            """
            SELECT jp.job_post_id,
                   jp.search_appearances_count,
                   DATE(jp.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh') AS job_created_date,
                   rp.account_id
            FROM job_posts jp
            JOIN recruiter_profiles rp ON rp.recruiter_id = jp.recruiter_id
            WHERE jp.job_post_id = :job_id
            """
        ),
        {"job_id": job_id},
    ).mappings().first()

    if not job_row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy tin tuyển dụng.",
        )

    if not is_admin and str(job_row["account_id"]) != str(account_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bạn không có quyền xem thống kê bài đăng này.",
        )

    job_id_str = str(job_id)

    views_count = int(
        db.execute(
            text(
                """
                SELECT COUNT(*)
                FROM activity_logs
                WHERE action_type = 'VIEW_JOB'
                  AND target_entity = 'JOB_POST'
                  AND target_id = :job_id_str
                """
            ),
            {"job_id_str": job_id_str},
        ).scalar()
        or 0
    )

    saves_count = int(
        db.execute(
            text("SELECT COUNT(*) FROM saved_jobs WHERE job_post_id = :job_id"),
            {"job_id": job_id},
        ).scalar()
        or 0
    )

    applications_count = int(
        db.execute(
            text("SELECT COUNT(*) FROM job_applications WHERE job_post_id = :job_id"),
            {"job_id": job_id},
        ).scalar()
        or 0
    )

    search_appearances_count = int(job_row["search_appearances_count"] or 0)

    mr_summary = db.execute(
        text(
            """
            SELECT COUNT(*) AS total_count, AVG(overall_score) AS avg_score
            FROM matched_results
            WHERE job_post_id = :job_id
            """
        ),
        {"job_id": job_id},
    ).mappings().first()

    cv_analyses_count = int((mr_summary["total_count"] if mr_summary else 0) or 0)
    avg_score_raw = mr_summary["avg_score"] if mr_summary else None
    avg_fit_score = round(float(avg_score_raw), 1) if avg_score_raw is not None else None

    today = date.today()
    normalized_period = period if period in ("14d", "30d", "all") else "14d"

    if normalized_period == "14d":
        view_date_filter = "AND created_at >= NOW() - INTERVAL '14 days'"
        analysis_date_filter = "AND COALESCE(ca.created_at, mr.created_at) >= NOW() - INTERVAL '14 days'"
        app_date_filter = "AND applied_at >= NOW() - INTERVAL '14 days'"
    elif normalized_period == "30d":
        view_date_filter = "AND created_at >= NOW() - INTERVAL '30 days'"
        analysis_date_filter = "AND COALESCE(ca.created_at, mr.created_at) >= NOW() - INTERVAL '30 days'"
        app_date_filter = "AND applied_at >= NOW() - INTERVAL '30 days'"
    else:
        view_date_filter = ""
        analysis_date_filter = ""
        app_date_filter = ""

    view_trend_rows = db.execute(
        text(
            f"""
            SELECT DATE(created_at AT TIME ZONE 'Asia/Ho_Chi_Minh') AS view_date,
                   COUNT(*) AS cnt
            FROM activity_logs
            WHERE action_type = 'VIEW_JOB'
              AND target_entity = 'JOB_POST'
              AND target_id = :job_id_str
              {view_date_filter}
            GROUP BY view_date
            ORDER BY view_date ASC
            """
        ),
        {"job_id_str": job_id_str},
    ).mappings().all()

    trend_rows = db.execute(
        text(
            f"""
            SELECT DATE(COALESCE(ca.created_at, mr.created_at) AT TIME ZONE 'Asia/Ho_Chi_Minh') AS analysis_date,
                   COUNT(*) AS cnt
            FROM matched_results mr
            LEFT JOIN cv_analyses ca ON ca.analysis_id = mr.analysis_id
            WHERE mr.job_post_id = :job_id
              {analysis_date_filter}
            GROUP BY analysis_date
            ORDER BY analysis_date ASC
            """
        ),
        {"job_id": job_id},
    ).mappings().all()

    app_trend_rows = db.execute(
        text(
            f"""
            SELECT DATE(applied_at AT TIME ZONE 'Asia/Ho_Chi_Minh') AS app_date,
                   COUNT(*) AS cnt
            FROM job_applications
            WHERE job_post_id = :job_id
              {app_date_filter}
            GROUP BY app_date
            ORDER BY app_date ASC
            """
        ),
        {"job_id": job_id},
    ).mappings().all()

    if normalized_period == "14d":
        start_date = today - timedelta(days=13)
    elif normalized_period == "30d":
        start_date = today - timedelta(days=29)
    else:
        candidate_starts = [today - timedelta(days=13)]
        if job_row.get("job_created_date"):
            candidate_starts.append(job_row["job_created_date"])
        if view_trend_rows:
            candidate_starts.append(view_trend_rows[0]["view_date"])
        if trend_rows:
            candidate_starts.append(trend_rows[0]["analysis_date"])
        if app_trend_rows:
            candidate_starts.append(app_trend_rows[0]["app_date"])
        start_date = min(d for d in candidate_starts if d is not None)
        if start_date > today:
            start_date = today

    total_days = (today - start_date).days + 1
    day_keys = [start_date + timedelta(days=i) for i in range(total_days)]
    date_counts = {d: 0 for d in day_keys}
    view_date_counts = {d: 0 for d in day_keys}
    app_date_counts = {d: 0 for d in day_keys}

    for row in view_trend_rows:
        d = row["view_date"]
        if d in view_date_counts:
            view_date_counts[d] = int(row["cnt"] or 0)

    for row in trend_rows:
        d = row["analysis_date"]
        if d in date_counts:
            date_counts[d] = int(row["cnt"] or 0)

    for row in app_trend_rows:
        d = row["app_date"]
        if d in app_date_counts:
            app_date_counts[d] = int(row["cnt"] or 0)

    return {
        "job_id": job_id_str,
        "period": normalized_period,
        "views_count": views_count,
        "saves_count": saves_count,
        "applications_count": applications_count,
        "search_appearances_count": search_appearances_count,
        "cv_analyses_count": cv_analyses_count,
        "avg_fit_score": avg_fit_score,
        "views_by_date": [
            {
                "date": d.isoformat(),
                "label": d.strftime("%d/%m"),
                "count": view_date_counts[d],
            }
            for d in day_keys
        ],
        "applications_by_date": [
            {
                "date": d.isoformat(),
                "label": d.strftime("%d/%m"),
                "count": app_date_counts[d],
            }
            for d in day_keys
        ],
        "cv_analyses_by_date": [
            {
                "date": d.isoformat(),
                "label": d.strftime("%d/%m"),
                "count": date_counts[d],
            }
            for d in day_keys
        ],
    }


def _verify_job_ownership(db: Session, account_id: str, job_id: uuid.UUID, is_admin: bool) -> None:
    job_row = db.execute(
        text(
            """
            SELECT rp.account_id
            FROM job_posts jp
            JOIN recruiter_profiles rp ON rp.recruiter_id = jp.recruiter_id
            WHERE jp.job_post_id = :job_id
            """
        ),
        {"job_id": job_id},
    ).mappings().first()

    if not job_row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy tin tuyển dụng.",
        )
    if not is_admin and str(job_row["account_id"]) != str(account_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bạn không có quyền xem dữ liệu của bài đăng này.",
        )


def get_recruiter_job_applications(
    db: Session,
    account_id: str,
    job_id: uuid.UUID,
    is_admin: bool = False,
) -> dict:
    """Lấy danh sách ứng viên đã ứng tuyển vào bài đăng của Nhà tuyển dụng (kèm thông tin hồ sơ & CV)."""
    _verify_job_ownership(db, account_id, job_id, is_admin)

    rows = db.execute(
        text(
            """
            SELECT
                ja.application_id,
                ja.status,
                ja.applied_at,
                cp.candidate_id,
                cp.full_name,
                cp.current_job_title,
                cp.years_of_experience,
                cp.education_level,
                cp.education_major,
                cp.education_school,
                cp.skills,
                cp.social_links,
                a.email,
                a.phone_number,
                addr.city,
                r.resume_id,
                r.title AS resume_title,
                r.file_url AS resume_file_url
            FROM job_applications ja
            JOIN candidate_profiles cp ON cp.candidate_id = ja.candidate_id
            JOIN accounts a ON a.account_id = cp.account_id
            LEFT JOIN addresses addr ON addr.address_id = cp.address_id
            JOIN resumes r ON r.resume_id = ja.resume_id
            WHERE ja.job_post_id = :job_id
            ORDER BY (CASE WHEN ja.status = 'SHORTLISTED' THEN 0 ELSE 1 END), ja.applied_at DESC
            """
        ),
        {"job_id": job_id},
    ).mappings().all()

    items = []
    for r in rows:
        items.append(
            {
                "application_id": str(r["application_id"]),
                "status": r["status"],
                "applied_at": r["applied_at"].isoformat() if r["applied_at"] else None,
                "candidate_id": str(r["candidate_id"]),
                "full_name": r["full_name"],
                "email": r["email"],
                "phone_number": r["phone_number"],
                "current_job_title": r["current_job_title"],
                "years_of_experience": float(r["years_of_experience"] or 0),
                "education_level": r["education_level"],
                "education_major": r["education_major"],
                "education_school": r["education_school"],
                "skills": r["skills"] if isinstance(r["skills"], list) else [],
                "social_links": r["social_links"] if isinstance(r["social_links"], dict) else {},
                "city": r["city"],
                "resume_id": str(r["resume_id"]),
                "resume_title": r["resume_title"],
            }
        )

    return {
        "job_id": str(job_id),
        "total": len(items),
        "items": items,
    }


def set_application_potential(
    db: Session,
    account_id: str,
    application_id: uuid.UUID,
    is_potential: bool,
    is_admin: bool = False,
) -> dict:
    """Đánh dấu hoặc bỏ đánh dấu CV tiềm năng (SHORTLISTED) cho hồ sơ ứng tuyển."""
    row = db.execute(
        text(
            """
            SELECT ja.application_id, rp.account_id
            FROM job_applications ja
            JOIN job_posts jp ON jp.job_post_id = ja.job_post_id
            JOIN recruiter_profiles rp ON rp.recruiter_id = jp.recruiter_id
            WHERE ja.application_id = :application_id
            """
        ),
        {"application_id": application_id},
    ).mappings().first()

    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy hồ sơ ứng tuyển.",
        )
    if not is_admin and str(row["account_id"]) != str(account_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bạn không có quyền cập nhật hồ sơ ứng tuyển này.",
        )

    new_status = "SHORTLISTED" if is_potential else "SUBMITTED"
    db.execute(
        text(
            """
            UPDATE job_applications
            SET status = :status
            WHERE application_id = :application_id
            """
        ),
        {"status": new_status, "application_id": application_id},
    )
    db.commit()

    return {
        "application_id": str(application_id),
        "status": new_status,
        "is_potential": is_potential,
    }


def get_recruiter_application_resume_file(
    db: Session,
    account_id: str,
    application_id: uuid.UUID,
    is_admin: bool = False,
) -> tuple[bytes, str]:
    """Kiểm tra quyền sở hữu bài đăng và đọc file CV PDF từ MinIO."""
    from app.services.storage_service import read_pdf_from_minio

    row = db.execute(
        text(
            """
            SELECT rp.account_id, r.file_url, r.title
            FROM job_applications ja
            JOIN job_posts jp ON jp.job_post_id = ja.job_post_id
            JOIN recruiter_profiles rp ON rp.recruiter_id = jp.recruiter_id
            JOIN resumes r ON r.resume_id = ja.resume_id
            WHERE ja.application_id = :application_id
            """
        ),
        {"application_id": application_id},
    ).mappings().first()

    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy hồ sơ ứng tuyển.",
        )
    if not is_admin and str(row["account_id"]) != str(account_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bạn không có quyền tải CV của ứng viên này.",
        )

    file_bytes = read_pdf_from_minio(str(row["file_url"] or ""))
    filename = f"{row['title'] or 'CV'}.pdf"
    return file_bytes, filename

