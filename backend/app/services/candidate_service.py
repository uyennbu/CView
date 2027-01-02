"""Business logic for Candidate Profile & Address management."""

from datetime import date
from decimal import Decimal
import logging
from pathlib import Path
import re
from typing import Optional
import uuid

from fastapi import HTTPException, status
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.business import Address, CandidateProfile, Resume, ResumeSkill, Skill
from app.models.system import Account
from app.schemas.candidate import (
    AddressResponse,
    CandidateProfileResponse,
    CandidateProfileUpdateRequest,
    SavedJobItemResponse,
    SavedJobListResponse,
    SocialLinksSchema,
)

logger = logging.getLogger(__name__)
_SCHOOL_RE = re.compile(
    r"(?:trường\s+đại\s+học|đại\s+học|học\s+viện|cao\s+đẳng|university|institute|college)[^\n|,;()]{2,80}",
    re.IGNORECASE,
)


def _extract_resume_career_extras(
    db: Session, candidate_id: uuid.UUID
) -> tuple[list[str], Optional[str], Optional[str]]:
    """Lấy danh sách kỹ năng và ngành/trường (nếu trích xuất được) từ CV mới nhất."""
    latest_resume = db.scalar(
        select(Resume)
        .where(Resume.candidate_id == candidate_id)
        .order_by(Resume.created_at.desc())
    )
    if not latest_resume:
        return [], None, None

    skills = list(
        db.scalars(
            select(Skill.skill_name)
            .join(ResumeSkill, ResumeSkill.skill_id == Skill.skill_id)
            .where(ResumeSkill.resume_id == latest_resume.resume_id)
        ).all()
    )

    major: Optional[str] = None
    school: Optional[str] = None
    try:
        if latest_resume.file_url:
            from app.services.pdf_parser import parse_resume_pdf
            from app.services.storage_service import read_pdf_from_minio

            pdf_bytes = read_pdf_from_minio(latest_resume.file_url)
            parsed = parse_resume_pdf(pdf_bytes)
            majors = parsed.get("education_majors") or []
            if majors:
                major = str(majors[0]).strip() or None
            cv_text = parsed.get("text") or ""
            school_match = _SCHOOL_RE.search(cv_text)
            if school_match:
                school = school_match.group(0).strip(" .:-")
    except Exception:
        pass

    return skills, major, school


def _serialize_candidate_profile(
    db: Session, account: Account, profile: CandidateProfile, address: Optional[Address]
) -> CandidateProfileResponse:
    needs_resume_fallback = (
        profile.skills is None
        or profile.education_major is None
        or profile.education_school is None
    )
    cv_skills, cv_major, cv_school = (
        _extract_resume_career_extras(db, profile.candidate_id)
        if needs_resume_fallback
        else ([], None, None)
    )
    return CandidateProfileResponse(
        candidate_id=profile.candidate_id,
        account_id=account.account_id,
        username=account.username,
        email=account.email,
        phone_number=account.phone_number,
        full_name=profile.full_name,
        date_of_birth=profile.date_of_birth,
        gender=profile.gender,
        current_job_title=profile.current_job_title,
        years_of_experience=float(profile.years_of_experience),
        education_level=profile.education_level,
        education_major=profile.education_major if profile.education_major is not None else cv_major,
        education_school=profile.education_school if profile.education_school is not None else cv_school,
        skills=profile.skills if profile.skills is not None else cv_skills,
        social_links=SocialLinksSchema(**(profile.social_links or {})),
        email_job_alerts_enabled=bool(getattr(profile, "email_job_alerts_enabled", True)),
        web_job_alerts_enabled=bool(getattr(profile, "web_job_alerts_enabled", True)),
        address=AddressResponse.model_validate(address) if address else None,
        created_at=profile.created_at,
    )


def get_candidate_profile(db: Session, account_id: uuid.UUID) -> CandidateProfileResponse:
    """Lấy chi tiết hồ sơ cá nhân và địa chỉ cư trú của Ứng viên theo account_id."""
    account = db.get(Account, account_id)
    if not account:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy tài khoản người dùng.",
        )

    profile = db.scalar(
        select(CandidateProfile).where(CandidateProfile.account_id == account.account_id)
    )

    # Trường hợp tài khoản CANDIDATE chưa có bản ghi hồ sơ, tự động khởi tạo mặc định
    if not profile:
        profile = CandidateProfile(
            account_id=account.account_id,
            full_name=account.username,
            years_of_experience=Decimal("0.0"),
            education_level="BACHELOR",
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)

    address: Optional[Address] = None
    if profile.address_id:
        address = db.get(Address, profile.address_id)

    return _serialize_candidate_profile(db, account, profile, address)


