"""Service layer for Job Postings, Skills, Certificates, and Domains."""

from datetime import datetime, timezone
from decimal import Decimal
import logging
from typing import Optional
import uuid

from fastapi import HTTPException, status
from sqlalchemy import and_, func, or_, select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.business import (
    Address,
    CandidateProfile,
    Certificate,
    Company,
    Domain,
    JobCertificate,
    JobDomain,
    JobPost,
    JobSkill,
    RecruiterProfile,
    Resume,
    SearchHistory,
    Skill,
)
from app.schemas.candidate import AddressResponse
from app.schemas.jobs import (
    CertificateCatalogItem,
    DomainCatalogItem,
    JobCertificateResponse,
    JobDomainResponse,
    JobModerationResponse,
    JobPostCreateRequest,
    JobPostResponse,
    JobSearchResponse,
    JobSkillResponse,
    RecruiterJobListResponse,
    SkillCatalogItem,
)
from app.services import notification_service

logger = logging.getLogger(__name__)


def _format_job_post_response(post: JobPost, db: Session) -> JobPostResponse:
    """Format JobPost ORM model into JobPostResponse schema."""
    address_response: Optional[AddressResponse] = None
    if post.address:
        address_response = AddressResponse.model_validate(post.address)
    elif post.address_id:
        addr = db.get(Address, post.address_id)
        if addr:
            address_response = AddressResponse.model_validate(addr)

    company_name: Optional[str] = None
    company_verified: Optional[bool] = None
    comp = post.company if post.company else (db.get(Company, post.company_id) if post.company_id else None)
    if comp:
        company_name = comp.name
        company_verified = comp.verification_status == "VERIFIED"

    skills_data = [
        JobSkillResponse(
            skill_id=js.skill_id,
            skill_name=js.skill.skill_name if js.skill else "",
            category=js.skill.category if js.skill else "",
            requirement_type=js.requirement_type,
            min_years_experience=float(js.min_years_experience or 0.0),
        )
        for js in post.skills
    ]

    certs_data = [
        JobCertificateResponse(
            certificate_id=jc.certificate_id,
            certificate_name=jc.certificate.certificate_name if jc.certificate else "",
            issuer=jc.certificate.issuer if jc.certificate else "",
            is_mandatory=jc.is_mandatory,
        )
        for jc in post.certificates
    ]

    domains_data = [
        JobDomainResponse(
            domain_id=jd.domain_id,
            domain_name=jd.domain.domain_name if jd.domain else "",
            description=jd.domain.description if jd.domain else None,
        )
        for jd in post.domains
    ]

    return JobPostResponse(
        job_id=post.job_post_id,
        recruiter_id=post.recruiter_id,
        company_id=post.company_id,
        company_name=company_name,
        company_verified=company_verified,
        title=post.title,
        position=post.position,
        job_description=post.job_description,
        requirements=post.requirements,
        benefits=post.benefits,
        job_type=post.job_type,
        workplace_type=post.workplace_type,
        address_id=post.address_id,
        address=address_response,
        salary_min=post.salary_min,
        salary_max=post.salary_max,
        is_salary_negotiable=post.is_salary_negotiable,
        experience_years_min=float(post.experience_years_min or 0.0),
        required_education=post.required_education,
        approval_status=post.approval_status,
        rejection_reason=post.rejection_reason,
        approved_by=post.approved_by,
        approved_at=post.approved_at,
        deadline=post.deadline,
        created_at=post.created_at,
        skills=skills_data,
        certificates=certs_data,
        domains=domains_data,
    )


