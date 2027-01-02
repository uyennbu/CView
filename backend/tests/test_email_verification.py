"""Tests for email OTP verification during candidate and recruiter registration."""

from app.core.config import settings


def test_candidate_registration_requires_and_consumes_email_otp(client, monkeypatch):
    """Kiểm thử gửi mã OTP và đăng ký ứng viên thành công; mã chỉ dùng được 1 lần."""
    monkeypatch.setattr(settings, "EMAIL_VERIFICATION_REQUIRED", True)
    sent_codes: list[tuple[str, str]] = []
    monkeypatch.setattr(
        "app.services.email_service.send_email_verification_code",
        lambda *, to_email, code: sent_codes.append((to_email, code)) or True,
    )

    email = "otp_candidate_01@example.com"

    # Chưa có mã -> bị chặn 400
    no_code_res = client.post(
        "/api/v1/auth/candidate/register",
        json={
            "username": "otp_cand_01",
            "email": email,
            "password": "StrongPassword@123",
            "full_name": "OTP Candidate",
        },
    )
    assert no_code_res.status_code == 400

    # Gửi mã OTP
    send_res = client.post("/api/v1/auth/register/send-code", json={"email": email})
    assert send_res.status_code == 200
    assert len(sent_codes) == 1
    otp_code = sent_codes[0][1]
    assert len(otp_code) == 6 and otp_code.isdigit()

    # Sai mã -> 400
    wrong_res = client.post(
        "/api/v1/auth/candidate/register",
        json={
            "username": "otp_cand_01",
            "email": email,
            "password": "StrongPassword@123",
            "full_name": "OTP Candidate",
            "verification_code": "000000" if otp_code != "000000" else "999999",
        },
    )
    assert wrong_res.status_code == 400

    # Đúng mã -> 201
    ok_res = client.post(
        "/api/v1/auth/candidate/register",
        json={
            "username": "otp_cand_01",
            "email": email,
            "password": "StrongPassword@123",
            "full_name": "OTP Candidate",
            "verification_code": otp_code,
        },
    )
    assert ok_res.status_code == 201

    # Email đã đăng ký -> gửi mã lại bị chặn 409
    dup_send = client.post("/api/v1/auth/register/send-code", json={"email": email})
    assert dup_send.status_code == 409


def test_recruiter_registration_with_email_otp(client, monkeypatch):
    """Kiểm thử gửi mã OTP và đăng ký nhà tuyển dụng thành công."""
    monkeypatch.setattr(settings, "EMAIL_VERIFICATION_REQUIRED", True)
    sent_codes: list[tuple[str, str]] = []
    monkeypatch.setattr(
        "app.services.email_service.send_email_verification_code",
        lambda *, to_email, code: sent_codes.append((to_email, code)) or True,
    )

    email = "otp_recruiter_01@example.com"
    send_res = client.post("/api/v1/auth/register/send-code", json={"email": email})
    assert send_res.status_code == 200
    otp_code = sent_codes[0][1]

    reg_res = client.post(
        "/api/v1/auth/recruiter/register",
        json={
            "username": "otp_rec_01",
            "email": email,
            "password": "StrongPassword@123",
            "full_name": "OTP Recruiter",
            "job_title": "HR Lead",
            "work_email": email,
            "company_name": "OTP Tech JSC",
            "tax_code": "0987654321",
            "industry": "Phần mềm",
            "verification_code": otp_code,
        },
    )
    assert reg_res.status_code == 201