def update_candidate_profile(
    db: Session, account_id: uuid.UUID, payload: CandidateProfileUpdateRequest
) -> CandidateProfileResponse:
    """Cập nhật hồ sơ cá nhân (candidate_profiles), số điện thoại (accounts) và địa chỉ (addresses) trong 1 transaction."""
    account = db.get(Account, account_id)
    if not account:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy tài khoản người dùng.",
        )

    profile = db.scalar(
        select(CandidateProfile).where(CandidateProfile.account_id == account.account_id)
    )
    if not profile:
        profile = CandidateProfile(
            account_id=account.account_id,
            full_name=account.username,
            years_of_experience=Decimal("0.0"),
            education_level="BACHELOR",
        )
        db.add(profile)
        db.flush()

    # 1. Cập nhật họ và tên
    if payload.full_name is not None:
        name_clean = payload.full_name.strip()
        if len(name_clean) < 2:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Họ và tên phải có ít nhất 2 ký tự.",
            )
        profile.full_name = name_clean

    # 2. Cập nhật số điện thoại (kiểm tra tính duy nhất trên bảng accounts)
    if payload.phone_number is not None:
        phone_clean = payload.phone_number.strip()
        if phone_clean != account.phone_number:
            conflict = db.scalar(
                select(Account).where(
                    Account.phone_number == phone_clean,
                    Account.account_id != account.account_id,
                )
            )
            if conflict:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Số điện thoại này đã được sử dụng bởi một tài khoản khác.",
                )
            account.phone_number = phone_clean

    # 3. Cập nhật ngày sinh (kiểm tra ràng buộc tuổi >= 16)
    if payload.date_of_birth is not None:
        today = date.today()
        dob = payload.date_of_birth
        age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
        if age < 16:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Ứng viên phải từ đủ 16 tuổi trở lên theo quy định.",
            )
        profile.date_of_birth = dob

    # 4. Cập nhật giới tính
    if payload.gender is not None:
        profile.gender = payload.gender

    # 5. Cập nhật chức danh công việc hiện tại
    if payload.current_job_title is not None:
        profile.current_job_title = payload.current_job_title.strip() or None

    # 6. Cập nhật số năm kinh nghiệm
    if payload.years_of_experience is not None:
        profile.years_of_experience = Decimal(str(round(payload.years_of_experience, 1)))

    # 7. Cập nhật trình độ học vấn, ngành học, trường & kỹ năng
    if payload.education_level is not None:
        profile.education_level = payload.education_level

    if payload.education_major is not None:
        profile.education_major = payload.education_major.strip() or None

    if payload.education_school is not None:
        profile.education_school = payload.education_school.strip() or None

    if payload.skills is not None:
        deduped: list[str] = []
        seen: set[str] = set()
        for raw_skill in payload.skills:
            clean = str(raw_skill).strip()
            if clean and clean.lower() not in seen:
                seen.add(clean.lower())
                deduped.append(clean[:80])
        profile.skills = deduped

    if payload.social_links is not None:
        profile.social_links = payload.social_links.model_dump(exclude_none=True)

    if payload.email_job_alerts_enabled is not None:
        profile.email_job_alerts_enabled = bool(payload.email_job_alerts_enabled)

    if payload.web_job_alerts_enabled is not None:
        profile.web_job_alerts_enabled = bool(payload.web_job_alerts_enabled)

    # 8. Cập nhật hoặc tạo mới thông tin địa chỉ cư trú (bảng addresses)
    if payload.address is not None:
        addr_data = payload.address
        if profile.address_id:
            address = db.get(Address, profile.address_id)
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
                profile.address_id = address.address_id
        else:
            address = Address(
                street_address=addr_data.street_address.strip(),
                ward=addr_data.ward.strip() if addr_data.ward else None,
                city=addr_data.city.strip(),
                country=addr_data.country.strip() if addr_data.country else "Việt Nam",
            )
            db.add(address)
            db.flush()
            profile.address_id = address.address_id

    try:
        db.commit()
        db.refresh(profile)
        db.refresh(account)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Thông tin cập nhật bị trùng lặp hoặc không hợp lệ.",
        ) from exc
    except Exception as exc:
        db.rollback()
        logger.error("Lỗi cập nhật hồ sơ ứng viên: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Không thể cập nhật hồ sơ ứng viên. Vui lòng thử lại sau.",
        ) from exc

    address_result: Optional[Address] = None
    if profile.address_id:
        address_result = db.get(Address, profile.address_id)

    return _serialize_candidate_profile(db, account, profile, address_result)


