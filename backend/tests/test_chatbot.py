"""Tests for CView AI Chatbot endpoints (anonymous & authenticated personalized flows)."""

from datetime import datetime, timedelta, timezone
import uuid

import pytest
from sqlalchemy import select

from app.core.security import create_access_token
from app.models.business import (
    Address,
    CVAnalysis,
    CandidateProfile,
    Company,
    JobPost,
    RecruiterProfile,
    Resume,
    ResumeSkill,
    Skill,
)
from app.models.system import Account


@pytest.fixture
def chatbot_test_data(db_session, monkeypatch):
    """Tạo ứng viên có CV + kỹ năng, tin tuyển dụng Python còn hạn và tắt gọi DeepSeek thật."""
    monkeypatch.setattr("app.services.chatbot_service.get_llm_client", lambda: None)

    addr = Address(street_address="100 Cau Giay", city="Ha Noi")
    db_session.add(addr)
    db_session.flush()

    comp = Company(
        name=f"Chatbot Test Tech {uuid.uuid4().hex[:6]}",
        address_id=addr.address_id,
        tax_code=f"{uuid.uuid4().int % 10**10:010d}",
        industry="Information Technology",
        verification_status="VERIFIED",
    )
    db_session.add(comp)
    db_session.flush()

    rec_acc = Account(
        username=f"rec_bot_{uuid.uuid4().hex[:6]}",
        email=f"rec_bot_{uuid.uuid4().hex[:6]}@example.com",
        password_hash="mock_hash",
        status="ACTIVE",
    )
    db_session.add(rec_acc)
    db_session.flush()

    recruiter = RecruiterProfile(
        account_id=rec_acc.account_id,
        company_id=comp.company_id,
        full_name="HR Test",
        job_title="HR Manager",
        work_email=f"hr_bot_{uuid.uuid4().hex[:6]}@example.com",
    )
    db_session.add(recruiter)
    db_session.flush()

    job = JobPost(
        recruiter_id=recruiter.recruiter_id,
        company_id=comp.company_id,
        address_id=addr.address_id,
        position="Python Backend Engineer",
        title="Backend Python FastAPI Developer",
        job_description="Phát triển API bằng Python và FastAPI.",
        requirements="Kinh nghiệm Python, SQL, Docker.",
        benefits="Lương thưởng hấp dẫn.",
        job_type="FULL_TIME",
        workplace_type="HYBRID",
        salary_min=15000000,
        salary_max=25000000,
        approval_status="APPROVED",
        deadline=datetime.now(timezone.utc) + timedelta(days=30),
    )
    db_session.add(job)

    cand_acc = Account(
        username=f"cand_bot_{uuid.uuid4().hex[:6]}",
        email=f"cand_bot_{uuid.uuid4().hex[:6]}@example.com",
        password_hash="mock_hash",
        status="ACTIVE",
    )
    other_acc = Account(
        username=f"other_bot_{uuid.uuid4().hex[:6]}",
        email=f"other_bot_{uuid.uuid4().hex[:6]}@example.com",
        password_hash="mock_hash",
        status="ACTIVE",
    )
    db_session.add_all([cand_acc, other_acc])
    db_session.flush()

    candidate = CandidateProfile(
        account_id=cand_acc.account_id,
        full_name="Nguyễn Bảo An",
        current_job_title="Python Developer",
        years_of_experience=2.0,
    )
    db_session.add(candidate)
    db_session.flush()

    resume = Resume(
        candidate_id=candidate.candidate_id,
        title="CV_NguyenBaoAn_Python",
        file_name="cv_bao_an.pdf",
        file_url="/uploads/resumes/cv_bao_an.pdf",
        file_size_bytes=102400,
    )
    db_session.add(resume)
    db_session.flush()

    skill = db_session.scalar(select(Skill).where(Skill.skill_name.ilike("Python")))
    if not skill:
        skill = Skill(skill_name="Python", category="PROGRAMMING")
        db_session.add(skill)
        db_session.flush()

    db_session.add(ResumeSkill(resume_id=resume.resume_id, skill_id=skill.skill_id))
    db_session.add(
        CVAnalysis(
            resume_id=resume.resume_id,
            status="COMPLETED",
            total_jobs_scanned=1,
            matched_jobs_count=1,
        )
    )
    db_session.commit()

    cand_token = create_access_token(subject=str(cand_acc.account_id), roles=["CANDIDATE"])
    other_token = create_access_token(subject=str(other_acc.account_id), roles=["CANDIDATE"])
    return {
        "cand_headers": {"Authorization": f"Bearer {cand_token}"},
        "other_headers": {"Authorization": f"Bearer {other_token}"},
        "job": job,
    }


def test_chatbot_anonymous_navigation_and_about(client, chatbot_test_data):
    """Khách chưa đăng nhập hỏi hướng dẫn truy cập phân tích CV và giới thiệu trang web."""
    res_nav = client.post(
        "/api/v1/chatbot/ask",
        json={"message": "Hướng dẫn tôi cách truy cập mục phân tích CV"},
    )
    assert res_nav.status_code == 200
    data_nav = res_nav.json()
    assert data_nav["is_authenticated"] is False
    assert data_nav["personalized"] is False
    assert data_nav["conversation_id"] is None
    assert data_nav["intent"] == "NAVIGATION"
    assert any(a["path"] == "/cv-analysis" for a in data_nav["suggested_actions"])

    res_about = client.post(
        "/api/v1/chatbot/ask",
        json={"message": "Giới thiệu về trang web CView là gì?"},
    )
    assert res_about.status_code == 200
    assert res_about.json()["intent"] == "ABOUT"


