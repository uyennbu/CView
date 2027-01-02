"""Notification service for managing other_notifications and job_notifications."""

from datetime import datetime, timezone
import logging
from typing import Any, Optional
import uuid

from sqlalchemy import delete, func, or_, select, text, update
from sqlalchemy.orm import Session

from app.models.business import (
    Address,
    CandidateProfile,
    Company,
    JobDomain,
    JobNotification,
    JobPost,
    SearchHistory,
)
from app.models.system import OtherNotification

logger = logging.getLogger(__name__)


def create_other_notification(
    db: Session,
    account_id: uuid.UUID,
    notification_type: str,
    title: str,
    message: str,
) -> OtherNotification:
    """Tạo bản ghi thông báo mới vào bảng other_notifications."""
    notification = OtherNotification(
        account_id=account_id,
        notification_type=notification_type,
        title=title,
        message=message,
        is_read=False,
    )
    db.add(notification)
    db.flush()
    logger.info(
        "Tạo thông báo type=%s cho account_id=%s thành công (id=%s)",
        notification_type,
        account_id,
        notification.notification_id,
    )
    return notification


def create_job_notification(
    db: Session,
    candidate_id: uuid.UUID,
    job_post_id: uuid.UUID,
    title: str,
    content: str,
) -> JobNotification:
    """Tạo bản ghi thông báo việc làm mới vào bảng job_notifications."""
    notification = JobNotification(
        candidate_id=candidate_id,
        job_post_id=job_post_id,
        title=title,
        content=content,
        is_read=False,
    )
    db.add(notification)
    db.flush()
    logger.info(
        "Tạo thông báo job_notifications cho candidate_id=%s, job_post_id=%s (id=%s)",
        candidate_id,
        job_post_id,
        notification.notification_id,
    )
    return notification


def get_account_notifications(
    db: Session,
    account_id: uuid.UUID,
    unread_only: bool = False,
    limit: int = 50,
) -> list[OtherNotification]:
    """Lấy danh sách thông báo hệ thống của một tài khoản."""
    query = select(OtherNotification).where(OtherNotification.account_id == account_id)
    if unread_only:
        query = query.where(OtherNotification.is_read.is_(False))

    return list(
        db.scalars(
            query.order_by(OtherNotification.created_at.desc()).limit(limit)
        ).all()
    )


def get_candidate_job_notifications(
    db: Session,
    candidate_id: uuid.UUID,
    unread_only: bool = False,
    limit: int = 50,
) -> list[JobNotification]:
    """Lấy danh sách thông báo việc làm phù hợp của một ứng viên."""
    query = select(JobNotification).where(JobNotification.candidate_id == candidate_id)
    if unread_only:
        query = query.where(JobNotification.is_read.is_(False))

    return list(
        db.scalars(
            query.order_by(JobNotification.created_at.desc()).limit(limit)
        ).all()
    )