def create_job_post(
    db: Session, account_id: uuid.UUID, payload: JobPostCreateRequest
) -> JobPostResponse:
    """Tạo mới tin tuyển dụng gắn kèm kỹ năng, chứng chỉ và lĩnh vực hoạt động."""
    recruiter = db.scalar(
        select(RecruiterProfile).where(RecruiterProfile.account_id == account_id)
    )
    if not recruiter:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Chỉ tài khoản Nhà tuyển dụng mới có quyền đăng tin tuyển dụng.",
        )

    company = db.get(Company, recruiter.company_id)
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy thông tin công ty của nhà tuyển dụng.",
        )

    now_utc = datetime.now(timezone.utc)
    deadline_dt = payload.deadline
    if deadline_dt.tzinfo is None:
        deadline_dt = deadline_dt.replace(tzinfo=timezone.utc)

    if deadline_dt <= now_utc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Hạn chót nộp hồ sơ (deadline) phải lớn hơn thời điểm hiện tại.",
        )

    # Xử lý địa chỉ làm việc
    address_id: Optional[uuid.UUID] = payload.address_id
    if payload.address:
        new_address = Address(
            street_address=payload.address.street_address,
            ward=payload.address.ward,
            city=payload.address.city,
            country=payload.address.country,
        )
        db.add(new_address)
        db.flush()
        address_id = new_address.address_id
    elif address_id:
        existing_addr = db.get(Address, address_id)
        if not existing_addr:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Địa chỉ với ID {address_id} không tồn tại trong hệ thống.",
            )
        is_company_addr = company.address_id == address_id
        if not is_company_addr:
            owned_post_addr = db.scalar(
                select(JobPost.job_post_id).where(
                    JobPost.company_id == company.company_id,
                    JobPost.address_id == address_id,
                )
            )
            if not owned_post_addr:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Địa chỉ không thuộc quyền quản lý của doanh nghiệp bạn.",
                )
    elif payload.workplace_type != "REMOTE" and company.address_id:
        address_id = company.address_id

    # Kiểm tra tính hợp lệ và chống trùng lặp kỹ năng
    skill_ids = [s.skill_id for s in payload.skills]
    if len(skill_ids) != len(set(skill_ids)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Danh sách kỹ năng chứa các ID kỹ năng trùng lặp.",
        )
    for s in payload.skills:
        skill = db.get(Skill, s.skill_id)
        if not skill:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Kỹ năng với ID {s.skill_id} không tồn tại trong hệ thống.",
            )

    # Kiểm tra chứng chỉ
    cert_ids = [c.certificate_id for c in payload.certificates]
    if len(cert_ids) != len(set(cert_ids)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Danh sách chứng chỉ chứa các ID chứng chỉ trùng lặp.",
        )
    for c in payload.certificates:
        cert = db.get(Certificate, c.certificate_id)
        if not cert:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Chứng chỉ với ID {c.certificate_id} không tồn tại trong hệ thống.",
            )

    # Kiểm tra lĩnh vực
    if len(payload.domain_ids) != len(set(payload.domain_ids)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Danh sách lĩnh vực chứa các ID lĩnh vực trùng lặp.",
        )
    for d_id in payload.domain_ids:
        domain = db.get(Domain, d_id)
        if not domain:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Lĩnh vực với ID {d_id} không tồn tại trong hệ thống.",
            )

    # Tạo bản ghi bài đăng tuyển dụng
    job_post = JobPost(
        recruiter_id=recruiter.recruiter_id,
        company_id=recruiter.company_id,
        position=payload.position,
        title=payload.title,
        job_description=payload.job_description,
        requirements=payload.requirements,
        benefits=payload.benefits,
        job_type=payload.job_type,
        workplace_type=payload.workplace_type,
        address_id=address_id,
        salary_min=payload.salary_min,
        salary_max=payload.salary_max,
        is_salary_negotiable=payload.is_salary_negotiable,
        experience_years_min=Decimal(str(payload.experience_years_min)),
        required_education=payload.required_education,
        approval_status="PENDING",
        deadline=deadline_dt,
    )
    db.add(job_post)
    db.flush()

    for s in payload.skills:
        db.add(
            JobSkill(
                job_post_id=job_post.job_post_id,
                skill_id=s.skill_id,
                requirement_type=s.requirement_type,
                min_years_experience=Decimal(str(s.min_years_experience)),
            )
        )

    for c in payload.certificates:
        db.add(
            JobCertificate(
                job_post_id=job_post.job_post_id,
                certificate_id=c.certificate_id,
                is_mandatory=c.is_mandatory,
            )
        )

    for d_id in payload.domain_ids:
        db.add(
            JobDomain(
                job_post_id=job_post.job_post_id,
                domain_id=d_id,
            )
        )

    db.commit()
    db.refresh(job_post)
    logger.info(
        "Tạo tin tuyển dụng thành công: %s bởi recruiter %s",
        job_post.job_post_id,
        recruiter.recruiter_id,
    )
    return _format_job_post_response(job_post, db)


