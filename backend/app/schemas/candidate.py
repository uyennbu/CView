"""Pydantic schemas for Candidate Profile and Addresses."""

from datetime import date, datetime
import re
from typing import Optional
import uuid

from pydantic import BaseModel, EmailStr, Field, field_validator

_HTTP_URL_RE = re.compile(r"^https?://[^\s]+$", re.IGNORECASE)


class SocialLinksSchema(BaseModel):
    """Liên kết mạng xã hội và blog cá nhân của ứng viên."""

    facebook: Optional[str] = Field(None, max_length=300)
    linkedin: Optional[str] = Field(None, max_length=300)
    github: Optional[str] = Field(None, max_length=300)
    youtube: Optional[str] = Field(None, max_length=300)
    blog: Optional[str] = Field(None, max_length=300)

    @field_validator("facebook", "linkedin", "github", "youtube", "blog", mode="before")
    @classmethod
    def validate_http_url(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = str(v).strip()
        if not cleaned:
            return None
        if not _HTTP_URL_RE.match(cleaned):
            raise ValueError("Đường dẫn mạng xã hội phải bắt đầu bằng http:// hoặc https://.")
        return cleaned


class AddressResponse(BaseModel):
    """Thông tin địa chỉ cư trú của ứng viên."""

    address_id: uuid.UUID
    street_address: str
    ward: Optional[str] = None
    city: str
    country: str = "Việt Nam"
    created_at: datetime

    model_config = {"from_attributes": True}


class AddressUpdateRequest(BaseModel):
    """Schema cập nhật địa chỉ cư trú."""

    street_address: str = Field(..., min_length=2, max_length=255, description="Địa chỉ chi tiết (số nhà, tên đường)")
    ward: Optional[str] = Field(None, max_length=100, description="Phường / Xã")
    city: str = Field(..., min_length=2, max_length=100, description="Tỉnh / Thành phố")
    country: str = Field(default="Việt Nam", max_length=50, description="Quốc gia")


class CandidateProfileResponse(BaseModel):
    """Schema phản hồi toàn bộ thông tin tài khoản và hồ sơ ứng viên."""

    candidate_id: uuid.UUID
    account_id: uuid.UUID
    username: str
    email: EmailStr
    phone_number: Optional[str] = None
    full_name: str
    date_of_birth: Optional[date] = None
    gender: Optional[str] = None
    current_job_title: Optional[str] = None
    years_of_experience: float
    education_level: str
    education_major: Optional[str] = None
    education_school: Optional[str] = None
    skills: list[str] = Field(default_factory=list)
    social_links: SocialLinksSchema = Field(default_factory=SocialLinksSchema)
    email_job_alerts_enabled: bool = True
    web_job_alerts_enabled: bool = True
    address: Optional[AddressResponse] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class CandidateProfileUpdateRequest(BaseModel):
    """Schema cập nhật hồ sơ cá nhân và địa chỉ cho ứng viên (PUT /candidate/profile)."""

    full_name: Optional[str] = Field(None, min_length=2, max_length=100, description="Họ và tên ứng viên")
    phone_number: Optional[str] = Field(
        None,
        pattern=r"^(0[3|5|7|8|9][0-9]{8}|\+84[3|5|7|8|9][0-9]{8})$",
        description="Số điện thoại di động Việt Nam",
    )
    date_of_birth: Optional[date] = Field(None, description="Ngày sinh (ứng viên phải từ đủ 16 tuổi trở lên)")
    gender: Optional[str] = Field(None, pattern=r"^(MALE|FEMALE|OTHER)$", description="Giới tính: MALE, FEMALE, OTHER")
    current_job_title: Optional[str] = Field(None, max_length=100, description="Vị trí công việc hiện tại")
    years_of_experience: Optional[float] = Field(None, ge=0.0, le=50.0, description="Số năm kinh nghiệm (0.0 - 50.0)")
    education_level: Optional[str] = Field(
        None,
        pattern=r"^(HIGH_SCHOOL|ASSOCIATE|BACHELOR|MASTER|DOCTORATE|OTHER)$",
        description="Trình độ học vấn cao nhất",
    )
    education_major: Optional[str] = Field(None, max_length=150, description="Ngành học")
    education_school: Optional[str] = Field(None, max_length=200, description="Trường học")
    skills: Optional[list[str]] = Field(None, max_length=50, description="Danh sách kỹ năng")
    social_links: Optional[SocialLinksSchema] = Field(None, description="Liên kết mạng xã hội")
    email_job_alerts_enabled: Optional[bool] = Field(
        None, description="Bật/tắt nhận email thông báo việc làm mới phù hợp"
    )
    web_job_alerts_enabled: Optional[bool] = Field(
        None, description="Bật/tắt nhận thông báo việc làm mới phù hợp trên web"
    )
    address: Optional[AddressUpdateRequest] = Field(None, description="Thông tin địa chỉ cư trú")


class SavedJobItemResponse(BaseModel):
    """Thông tin một tin tuyển dụng đã lưu của ứng viên."""

    job_post_id: uuid.UUID
    title: str
    position: str
    company_name: str
    city: Optional[str] = None
    job_type: str
    workplace_type: str
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    is_salary_negotiable: bool = False
    saved_at: Optional[datetime] = None


class SavedJobListResponse(BaseModel):
    """Danh sách việc làm đã lưu có phân trang."""

    items: list[SavedJobItemResponse] = Field(default_factory=list)
    total: int = Field(..., ge=0)
    page: int = Field(..., ge=1)
    limit: int = Field(..., ge=1, le=100)
    total_pages: int = Field(..., ge=0)

