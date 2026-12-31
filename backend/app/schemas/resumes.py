"""Pydantic schemas for Resumes, Skill Extraction, CV Analyses, and Job Matching."""

from datetime import datetime
from typing import Optional
import uuid

from pydantic import BaseModel, Field, model_validator


class ResumeSkillResponse(BaseModel):
    """Kỹ năng trích xuất từ CV gắn với danh mục skills chuẩn hóa."""

    skill_id: int
    skill_name: str
    category: str
    years_experience: Optional[float] = Field(None, ge=0.0, le=50.0)
    proficiency_level: str = Field(
        default="MEDIUM",
        pattern=r"^(BEGINNER|MEDIUM|ADVANCED|EXPERT)$",
    )
    confidence_score: float = Field(default=1.0, ge=0.0, le=1.0)

    model_config = {"from_attributes": True}


class ResumeResponse(BaseModel):
    """Thông tin CV đã lưu trong hệ thống."""

    resume_id: uuid.UUID
    candidate_id: uuid.UUID
    title: str = Field(..., min_length=1, max_length=150)
    file_name: str = Field(..., min_length=1, max_length=255)
    file_url: str = Field(..., min_length=1, max_length=500)
    file_size_bytes: int = Field(..., gt=0, le=10485760)
    created_at: datetime
    skills: list[ResumeSkillResponse] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class ResumeUploadResponse(BaseModel):
    """Kết quả trả về sau khi tải lên và phân tích sơ bộ CV PDF."""

    resume: ResumeResponse
    extracted_skills_raw: list[str] = Field(
        default_factory=list,
        description="Danh sách từ khóa kỹ năng thô trích xuất được từ PDF",
    )
    detected_education: Optional[str] = Field(
        None, description="Trình độ học vấn nhận diện từ CV"
    )
    detected_years_experience: Optional[float] = Field(
        None, ge=0.0, le=50.0, description="Số năm kinh nghiệm ước tính từ CV"
    )
    message: str = "Tải lên và trích xuất CV thành công"


class CVAnalysisCreateRequest(BaseModel):
    """Yêu cầu chạy phiên phân tích & so khớp CV với các tin tuyển dụng."""

    resume_id: uuid.UUID = Field(..., description="ID của CV cần phân tích")
    target_position_title: Optional[str] = Field(
        None, max_length=100, description="Vị trí công việc mục tiêu"
    )
    target_city: Optional[str] = Field(
        None, max_length=100, description="Thành phố làm việc mong muốn"
    )
    target_domain_id: Optional[int] = Field(
        None, ge=1, description="ID lĩnh vực chuyên môn mục tiêu"
    )
    target_job_type: Optional[str] = Field(
        None,
        pattern=r"^(FULL_TIME|PART_TIME|INTERNSHIP|CONTRACT|FREELANCE)$",
        description="Hình thức làm việc: FULL_TIME, PART_TIME, INTERNSHIP, CONTRACT, FREELANCE",
    )
    target_workplace_type: Optional[str] = Field(
        None,
        pattern=r"^(ON_SITE|HYBRID|REMOTE)$",
        description="Môi trường làm việc: ON_SITE, HYBRID, REMOTE",
    )
    target_min_salary: Optional[int] = Field(
        None, ge=0, description="Mức lương tối thiểu mong muốn"
    )
    target_experience_years: Optional[float] = Field(
        None, ge=0.0, le=50.0, description="Số năm kinh nghiệm mục tiêu"
    )
    target_job_level: Optional[str] = Field(
        None,
        pattern=r"^(INTERN|FRESHER|JUNIOR|MIDDLE|SENIOR|LEAD)$",
        description="Cấp bậc mục tiêu: INTERN, FRESHER, JUNIOR, MIDDLE, SENIOR, LEAD",
    )
    time_range: str = Field(
        default="ACTIVE",
        pattern=r"^(ACTIVE|WITHIN_3_MONTHS|WITHIN_6_MONTHS|WITHIN_1_YEAR)$",
        description="Khoảng thời gian hạn nộp của công việc cho phép phân tích",
    )
    top_k: int = Field(
        default=20,
        ge=1,
        le=100,
        description="Số lượng tin tuyển dụng phù hợp tối đa trả về (<= 100)",
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "resume_id": "00000000-0000-0000-0000-000000000000",
                "top_k": 20,
            }
        }
    }

    @model_validator(mode="before")
    @classmethod
    def _normalize_empty_targets(cls, data):
        """Chuyển các giá trị rỗng / 0 / placeholder Swagger thành None để phân tích toàn bộ job."""
        if not isinstance(data, dict):
            return data
        cleaned = dict(data)
        for str_field in (
            "target_position_title",
            "target_city",
            "target_job_type",
            "target_workplace_type",
            "target_job_level",
        ):
            val = cleaned.get(str_field)
            if isinstance(val, str) and (not val.strip() or val.strip().lower() == "string"):
                cleaned[str_field] = None
        if cleaned.get("target_domain_id") in (0, "0", "", None):
            cleaned["target_domain_id"] = None
        for num_field in ("target_min_salary", "target_experience_years"):
            if cleaned.get(num_field) == "":
                cleaned[num_field] = None
        if not cleaned.get("time_range"):
            cleaned["time_range"] = "ACTIVE"
        return cleaned


