from fastapi import APIRouter, BackgroundTasks, Body, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.dependencies import (
    ACCESS_TOKEN_COOKIE_NAME,
    REFRESH_TOKEN_COOKIE_NAME,
    get_current_token_payload,
)
from app.middlewares.logger_utils import extract_client_info
from app.schemas.auth import (
    CandidateRegisterRequest,
    CurrentAccountResponse,
    DeleteAccountRequest,
    ForgotPasswordRequest,
    LoginRequest,
    RecruiterRegisterRequest,
    RefreshTokenRequest,
    ResetPasswordRequest,
    SendVerificationCodeRequest,
    TokenResponse,
)
from app.services.auth_service import (
    authenticate_and_login,
    delete_own_account,
    get_current_account_info,
    logout_session,
    refresh_session_token,
    register_candidate_account,
    register_recruiter_account,
    request_email_verification_code,
    request_password_reset,
    reset_password_with_token,
)

router = APIRouter(prefix="/auth", tags=["Authentication & RBAC"])


def _extract_client_info(request: Request) -> tuple[str, str | None]:
    return extract_client_info(request)


def _cookie_samesite_value() -> str:
    value = settings.COOKIE_SAMESITE.strip().lower()
    return value if value in ("lax", "strict", "none") else "lax"


def _cookie_secure_flag(samesite: str) -> bool:
    if samesite == "none":
        return True
    if settings.COOKIE_SECURE is not None:
        return bool(settings.COOKIE_SECURE)
    return settings.APP_ENV.strip().lower() == "production"


def _set_auth_cookies(response: Response, token_data: TokenResponse | dict) -> None:
    """Thiết lập HttpOnly cookie cho access_token và refresh_token (giảm rủi ro XSS)."""
    access_token = token_data["access_token"] if isinstance(token_data, dict) else token_data.access_token
    refresh_token = token_data["refresh_token"] if isinstance(token_data, dict) else token_data.refresh_token
    samesite = _cookie_samesite_value()
    is_secure = _cookie_secure_flag(samesite)
    response.set_cookie(
        key=ACCESS_TOKEN_COOKIE_NAME,
        value=access_token,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        httponly=True,
        secure=is_secure,
        samesite=samesite,
        path="/",
    )
    response.set_cookie(
        key=REFRESH_TOKEN_COOKIE_NAME,
        value=refresh_token,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        httponly=True,
        secure=is_secure,
        samesite=samesite,
        path=f"{settings.API_V1_PREFIX.rstrip('/')}/auth",
    )


def _clear_auth_cookies(response: Response) -> None:
    """Xóa HttpOnly cookie xác thực khi đăng xuất."""
    samesite = _cookie_samesite_value()
    is_secure = _cookie_secure_flag(samesite)
    response.delete_cookie(
        key=ACCESS_TOKEN_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=is_secure,
        samesite=samesite,
    )
    response.delete_cookie(
        key=REFRESH_TOKEN_COOKIE_NAME,
        path=f"{settings.API_V1_PREFIX.rstrip('/')}/auth",
        httponly=True,
        secure=is_secure,
        samesite=samesite,
    )