def get_notifications_for_account(
    db: Session,
    account_id: uuid.UUID,
    page: int = 1,
    limit: int = 20,
    is_read: Optional[bool] = None,
    notification_type: Optional[str] = None,
    unread_only: bool = False,
) -> dict[str, Any]:
    """Lấy danh sách thông báo hệ thống và gợi ý việc làm kèm phân trang và bộ lọc trạng thái/loại."""
    # Xác định trạng thái đọc
    effective_is_read = is_read
    if effective_is_read is None and unread_only:
        effective_is_read = False

    type_clean = notification_type.strip().upper() if notification_type else None
    offset = (page - 1) * limit

    candidate = db.scalar(
        select(CandidateProfile).where(CandidateProfile.account_id == account_id)
    )

    # 1. Xây dựng truy vấn job_notifications (nếu loại yêu cầu bao gồm JOB)
    job_notifs: list[JobNotification] = []
    total_job = 0
    allow_job = bool(type_clean in [None, "ALL", "JOB", "JOB_SUGGESTION"] and candidate)
    query_job = None
    if allow_job:
        query_job = select(JobNotification).where(
            JobNotification.candidate_id == candidate.candidate_id
        )
        if effective_is_read is not None:
            query_job = query_job.where(JobNotification.is_read.is_(effective_is_read))

        total_job = (
            db.scalar(
                select(func.count()).select_from(
                    query_job.subquery()
                )
            )
            or 0
        )

    # 2. Xây dựng truy vấn other_notifications (nếu loại yêu cầu bao gồm SYSTEM / OTHER hoặc mã cụ thể)
    other_notifs: list[OtherNotification] = []
    total_other = 0
    allow_other = type_clean not in ["JOB", "JOB_SUGGESTION"]
    query_other = None
    if allow_other:
        query_other = select(OtherNotification).where(
            OtherNotification.account_id == account_id
        )
        if effective_is_read is not None:
            query_other = query_other.where(
                OtherNotification.is_read.is_(effective_is_read)
            )

        if type_clean and type_clean not in ["ALL", "SYSTEM", "OTHER"]:
            query_other = query_other.where(
                OtherNotification.notification_type == type_clean
            )

        total_other = (
            db.scalar(
                select(func.count()).select_from(
                    query_other.subquery()
                )
            )
            or 0
        )

    # 2b. Phân trang chính xác theo thứ tự thời gian (không bị trả về gấp đôi limit khi gộp 2 bảng)
    if query_job is not None and query_other is not None:
        window = offset + limit
        top_jobs = list(
            db.scalars(
                query_job.order_by(JobNotification.created_at.desc()).limit(window)
            ).all()
        )
        top_others = list(
            db.scalars(
                query_other.order_by(OtherNotification.created_at.desc()).limit(window)
            ).all()
        )
        combined = [("job", n.created_at, n) for n in top_jobs] + [
            ("other", n.created_at, n) for n in top_others
        ]
        combined.sort(key=lambda item: item[1], reverse=True)
        page_slice = combined[offset : offset + limit]
        job_notifs = [item[2] for item in page_slice if item[0] == "job"]
        other_notifs = [item[2] for item in page_slice if item[0] == "other"]
    elif query_job is not None:
        job_notifs = list(
            db.scalars(
                query_job.order_by(JobNotification.created_at.desc())
                .offset(offset)
                .limit(limit)
            ).all()
        )
    elif query_other is not None:
        other_notifs = list(
            db.scalars(
                query_other.order_by(OtherNotification.created_at.desc())
                .offset(offset)
                .limit(limit)
            ).all()
        )

    # 3. Đếm tổng số thông báo chưa đọc toàn bộ của tài khoản (dành cho badge)
    unread_counts = get_unread_count(db=db, account_id=account_id)
    total_unread = unread_counts["total_unread"]

    total = total_job + total_other
    total_pages = (total + limit - 1) // limit if limit > 0 and total > 0 else (0 if total == 0 else 1)

    return {
        "job_notifications": job_notifs,
        "other_notifications": other_notifs,
        "total_unread": total_unread,
        "total": total,
        "page": page,
        "limit": limit,
        "total_pages": total_pages,
    }


def get_unread_count(db: Session, account_id: uuid.UUID) -> dict[str, int]:
    """Lấy số lượng thông báo chưa đọc của tài khoản."""
    unread_other = (
        db.scalar(
            select(func.count(OtherNotification.notification_id)).where(
                OtherNotification.account_id == account_id,
                OtherNotification.is_read.is_(False),
            )
        )
        or 0
    )

    candidate = db.scalar(
        select(CandidateProfile).where(CandidateProfile.account_id == account_id)
    )
    unread_job = 0
    if candidate:
        unread_job = (
            db.scalar(
                select(func.count(JobNotification.notification_id)).where(
                    JobNotification.candidate_id == candidate.candidate_id,
                    JobNotification.is_read.is_(False),
                )
            )
            or 0
        )

    return {
        "unread_other_count": unread_other,
        "unread_job_count": unread_job,
        "total_unread": unread_other + unread_job,
    }