class CVEvaluationLLMResponse(BaseModel):
    """Nhận xét tổng quan CV do LLM sinh ra."""

    overall_score: float = Field(..., ge=0.0, le=100.0)
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    ai_summary: str


class MatchedJobResultResponse(BaseModel):
    """Chi tiết độ phù hợp giữa CV và một tin tuyển dụng cụ thể."""

    match_id: int
    job_post_id: uuid.UUID
    job_title: str
    position: str
    company_name: str
    city: Optional[str] = None
    job_type: str
    workplace_type: str
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    is_salary_negotiable: bool = False
    experience_years_min: Optional[float] = None
    required_education: Optional[str] = None
    overall_score: float = Field(..., ge=0.0, le=100.0)
    skill_score: float = Field(..., ge=0.0, le=100.0)
    experience_score: float = Field(..., ge=0.0, le=100.0)
    education_score: float = Field(..., ge=0.0, le=100.0)
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    ai_feedback: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class CVAnalysisResponse(BaseModel):
    """Kết quả chi tiết của một phiên phân tích CV."""

    analysis_id: uuid.UUID
    resume_id: uuid.UUID
    target_position_title: Optional[str] = None
    target_city: Optional[str] = None
    target_domain_id: Optional[int] = None
    target_job_type: Optional[str] = None
    target_workplace_type: Optional[str] = None
    target_min_salary: Optional[int] = None
    target_experience_years: Optional[float] = None
    target_job_level: Optional[str] = None
    status: str = Field(..., pattern=r"^(PENDING|PROCESSING|COMPLETED|FAILED)$")
    total_jobs_scanned: int = Field(..., ge=0)
    matched_jobs_count: int = Field(..., ge=0)
    execution_time_ms: Optional[int] = Field(None, ge=0)
    created_at: datetime
    evaluation: Optional[CVEvaluationLLMResponse] = None
    matched_results: list[MatchedJobResultResponse] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class JobExplanationResponse(BaseModel):
    """Giải thích chi tiết từ LLM cho cặp (CV analysis, job post)."""

    analysis_id: uuid.UUID
    job_post_id: uuid.UUID
    ai_feedback: str
    cached: bool = False


class ResumeListResponse(BaseModel):
    """Danh sách CV có phân trang."""

    items: list[ResumeResponse] = Field(default_factory=list)
    total: int = Field(..., ge=0)
    page: int = Field(..., ge=1)
    limit: int = Field(..., ge=1, le=100)
    total_pages: int = Field(..., ge=0)


class CVAnalysisListResponse(BaseModel):
    """Danh sách lịch sử phân tích CV có phân trang."""

    items: list[CVAnalysisResponse] = Field(default_factory=list)
    total: int = Field(..., ge=0)
    page: int = Field(..., ge=1)
    limit: int = Field(..., ge=1, le=100)
    total_pages: int = Field(..., ge=0)