def test_chatbot_anonymous_job_search_and_history_requires_auth(client, chatbot_test_data):
    """Khách chưa đăng nhập vẫn tìm việc qua chatbot được, nhưng xem lịch sử lưu DB phải 401."""
    res = client.post(
        "/api/v1/chatbot/ask",
        json={
            "message": "Tìm việc Python ở Hà Nội",
            "history": [{"role": "USER", "content": "Xin chào"}],
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["intent"] == "JOB_SEARCH"
    assert any("Python" in j["title"] for j in data["suggested_jobs"])

    res_hist = client.get("/api/v1/chatbot/conversations")
    assert res_hist.status_code == 401


def test_chatbot_authenticated_personalization_history_and_idor(client, chatbot_test_data):
    """Người dùng đã đăng nhập được cá nhân hóa theo CV, lưu lịch sử và chặn IDOR từ user khác."""
    cand_headers = chatbot_test_data["cand_headers"]
    other_headers = chatbot_test_data["other_headers"]

    # 1. Hỏi về CV -> tạo cuộc hội thoại mới + cá nhân hóa theo tên/kỹ năng ứng viên
    res1 = client.post(
        "/api/v1/chatbot/ask",
        headers=cand_headers,
        json={"message": "Làm sao cải thiện CV của tôi?"},
    )
    assert res1.status_code == 200
    d1 = res1.json()
    assert d1["is_authenticated"] is True
    assert d1["personalized"] is True
    assert d1["conversation_id"] is not None
    assert d1["suggested_jobs"] == []
    assert "Nguyễn Bảo An" in d1["reply"]
    assert "Python" in d1["reply"]
    conv_id = d1["conversation_id"]

    # 2. Hỏi tiếp trong cùng conversation_id
    res2 = client.post(
        "/api/v1/chatbot/ask",
        headers=cand_headers,
        json={"message": "Gợi ý việc làm phù hợp cho tôi", "conversation_id": conv_id},
    )
    assert res2.status_code == 200
    assert res2.json()["conversation_id"] == conv_id

    # 3. Xem danh sách & chi tiết lịch sử
    res_list = client.get("/api/v1/chatbot/conversations", headers=cand_headers)
    assert res_list.status_code == 200
    assert res_list.json()["total"] >= 1

    res_detail = client.get(f"/api/v1/chatbot/conversations/{conv_id}", headers=cand_headers)
    assert res_detail.status_code == 200
    assert len(res_detail.json()["messages"]) == 4  # 2 user + 2 assistant

    # 4. IDOR: tài khoản khác không đọc và không xóa được cuộc hội thoại này
    assert client.get(f"/api/v1/chatbot/conversations/{conv_id}", headers=other_headers).status_code == 404
    assert client.delete(f"/api/v1/chatbot/conversations/{conv_id}", headers=other_headers).status_code == 404

    # 5. Tài khoản đã đăng nhập nhưng chưa có hồ sơ ứng viên/CV -> personalized phải là False
    res_other = client.post(
        "/api/v1/chatbot/ask",
        headers=other_headers,
        json={"message": "Làm sao cải thiện CV của tôi?"},
    )
    assert res_other.status_code == 200
    assert res_other.json()["is_authenticated"] is True
    assert res_other.json()["personalized"] is False

    # 6. Chủ sở hữu xóa cuộc hội thoại thành công
    res_del = client.delete(f"/api/v1/chatbot/conversations/{conv_id}", headers=cand_headers)
    assert res_del.status_code == 200
    assert client.get(f"/api/v1/chatbot/conversations/{conv_id}", headers=cand_headers).status_code == 404


def test_chatbot_llm_tool_calling_for_jobs(client, chatbot_test_data, monkeypatch):
    """Kiểm thử LLM Tool Calling: chỉ trả về suggested_jobs khi LLM gọi tool search_jobs."""
    from types import SimpleNamespace

    class _FakeCompletions:
        def __init__(self):
            self.calls = 0

        def create(self, **kwargs):
            self.calls += 1
            if "tools" in kwargs and self.calls == 1:
                tc = SimpleNamespace(
                    id="call_1",
                    function=SimpleNamespace(
                        name="search_jobs",
                        arguments='{"keyword": "Python", "limit": 2}',
                    ),
                )
                return SimpleNamespace(
                    choices=[SimpleNamespace(message=SimpleNamespace(content="", tool_calls=[tc]))]
                )
            if self.calls == 2:
                return SimpleNamespace(
                    choices=[
                        SimpleNamespace(
                            message=SimpleNamespace(
                                content="Hiện có vị trí Backend Python FastAPI Developer đang mở.",
                                tool_calls=None,
                            )
                        )
                    ]
                )
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(
                            content="Chuẩn ATS là hệ thống lọc CV tự động theo từ khóa và bố cục.",
                            tool_calls=None,
                        )
                    )
                ]
            )

    fake_client = SimpleNamespace(chat=SimpleNamespace(completions=_FakeCompletions()))
    monkeypatch.setattr("app.services.chatbot_service.get_llm_client", lambda: fake_client)

    res_jobs = client.post(
        "/api/v1/chatbot/ask",
        json={"message": "Có công việc Python nào đang mở không?"},
    )
    assert res_jobs.status_code == 200
    assert len(res_jobs.json()["suggested_jobs"]) >= 1
    assert any("Python" in j["title"] for j in res_jobs.json()["suggested_jobs"])

    res_ats = client.post(
        "/api/v1/chatbot/ask",
        json={"message": "Tìm hiểu về chuẩn ATS"},
    )
    assert res_ats.status_code == 200
    assert res_ats.json()["suggested_jobs"] == []
