"""Tests for Job Search API and search_history recording (GET /api/v1/jobs/search)."""
from datetime import datetime, timedelta, timezone
import uuid
import pytest
from sqlalchemy import func, select

from app.core.security import create_access_token
from app.models.business import (
    Address,
    CandidateProfile,
    Company,
    Domain,
    JobDomain,
    JobPost,
    RecruiterProfile,
    SearchHistory,
)
from app.models.system import Account


@pytest.fixture
def search_dataset(db_session):
    """Create predictable approved and non-approved jobs for search tests."""
    suffix = uuid.uuid4().hex
    address = Address(
        street_address="1 Search Test Road",
        city="Ha Noi",
        country="Việt Nam",
    )
    account = Account(
        username=f"search_recruiter_{suffix}",
        email=f"search_recruiter_{suffix}@example.com",
        password_hash="not-a-login-credential",
        status="ACTIVE",
    )
    db_session.add_all([address, account])
    db_session.flush()

    company = Company(
        name=f"Search Test Company {suffix}",
        address_id=address.address_id,
        tax_code=f"{uuid.uuid4().int % 10**10:010d}",
        industry="Testing",
        verification_status="VERIFIED",
    )
    db_session.add(company)
    db_session.flush()

    recruiter = RecruiterProfile(
        account_id=account.account_id,
        company_id=company.company_id,
        full_name="Search Test Recruiter",
        job_title="Recruiter",
        work_email=f"search_work_{suffix}@example.com",
    )
    db_session.add(recruiter)

    domain = db_session.scalars(select(Domain).order_by(Domain.domain_id)).first()
    if domain is None:
        domain = Domain(domain_name=f"Search Test Domain {suffix}")
        db_session.add(domain)
        db_session.flush()

    now = datetime.now(timezone.utc)
    jobs = []
    for index, (title, approval_status) in enumerate(
        [
            ("Python Search Test Job", "APPROVED"),
            ("Backend Search Test Job Two", "APPROVED"),
            ("Backend Search Test Job Three", "APPROVED"),
            ("Pending Search Test Job", "PENDING"),
            ("Rejected Search Test Job", "REJECTED"),
        ]
    ):
        job = JobPost(
            recruiter_id=recruiter.recruiter_id,
            company_id=company.company_id,
            address_id=address.address_id,
            position="Backend Developer",
            title=f"{title} {suffix}",
            job_description="Search test job description.",
            requirements="Search test requirements.",
            job_type="FULL_TIME",
            workplace_type="HYBRID",
            salary_min=35000000,
            salary_max=50000000,
            approval_status=approval_status,
            deadline=now + timedelta(days=30),
            created_at=now - timedelta(seconds=index),
        )
        db_session.add(job)
        db_session.flush()
        db_session.add(
            JobDomain(job_post_id=job.job_post_id, domain_id=domain.domain_id)
        )
        jobs.append(job)

    db_session.flush()
    return {"domain": domain, "jobs": jobs}


@pytest.fixture
def candidate_auth(db_session):
    """Fixture tạo hoặc lấy tài khoản candidate01 kèm hồ sơ ứng viên và Bearer token."""
    account = db_session.scalar(select(Account).where(Account.username == "candidate01"))
    if not account:
        account = Account(
            username="candidate01",
            email="candidate01@gmail.com",
            password_hash="test_hash",
            status="ACTIVE",
        )
        db_session.add(account)
        db_session.flush()

    profile = db_session.scalar(
        select(CandidateProfile).where(CandidateProfile.account_id == account.account_id)
    )
    if not profile:
        profile = CandidateProfile(
            account_id=account.account_id,
            full_name="Nguyễn Văn Ứng Viên",
            years_of_experience=2.0,
            education_level="BACHELOR",
        )
        db_session.add(profile)
        db_session.flush()

    token = create_access_token(
        subject=str(account.account_id),
        roles=["CANDIDATE"],
    )
    return {"Authorization": f"Bearer {token}"}, profile


def test_search_jobs_guest_no_filter(client, db_session, search_dataset):
    """Khách vãng lai tìm kiếm không kèm bộ lọc: Trả về danh sách việc làm đã duyệt, không ghi search_history."""
    history_count_before = db_session.scalar(select(func.count(SearchHistory.search_id))) or 0

    res = client.get("/api/v1/jobs/search")
    assert res.status_code == 200

    data = res.json()
    assert "items" in data
    assert "total" in data
    assert data["total"] >= 1
    assert data["page"] == 1
    assert data["limit"] == 20
    # Tất cả các việc làm trả về đều phải là APPROVED
    for item in data["items"]:
        assert item["approval_status"] == "APPROVED"
        assert "job_id" in item

    # Không tăng số lượng bản ghi search_history vì là khách chưa đăng nhập
    history_count_after = db_session.scalar(select(func.count(SearchHistory.search_id))) or 0
    assert history_count_after == history_count_before


def test_search_jobs_by_keyword(client, search_dataset):
    """Tìm kiếm theo từ khóa 'Python': Trả về công việc liên quan đến Python (còn hạn)."""
    res = client.get("/api/v1/jobs/search?keyword=Python")
    assert res.status_code == 200

    data = res.json()
    assert data["keyword"] == "Python"
    assert data["total"] >= 1
    # Ít nhất 1 bài có chứa Python trong tiêu đề hoặc vị trí
    matched_titles = [item["title"] for item in data["items"] if "Python" in item["title"]]
    assert len(matched_titles) >= 1