def get_recruiter_jobs(
    db: Session,
    account_id: uuid.UUID,
    approval_status: Optional[str] = None,
    page: int = 1,
    limit: int = 20,
) -> RecruiterJobListResponse:
    """Lấy danh sách tin tuyển dụng do nhà tuyển dụng đăng tải kèm trạng thái duyệt."""
    recruiter = db.scalar(
        select(RecruiterProfile).where(RecruiterProfile.account_id == account_id)
    )
    if not recruiter:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Chỉ tài khoản Nhà tuyển dụng mới có danh sách tin đã đăng.",
        )

    query = select(JobPost).where(JobPost.recruiter_id == recruiter.recruiter_id)
    count_query = select(func.count(JobPost.job_post_id)).where(
        JobPost.recruiter_id == recruiter.recruiter_id
    )

    if approval_status:
        status_normalized = approval_status.upper().strip()
        query = query.where(JobPost.approval_status == status_normalized)
        count_query = count_query.where(JobPost.approval_status == status_normalized)

    total = db.scalar(count_query) or 0
    offset = (page - 1) * limit
    posts = db.scalars(
        query.order_by(JobPost.created_at.desc()).offset(offset).limit(limit)
    ).all()

    items = [_format_job_post_response(post, db) for post in posts]
    return RecruiterJobListResponse(items=items, total=total, page=page, limit=limit)


def delete_job_post(
    db: Session,
    account_id: uuid.UUID,
    job_id: uuid.UUID,
    is_admin: bool = False,
) -> dict:
    """Xóa tin tuyển dụng (nếu còn hạn và có ứng viên đã ứng tuyển thì gửi thông báo ngừng tuyển)."""
    from app.services.notification_service import create_other_notification

    job_post = db.scalar(select(JobPost).where(JobPost.job_post_id == job_id))
    if not job_post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy tin tuyển dụng.",
        )

    if not is_admin:
        recruiter = db.scalar(
            select(RecruiterProfile).where(RecruiterProfile.account_id == account_id)
        )
        if not recruiter or job_post.recruiter_id != recruiter.recruiter_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Bạn không có quyền xóa tin tuyển dụng này.",
            )

    now = datetime.now(timezone.utc)
    deadline_dt = job_post.deadline
    if deadline_dt is not None and deadline_dt.tzinfo is None:
        deadline_dt = deadline_dt.replace(tzinfo=timezone.utc)
    is_still_open = deadline_dt is None or deadline_dt >= now

    applicant_rows = db.execute(
        text(
            """
            SELECT ja.status, cp.account_id
            FROM job_applications ja
            JOIN candidate_profiles cp ON cp.candidate_id = ja.candidate_id
            WHERE ja.job_post_id = :job_id
            """
        ),
        {"job_id": job_post.job_post_id},
    ).mappings().all()

    notified_count = 0
    if applicant_rows and is_still_open:
        seen_accounts: set[uuid.UUID] = set()
        for row in applicant_rows:
            candidate_account_id = row["account_id"]
            if row["status"] == "WITHDRAWN" or candidate_account_id in seen_accounts:
                continue
            seen_accounts.add(candidate_account_id)
            create_other_notification(
                db=db,
                account_id=candidate_account_id,
                notification_type="APPLICATION_UPDATE",
                title="Tin tuyển dụng đã ngừng tuyển",
                message=f'Tin tuyển dụng "{job_post.title}" mà bạn đã ứng tuyển đã ngừng tuyển.',
            )
            notified_count += 1

    if applicant_rows:
        db.execute(
            text("DELETE FROM job_applications WHERE job_post_id = :job_id"),
            {"job_id": job_post.job_post_id},
        )

    db.delete(job_post)
    db.commit()

    return {
        "message": "Đã xóa tin tuyển dụng thành công.",
        "job_id": str(job_id),
        "notified_applicants": notified_count,
    }


