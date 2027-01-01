"""Tests for HttpOnly cookie authentication and Content-Security-Policy headers."""

from app.core.dependencies import ACCESS_TOKEN_COOKIE_NAME, REFRESH_TOKEN_COOKIE_NAME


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