def test_search_jobs_by_city(client, search_dataset):
    """Tìm kiếm theo thành phố 'Ha Noi': Chỉ trả về các công việc tại Hà Nội."""
    res = client.get("/api/v1/jobs/search?city=Ha Noi")
    assert res.status_code == 200

    data = res.json()
    assert data["city"] == "Ha Noi"
    assert data["total"] >= 1
    for item in data["items"]:
        if item["address"]:
            assert "Ha Noi" in item["address"]["city"] or "Hà Nội" in item["address"]["city"]


def test_search_jobs_by_domain(client, search_dataset):
    """Tìm kiếm theo lĩnh vực domain_id."""
    domain = search_dataset["domain"]

    res = client.get(f"/api/v1/jobs/search?domain_id={domain.domain_id}")
    assert res.status_code == 200

    data = res.json()
    assert data["domain_id"] == domain.domain_id
    for item in data["items"]:
        domain_ids = [d["domain_id"] for d in item["domains"]]
        assert domain.domain_id in domain_ids


def test_search_jobs_by_job_type_and_workplace(client, search_dataset):
    """Tìm kiếm kết hợp theo hình thức làm việc và môi trường làm việc."""
    res = client.get("/api/v1/jobs/search?job_type=FULL_TIME&workplace_type=HYBRID")
    assert res.status_code == 200

    data = res.json()
    assert data["job_type"] == "FULL_TIME"
    assert data["workplace_type"] == "HYBRID"
    for item in data["items"]:
        assert item["job_type"] == "FULL_TIME"
        assert item["workplace_type"] == "HYBRID"


def test_search_jobs_by_salary_min(client, search_dataset):
    """Tìm kiếm theo mức lương tối thiểu (salary_min)."""
    min_sal = 30000000
    res = client.get(f"/api/v1/jobs/search?salary_min={min_sal}")
    assert res.status_code == 200

    data = res.json()
    assert data["salary_min"] == min_sal
    for item in data["items"]:
        # Công việc phải có salary_max >= 30tr hoặc salary_min >= 30tr hoặc thỏa thuận
        is_negotiable = item["is_salary_negotiable"]
        sal_max = item["salary_max"] or 0
        sal_min = item["salary_min"] or 0
        assert is_negotiable or sal_max >= min_sal or sal_min >= min_sal


def test_search_jobs_does_not_return_pending_or_rejected(
    client, db_session, search_dataset
):
    """Đảm bảo tin tuyển dụng PENDING hoặc REJECTED không xuất hiện trong kết quả tìm việc."""
    res = client.get("/api/v1/jobs/search")
    assert res.status_code == 200

    data = res.json()
    returned_job_ids = [item["job_id"] for item in data["items"]]

    # Lấy danh sách ID các bài chưa duyệt trong DB
    pending_ids = [str(jid) for jid in db_session.scalars(
        select(JobPost.job_post_id).where(JobPost.approval_status != "APPROVED")
    ).all()]

    for pid in pending_ids:
        assert pid not in returned_job_ids


def test_search_jobs_candidate_auto_records_search_history(client, candidate_auth, db_session):
    """Ứng viên đăng nhập tìm kiếm việc làm: Hệ thống tự động ghi vết vào bảng search_history."""
    headers, candidate = candidate_auth
    keyword = f"Backend_{uuid.uuid4().hex[:6]}"
    city = "Ha Noi"
    min_salary = 20000000

    res = client.get(
        f"/api/v1/jobs/search?keyword={keyword}&city={city}&salary_min={min_salary}",
        headers=headers,
    )
    assert res.status_code == 200

    # Kiểm tra bản ghi trong bảng search_history
    history = db_session.scalar(
        select(SearchHistory)
        .where(
            SearchHistory.candidate_id == candidate.candidate_id,
            SearchHistory.keyword == keyword,
        )
        .order_by(SearchHistory.search_id.desc())
    )
    assert history is not None
    assert history.city == city
    assert history.min_salary == min_salary
    assert history.results_count == res.json()["total"]
    assert history.created_at is not None


def test_search_jobs_pagination(client, search_dataset):
    """Kiểm tra phân trang page và limit."""
    res_p1 = client.get("/api/v1/jobs/search?page=1&limit=2")
    assert res_p1.status_code == 200
    data_p1 = res_p1.json()
    assert data_p1["page"] == 1
    assert data_p1["limit"] == 2
    assert len(data_p1["items"]) <= 2

    if data_p1["total"] > 2:
        res_p2 = client.get("/api/v1/jobs/search?page=2&limit=2")
        assert res_p2.status_code == 200
        data_p2 = res_p2.json()
        assert data_p2["page"] == 2
        # Danh sách bài trang 2 không trùng với trang 1
        p1_ids = {item["job_id"] for item in data_p1["items"]}
        p2_ids = {item["job_id"] for item in data_p2["items"]}
        assert p1_ids.isdisjoint(p2_ids)


def test_search_jobs_invalid_filters_validation(client):
    """Kiểm tra validation khi truyền tham số bộ lọc không đúng định dạng."""
    # job_type không hợp lệ
    res_type = client.get("/api/v1/jobs/search?job_type=INVALID_TYPE")
    assert res_type.status_code == 422

    # workplace_type không hợp lệ
    res_wp = client.get("/api/v1/jobs/search?workplace_type=ON_MARS")
    assert res_wp.status_code == 422

    # salary_min âm
    res_sal = client.get("/api/v1/jobs/search?salary_min=-500")
    assert res_sal.status_code == 422