def get_job_detail(
    db: Session,
    job_id: uuid.UUID,
    token_payload: Optional[dict] = None,
) -> JobPostResponse:
    """Xem chi tiết bài đăng tuyển dụng theo ID (chỉ cho phép xem tin chưa duyệt nếu là ADMIN hoặc chính chủ)."""
    job_post = db.get(JobPost, job_id)
    if not job_post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy tin tuyển dụng.",
        )

    if job_post.approval_status != "APPROVED":
        roles = (token_payload or {}).get("roles", [])
        is_allowed = "ADMIN" in roles
        if not is_allowed and "RECRUITER" in roles and token_payload and token_payload.get("sub"):
            try:
                account_uuid = uuid.UUID(str(token_payload.get("sub")))
                recruiter = db.scalar(
                    select(RecruiterProfile).where(RecruiterProfile.account_id == account_uuid)
                )
                is_allowed = bool(recruiter and recruiter.recruiter_id == job_post.recruiter_id)
            except ValueError:
                is_allowed = False
        if not is_allowed:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Không tìm thấy tin tuyển dụng.",
            )

    return _format_job_post_response(job_post, db)


def save_job_for_candidate(
    db: Session,
    account_id: uuid.UUID,
    job_id: uuid.UUID,
) -> dict:
    """Lưu tin tuyển dụng đã duyệt vào bảng saved_jobs của ứng viên."""
    candidate = db.scalar(
        select(CandidateProfile).where(CandidateProfile.account_id == account_id)
    )
    if not candidate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy hồ sơ ứng viên.",
        )

    job_post = db.get(JobPost, job_id)
    if not job_post or job_post.approval_status != "APPROVED":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy tin tuyển dụng hợp lệ để lưu.",
        )

    db.execute(
        text("""
            INSERT INTO saved_jobs (candidate_id, job_post_id)
            VALUES (:candidate_id, :job_post_id)
            ON CONFLICT (candidate_id, job_post_id) DO NOTHING
        """),
        {"candidate_id": str(candidate.candidate_id), "job_post_id": str(job_id)},
    )
    db.commit()
    return {
        "job_id": str(job_id),
        "candidate_id": str(candidate.candidate_id),
        "saved": True,
        "message": f"Đã lưu công việc {job_id} vào danh sách yêu thích.",
    }


def unsave_job_for_candidate(
    db: Session,
    account_id: uuid.UUID,
    job_id: uuid.UUID,
) -> dict:
    """Xóa tin tuyển dụng khỏi danh sách saved_jobs của ứng viên."""
    candidate = db.scalar(
        select(CandidateProfile).where(CandidateProfile.account_id == account_id)
    )
    if not candidate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy hồ sơ ứng viên.",
        )

    db.execute(
        text("""
            DELETE FROM saved_jobs
            WHERE candidate_id = :candidate_id AND job_post_id = :job_post_id
        """),
        {"candidate_id": str(candidate.candidate_id), "job_post_id": str(job_id)},
    )
    db.commit()
    return {
        "job_id": str(job_id),
        "candidate_id": str(candidate.candidate_id),
        "saved": False,
        "message": "Đã bỏ lưu công việc khỏi danh sách yêu thích.",
    }


