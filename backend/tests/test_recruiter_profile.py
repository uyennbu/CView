"""Unit and integration tests for Recruiter Profile & Company API (GET/PUT /recruiter/profile)."""

import uuid

import pytest
from sqlalchemy import select

from app.core.security import create_access_token
from app.models.business import Address, Company, RecruiterProfile
from app.models.system import Account, AccountRole, Role


@pytest.fixture
def recruiter_auth_headers(db_session):
    """Lấy hoặc tạo tài khoản recruiter và hồ sơ RecruiterProfile để test và trả về Bearer Token."""
    account = db_session.scalar(select(Account).where(Account.username == "recruiter01"))
    if not account:
        account = Account(
            username=f"rec_test_{uuid.uuid4().hex[:6]}",
            email=f"rec_{uuid.uuid4().hex[:6]}@example.com",
            password_hash="mock_hash",
            status="ACTIVE",
        )
        db_session.add(account)
        db_session.commit()
        db_session.refresh(account)

    # Kiểm tra hồ sơ recruiter đã tồn tại trước khi tạo mới để tránh trùng lặp
    recruiter = db_session.scalar(
        select(RecruiterProfile).where(RecruiterProfile.account_id == account.account_id)
    )
    if not recruiter:
        address = Address(
            street_address="1 Phạm Văn Bạch",
            ward="Dịch Vọng",
            city="Hà Nội",
            country="Việt Nam",
        )
        db_session.add(address)
        db_session.flush()

        company = Company(
            name=f"Công ty Test {uuid.uuid4().hex[:6]}",
            address_id=address.address_id,
            tax_code=f"{uuid.uuid4().int % 10000000000:010d}",
            industry="Công nghệ phần mềm",
            verification_status="VERIFIED",
        )
        db_session.add(company)
        db_session.flush()

        recruiter = RecruiterProfile(
            account_id=account.account_id,
            company_id=company.company_id,
            full_name="Nguyễn Thị Lan Anh",
            job_title="Technical Recruiter",
            work_email=f"work_{uuid.uuid4().hex[:6]}@techcorp.vn",
        )
        db_session.add(recruiter)
        db_session.commit()
        db_session.refresh(recruiter)

    token = create_access_token(
        subject=str(account.account_id),
        roles=["RECRUITER"],
    )
    return {"Authorization": f"Bearer {token}"}, account