def mark_notification_as_read(
    db: Session,
    notification_id: int,
    account_id: uuid.UUID,
    notification_type: Optional[str] = None,
) -> Optional[tuple[Any, str]]:
    """Đánh dấu một thông báo là đã đọc (hỗ trợ cả OtherNotification và JobNotification)."""
    now_utc = datetime.now(timezone.utc)
    type_clean = notification_type.strip().upper() if notification_type else None

    # 1. Kiểm tra trong other_notifications nếu type cho phép
    if type_clean not in ["JOB", "JOB_SUGGESTION"]:
        other_notif = db.get(OtherNotification, notification_id)
        if other_notif and other_notif.account_id == account_id:
            if not other_notif.is_read:
                other_notif.is_read = True
                other_notif.read_at = now_utc
                db.commit()
                db.refresh(other_notif)
            return other_notif, other_notif.notification_type

    # 2. Kiểm tra trong job_notifications nếu tài khoản là Candidate và type cho phép
    if type_clean in [None, "ALL", "JOB", "JOB_SUGGESTION"]:
        candidate = db.scalar(
            select(CandidateProfile).where(CandidateProfile.account_id == account_id)
        )
        if candidate:
            job_notif = db.get(JobNotification, notification_id)
            if job_notif and job_notif.candidate_id == candidate.candidate_id:
                if not job_notif.is_read:
                    job_notif.is_read = True
                    job_notif.read_at = now_utc
                    db.commit()
                    db.refresh(job_notif)
                return job_notif, "JOB"

    return None


def mark_all_notifications_as_read(db: Session, account_id: uuid.UUID) -> int:
    """Đánh dấu tất cả thông báo của tài khoản là đã đọc."""
    now_utc = datetime.now(timezone.utc)

    stmt_other = (
        update(OtherNotification)
        .where(
            OtherNotification.account_id == account_id,
            OtherNotification.is_read.is_(False),
        )
        .values(is_read=True, read_at=now_utc)
    )
    res_other = db.execute(stmt_other)
    count = res_other.rowcount or 0

    candidate = db.scalar(
        select(CandidateProfile).where(CandidateProfile.account_id == account_id)
    )
    if candidate:
        stmt_job = (
            update(JobNotification)
            .where(
                JobNotification.candidate_id == candidate.candidate_id,
                JobNotification.is_read.is_(False),
            )
            .values(is_read=True, read_at=now_utc)
        )
        res_job = db.execute(stmt_job)
        count += res_job.rowcount or 0

    db.commit()
    return count


def delete_notification(
    db: Session,
    notification_id: int,
    account_id: uuid.UUID,
    notification_type: Optional[str] = None,
) -> bool:
    """Xóa một thông báo nếu thuộc quyền sở hữu của tài khoản (ưu tiên đúng bảng theo notification_type)."""
    type_upper = notification_type.upper() if notification_type else None

    if type_upper in ("JOB", "JOB_SUGGESTION"):
        candidate = db.scalar(
            select(CandidateProfile).where(CandidateProfile.account_id == account_id)
        )
        if candidate:
            job_notif = db.get(JobNotification, notification_id)
            if job_notif and job_notif.candidate_id == candidate.candidate_id:
                db.delete(job_notif)
                db.commit()
                return True
        return False

    if type_upper in ("OTHER", "SYSTEM", "SYSTEM_ANNOUNCEMENT", "JOB_APPROVAL_STATUS", "ACCOUNT_SECURITY"):
        other_notif = db.get(OtherNotification, notification_id)
        if other_notif and other_notif.account_id == account_id:
            db.delete(other_notif)
            db.commit()
            return True
        return False

    # Fallback khi không truyền type
    other_notif = db.get(OtherNotification, notification_id)
    if other_notif and other_notif.account_id == account_id:
        db.delete(other_notif)
        db.commit()
        return True

    candidate = db.scalar(
        select(CandidateProfile).where(CandidateProfile.account_id == account_id)
    )
    if candidate:
        job_notif = db.get(JobNotification, notification_id)
        if job_notif and job_notif.candidate_id == candidate.candidate_id:
            db.delete(job_notif)
            db.commit()
            return True

    return False