def get_candidate_saved_jobs(
    db: Session,
    account_id: uuid.UUID,
    page: int = 1,
    limit: int = 10,
) -> SavedJobListResponse:
    """Lấy danh sách việc làm đã lưu của Ứng viên (có phân trang)."""
    candidate = (
        db.query(CandidateProfile)
        .filter(CandidateProfile.account_id == account_id)
        .first()
    )
    if candidate is None:
        return SavedJobListResponse(items=[], total=0, page=page, limit=limit, total_pages=0)

    total = int(
        db.execute(
            text("SELECT COUNT(*) FROM saved_jobs WHERE candidate_id = :candidate_id"),
            {"candidate_id": str(candidate.candidate_id)},
        ).scalar()
        or 0
    )

    rows = db.execute(
        text("""
            SELECT
                jp.job_post_id,
                jp.title,
                jp.position,
                c.name AS company_name,
                a.city,
                jp.job_type,
                jp.workplace_type,
                jp.salary_min,
                jp.salary_max,
                jp.is_salary_negotiable,
                sj.created_at AS saved_at
            FROM saved_jobs sj
            JOIN job_posts jp ON sj.job_post_id = jp.job_post_id
            JOIN companies c ON jp.company_id = c.company_id
            LEFT JOIN addresses a ON jp.address_id = a.address_id
            WHERE sj.candidate_id = :candidate_id
            ORDER BY sj.created_at DESC
            LIMIT :limit OFFSET :offset
        """),
        {
            "candidate_id": str(candidate.candidate_id),
            "limit": limit,
            "offset": (page - 1) * limit,
        },
    ).mappings().all()

    total_pages = (total + limit - 1) // limit if total > 0 else 0
    items = [
        SavedJobItemResponse(
            job_post_id=r["job_post_id"],
            title=r["title"],
            position=r["position"],
            company_name=r["company_name"],
            city=r["city"],
            job_type=r["job_type"],
            workplace_type=r["workplace_type"],
            salary_min=r["salary_min"],
            salary_max=r["salary_max"],
            is_salary_negotiable=r["is_salary_negotiable"],
            saved_at=r["saved_at"],
        )
        for r in rows
    ]
    return SavedJobListResponse(
        items=items,
        total=total,
        page=page,
        limit=limit,
        total_pages=total_pages,
    )


def get_candidate_applied_job_ids(db: Session, account_id: uuid.UUID) -> list[str]:
    """Lấy danh sách job_post_id mà ứng viên đã nộp đơn ứng tuyển."""
    profile = db.scalar(
        select(CandidateProfile).where(CandidateProfile.account_id == account_id)
    )
    if not profile:
        return []
    rows = db.execute(
        text(
            """
            SELECT job_post_id
            FROM job_applications
            WHERE candidate_id = :candidate_id
            ORDER BY applied_at DESC
            """
        ),
        {"candidate_id": profile.candidate_id},
    ).scalars().all()
    return [str(r) for r in rows]


def get_candidate_applications(
    db: Session,
    account_id: uuid.UUID,
    page: int = 1,
    limit: int = 20,
) -> dict:
    """Lấy danh sách các việc làm ứng viên đã ứng tuyển kèm thông tin CV đã nộp."""
    profile = db.scalar(
        select(CandidateProfile).where(CandidateProfile.account_id == account_id)
    )
    if not profile:
        return {"items": [], "total": 0, "page": page, "limit": limit, "total_pages": 0}

    total = db.execute(
        text("SELECT COUNT(*) FROM job_applications WHERE candidate_id = :candidate_id"),
        {"candidate_id": str(profile.candidate_id)},
    ).scalar() or 0

    rows = db.execute(
        text(
            """
            SELECT
                ja.application_id,
                ja.job_post_id,
                ja.resume_id,
                ja.status,
                ja.applied_at,
                jp.title,
                jp.position,
                jp.job_type,
                jp.workplace_type,
                jp.salary_min,
                jp.salary_max,
                jp.is_salary_negotiable,
                c.name AS company_name,
                a.city,
                r.title AS resume_title,
                r.file_name AS resume_file_name
            FROM job_applications ja
            JOIN job_posts jp ON jp.job_post_id = ja.job_post_id
            JOIN companies c ON c.company_id = jp.company_id
            LEFT JOIN addresses a ON a.address_id = jp.address_id
            LEFT JOIN resumes r ON r.resume_id = ja.resume_id
            WHERE ja.candidate_id = :candidate_id
            ORDER BY ja.applied_at DESC
            LIMIT :limit OFFSET :offset
            """
        ),
        {
            "candidate_id": str(profile.candidate_id),
            "limit": limit,
            "offset": (page - 1) * limit,
        },
    ).mappings().all()

    total_pages = (total + limit - 1) // limit if total > 0 else 0
    items = [
        {
            "application_id": str(r["application_id"]),
            "job_post_id": str(r["job_post_id"]),
            "resume_id": str(r["resume_id"]),
            "status": r["status"],
            "applied_at": r["applied_at"].isoformat() if r["applied_at"] else None,
            "title": r["title"],
            "position": r["position"],
            "job_type": r["job_type"],
            "workplace_type": r["workplace_type"],
            "salary_min": r["salary_min"],
            "salary_max": r["salary_max"],
            "is_salary_negotiable": r["is_salary_negotiable"],
            "company_name": r["company_name"],
            "city": r["city"],
            "resume_title": r["resume_title"],
            "resume_file_name": r["resume_file_name"],
        }
        for r in rows
    ]
    return {
        "items": items,
        "total": total,
        "page": page,
        "limit": limit,
        "total_pages": total_pages,
    }