def apply_job_for_candidate(
    db: Session,
    account_id: uuid.UUID,
    job_id: uuid.UUID,
    resume_id: Optional[uuid.UUID] = None,
) -> dict:
    """Nộp đơn ứng tuyển vào bảng job_applications của ứng viên."""
    candidate = db.scalar(
        select(CandidateProfile).where(CandidateProfile.account_id == account_id)
    )
    if not candidate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy hồ sơ ứng viên.",
        )

    job_post = db.get(JobPost, job_id)
    if not job_post or job_post.approval_status != "APPROVED":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy tin tuyển dụng hợp lệ để ứng tuyển.",
        )

    now_utc = datetime.now(timezone.utc)
    if job_post.deadline is not None:
        dl = job_post.deadline
        if dl.tzinfo is None:
            dl = dl.replace(tzinfo=timezone.utc)
        if dl <= now_utc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Tin tuyển dụng đã hết hạn nộp hồ sơ.",
            )

    if resume_id is not None:
        resume = db.get(Resume, resume_id)
        if not resume or resume.candidate_id != candidate.candidate_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Không tìm thấy CV hợp lệ thuộc tài khoản của bạn.",
            )
    else:
        resume = db.scalar(
            select(Resume)
            .where(Resume.candidate_id == candidate.candidate_id)
            .order_by(Resume.created_at.desc())
        )
        if not resume:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Vui lòng tải lên ít nhất một CV trước khi ứng tuyển.",
            )

    try:
        app_id = db.execute(
            text("""
                INSERT INTO job_applications (job_post_id, candidate_id, resume_id, status)
                VALUES (:job_post_id, :candidate_id, :resume_id, 'SUBMITTED')
                ON CONFLICT (job_post_id, candidate_id) DO NOTHING
                RETURNING application_id
            """),
            {
                "job_post_id": str(job_id),
                "candidate_id": str(candidate.candidate_id),
                "resume_id": str(resume.resume_id),
            },
        ).scalar()
        if not app_id:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bạn đã nộp đơn ứng tuyển công việc này trước đó.",
            )
        recruiter = db.get(RecruiterProfile, job_post.recruiter_id)
        if recruiter and getattr(recruiter, "notify_new_applications", True):
            notification_service.create_other_notification(
                db=db,
                account_id=recruiter.account_id,
                notification_type="APPLICATION_UPDATE",
                title="Có ứng viên mới ứng tuyển",
                message=f'Ứng viên {candidate.full_name} vừa ứng tuyển vào tin "{job_post.title}".',
            )
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bạn đã nộp đơn ứng tuyển công việc này trước đó.",
        )

    return {
        "application_id": str(app_id),
        "job_id": str(job_id),
        "candidate_id": str(candidate.candidate_id),
        "resume_id": str(resume.resume_id),
        "status": "SUBMITTED",
        "message": f"Đã nộp đơn ứng tuyển công việc {job_id} thành công.",
    }


def get_skills_catalog(db: Session, category: Optional[str] = None) -> list[SkillCatalogItem]:
    """Lấy danh mục các kỹ năng chuẩn hóa hệ thống."""
    query = select(Skill)
    if category:
        query = query.where(Skill.category == category)
    skills = db.scalars(query.order_by(Skill.skill_name.asc())).all()
    return [SkillCatalogItem.model_validate(s) for s in skills]


def get_certificates_catalog(
    db: Session, category: Optional[str] = None
) -> list[CertificateCatalogItem]:
    """Lấy danh mục các chứng chỉ chuẩn hóa hệ thống."""
    query = select(Certificate)
    if category:
        query = query.where(Certificate.category == category)
    certs = db.scalars(query.order_by(Certificate.certificate_name.asc())).all()
    return [CertificateCatalogItem.model_validate(c) for c in certs]


def get_domains_catalog(db: Session) -> list[DomainCatalogItem]:
    """Lấy danh mục các lĩnh vực chuẩn hóa hệ thống."""
    domains = db.scalars(select(Domain).order_by(Domain.domain_name.asc())).all()
    return [DomainCatalogItem.model_validate(d) for d in domains]


