"""Authentication, RBAC, session management, and auth_logs service."""
from datetime import datetime, timedelta, timezone
import uuid

from fastapi import HTTPException, status
from sqlalchemy import exists, false, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.models.business import Address, CandidateProfile, Company, RecruiterProfile
from app.models.system import Account, AccountRole, AuthLog, Role, SessionRecord
from app.schemas.auth import (
    CandidateRegisterRequest,
    CurrentAccountResponse,
    LoginRequest,
    RecruiterRegisterRequest,
    TokenResponse,
)


def _get_or_create_role(db: Session, role_name: str, description: str) -> Role:
    role = db.scalar(select(Role).where(Role.role_name == role_name))
    if not role:
        role = Role(role_name=role_name, description=description)
        db.add(role)
        db.flush()
    return role


def _get_account_roles(db: Session, account_id: uuid.UUID) -> list[str]:
    stmt = (
        select(Role.role_name)
        .join(AccountRole, AccountRole.role_id == Role.role_id)
        .where(AccountRole.account_id == account_id)
    )
    return list(db.scalars(stmt).all())


def register_candidate_account(
    db: Session, payload: CandidateRegisterRequest
) -> CurrentAccountResponse:
    """Đăng ký Ứng viên, gán role CANDIDATE và tạo candidate_profiles trong 1 transaction."""
    email_lower = payload.email.lower()
    account_conflict, phone_conflict = db.execute(
        select(
            exists().where(
                or_(Account.username == payload.username, Account.email == email_lower)
            ),
            exists().where(Account.phone_number == payload.phone_number)
            if payload.phone_number
            else false(),
        )
    ).one()
    if account_conflict:
        raise HTTPException(status.HTTP_409_CONFLICT, "Username hoặc Email đã tồn tại trên hệ thống.")
    if phone_conflict:
        raise HTTPException(status.HTTP_409_CONFLICT, "Số điện thoại đã được sử dụng.")

    try:
        role = _get_or_create_role(db, "CANDIDATE", "Ứng viên tìm kiếm việc làm")
        account = Account(
            username=payload.username,
            email=email_lower,
            password_hash=hash_password(payload.password),
            phone_number=payload.phone_number,
            status="ACTIVE",
        )
        db.add(account)
        db.flush()
        db.add(AccountRole(account_id=account.account_id, role_id=role.role_id))
        profile = CandidateProfile(account_id=account.account_id, full_name=payload.full_name)
        db.add(profile)
        db.commit()
        db.refresh(account)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Tên đăng nhập, email hoặc số điện thoại đã tồn tại.",
        ) from exc
    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "Không thể tạo tài khoản ứng viên. Vui lòng thử lại sau.",
        ) from exc

    return CurrentAccountResponse(
        account_id=account.account_id,
        username=account.username,
        email=account.email,
        phone_number=account.phone_number,
        status=account.status,
        roles=["CANDIDATE"],
        full_name=profile.full_name,
        candidate_id=profile.candidate_id,
        created_at=account.created_at,
    )


def register_recruiter_account(
    db: Session, payload: RecruiterRegisterRequest
) -> CurrentAccountResponse:
    """Đăng ký Nhà tuyển dụng, tạo addresses, companies và recruiter_profiles trong 1 transaction."""
    email_lower = payload.email.lower()
    work_email_lower = payload.work_email.lower()

    account_conflict, phone_conflict, company_conflict, work_email_conflict = db.execute(
        select(
            exists().where(
                or_(Account.username == payload.username, Account.email == email_lower)
            ),
            exists().where(Account.phone_number == payload.phone_number)
            if payload.phone_number
            else false(),
            exists().where(
                or_(Company.name == payload.company_name, Company.tax_code == payload.tax_code)
            ),
            exists().where(RecruiterProfile.work_email == work_email_lower),
        )
    ).one()
    if account_conflict:
        raise HTTPException(status.HTTP_409_CONFLICT, "Username hoặc Email tài khoản đã tồn tại.")
    if phone_conflict:
        raise HTTPException(status.HTTP_409_CONFLICT, "Số điện thoại đã được sử dụng.")
    if company_conflict:
        raise HTTPException(status.HTTP_409_CONFLICT, "Tên doanh nghiệp hoặc Mã số thuế đã được đăng ký.")
    if work_email_conflict:
        raise HTTPException(status.HTTP_409_CONFLICT, "Email công vụ (work_email) đã được sử dụng.")

    try:
        role = _get_or_create_role(db, "RECRUITER", "Nhà tuyển dụng doanh nghiệp")
        account = Account(
            username=payload.username,
            email=email_lower,
            password_hash=hash_password(payload.password),
            phone_number=payload.phone_number,
            status="ACTIVE",
        )
        db.add(account)
        db.flush()
        db.add(AccountRole(account_id=account.account_id, role_id=role.role_id))

        address = Address(street_address=payload.street_address, ward=payload.ward, city=payload.city)
        db.add(address)
        db.flush()

        company = Company(
            name=payload.company_name,
            address_id=address.address_id,
            tax_code=payload.tax_code,
            website=payload.website,
            industry=payload.industry,
            verification_status="PENDING",
        )
        db.add(company)
        db.flush()

        recruiter = RecruiterProfile(
            account_id=account.account_id,
            company_id=company.company_id,
            full_name=payload.full_name,
            job_title=payload.job_title,
            work_email=work_email_lower,
            phone_number=payload.phone_number,
        )
        db.add(recruiter)
        db.commit()
        db.refresh(account)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Thông tin tài khoản, email công việc hoặc mã số thuế đã tồn tại.",
        ) from exc
    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "Không thể tạo tài khoản nhà tuyển dụng. Vui lòng thử lại sau.",
        ) from exc

    return CurrentAccountResponse(
        account_id=account.account_id,
        username=account.username,
        email=account.email,
        phone_number=account.phone_number,
        status=account.status,
        roles=["RECRUITER"],
        full_name=recruiter.full_name,
        recruiter_id=recruiter.recruiter_id,
        company_id=company.company_id,
        created_at=account.created_at,
    )


