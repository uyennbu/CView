"""Integration tests for Statistics & Candidate Saved Jobs endpoints (baseline before service refactor)."""

import uuid

import pytest
from sqlalchemy import select

from app.core.security import create_access_token
from app.models.business import Address, CandidateProfile, Company, RecruiterProfile
from app.models.system import Account


@pytest.fixture
def admin_headers(db_session):
    account = db_session.scalar(select(Account).where(Account.username == "admin_root"))
    if not account:
        account = Account(
            username=f"admin_stat_{uuid.uuid4().hex[:6]}",
            email=f"admin_stat_{uuid.uuid4().hex[:6]}@cview.vn",
            password_hash="mock_hash",
            status="ACTIVE",
        )
        db_session.add(account)
        db_session.commit()
        db_session.refresh(account)
    token = create_access_token(subject=str(account.account_id), roles=["ADMIN"])
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def candidate_user(db_session):
    account = Account(
        username=f"cand_stat_{uuid.uuid4().hex[:6]}",
        email=f"cand_stat_{uuid.uuid4().hex[:6]}@example.com",
        password_hash="mock_hash",
        status="ACTIVE",
    )
    db_session.add(account)
    db_session.flush()
    profile = CandidateProfile(
        account_id=account.account_id,
        full_name="Nguyễn Văn Thống Kê",
        education_level="BACHELOR",
    )
    db_session.add(profile)
    db_session.commit()
    db_session.refresh(profile)
    token = create_access_token(subject=str(account.account_id), roles=["CANDIDATE"])
    return {"Authorization": f"Bearer {token}"}, account, profile


@pytest.fixture
def recruiter_user(db_session):
    account = Account(
        username=f"rec_stat_{uuid.uuid4().hex[:6]}",
        email=f"rec_stat_{uuid.uuid4().hex[:6]}@example.com",
        password_hash="mock_hash",
        status="ACTIVE",
    )
    db_session.add(account)
    db_session.flush()
    addr = Address(street_address="123 Lê Lợi", city="Hà Nội", country="Việt Nam")
    db_session.add(addr)
    db_session.flush()
    comp = Company(
        name=f"Công ty Test {uuid.uuid4().hex[:6]}",
        tax_code=f"010{uuid.uuid4().int % 10000000:07d}",
        industry="CNTT",
        address_id=addr.address_id,
        verification_status="PENDING",
    )
    db_session.add(comp)
    db_session.flush()
    rec = RecruiterProfile(
        account_id=account.account_id,
        company_id=comp.company_id,
        full_name="Trần Nhà Tuyển Dụng",
        job_title="HR Manager",
        work_email=f"hr_{uuid.uuid4().hex[:6]}@company.vn",
    )
    db_session.add(rec)
    db_session.commit()
    db_session.refresh(rec)
    token = create_access_token(subject=str(account.account_id), roles=["RECRUITER"])
    return {"Authorization": f"Bearer {token}"}, account, comp, rec


def test_statistics_rbac_unauthorized_and_forbidden(client, candidate_user):
    cand_headers, _, _ = candidate_user
    admin_paths = [
        "/api/v1/statistics/admin",
        "/api/v1/statistics/admin/moderation",
        "/api/v1/statistics/admin/security",
        "/api/v1/statistics/admin/candidates",
        "/api/v1/statistics/admin/recruiters",
    ]
    for path in admin_paths:
        assert client.get(path).status_code == 401
        assert client.get(path, headers=cand_headers).status_code == 403

    assert client.get("/api/v1/recruiter/statistics").status_code == 401
    assert client.get("/api/v1/recruiter/statistics", headers=cand_headers).status_code == 403
    assert client.get("/api/v1/candidate/saved-jobs").status_code == 401


def test_candidate_saved_jobs(client, candidate_user):
    cand_headers, _, _ = candidate_user
    res_saved = client.get("/api/v1/candidate/saved-jobs?page=1&limit=10", headers=cand_headers)
    assert res_saved.status_code == 200
    body_saved = res_saved.json()
    assert set(["items", "total", "page", "limit", "total_pages"]).issubset(body_saved.keys())


def test_recruiter_statistics_shape(client, recruiter_user):
    rec_headers, _, _, _ = recruiter_user
    res = client.get("/api/v1/recruiter/statistics", headers=rec_headers)
    assert res.status_code == 200
    reach = res.json()["summary"]["reach"]
    for key in ("Ngày", "Tuần", "Tháng"):
        assert key in reach
        assert set(["total", "growth_pct", "range_label", "dates", "values"]).issubset(reach[key].keys())