def _format_job_salary_text(job: JobPost) -> str:
    """Định dạng mức lương hiển thị trong email thông báo."""
    if job.is_salary_negotiable:
        return "Thỏa thuận"
    s_min = int(job.salary_min) if job.salary_min is not None else 0
    s_max = int(job.salary_max) if job.salary_max is not None else 0
    if s_min > 0 and s_max > 0:
        return f"{s_min // 1_000_000} - {s_max // 1_000_000} triệu VNĐ"
    if s_min > 0:
        return f"Từ {s_min // 1_000_000} triệu VNĐ"
    if s_max > 0:
        return f"Đến {s_max // 1_000_000} triệu VNĐ"
    return "Thỏa thuận"


def auto_generate_job_notifications_for_post(
    db: Session, job_post_id: uuid.UUID
) -> list[JobNotification]:
    """Chấm điểm nhanh theo hồ sơ, kết quả phân tích CV cũ và lịch sử tìm kiếm để tạo job_notifications."""
    job = db.get(JobPost, job_post_id)
    if not job:
        return []

    company_name = job.company.name if job.company else "Nhà tuyển dụng"
    address = db.get(Address, job.address_id) if job.address_id else None
    city = address.city if address else None

    job_domain_ids = [int(jd.domain_id) for jd in job.domains if jd.domain_id is not None]
    job_skill_ids = [int(js.skill_id) for js in job.skills if js.skill_id is not None]
    raw_words = [
        w.strip()
        for w in f"{job.title or ''} {job.position or ''}".split()
        if len(w.strip()) >= 3
    ]
    kw_patterns = [f"%{w}%" for w in dict.fromkeys(raw_words)][:8]

    if not job_domain_ids and not job_skill_ids and not kw_patterns and not city:
        return []

    matched_rows = db.execute(
        text(
            """
            WITH skill_hits AS (
                SELECT r.candidate_id,
                       COUNT(DISTINCT rs.skill_id) AS matched_skills
                FROM resume_skills rs
                JOIN resumes r ON r.resume_id = rs.resume_id
                WHERE :has_skills IS TRUE
                  AND rs.skill_id = ANY(:job_skill_ids)
                GROUP BY r.candidate_id
            ),
            fit_topic_hits AS (
                SELECT candidate_id,
                       MAX(domain_hit) AS fit_domain_hit
                FROM (
                    SELECT r.candidate_id, 1 AS domain_hit
                    FROM cv_analyses ca
                    JOIN resumes r ON r.resume_id = ca.resume_id
                    WHERE :has_domains IS TRUE
                      AND ca.target_domain_id = ANY(:job_domain_ids)
                      AND ca.created_at >= NOW() - INTERVAL '90 days'
                    UNION ALL
                    SELECT r.candidate_id, 1 AS domain_hit
                    FROM matched_results mr
                    JOIN cv_analyses ca ON ca.analysis_id = mr.analysis_id
                    JOIN resumes r ON r.resume_id = ca.resume_id
                    JOIN job_domains jd ON jd.job_post_id = mr.job_post_id
                    WHERE :has_domains IS TRUE
                      AND mr.overall_score >= 60
                      AND jd.domain_id = ANY(:job_domain_ids)
                      AND mr.created_at >= NOW() - INTERVAL '90 days'
                ) t
                GROUP BY candidate_id
            ),
            search_hits AS (
                SELECT candidate_id,
                       MAX(CASE WHEN :has_domains IS TRUE AND domain_id = ANY(:job_domain_ids) THEN 1 ELSE 0 END) AS search_domain_hit,
                       MAX(CASE WHEN :has_kw IS TRUE AND keyword ILIKE ANY(:kw_patterns) THEN 1 ELSE 0 END) AS search_kw_hit,
                       MAX(CASE WHEN :has_city IS TRUE AND city ILIKE :city_pattern THEN 1 ELSE 0 END) AS search_city_hit
                FROM search_history
                WHERE created_at >= NOW() - INTERVAL '30 days'
                  AND (
                      (:has_domains IS TRUE AND domain_id = ANY(:job_domain_ids))
                      OR (:has_kw IS TRUE AND keyword ILIKE ANY(:kw_patterns))
                      OR (:has_city IS TRUE AND city ILIKE :city_pattern)
                  )
                GROUP BY candidate_id
            ),
            candidate_pool AS (
                SELECT candidate_id FROM skill_hits
                UNION
                SELECT candidate_id FROM fit_topic_hits
                UNION
                SELECT candidate_id FROM search_hits
            ),
            scored AS (
                SELECT
                    cp.candidate_id,
                    COALESCE(sh.matched_skills, 0) AS matched_skills,
                    COALESCE(ft.fit_domain_hit, 0) AS fit_domain_hit,
                    COALESCE(sr.search_domain_hit, 0) AS search_domain_hit,
                    COALESCE(sr.search_kw_hit, 0) AS search_kw_hit,
                    COALESCE(sr.search_city_hit, 0) AS search_city_hit,
                    (
                        LEAST(40, COALESCE(sh.matched_skills, 0) * 15)
                        + (COALESCE(ft.fit_domain_hit, 0) * 25)
                        + LEAST(30,
                            (COALESCE(sr.search_domain_hit, 0) * 15)
                            + (COALESCE(sr.search_kw_hit, 0) * 15)
                            + (COALESCE(sr.search_city_hit, 0) * 5)
                        )
                        + (CASE WHEN cp.years_of_experience >= :exp_min THEN 5 ELSE 0 END)
                        + (CASE WHEN :has_city IS TRUE AND addr.city ILIKE :city_pattern THEN 5 ELSE 0 END)
                    ) AS match_score
                FROM candidate_pool pool
                JOIN candidate_profiles cp ON cp.candidate_id = pool.candidate_id
                JOIN accounts a ON a.account_id = cp.account_id
                LEFT JOIN addresses addr ON addr.address_id = cp.address_id
                LEFT JOIN skill_hits sh ON sh.candidate_id = cp.candidate_id
                LEFT JOIN fit_topic_hits ft ON ft.candidate_id = cp.candidate_id
                LEFT JOIN search_hits sr ON sr.candidate_id = cp.candidate_id
                WHERE a.status = 'ACTIVE'
                  AND COALESCE(cp.web_job_alerts_enabled, TRUE) IS TRUE
                  AND NOT EXISTS (
                      SELECT 1 FROM job_notifications jn
                      WHERE jn.candidate_id = cp.candidate_id
                        AND jn.job_post_id = :job_post_id
                  )
            )
            SELECT candidate_id,
                   matched_skills,
                   fit_domain_hit,
                   search_domain_hit,
                   search_kw_hit,
                   search_city_hit,
                   match_score
            FROM scored
            WHERE match_score >= 25
               OR matched_skills >= 1
               OR fit_domain_hit = 1
               OR search_domain_hit = 1
               OR search_kw_hit = 1
            ORDER BY match_score DESC
            LIMIT 100
            """
        ),
        {
            "has_skills": bool(job_skill_ids),
            "job_skill_ids": job_skill_ids or [-1],
            "has_domains": bool(job_domain_ids),
            "job_domain_ids": job_domain_ids or [-1],
            "has_kw": bool(kw_patterns),
            "kw_patterns": kw_patterns or [""],
            "has_city": bool(city),
            "city_pattern": f"%{city}%" if city else "",
            "exp_min": float(job.experience_years_min or 0),
            "job_post_id": job_post_id,
        },
    ).mappings().all()

    created_notifs: list[JobNotification] = []
    for row in matched_rows:
        reasons: list[str] = []
        if int(row["matched_skills"] or 0) > 0:
            reasons.append(f"khớp {int(row['matched_skills'])} kỹ năng trong hồ sơ/CV")
        if int(row["fit_domain_hit"] or 0) > 0:
            reasons.append("cùng lĩnh vực bạn từng phân tích CV")
        if int(row["search_domain_hit"] or 0) > 0 or int(row["search_kw_hit"] or 0) > 0:
            reasons.append("phù hợp lịch sử tìm kiếm gần đây")
        if not reasons and int(row["search_city_hit"] or 0) > 0:
            reasons.append("phù hợp khu vực bạn đang tìm việc")
        reason_text = ", ".join(reasons) if reasons else "phù hợp với hồ sơ của bạn"

        notif = JobNotification(
            candidate_id=row["candidate_id"],
            job_post_id=job_post_id,
            title=f"Cơ hội việc làm mới: {job.title}",
            content=(
                f"{company_name} vừa đăng tuyển vị trí '{job.title}' ({reason_text})."
            ),
            is_read=False,
        )
        db.add(notif)
        created_notifs.append(notif)

    if created_notifs:
        db.flush()
        logger.info(
            "Đã tự động tạo %d job_notifications cho job_post_id=%s",
            len(created_notifs),
            job_post_id,
        )

    return created_notifs