def authenticate_and_login(
    db: Session,
    payload: LoginRequest,
    required_role: str,
    ip_address: str,
    user_agent: str | None,
) -> TokenResponse:
    """Xác thực đăng nhập theo vai trò, lưu phiên vào sessions và ghi nhật ký vào auth_logs."""
    identifier = payload.username_or_email.strip()
    account = db.scalar(
        select(Account).where(or_(Account.username == identifier, Account.email == identifier.lower()))
    )

    window_start = datetime.now(timezone.utc) - timedelta(minutes=15)
    account_filter = (
        AuthLog.account_id == account.account_id if account else false()
    )
    ip_failures, account_failures = db.execute(
        select(
            func.count(AuthLog.log_id)
            .filter(AuthLog.ip_address == ip_address)
            .label("ip_failures"),
            func.count(AuthLog.log_id)
            .filter(account_filter)
            .label("account_failures"),
        ).where(
            AuthLog.event_type == "LOGIN_FAILED",
            AuthLog.created_at >= window_start,
            or_(AuthLog.ip_address == ip_address, account_filter),
        )
    ).one()
    ip_failures = ip_failures or 0
    account_failures = account_failures or 0
    if ip_failures >= 10 or account_failures >= 5:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Quá nhiều lần đăng nhập thất bại. Vui lòng thử lại sau 15 phút.",
        )

    if not account:
        verify_password(payload.password, "$2b$12$C6UzMDM.H6dfI/f/IKcEeO6tP5sG6tS8tB5P7G1J5b8K6G8x7Z9mS")
        db.add(AuthLog(account_id=None, event_type="LOGIN_FAILED", ip_address=ip_address, user_agent=user_agent, failure_reason="INVALID_CREDENTIALS"))
        db.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Tên đăng nhập/Email hoặc mật khẩu không chính xác.")

    if not verify_password(payload.password, account.password_hash):
        db.add(AuthLog(account_id=account.account_id, event_type="LOGIN_FAILED", ip_address=ip_address, user_agent=user_agent, failure_reason="INVALID_CREDENTIALS"))
        db.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Tên đăng nhập/Email hoặc mật khẩu không chính xác.")

    if account.status != "ACTIVE":
        db.add(AuthLog(account_id=account.account_id, event_type="LOGIN_FAILED", ip_address=ip_address, user_agent=user_agent, failure_reason="ACCOUNT_LOCKED"))
        db.commit()
        raise HTTPException(status.HTTP_403_FORBIDDEN, f"Tài khoản đang ở trạng thái '{account.status}'.")

    roles = _get_account_roles(db, account.account_id)
    if required_role not in roles and "ADMIN" not in roles:
        raise HTTPException(status.HTTP_403_FORBIDDEN, f"Tài khoản không thuộc nhóm quyền {required_role}.")

    raw_refresh, refresh_hash, expires_at = generate_refresh_token()
    session_record = SessionRecord(
        account_id=account.account_id,
        refresh_token_hash=refresh_hash,
        ip_address=ip_address,
        user_agent=user_agent,
        is_revoked=False,
        expires_at=expires_at,
    )
    account.last_login_at = datetime.now(timezone.utc)
    db.add(session_record)
    db.add(AuthLog(account_id=account.account_id, event_type="LOGIN_SUCCESS", ip_address=ip_address, user_agent=user_agent))
    db.commit()

    access_token = create_access_token(
        subject=str(account.account_id),
        roles=roles,
        extra_claims={"session_id": str(session_record.session_id)},
    )
    return TokenResponse(access_token=access_token, refresh_token=raw_refresh, roles=roles)


