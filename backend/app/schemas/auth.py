from datetime import datetime
import re
from typing import List
import uuid
from pydantic import BaseModel, EmailStr, Field, field_validator

_VN_PHONE_RE = re.compile(r"^(0[35789][0-9]{8}|\+84[35789][0-9]{8})$")
_WEBSITE_URL_RE = re.compile(r"^https?://.+$")
_PASSWORD_UPPER_RE = re.compile(r"[A-Z]")
_PASSWORD_LOWER_RE = re.compile(r"[a-z]")
_PASSWORD_DIGIT_RE = re.compile(r"[0-9]")
_PASSWORD_SPECIAL_RE = re.compile(r"[^A-Za-z0-9\s]")


def _validate_strong_password(value: str) -> str:
    """Kiểm tra độ mạnh mật khẩu: >= 8 ký tự, gồm chữ hoa, chữ thường, số và ký tự đặc biệt."""
    if (
        not _PASSWORD_UPPER_RE.search(value)
        or not _PASSWORD_LOWER_RE.search(value)
        or not _PASSWORD_DIGIT_RE.search(value)
        or not _PASSWORD_SPECIAL_RE.search(value)
    ):
        raise ValueError(
            "Mật khẩu phải bao gồm chữ in hoa, chữ in thường, số và ký tự đặc biệt."
        )
    return value


def _validate_optional_vn_phone(value: str | None) -> str | None:
    """Chuẩn hóa chuỗi rỗng thành None và kiểm tra định dạng số điện thoại VN theo chk_accounts_phone."""
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    if not _VN_PHONE_RE.match(cleaned):
        raise ValueError("Số điện thoại không hợp lệ (ví dụ: 0912345678 hoặc +84912345678).")
    return cleaned


class LoginRequest(BaseModel):
    """Schema đăng nhập cho Ứng viên, Nhà tuyển dụng và Admin."""

    username_or_email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=6, max_length=128)


class CandidateRegisterRequest(BaseModel):
    """Schema đăng ký từ nút 'Đăng ký' trên Navbar dành cho Ứng viên."""

    username: str = Field(..., pattern=r"^[a-zA-Z0-9_]{6,50}$")
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=100)
    phone_number: str | None = None
    verification_code: str | None = Field(default=None, min_length=6, max_length=6, pattern=r"^\d{6}$")

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        return _validate_strong_password(v)

    @field_validator("phone_number", mode="before")
    @classmethod
    def validate_phone_number(cls, v: str | None) -> str | None:
        return _validate_optional_vn_phone(v)


class RecruiterRegisterRequest(BaseModel):
    """Schema đăng ký từ nút 'Tuyển dụng' trên Navbar dành cho Nhà tuyển dụng."""

    username: str = Field(..., pattern=r"^[a-zA-Z0-9_]{6,50}$")
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=100)
    job_title: str = Field(..., min_length=2, max_length=100)
    work_email: EmailStr
    phone_number: str | None = None
    company_name: str = Field(..., min_length=3, max_length=255)
    tax_code: str | None = None
    industry: str = Field(..., min_length=2, max_length=100)
    street_address: str = Field(default="Chưa cập nhật", min_length=2, max_length=255)
    ward: str | None = None
    city: str = Field(default="TP. Hồ Chí Minh", min_length=2, max_length=100)
    website: str | None = None
    verification_code: str | None = Field(default=None, min_length=6, max_length=6, pattern=r"^\d{6}$")

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        return _validate_strong_password(v)

    @field_validator("phone_number", mode="before")
    @classmethod
    def validate_phone_number(cls, v: str | None) -> str | None:
        return _validate_optional_vn_phone(v)

    @field_validator("tax_code", mode="before")
    @classmethod
    def validate_tax_code(cls, v: str | None) -> str | None:
        if v is None:
            return None
        cleaned = v.strip()
        if not cleaned:
            return None
        if not re.match(r"^[0-9]{10}(-[0-9]{3})?$", cleaned):
            raise ValueError("Mã số thuế phải gồm 10 chữ số hoặc 10-3 chữ số.")
        return cleaned

    @field_validator("website", mode="before")
    @classmethod
    def validate_website(cls, v: str | None) -> str | None:
        if v is None:
            return None
        cleaned = v.strip()
        if not cleaned:
            return None
        if not _WEBSITE_URL_RE.match(cleaned):
            raise ValueError("Website công ty phải bắt đầu bằng http:// hoặc https://.")
        return cleaned


class DeleteAccountRequest(BaseModel):
    """Schema xác nhận mật khẩu khi người dùng tự xóa tài khoản."""

    password: str = Field(..., min_length=6, max_length=128)


class RefreshTokenRequest(BaseModel):
    """Schema yêu cầu cấp mới Access Token hoặc Đăng xuất (thu hồi phiên)."""

    refresh_token: str = Field(..., min_length=10)


class TokenResponse(BaseModel):
    """Token trả về sau khi đăng nhập hoặc làm mới phiên thành công."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    roles: List[str]


class CurrentAccountResponse(BaseModel):
    """Thông tin tài khoản hiện tại để Navbar hiển thị hình Account hoặc chuyển vào UI Tuyển dụng."""

    account_id: uuid.UUID
    username: str
    email: EmailStr
    phone_number: str | None = None
    status: str
    roles: List[str]
    full_name: str | None = None
    candidate_id: uuid.UUID | None = None
    recruiter_id: uuid.UUID | None = None
    company_id: uuid.UUID | None = None
    created_at: datetime


class SendVerificationCodeRequest(BaseModel):
    """Schema yêu cầu gửi mã OTP xác thực email trước khi đăng ký tài khoản."""

    email: EmailStr


class ForgotPasswordRequest(BaseModel):
    """Schema yêu cầu gửi liên kết đặt lại mật khẩu."""

    email: EmailStr


class ResetPasswordRequest(BaseModel):
    """Schema xác nhận đặt lại mật khẩu mới bằng token."""

    token: str = Field(..., min_length=20, max_length=255)
    new_password: str = Field(..., min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, v: str) -> str:
        return _validate_strong_password(v)
