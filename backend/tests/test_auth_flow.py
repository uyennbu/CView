"""Các bài kiểm thử tích hợp cho xác thực (authentication), đăng ký tài khoản, 
phân quyền theo vai trò (RBAC) và quản lý phiên đăng nhập"""

import uuid

from sqlalchemy import func, select

from app.core.security import hash_refresh_token, verify_password
from app.models.business import CandidateProfile, Company, RecruiterProfile
from app.models.system import Account, AccountRole, AuthLog, Role, SessionRecord

# hàm sinh dữ liệu ứng viên
def _candidate_payload():
    suffix = uuid.uuid4().hex
    return {
        "username": f"candidate_{suffix}",
        "email": f"candidate_{suffix}@example.com",
        "password": "TestPassword@123",
        "full_name": "Test Candidate",
    }

# hàm sinh dữ liệu NTD
def _recruiter_payload():
    suffix = uuid.uuid4().hex
    return {
        "username": f"recruiter_{suffix}",
        "email": f"recruiter_{suffix}@example.com",
        "password": "TestPassword@123",
        "full_name": "Test Recruiter",
        "job_title": "Talent Acquisition Lead",
        "work_email": f"work_{suffix}@example.com",
        "company_name": f"Test Company {suffix}",
        "tax_code": f"{uuid.uuid4().int % 10**10:010d}",
        "industry": "Software",
    }


def test_candidate_registration_creates_account_role_and_profile(client, db_session):
    payload = _candidate_payload()

    response = client.post("/api/v1/auth/candidate/register", json=payload)

    assert response.status_code == 201
    data = response.json()
    account_id = uuid.UUID(data["account_id"])
    account = db_session.get(Account, account_id)
    profile = db_session.scalar(
        select(CandidateProfile).where(CandidateProfile.account_id == account_id)
    )
    role_names = db_session.scalars(
        select(Role.role_name)
        .join(AccountRole, AccountRole.role_id == Role.role_id)
        .where(AccountRole.account_id == account_id)
    ).all()

    assert data["roles"] == ["CANDIDATE"]
    assert data["candidate_id"] == str(profile.candidate_id)
    assert account.status == "ACTIVE"
    assert account.email == payload["email"]
    assert verify_password(payload["password"], account.password_hash)
    assert role_names == ["CANDIDATE"]
    assert profile.full_name == payload["full_name"]
    assert "password_hash" not in data


def test_candidate_registration_rejects_invalid_email_and_short_password(
    client, db_session
):
    payload = _candidate_payload()
    username = payload["username"]
    payload["email"] = "not-an-email"
    payload["password"] = "123"

    response = client.post("/api/v1/auth/candidate/register", json=payload)

    assert response.status_code == 422
    errors = response.json()["detail"]
    error_fields = {error["loc"][-1] for error in errors}
    assert {"email", "password"} <= error_fields
    assert db_session.scalar(select(Account).where(Account.username == username)) is None


def test_candidate_registration_rejects_duplicate_email_without_partial_account(
    client, db_session
):
    first_payload = _candidate_payload()
    first_response = client.post(
        "/api/v1/auth/candidate/register", json=first_payload
    )
    assert first_response.status_code == 201

    duplicate_payload = _candidate_payload()
    duplicate_username = duplicate_payload["username"]
    duplicate_payload["email"] = first_payload["email"]
    response = client.post(
        "/api/v1/auth/candidate/register", json=duplicate_payload
    )

    assert response.status_code == 409
    assert "đã tồn tại" in response.json()["detail"]
    assert db_session.scalar(
        select(Account).where(Account.username == duplicate_username)
    ) is None
    assert (
        db_session.scalar(
            select(func.count(Account.account_id)).where(
                Account.email == first_payload["email"]
            )
        )
        == 1
    )


def test_recruiter_registration_creates_pending_company_and_profile(
    client, db_session
):
    payload = _recruiter_payload()

    response = client.post("/api/v1/auth/recruiter/register", json=payload)

    assert response.status_code == 201
    data = response.json()
    account_id = uuid.UUID(data["account_id"])
    account = db_session.get(Account, account_id)
    recruiter = db_session.scalar(
        select(RecruiterProfile).where(RecruiterProfile.account_id == account_id)
    )
    company = db_session.get(Company, uuid.UUID(data["company_id"]))
    role_names = db_session.scalars(
        select(Role.role_name)
        .join(AccountRole, AccountRole.role_id == Role.role_id)
        .where(AccountRole.account_id == account_id)
    ).all()

    assert data["roles"] == ["RECRUITER"]
    assert data["recruiter_id"] == str(recruiter.recruiter_id)
    assert account.status == "ACTIVE"
    assert role_names == ["RECRUITER"]
    assert recruiter.company_id == company.company_id
    assert company.name == payload["company_name"]
    assert company.tax_code == payload["tax_code"]
    assert company.verification_status == "PENDING"
    assert verify_password(payload["password"], account.password_hash)


def test_recruiter_registration_rejects_duplicate_tax_code_without_partial_account(
    client, db_session
):
    first_payload = _recruiter_payload()
    first_response = client.post(
        "/api/v1/auth/recruiter/register", json=first_payload
    )
    assert first_response.status_code == 201

    duplicate_payload = _recruiter_payload()
    duplicate_username = duplicate_payload["username"]
    duplicate_payload["tax_code"] = first_payload["tax_code"]
    response = client.post(
        "/api/v1/auth/recruiter/register", json=duplicate_payload
    )

    assert response.status_code == 409
    assert "đã được đăng ký" in response.json()["detail"]
    assert db_session.scalar(
        select(Account).where(Account.username == duplicate_username)
    ) is None
    assert (
        db_session.scalar(
            select(func.count(Company.company_id)).where(
                Company.tax_code == first_payload["tax_code"]
            )
        )
        == 1
    )

