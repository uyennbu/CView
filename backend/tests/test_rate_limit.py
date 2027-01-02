"""Tests for sliding-window RateLimitMiddleware on sensitive endpoints."""

from types import SimpleNamespace

from app.core.config import settings
from app.middlewares import reset_rate_limiter
from app.middlewares.logger_utils import extract_client_info


def test_rate_limit_forgot_password_blocks_excess_requests(client, monkeypatch):
    """Kiểm thử /auth/forgot-password bị chặn 429 sau khi vượt ngưỡng 5 lần / 60s."""
    reset_rate_limiter()
    monkeypatch.setattr(settings, "RATE_LIMIT_ENABLED", True)

    for _ in range(5):
        res = client.post(
            "/api/v1/auth/forgot-password",
            json={"email": "not_registered_rl@example.com"},
        )
        assert res.status_code == 200
        assert res.headers.get("X-RateLimit-Limit") == "5"

    blocked = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "not_registered_rl@example.com"},
    )
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers
    assert blocked.headers.get("X-RateLimit-Remaining") == "0"
    reset_rate_limiter()


def test_rate_limit_login_blocks_brute_force(client, monkeypatch):
    """Kiểm thử /auth/candidate/login bị chặn 429 sau 10 lần thử sai liên tiếp trong 60s."""
    reset_rate_limiter()
    monkeypatch.setattr(settings, "RATE_LIMIT_ENABLED", True)

    for _ in range(10):
        res = client.post(
            "/api/v1/auth/candidate/login",
            json={"username_or_email": "unknown_user_rl", "password": "WrongPassword@123"},
        )
        assert res.status_code == 401
        assert res.headers.get("X-RateLimit-Limit") == "10"

    blocked = client.post(
        "/api/v1/auth/candidate/login",
        json={"username_or_email": "unknown_user_rl", "password": "WrongPassword@123"},
    )
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers
    reset_rate_limiter()


def test_rate_limit_register_and_upload_rules(client, monkeypatch):
    """Kiểm thử /auth/candidate/register và /resumes/upload bị chặn 429 sau 10 lần / 60s."""
    reset_rate_limiter()
    monkeypatch.setattr(settings, "RATE_LIMIT_ENABLED", True)

    for _ in range(10):
        res = client.post("/api/v1/auth/candidate/register", json={})
        assert res.status_code == 422
        assert res.headers.get("X-RateLimit-Limit") == "10"

    blocked_reg = client.post("/api/v1/auth/candidate/register", json={})
    assert blocked_reg.status_code == 429

    for _ in range(10):
        res = client.post("/api/v1/resumes/upload")
        assert res.status_code in (401, 403, 422)
        assert res.headers.get("X-RateLimit-Limit") == "10"

    blocked_upload = client.post("/api/v1/resumes/upload")
    assert blocked_upload.status_code == 429
    reset_rate_limiter()


def test_extract_client_info_cloudflare_and_spoof_protection():
    """Chỉ tin CF-Connecting-IP khi peer là proxy nội bộ hoặc dải IP Cloudflare."""
    req_from_cf = SimpleNamespace(
        client=SimpleNamespace(host="104.16.10.5"),
        headers={"cf-connecting-ip": "203.0.113.45", "x-forwarded-for": "198.51.100.2"},
    )
    assert extract_client_info(req_from_cf)[0] == "203.0.113.45"

    req_from_local_proxy = SimpleNamespace(
        client=SimpleNamespace(host="172.18.0.1"),
        headers={"cf-connecting-ip": "203.0.113.99"},
    )
    assert extract_client_info(req_from_local_proxy)[0] == "203.0.113.99"

    req_spoofed_direct = SimpleNamespace(
        client=SimpleNamespace(host="8.8.8.8"),
        headers={"cf-connecting-ip": "1.2.3.4", "x-forwarded-for": "5.6.7.8"},
    )
    assert extract_client_info(req_spoofed_direct)[0] == "8.8.8.8"


def test_forgot_password_prevents_user_enumeration(client, monkeypatch):
    """Kiểm thử /auth/forgot-password trả 200 đồng nhất cho email chưa đăng ký để chống User Enumeration."""
    monkeypatch.setattr("app.services.email_service.send_password_reset_email", lambda **kwargs: None)

    res_missing = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "definitely_not_exists_enum@example.com"},
    )
    assert res_missing.status_code == 200
    assert res_missing.json() == {
        "message": "Nếu email tồn tại trong hệ thống và đang hoạt động, liên kết đặt lại mật khẩu đã được gửi tới hộp thư của bạn."
    }
