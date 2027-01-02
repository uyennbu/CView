"""Tests for user self-deletion and optional tax_code on recruiter registration."""

import uuid

from app.core.security import create_access_token
from app.models.business import Company
from app.models.system import Account, AccountRole, Role


def test_recruiter_registration_without_tax_code_is_unverified_and_cannot_verify_until_added(
    client, db_session
):
    """Nhà tuyển dụng có thể đăng ký không cần MST; Admin chỉ duyệt xác thực khi đã có đủ MST."""
    reg = client.post(
        "/api/v1/auth/recruiter/register",
        json={
            "username": "rec_notax_01",
            "email": "rec_notax_01@example.com",
            "password": "StrongPassword@123",
            "full_name": "Recruiter No Tax",
            "job_title": "HR Manager",
            "work_email": "rec_notax_01@example.com",
            "company_name": "No Tax Tech JSC",
            "tax_code": None,
            "industry": "Phần mềm",
        },
    )
    assert reg.status_code == 201
    company = db_session.query(Company).filter(Company.name == "No Tax Tech JSC").first()
    assert company is not None
    assert company.tax_code is None
    assert company.verification_status == "UNVERIFIED"

    # Tạo token ADMIN để kiểm tra chặn duyệt xác thực khi chưa có MST
    admin_acc = Account(
        username="admin_verify_tax_test",
        email="admin_verify_tax_test@example.com",
        password_hash="hashed",
        status="ACTIVE",
    )
    db_session.add(admin_acc)
    db_session.flush()
    admin_role = db_session.query(Role).filter(Role.role_name == "ADMIN").first()
    if not admin_role:
        admin_role = Role(role_name="ADMIN", description="Admin")
        db_session.add(admin_role)
        db_session.flush()
    db_session.add(AccountRole(account_id=admin_acc.account_id, role_id=admin_role.role_id))
    db_session.flush()

    admin_token = create_access_token(
        subject=str(admin_acc.account_id),
        roles=["ADMIN"],
    )
    verify_res = client.patch(
        f"/api/v1/statistics/admin/companies/{company.company_id}/verify-tax",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert verify_res.status_code == 400
    assert "mã số thuế" in verify_res.json()["detail"].lower()


def test_delete_own_account_requires_password_and_blocks_relogin(client, db_session):
    """Ứng viên tự xóa tài khoản cần đúng mật khẩu, sau đó bị thu hồi phiên và không đăng nhập lại được."""
    username = "delete_me_01"
    email = "delete_me_01@example.com"
    password = "StrongPassword@123"

    reg = client.post(
        "/api/v1/auth/candidate/register",
        json={
            "username": username,
            "email": email,
            "password": password,
            "full_name": "Delete Me User",
        },
    )
    assert reg.status_code == 201
    account_id = uuid.UUID(reg.json()["account_id"])

    login_res = client.post(
        "/api/v1/auth/candidate/login",
        json={"username_or_email": username, "password": password},
    )
    assert login_res.status_code == 200

    wrong_del = client.post(
        "/api/v1/auth/me/delete",
        json={"password": "WrongPassword@999"},
    )
    assert wrong_del.status_code == 401

    ok_del = client.post(
        "/api/v1/auth/me/delete",
        json={"password": password},
    )
    assert ok_del.status_code == 200

    account = db_session.get(Account, account_id)
    assert account is not None
    assert account.status == "DELETED"

    me_after = client.get("/api/v1/auth/me")
    assert me_after.status_code == 401

    relogin = client.post(
        "/api/v1/auth/candidate/login",
        json={"username_or_email": username, "password": password},
    )
    assert relogin.status_code == 403