def moderate_job_post(
    db: Session,
    job_id: uuid.UUID,
    admin_account_id: uuid.UUID,
    approval_status: str,
    rejection_reason: Optional[str] = None,
) -> JobModerationResponse:
    """Admin duyệt hoặc từ chối bài đăng tuyển dụng và tự động gửi thông báo tới nhà tuyển dụng."""
    job_post = db.get(JobPost, job_id)
    if not job_post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy tin tuyển dụng với ID đã cung cấp.",
        )

    status_upper = approval_status.upper().strip()
    if status_upper not in ("APPROVED", "REJECTED"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Trạng thái kiểm duyệt chỉ chấp nhận 'APPROVED' hoặc 'REJECTED'.",
        )

    if status_upper == "REJECTED":
        if not rejection_reason or not rejection_reason.strip():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Vui lòng cung cấp lý do từ chối bài đăng tuyển dụng.",
            )
        rejection_reason_clean = rejection_reason.strip()
    else:
        rejection_reason_clean = None

    now_utc = datetime.now(timezone.utc)
    job_post.approval_status = status_upper
    job_post.approved_by = admin_account_id
    job_post.approved_at = now_utc
    job_post.rejection_reason = rejection_reason_clean

    # Gửi thông báo đến tài khoản nhà tuyển dụng
    notification_id: Optional[int] = None
    recruiter = db.get(RecruiterProfile, job_post.recruiter_id)
    if recruiter and getattr(recruiter, "notify_job_approval", True):
        if status_upper == "APPROVED":
            notif_title = "Tin tuyển dụng của bạn đã được phê duyệt"
            notif_msg = (
                f'Tin tuyển dụng "{job_post.title}" đã được Admin phê duyệt thành công '
                f"và hiện đang được hiển thị công khai trên hệ thống CView."
            )
        else:
            notif_title = "Tin tuyển dụng của bạn bị từ chối phê duyệt"
            notif_msg = (
                f'Tin tuyển dụng "{job_post.title}" đã bị Admin từ chối phê duyệt. '
                f"Lý do: {rejection_reason_clean}. Vui lòng kiểm tra và cập nhật lại bài đăng."
            )

        notif = notification_service.create_other_notification(
            db=db,
            account_id=recruiter.account_id,
            notification_type="JOB_APPROVAL_STATUS",
            title=notif_title,
            message=notif_msg,
        )
        notification_id = notif.notification_id

    # Nếu tin được phê duyệt (APPROVED), tự động tạo job_notifications cho ứng viên có tìm kiếm phù hợp
    if status_upper == "APPROVED":
        try:
            notification_service.auto_generate_job_notifications_for_post(
                db=db, job_post_id=job_post.job_post_id
            )
        except Exception as exc:
            logger.warning(
                "Không thể tự động tạo job_notifications cho tin %s: %s",
                job_post.job_post_id,
                exc,
            )

    db.commit()
    db.refresh(job_post)

    msg = (
        f"Tin tuyển dụng '{job_post.title}' đã được phê duyệt thành công."
        if status_upper == "APPROVED"
        else f"Tin tuyển dụng '{job_post.title}' đã bị từ chối phê duyệt."
    )

    logger.info(
        "Admin %s đã kiểm duyệt tin %s: status=%s",
        admin_account_id,
        job_id,
        status_upper,
    )

    return JobModerationResponse(
        job_id=job_post.job_post_id,
        title=job_post.title,
        approval_status=job_post.approval_status,
        approved_by=job_post.approved_by,
        approved_at=job_post.approved_at,
        rejection_reason=job_post.rejection_reason,
        notification_id=notification_id,
        message=msg,
    )


def get_pending_jobs(
    db: Session,
    page: int = 1,
    limit: int = 20,
) -> RecruiterJobListResponse:
    """Lấy danh sách các tin tuyển dụng đang chờ kiểm duyệt (approval_status = 'PENDING')."""
    query = select(JobPost).where(JobPost.approval_status == "PENDING")
    count_query = select(func.count(JobPost.job_post_id)).where(
        JobPost.approval_status == "PENDING"
    )

    total = db.scalar(count_query) or 0
    offset = (page - 1) * limit
    posts = db.scalars(
        query.order_by(JobPost.created_at.desc()).offset(offset).limit(limit)
    ).all()

    items = [_format_job_post_response(post, db) for post in posts]
    return RecruiterJobListResponse(items=items, total=total, page=page, limit=limit)