def refresh_session_token(
    db: Session, refresh_token: str, ip_address: str, user_agent: str | None
) -> TokenResponse:
    """Làm mới Access Token và Refresh Token dựa trên bảng sessions, ghi TOKEN_REFRESH vào auth_logs."""
    token_hash = hash_refresh_token(refresh_token)
    session_row = db.execute(
        select(SessionRecord, Account)
        .join(Account, Account.account_id == SessionRecord.account_id)
        .where(SessionRecord.refresh_token_hash == token_hash)
    ).first()
    session_record = session_row[0] if session_row else None
    account = session_row[1] if session_row else None
    now = datetime.now(timezone.utc)

    if not session_record or session_record.is_revoked or session_record.expires_at <= now:
        if session_record:
            session_record.is_revoked = True
            db.add(AuthLog(account_id=session_record.account_id, event_type="TOKEN_REFRESH", ip_address=ip_address, user_agent=user_agent, failure_reason="TOKEN_EXPIRED"))
            db.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Refresh Token không hợp lệ hoặc đã hết hạn.")

    if not account or account.status != "ACTIVE":
        session_record.is_revoked = True
        db.add(AuthLog(account_id=session_record.account_id, event_type="TOKEN_REFRESH", ip_address=ip_address, user_agent=user_agent, failure_reason="ACCOUNT_LOCKED"))
        db.commit()
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Tài khoản đã bị tạm khóa hoặc vô hiệu hóa.")

    roles = _get_account_roles(db, session_record.account_id)
    new_raw, new_hash, new_expires_at = generate_refresh_token()
    session_record.refresh_token_hash = new_hash
    session_record.expires_at = new_expires_at
    session_record.ip_address = ip_address
    session_record.user_agent = user_agent

    db.add(AuthLog(account_id=session_record.account_id, event_type="TOKEN_REFRESH", ip_address=ip_address, user_agent=user_agent))
    db.commit()

    access_token = create_access_token(
        subject=str(session_record.account_id),
        roles=roles,
        extra_claims={"session_id": str(session_record.session_id)},
    )
    return TokenResponse(access_token=access_token, refresh_token=new_raw, roles=roles)


def logout_session(
    db: Session, refresh_token: str, ip_address: str, user_agent: str | None
) -> dict:
    """Thu hồi phiên trong bảng sessions (is_revoked=True) và ghi LOGOUT vào auth_logs."""
    token_hash = hash_refresh_token(refresh_token)
    session_record = db.scalar(select(SessionRecord).where(SessionRecord.refresh_token_hash == token_hash))
    if not session_record:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy phiên đăng nhập tương ứng.")

    session_record.is_revoked = True
    db.add(AuthLog(account_id=session_record.account_id, event_type="LOGOUT", ip_address=ip_address, user_agent=user_agent))
    db.commit()
    return {"message": "Đăng xuất thành công, phiên làm việc đã được thu hồi."}


def get_current_account_info(db: Session, account_id_str: str) -> CurrentAccountResponse:
    """Lấy thông tin tài khoản, roles và hồ sơ để Frontend điều hướng Navbar / Recruiter Portal."""
    try:
        account_uuid = uuid.UUID(account_id_str)
    except ValueError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Định dạng account_id không hợp lệ.") from exc

    account_row = db.execute(
        select(
            Account,
            CandidateProfile.candidate_id,
            CandidateProfile.full_name,
            RecruiterProfile.recruiter_id,
            RecruiterProfile.full_name,
            RecruiterProfile.company_id,
        )
        .select_from(Account)
        .outerjoin(CandidateProfile, CandidateProfile.account_id == Account.account_id)
        .outerjoin(RecruiterProfile, RecruiterProfile.account_id == Account.account_id)
        .where(Account.account_id == account_uuid)
    ).first()
    account = account_row[0] if account_row else None
    if not account:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy tài khoản người dùng.")

    roles = _get_account_roles(db, account.account_id)
    candidate_id = account_row[1]
    candidate_full_name = account_row[2]
    recruiter_id = account_row[3]
    recruiter_full_name = account_row[4]
    company_id = account_row[5]
    full_name = candidate_full_name or recruiter_full_name

    return CurrentAccountResponse(
        account_id=account.account_id,
        username=account.username,
        email=account.email,
        phone_number=account.phone_number,
        status=account.status,
        roles=roles,
        full_name=full_name,
        candidate_id=candidate_id,
        recruiter_id=recruiter_id,
        company_id=company_id,
        created_at=account.created_at,
    )
