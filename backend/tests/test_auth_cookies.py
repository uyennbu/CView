"""Tests for HttpOnly cookie authentication and Content-Security-Policy headers."""

from app.core.config import settings
from app.core.dependencies import ACCESS_TOKEN_COOKIE_NAME, REFRESH_TOKEN_COOKIE_NAME
from app.services.auth_service import request_password_reset, reset_password_with_token


def test_http_only_cookie_auth_flow_and_csp_header(client):
    """Kiểm thử đăng nhập, gọi /auth/me, /auth/refresh và /auth/logout hoàn toàn qua HttpOnly cookie + kiểm tra CSP."""
    username = "cookie_user_test_01"
    email = "cookie_user_test_01@example.com"
    password = "StrongPassword@123"

    reg = client.post(
        "/api/v1/auth/candidate/register",
        json={
            "username": username,
            "email": email,
            "password": password,
            "full_name": "Cookie Test User",
        },
    )
    assert reg.status_code == 201
    assert "Content-Security-Policy" in reg.headers

    login_res = client.post(
        "/api/v1/auth/candidate/login",
        json={"username_or_email": username, "password": password},
    )
    assert login_res.status_code == 200
    assert ACCESS_TOKEN_COOKIE_NAME in login_res.cookies
    assert REFRESH_TOKEN_COOKIE_NAME in login_res.cookies

    set_cookie_headers = login_res.headers.get_list("set-cookie")
    assert any("HttpOnly" in h and ACCESS_TOKEN_COOKIE_NAME in h for h in set_cookie_headers)
    assert any("HttpOnly" in h and REFRESH_TOKEN_COOKIE_NAME in h for h in set_cookie_headers)

    me_res = client.get("/api/v1/auth/me")
    assert me_res.status_code == 200
    assert me_res.json()["username"] == username

    refresh_res = client.post("/api/v1/auth/refresh")
    assert refresh_res.status_code == 200
    assert ACCESS_TOKEN_COOKIE_NAME in refresh_res.cookies

    logout_res = client.post("/api/v1/auth/logout")
    assert logout_res.status_code == 200

    me_after_logout = client.get("/api/v1/auth/me")
    assert me_after_logout.status_code == 401


def test_cross_site_cookie_samesite_none_forces_secure(client, monkeypatch):
    """Kiểm thử khi cấu hình COOKIE_SAMESITE=none thì cookie tự động bật Secure=True."""
    monkeypatch.setattr(settings, "COOKIE_SAMESITE", "none")
    monkeypatch.setattr(settings, "COOKIE_SECURE", None)

    username = "cookie_samesite_01"
    email = "cookie_samesite_01@example.com"
    password = "StrongPassword@123"

    reg = client.post(
        "/api/v1/auth/candidate/register",
        json={
            "username": username,
            "email": email,
            "password": password,
            "full_name": "SameSite None User",
        },
    )
    assert reg.status_code == 201

    login_res = client.post(
        "/api/v1/auth/candidate/login",
        json={"username_or_email": username, "password": password},
    )
    assert login_res.status_code == 200
    set_cookie_headers = login_res.headers.get_list("set-cookie")
    assert any(
        ACCESS_TOKEN_COOKIE_NAME in h and "SameSite=none" in h.replace("SameSite=None", "SameSite=none") and "Secure" in h
        for h in set_cookie_headers
    )


def test_reset_password_token_is_single_use_atomic(client, db_session):
    """Kiểm thử token đặt lại mật khẩu chỉ dùng được đúng 1 lần (atomic UPDATE RETURNING)."""
    username = "reset_atomic_01"
    email = "reset_atomic_01@example.com"
    password = "StrongPassword@123"

    reg = client.post(
        "/api/v1/auth/candidate/register",
        json={
            "username": username,
            "email": email,
            "password": password,
            "full_name": "Atomic Reset User",
        },
    )
    assert reg.status_code == 201

    reset_data = request_password_reset(db_session, email)
    assert reset_data is not None
    raw_token = reset_data[2].split("token=")[-1]

    first_res = reset_password_with_token(db_session, raw_token, "NewStrongPass@123")
    assert "thành công" in first_res["message"]

    try:
        reset_password_with_token(db_session, raw_token, "AnotherStrongPass@123")
        assert False, "Token đã dùng không thể dùng lại lần 2"
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 400