def test_admin_overview_moderation_and_security(client, admin_headers):
    res_admin = client.get("/api/v1/statistics/admin", headers=admin_headers)
    assert res_admin.status_code == 200
    summary = res_admin.json()["summary"]
    assert set(["sla_alert", "kpis", "priority_queue", "matching_quality", "account_growth", "skill_gaps", "anomalous_logins_24h", "recent_incidents_24h"]).issubset(summary.keys())

    res_mod = client.get("/api/v1/statistics/admin/moderation?days=30", headers=admin_headers)
    assert res_mod.status_code == 200
    mod = res_mod.json()
    assert set(["topCards", "decisionSummary", "rejectReasons"]).issubset(mod.keys())

    res_sec = client.get("/api/v1/statistics/admin/security", headers=admin_headers)
    assert res_sec.status_code == 200
    sec = res_sec.json()
    assert set(["topCards", "sessionAndLogin", "apiLatency", "suspiciousIps", "endpointLatencies", "serviceErrors", "incidentLogs"]).issubset(sec.keys())


def test_admin_growth_weekly_statistics(client, admin_headers):
    response = client.get(
        "/api/v1/statistics/admin/growth?start_date=2026-12-01&end_date=2026-12-31",
        headers=admin_headers,
    )

    assert response.status_code == 200
    weekly_production = response.json()["weekly_production"]
    assert weekly_production["weeks"]
    assert set(weekly_production["totals_30d"]) == {
        "new_candidates",
        "new_recruiters",
        "resumes_uploaded",
        "new_job_posts",
    }
    assert all(
        {
            "week_start",
            "label",
            "new_candidates",
            "new_recruiters",
            "resumes_uploaded",
            "new_job_posts",
        }.issubset(week)
        for week in weekly_production["weeks"]
    )


def test_admin_candidates_list_detail_lock_unlock(client, admin_headers, candidate_user):
    _, _, profile = candidate_user
    cid = str(profile.candidate_id)

    res_list = client.get("/api/v1/statistics/admin/candidates?limit=20", headers=admin_headers)
    assert res_list.status_code == 200
    assert "kpis" in res_list.json()
    assert "items" in res_list.json()

    res_detail = client.get(f"/api/v1/statistics/admin/candidates/{cid}", headers=admin_headers)
    assert res_detail.status_code == 200
    assert res_detail.json()["candidate_id"] == cid

    res_lock = client.patch(
        f"/api/v1/statistics/admin/candidates/{cid}/lock",
        json={"reason": "Vi phạm kiểm thử"},
        headers=admin_headers,
    )
    assert res_lock.status_code == 200
    assert res_lock.json()["status"] == "LOCKED"

    res_unlock = client.patch(
        f"/api/v1/statistics/admin/candidates/{cid}/unlock",
        headers=admin_headers,
    )
    assert res_unlock.status_code == 200
    assert res_unlock.json()["status"] == "ACTIVE"


def test_admin_recruiters_list_detail_mst_and_lock(client, admin_headers, recruiter_user):
    _, _, comp, rec = recruiter_user
    rid = str(rec.recruiter_id)
    comp_id = str(comp.company_id)

    res_list = client.get("/api/v1/statistics/admin/recruiters?limit=20", headers=admin_headers)
    assert res_list.status_code == 200
    assert "kpis" in res_list.json()
    assert "items" in res_list.json()

    res_detail = client.get(f"/api/v1/statistics/admin/recruiters/{rid}", headers=admin_headers)
    assert res_detail.status_code == 200
    assert res_detail.json()["recruiter_id"] == rid

    res_verify = client.patch(
        f"/api/v1/statistics/admin/companies/{comp_id}/verify-tax",
        headers=admin_headers,
    )
    assert res_verify.status_code == 200
    assert res_verify.json()["verification_status"] == "VERIFIED"

    res_reject = client.patch(
        f"/api/v1/statistics/admin/companies/{comp_id}/reject-tax",
        json={"reason": "MST không hợp lệ"},
        headers=admin_headers,
    )
    assert res_reject.status_code == 200
    assert res_reject.json()["verification_status"] == "REJECTED"

    res_lock = client.patch(
        f"/api/v1/statistics/admin/recruiters/{rid}/lock",
        json={"reason": "Vi phạm kiểm thử"},
        headers=admin_headers,
    )
    assert res_lock.status_code == 200
    assert res_lock.json()["status"] == "LOCKED"

    res_unlock = client.patch(
        f"/api/v1/statistics/admin/recruiters/{rid}/unlock",
        headers=admin_headers,
    )
    assert res_unlock.status_code == 200
    assert res_unlock.json()["status"] == "ACTIVE"