@pytest.fixture
def candidate_auth_headers(db_session):
    """Token của tài khoản Candidate để kiểm thử phân quyền 403 Forbidden."""
    suffix = uuid.uuid4().hex[:12]
    account = Account(
        username=f"candidate_forbidden_{suffix}",
        email=f"candidate_forbidden_{suffix}@example.com",
        password_hash="test-only-hash",
        status="ACTIVE",
    )
    role = db_session.scalar(select(Role).where(Role.role_name == "CANDIDATE"))
    if role is None:
        role = Role(role_name="CANDIDATE", description="Test candidate role")
        db_session.add(role)
        db_session.flush()

    db_session.add(account)
    db_session.flush()
    db_session.add(AccountRole(account_id=account.account_id, role_id=role.role_id))
    db_session.flush()

    token = create_access_token(
        subject=str(account.account_id),
        roles=["CANDIDATE"],
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def other_company(db_session):
    """Create a separate company to exercise duplicate tax-code validation."""
    address = Address(
        street_address="1 Test Road",
        city="Hà Nội",
        country="Việt Nam",
    )
    db_session.add(address)
    db_session.flush()

    company = Company(
        name=f"Duplicate Check Co {uuid.uuid4().hex}",
        address_id=address.address_id,
        tax_code=f"{uuid.uuid4().int % 10**10:010d}",
        industry="Testing",
        verification_status="VERIFIED",
    )
    db_session.add(company)
    db_session.flush()
    return company


@pytest.fixture
def other_recruiter(db_session, other_company):
    """Create a separate recruiter to exercise duplicate work-email validation."""
    suffix = uuid.uuid4().hex
    account = Account(
        username=f"other_recruiter_{suffix}",
        email=f"other_recruiter_{suffix}@example.com",
        password_hash="not-a-login-credential",
        status="ACTIVE",
    )
    db_session.add(account)
    db_session.flush()
    recruiter = RecruiterProfile(
        account_id=account.account_id,
        company_id=other_company.company_id,
        full_name="Other Test Recruiter",
        job_title="Recruiter",
        work_email=f"other_work_{suffix}@example.com",
    )
    db_session.add(recruiter)
    db_session.flush()
    return recruiter


def test_get_recruiter_profile_success(client, recruiter_auth_headers):
    """Kiểm thử GET /api/v1/recruiter/profile lấy đầy đủ thông tin nhà tuyển dụng, công ty và địa chỉ."""
    headers, account = recruiter_auth_headers
    res = client.get("/api/v1/recruiter/profile", headers=headers)
    assert res.status_code == 200

    data = res.json()
    assert data["account_id"] == str(account.account_id)
    assert data["username"] == account.username
    assert "recruiter_id" in data
    assert "full_name" in data
    assert "job_title" in data
    assert "work_email" in data
    assert "company" in data
    assert "name" in data["company"]
    assert "tax_code" in data["company"]
    assert "industry" in data["company"]
    assert "address" in data["company"]


def test_update_recruiter_profile_success(client, recruiter_auth_headers, db_session):
    """Kiểm thử PUT /api/v1/recruiter/profile cập nhật hồ sơ nhà tuyển dụng và công ty."""
    headers, account = recruiter_auth_headers

    unique_title = f"Head of HR {uuid.uuid4().hex[:4]}"
    update_payload = {
        "full_name": "Nguyễn Thị Lan Anh Cập Nhật",
        "job_title": unique_title,
        "company": {
            "website": "https://techcorp.vn/careers",
            "industry": "Trí tuệ nhân tạo & Điện toán đám mây",
            "address": {
                "street_address": "88 Đường Cầu Giấy",
                "ward": "Dịch Vọng",
                "city": "Hà Nội",
                "country": "Việt Nam",
            },
        },
    }

    res = client.put("/api/v1/recruiter/profile", headers=headers, json=update_payload)
    assert res.status_code == 200

    data = res.json()
    assert data["full_name"] == "Nguyễn Thị Lan Anh Cập Nhật"
    assert data["job_title"] == unique_title
    assert data["company"]["website"] == "https://techcorp.vn/careers"
    assert data["company"]["industry"] == "Trí tuệ nhân tạo & Điện toán đám mây"
    assert data["company"]["address"]["street_address"] == "88 Đường Cầu Giấy"

    # Kiểm tra trực tiếp trong CSDL
    recruiter = db_session.scalar(
        select(RecruiterProfile).where(RecruiterProfile.account_id == account.account_id)
    )
    assert recruiter.full_name == "Nguyễn Thị Lan Anh Cập Nhật"
    assert recruiter.job_title == unique_title

    company = db_session.get(Company, recruiter.company_id)
    assert company.website == "https://techcorp.vn/careers"
    assert company.industry == "Trí tuệ nhân tạo & Điện toán đám mây"

    address = db_session.get(Address, company.address_id)
    assert address.street_address == "88 Đường Cầu Giấy"


def test_update_recruiter_profile_duplicate_work_email_fails(
    client, recruiter_auth_headers, other_recruiter
):
    """Kiểm thử cập nhật email công vụ bị trùng với nhà tuyển dụng khác -> HTTP 409 Conflict."""
    headers, _ = recruiter_auth_headers
    res = client.put(
        "/api/v1/recruiter/profile",
        headers=headers,
        json={"work_email": other_recruiter.work_email},
    )
    assert res.status_code == 409
    assert "Email công vụ" in res.json()["detail"]


def test_update_recruiter_profile_duplicate_tax_code_fails(
    client, recruiter_auth_headers, other_company
):
    """Kiểm thử cập nhật mã số thuế bị trùng với doanh nghiệp khác -> HTTP 409 Conflict."""
    headers, account = recruiter_auth_headers

    res = client.put(
        "/api/v1/recruiter/profile",
        headers=headers,
        json={"company": {"tax_code": other_company.tax_code}},
    )
    assert res.status_code == 409
    assert "Mã số thuế" in res.json()["detail"]


def test_update_recruiter_profile_invalid_tax_code_fails(client, recruiter_auth_headers):
    """Kiểm thử mã số thuế không đúng định dạng (10 hoặc 13 số)."""
    headers, _ = recruiter_auth_headers
    res = client.put(
        "/api/v1/recruiter/profile",
        headers=headers,
        json={"company": {"tax_code": "12345"}},
    )
    assert res.status_code == 422


def test_update_recruiter_profile_invalid_website_fails(client, recruiter_auth_headers):
    """Kiểm thử website không đúng định dạng URL http/https."""
    headers, _ = recruiter_auth_headers
    res = client.put(
        "/api/v1/recruiter/profile",
        headers=headers,
        json={"company": {"website": "ftp://techcorp.vn"}},
    )
    assert res.status_code == 422


def test_recruiter_profile_unauthorized(client):
    """Kiểm thử không có token truy cập -> HTTP 401 Unauthorized."""
    res_get = client.get("/api/v1/recruiter/profile")
    assert res_get.status_code == 401

    res_put = client.put("/api/v1/recruiter/profile", json={"full_name": "Test"})
    assert res_put.status_code == 401


def test_recruiter_profile_forbidden_for_candidate(client, candidate_auth_headers):
    """Kiểm thử tài khoản Ứng viên không có quyền RECRUITER -> HTTP 403 Forbidden."""
    res = client.get("/api/v1/recruiter/profile", headers=candidate_auth_headers)
    assert res.status_code == 403
    assert "Nhà tuyển dụng" in res.json()["detail"]