@router.post("/register/send-code", status_code=status.HTTP_200_OK)
def send_register_verification_code(
    payload: SendVerificationCodeRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """Gửi mã OTP 6 chữ số tới email để xác thực trước khi đăng ký ứng viên / nhà tuyển dụng."""
    to_email, code = request_email_verification_code(db, payload.email)
    from app.services.email_service import send_email_verification_code

    background_tasks.add_task(
        send_email_verification_code,
        to_email=to_email,
        code=code,
    )
    return {
        "message": "Đã gửi mã xác thực 6 chữ số tới email của bạn. Vui lòng kiểm tra hộp thư."
    }


@router.post("/candidate/register", status_code=status.HTTP_201_CREATED, response_model=CurrentAccountResponse)
def register_candidate(
    payload: CandidateRegisterRequest,
    db: Session = Depends(get_db),
):
    """Đăng ký tài khoản Ứng viên (từ nút 'Đăng ký' trên Navbar)."""
    return register_candidate_account(db, payload)


@router.post("/candidate/login", response_model=TokenResponse)
def login_candidate(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    """Đăng nhập Ứng viên (từ nút 'Đăng nhập' trên Navbar)."""
    ip_address, user_agent = _extract_client_info(request)
    token_data = authenticate_and_login(
        db, payload, required_role="CANDIDATE", ip_address=ip_address, user_agent=user_agent
    )
    _set_auth_cookies(response, token_data)
    return token_data


@router.post("/recruiter/register", status_code=status.HTTP_201_CREATED, response_model=CurrentAccountResponse)
def register_recruiter(
    payload: RecruiterRegisterRequest,
    db: Session = Depends(get_db),
):
    """Đăng ký tài khoản Nhà tuyển dụng & Công ty (từ nút 'Tuyển dụng' trên Navbar)."""
    return register_recruiter_account(db, payload)


@router.post("/recruiter/login", response_model=TokenResponse)
def login_recruiter(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    """Đăng nhập Nhà tuyển dụng (dẫn vào UI Nhà tuyển dụng: Đăng bài & Theo dõi thống kê)."""
    ip_address, user_agent = _extract_client_info(request)
    token_data = authenticate_and_login(
        db, payload, required_role="RECRUITER", ip_address=ip_address, user_agent=user_agent
    )
    _set_auth_cookies(response, token_data)
    return token_data


@router.post("/admin/login", response_model=TokenResponse)
def login_admin(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    """Đăng nhập Quản trị viên (Admin Portal)."""
    ip_address, user_agent = _extract_client_info(request)
    token_data = authenticate_and_login(
        db, payload, required_role="ADMIN", ip_address=ip_address, user_agent=user_agent
    )
    _set_auth_cookies(response, token_data)
    return token_data


@router.get("/me", response_model=CurrentAccountResponse)
def get_me(
    token_payload: dict = Depends(get_current_token_payload),
    db: Session = Depends(get_db),
):
    """Lấy thông tin tài khoản hiện tại để Navbar hiển thị hình Account hoặc chuyển luồng role."""
    account_id = token_payload.get("sub")
    return get_current_account_info(db, str(account_id))


@router.post("/me/delete", status_code=status.HTTP_200_OK)
def delete_my_account(
    payload: DeleteAccountRequest,
    request: Request,
    response: Response,
    token_payload: dict = Depends(get_current_token_payload),
    db: Session = Depends(get_db),
):
    """Xác nhận mật khẩu và xóa tài khoản hiện tại (Ứng viên / Nhà tuyển dụng)."""
    account_id = token_payload.get("sub")
    ip_address, user_agent = _extract_client_info(request)
    result = delete_own_account(
        db,
        str(account_id),
        payload.password,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    _clear_auth_cookies(response)
    return result


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(
    request: Request,
    response: Response,
    payload: RefreshTokenRequest | None = Body(default=None),
    db: Session = Depends(get_db),
):
    """Làm mới Access Token & xoay vòng Refresh Token (hỗ trợ cả HttpOnly cookie và JSON body)."""
    raw_refresh = (
        payload.refresh_token
        if (payload and payload.refresh_token)
        else request.cookies.get(REFRESH_TOKEN_COOKIE_NAME)
    )
    if not raw_refresh:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Thiếu Refresh Token.",
        )
    ip_address, user_agent = _extract_client_info(request)
    token_data = refresh_session_token(db, raw_refresh, ip_address=ip_address, user_agent=user_agent)
    _set_auth_cookies(response, token_data)
    return token_data


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    payload: RefreshTokenRequest | None = Body(default=None),
    db: Session = Depends(get_db),
):
    """Đăng xuất và thu hồi phiên làm việc (Session Revoke)."""
    raw_refresh = (
        payload.refresh_token
        if (payload and payload.refresh_token)
        else request.cookies.get(REFRESH_TOKEN_COOKIE_NAME)
    )
    ip_address, user_agent = _extract_client_info(request)
    result = (
        logout_session(db, raw_refresh, ip_address=ip_address, user_agent=user_agent)
        if raw_refresh
        else {"message": "Đăng xuất thành công."}
    )
    _clear_auth_cookies(response)
    return result


@router.post("/forgot-password", status_code=status.HTTP_200_OK)
def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """Yêu cầu khôi phục mật khẩu; luôn trả về thông báo đồng nhất để chống User Enumeration."""
    ip_address, user_agent = _extract_client_info(request)
    reset_data = request_password_reset(
        db, payload.email, ip_address=ip_address, user_agent=user_agent
    )
    if reset_data is not None:
        to_email, username, reset_url = reset_data
        from app.services.email_service import send_password_reset_email

        background_tasks.add_task(
            send_password_reset_email,
            to_email=to_email,
            username=username,
            reset_url=reset_url,
        )
    return {
        "message": "Nếu email tồn tại trong hệ thống và đang hoạt động, liên kết đặt lại mật khẩu đã được gửi tới hộp thư của bạn."
    }


@router.post("/reset-password", status_code=status.HTTP_200_OK)
def reset_password(
    payload: ResetPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Đặt lại mật khẩu mới bằng token khôi phục."""
    ip_address, user_agent = _extract_client_info(request)
    return reset_password_with_token(
        db,
        raw_token=payload.token,
        new_password=payload.new_password,
        ip_address=ip_address,
        user_agent=user_agent,
    )