def dispatch_job_alert_emails(job_post_id: uuid.UUID) -> int:
    """Chạy ở background task: gửi email cho các ứng viên đã bật nhận thông báo việc làm."""
    from datetime import datetime, timezone
    from app.core.config import settings
    from app.core.database import SessionLocal
    from app.models.system import Account
    from app.services.email_service import send_job_recommendation_email

    if not settings.SMTP_HOST:
        return 0

    sent_count = 0
    db = SessionLocal()
    try:
        job = db.get(JobPost, job_post_id)
        if not job or job.approval_status != "APPROVED":
            return 0

        company_name = job.company.name if job.company else "Nhà tuyển dụng"
        address = db.get(Address, job.address_id) if job.address_id else None
        city = address.city if address else None
        salary_text = _format_job_salary_text(job)
        base_url = settings.FRONTEND_BASE_URL.rstrip("/")
        job_url = f"{base_url}/jobs?jobId={job_post_id}"
        settings_url = f"{base_url}/candidate/account"

        rows = db.execute(
            select(
                JobNotification.notification_id,
                JobNotification.content,
                CandidateProfile.full_name,
                Account.email,
            )
            .join(CandidateProfile, CandidateProfile.candidate_id == JobNotification.candidate_id)
            .join(Account, Account.account_id == CandidateProfile.account_id)
            .where(
                JobNotification.job_post_id == job_post_id,
                JobNotification.email_sent_at.is_(None),
                CandidateProfile.email_job_alerts_enabled.is_(True),
                Account.status == "ACTIVE",
            )
        ).all()

        for notif_id, content, full_name, email in rows:
            ok = send_job_recommendation_email(
                to_email=email,
                candidate_name=full_name,
                job_title=job.title,
                company_name=company_name,
                city=city,
                salary_text=salary_text,
                match_reasons=content,
                job_url=job_url,
                settings_url=settings_url,
            )
            if ok:
                notif_obj = db.get(JobNotification, notif_id)
                if notif_obj:
                    notif_obj.email_sent_at = datetime.now(timezone.utc)
                    sent_count += 1

        if sent_count > 0:
            db.commit()
    except Exception as exc:
        db.rollback()
        logger.warning("Lỗi khi gửi background email cho job_post_id=%s: %s", job_post_id, exc)
    finally:
        db.close()

    return sent_count