# Kiểm tra trọn vòng đời token: lưu hash token, xem /me bằng Bearer token, xoay vòng refresh token, 
# chặn dùng lại token cũ, logout thu hồi phiên và ghi đủ 3 loại AuthLog
def test_candidate_login_refresh_rotation_and_logout_are_audited(
    client, db_session
):
    payload = _candidate_payload()
    registration = client.post("/api/v1/auth/candidate/register", json=payload)
    assert registration.status_code == 201
    account_id = uuid.UUID(registration.json()["account_id"])

    login = client.post(
        "/api/v1/auth/candidate/login",
        json={
            "username_or_email": payload["email"],
            "password": payload["password"],
        },
    )
    assert login.status_code == 200
    login_data = login.json()
    assert login_data["roles"] == ["CANDIDATE"]

    session_record = db_session.scalar(
        select(SessionRecord).where(SessionRecord.account_id == account_id)
    )
    assert session_record is not None
    assert session_record.refresh_token_hash == hash_refresh_token(
        login_data["refresh_token"]
    )
    assert session_record.refresh_token_hash != login_data["refresh_token"]

    me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {login_data['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["account_id"] == str(account_id)
    assert me.json()["roles"] == ["CANDIDATE"]
    assert "password_hash" not in me.json()

    refresh = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": login_data["refresh_token"]},
    )
    assert refresh.status_code == 200
    refreshed_data = refresh.json()
    assert refreshed_data["refresh_token"] != login_data["refresh_token"]
    assert session_record.refresh_token_hash == hash_refresh_token(
        refreshed_data["refresh_token"]
    )

    replay = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": login_data["refresh_token"]},
    )
    assert replay.status_code == 401

    logout = client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": refreshed_data["refresh_token"]},
    )
    assert logout.status_code == 200
    db_session.refresh(session_record)
    assert session_record.is_revoked is True

    revoked_refresh = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refreshed_data["refresh_token"]},
    )
    assert revoked_refresh.status_code == 401

    event_types = set(
        db_session.scalars(
            select(AuthLog.event_type).where(AuthLog.account_id == account_id)
        ).all()
    )
    assert {"LOGIN_SUCCESS", "TOKEN_REFRESH", "LOGOUT"} <= event_types

# Sai mật khẩu và không tồn tại tài khoản phải trả cùng 1 thông báo lỗi
def test_login_failures_use_generic_error_and_record_known_account_failure(
    client, db_session
):
    payload = _candidate_payload()
    registration = client.post("/api/v1/auth/candidate/register", json=payload)
    assert registration.status_code == 201
    account_id = uuid.UUID(registration.json()["account_id"])

    wrong_password = client.post(
        "/api/v1/auth/candidate/login",
        json={
            "username_or_email": payload["email"],
            "password": "WrongPassword@123",
        },
    )
    unknown_account = client.post(
        "/api/v1/auth/candidate/login",
        json={
            "username_or_email": f"missing_{uuid.uuid4().hex}@example.com",
            "password": "WrongPassword@123",
        },
    )

    assert wrong_password.status_code == 401
    assert unknown_account.status_code == 401
    assert wrong_password.json()["detail"] == unknown_account.json()["detail"]
    failure_log = db_session.scalar(
        select(AuthLog).where(
            AuthLog.account_id == account_id,
            AuthLog.event_type == "LOGIN_FAILED",
        )
    )
    assert failure_log is not None
    assert failure_log.failure_reason == "INVALID_CREDENTIALS"


def test_suspended_candidate_and_wrong_role_login_are_forbidden(client, db_session):
    payload = _candidate_payload()
    registration = client.post("/api/v1/auth/candidate/register", json=payload)
    assert registration.status_code == 201
    account_id = uuid.UUID(registration.json()["account_id"])
    account = db_session.get(Account, account_id)
    account.status = "SUSPENDED"
    db_session.flush()

    suspended_login = client.post(
        "/api/v1/auth/candidate/login",
        json={
            "username_or_email": payload["email"],
            "password": payload["password"],
        },
    )
    assert suspended_login.status_code == 403
    assert "SUSPENDED" in suspended_login.json()["detail"]

    locked_log = db_session.scalar(
        select(AuthLog).where(
            AuthLog.account_id == account_id,
            AuthLog.failure_reason == "ACCOUNT_LOCKED",
        )
    )
    assert locked_log is not None

    account.status = "ACTIVE"
    db_session.flush()
    wrong_role_login = client.post(
        "/api/v1/auth/recruiter/login",
        json={
            "username_or_email": payload["email"],
            "password": payload["password"],
        },
    )
    assert wrong_role_login.status_code == 403
    assert "Nhà tuyển dụng" in wrong_role_login.json()["detail"]


def test_candidate_registration_cannot_assign_admin_role(client, db_session):
    payload = _candidate_payload()
    payload["roles"] = ["ADMIN"]

    response = client.post("/api/v1/auth/candidate/register", json=payload)

    if response.status_code == 422:
        errors = response.json()["detail"]
        assert any("roles" in error["loc"] for error in errors)
        assert db_session.scalar(
            select(Account).where(Account.username == payload["username"])
        ) is None
        return

    assert response.status_code == 201
    account_id = uuid.UUID(response.json()["account_id"])
    assert response.json()["roles"] == ["CANDIDATE"]
    role_names = db_session.scalars(
        select(Role.role_name)
        .join(AccountRole, AccountRole.role_id == Role.role_id)
        .where(AccountRole.account_id == account_id)
    ).all()
    assert role_names == ["CANDIDATE"]