def search_jobs(
    db: Session,
    keyword: Optional[str] = None,
    city: Optional[str] = None,
    domain_id: Optional[int] = None,
    job_type: Optional[str] = None,
    workplace_type: Optional[str] = None,
    salary_min: Optional[int] = None,
    salary_max: Optional[int] = None,
    page: int = 1,
    limit: int = 20,
    current_account_id: Optional[uuid.UUID] = None,
) -> JobSearchResponse:
    """Tìm kiếm việc làm đã phê duyệt và còn hạn nộp hồ sơ theo từ khóa và các tiêu chí lọc, tự động ghi search_history nếu là ứng viên."""
    query = select(JobPost).where(
        JobPost.approval_status == "APPROVED",
        or_(JobPost.deadline.is_(None), JobPost.deadline > func.now()),
    )

    if keyword:
        kw = keyword.strip()
        if kw:
            query = query.outerjoin(Company, JobPost.company_id == Company.company_id)
            query = query.where(
                or_(
                    JobPost.title.ilike(f"%{kw}%"),
                    JobPost.position.ilike(f"%{kw}%"),
                    JobPost.job_description.ilike(f"%{kw}%"),
                    JobPost.requirements.ilike(f"%{kw}%"),
                    Company.name.ilike(f"%{kw}%"),
                )
            )

    if city:
        c = city.strip()
        if c:
            c_variants = [c]
            c_lower = c.lower()
            if "hà nội" in c_lower or "ha noi" in c_lower:
                c_variants.extend(["Ha Noi", "Hà Nội"])
            elif "hồ chí minh" in c_lower or "ho chi minh" in c_lower:
                c_variants.extend(["Ho Chi Minh", "Hồ Chí Minh", "TP. Hồ Chí Minh"])
            elif "đà nẵng" in c_lower or "da nang" in c_lower:
                c_variants.extend(["Da Nang", "Đà Nẵng"])

            query = query.join(Address, JobPost.address_id == Address.address_id)
            query = query.where(or_(*[Address.city.ilike(f"%{v}%") for v in set(c_variants)]))

    valid_domain_id = None
    if domain_id is not None:
        dom = db.get(Domain, domain_id)
        if dom:
            valid_domain_id = domain_id
            query = query.where(JobPost.domains.any(JobDomain.domain_id == domain_id))
        else:
            # Nếu domain_id không tồn tại trong hệ thống, không có bài tuyển dụng nào khớp
            query = query.where(JobPost.job_post_id == None)

    if job_type:
        query = query.where(JobPost.job_type == job_type.upper().strip())

    if workplace_type:
        query = query.where(JobPost.workplace_type == workplace_type.upper().strip())

    if salary_min is not None:
        query = query.where(
            or_(
                JobPost.salary_max >= salary_min,
                JobPost.salary_min >= salary_min,
                JobPost.is_salary_negotiable.is_(True),
            )
        )

    if salary_max is not None:
        query = query.where(
            JobPost.is_salary_negotiable.is_(False),
            or_(
                and_(
                    JobPost.salary_min.is_not(None),
                    JobPost.salary_min <= salary_max,
                ),
                and_(
                    JobPost.salary_min.is_(None),
                    JobPost.salary_max.is_not(None),
                    JobPost.salary_max <= salary_max,
                ),
            ),
        )

    count_query = select(func.count()).select_from(query.subquery())
    total = db.scalar(count_query) or 0

    offset = (page - 1) * limit
    posts = (
        db.scalars(
            query.order_by(JobPost.created_at.desc()).offset(offset).limit(limit)
        )
        .unique()
        .all()
    )

    items = [_format_job_post_response(post, db) for post in posts]

    if posts:
        returned_job_ids = [post.job_post_id for post in posts]
        try:
            db.execute(
                update(JobPost)
                .where(JobPost.job_post_id.in_(returned_job_ids))
                .values(search_appearances_count=JobPost.search_appearances_count + 1)
            )
            db.commit()
        except Exception as exc:
            db.rollback()
            logger.warning("Không thể cập nhật search_appearances_count: %s", exc)

    # Tự động ghi vết vào bảng search_history nếu tài khoản đăng nhập là Ứng viên (CANDIDATE)
    if current_account_id:
        candidate = db.scalar(
            select(CandidateProfile).where(CandidateProfile.account_id == current_account_id)
        )
        if candidate:
            try:
                history_record = SearchHistory(
                    candidate_id=candidate.candidate_id,
                    keyword=keyword.strip() if keyword else None,
                    domain_id=valid_domain_id,
                    city=city.strip() if city else None,
                    min_salary=salary_min,
                    results_count=total,
                )
                db.add(history_record)
                db.commit()
            except Exception as exc:
                db.rollback()
                logger.warning("Không thể lưu search_history do lỗi ràng buộc: %s", exc)

    return JobSearchResponse(
        items=items,
        total=total,
        page=page,
        limit=limit,
        keyword=keyword,
        city=city,
        domain_id=domain_id,
        job_type=job_type,
        workplace_type=workplace_type,
        salary_min=salary_min,
        salary_max=salary_max,
    )


