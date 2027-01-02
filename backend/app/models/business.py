"""Business models for Tables 10-22 in docs/DESIGN.md."""
from datetime import date, datetime
from decimal import Decimal
import uuid

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Address(Base):
    """Bảng 11: addresses."""

    __tablename__ = "addresses"

    address_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    street_address: Mapped[str] = mapped_column(String(255), nullable=False)
    ward: Mapped[str | None] = mapped_column(String(100), nullable=True)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    country: Mapped[str] = mapped_column(String(50), nullable=False, default="Việt Nam")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class Company(Base):
    """Bảng 10: companies."""

    __tablename__ = "companies"

    company_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    address_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("addresses.address_id", ondelete="RESTRICT"),
        unique=True,
        nullable=False,
    )
    tax_code: Mapped[str | None] = mapped_column(String(20), unique=True, nullable=True)
    website: Mapped[str | None] = mapped_column(String(255), nullable=True)
    logo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    industry: Mapped[str] = mapped_column(String(100), nullable=False)
    verification_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="UNVERIFIED"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class RecruiterProfile(Base):
    """Bảng 12: recruiter_profiles."""

    __tablename__ = "recruiter_profiles"

    recruiter_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    account_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("accounts.account_id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("companies.company_id", ondelete="RESTRICT"),
        nullable=False,
    )
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    job_title: Mapped[str] = mapped_column(String(100), nullable=False)
    work_email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    phone_number: Mapped[str | None] = mapped_column(String(15), nullable=True)
    notify_job_approval: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    notify_company_verification: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    notify_new_applications: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class CandidateProfile(Base):
    """Bảng 13: candidate_profiles."""

    __tablename__ = "candidate_profiles"

    candidate_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    account_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("accounts.account_id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    date_of_birth: Mapped[date | None] = mapped_column(Date, nullable=True)
    gender: Mapped[str | None] = mapped_column(String(10), nullable=True)
    address_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("addresses.address_id", ondelete="SET NULL"),
        nullable=True,
    )
    current_job_title: Mapped[str | None] = mapped_column(String(100), nullable=True)
    years_of_experience: Mapped[Decimal] = mapped_column(
        Numeric(3, 1), nullable=False, default=Decimal("0.0")
    )
    education_level: Mapped[str] = mapped_column(
        String(30), nullable=False, default="BACHELOR"
    )
    education_major: Mapped[str | None] = mapped_column(String(150), nullable=True)
    education_school: Mapped[str | None] = mapped_column(String(200), nullable=True)
    skills: Mapped[list[str] | None] = mapped_column(JSONB, nullable=True)
    social_links: Mapped[dict[str, str] | None] = mapped_column(JSONB, nullable=True)
    email_job_alerts_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    web_job_alerts_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class Domain(Base):
    """Bảng 14: domains."""

    __tablename__ = "domains"

    domain_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    domain_name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class Skill(Base):
    """Bảng 15: skills."""

    __tablename__ = "skills"

    skill_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    skill_name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    category: Mapped[str] = mapped_column(String(30), nullable=False)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class Certificate(Base):
    """Bảng 16: certificates."""

    __tablename__ = "certificates"

    certificate_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    certificate_name: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    issuer: Mapped[str] = mapped_column(String(100), nullable=False)
    score: Mapped[float | None] = mapped_column(Float, nullable=True)
    category: Mapped[str] = mapped_column(String(30), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class JobPost(Base):
    """Bảng 19: job_posts."""

    __tablename__ = "job_posts"

    job_post_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    recruiter_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("recruiter_profiles.recruiter_id", ondelete="RESTRICT"),
        nullable=False,
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("companies.company_id", ondelete="RESTRICT"),
        nullable=False,
    )
    position: Mapped[str] = mapped_column(String(100), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    job_description: Mapped[str] = mapped_column(Text, nullable=False)
    requirements: Mapped[str] = mapped_column(Text, nullable=False)
    benefits: Mapped[str | None] = mapped_column(Text, nullable=True)
    job_type: Mapped[str] = mapped_column(String(20), nullable=False)
    workplace_type: Mapped[str] = mapped_column(String(20), nullable=False)
    address_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("addresses.address_id", ondelete="SET NULL"),
        nullable=True,
    )
    salary_min: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    salary_max: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    is_salary_negotiable: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    experience_years_min: Mapped[Decimal] = mapped_column(
        Numeric(3, 1), nullable=False, default=Decimal("0.0")
    )
    required_education: Mapped[str] = mapped_column(
        String(30), nullable=False, default="NONE"
    )
    approval_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="PENDING"
    )
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    approved_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("accounts.account_id", ondelete="SET NULL"),
        nullable=True,
    )
    approved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    deadline: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    search_appearances_count: Mapped[int] = mapped_column(
        BigInteger, nullable=False, default=0, server_default="0"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    recruiter: Mapped["RecruiterProfile"] = relationship(
        "RecruiterProfile", foreign_keys=[recruiter_id], lazy="joined"
    )
    company: Mapped["Company"] = relationship(
        "Company", foreign_keys=[company_id], lazy="joined"
    )
    address: Mapped[Address | None] = relationship(
        "Address", foreign_keys=[address_id], lazy="joined"
    )
    skills: Mapped[list["JobSkill"]] = relationship(
        "JobSkill", back_populates="job_post", cascade="all, delete-orphan", lazy="selectin"
    )
    certificates: Mapped[list["JobCertificate"]] = relationship(
        "JobCertificate",
        back_populates="job_post",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    domains: Mapped[list["JobDomain"]] = relationship(
        "JobDomain", back_populates="job_post", cascade="all, delete-orphan", lazy="selectin"
    )


class JobSkill(Base):
    """Bảng 20: job_skills."""

    __tablename__ = "job_skills"

    job_post_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("job_posts.job_post_id", ondelete="CASCADE"),
        primary_key=True,
    )
    skill_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("skills.skill_id", ondelete="RESTRICT"), primary_key=True
    )
    requirement_type: Mapped[str] = mapped_column(
        String(20), nullable=False, default="MANDATORY"
    )
    min_years_experience: Mapped[Decimal] = mapped_column(
        Numeric(3, 1), nullable=False, default=Decimal("0.0")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    job_post: Mapped["JobPost"] = relationship("JobPost", back_populates="skills")
    skill: Mapped["Skill"] = relationship("Skill", lazy="joined")


class JobCertificate(Base):
    """Bảng 21: job_certificates."""

    __tablename__ = "job_certificates"

    job_post_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("job_posts.job_post_id", ondelete="CASCADE"),
        primary_key=True,
    )
    certificate_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("certificates.certificate_id", ondelete="RESTRICT"),
        primary_key=True,
    )
    is_mandatory: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    job_post: Mapped["JobPost"] = relationship("JobPost", back_populates="certificates")
    certificate: Mapped["Certificate"] = relationship("Certificate", lazy="joined")


class JobDomain(Base):
    """Bảng 22: job_domains."""

    __tablename__ = "job_domains"

    job_post_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("job_posts.job_post_id", ondelete="CASCADE"),
        primary_key=True,
    )
    domain_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("domains.domain_id", ondelete="RESTRICT"), primary_key=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    job_post: Mapped["JobPost"] = relationship("JobPost", back_populates="domains")
    domain: Mapped["Domain"] = relationship("Domain", lazy="joined")


class SearchHistory(Base):
    """Bảng 27: search_history."""

    __tablename__ = "search_history"

    search_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    candidate_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("candidate_profiles.candidate_id", ondelete="CASCADE"),
        nullable=False,
    )
    keyword: Mapped[str | None] = mapped_column(String(255), nullable=True)
    domain_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("domains.domain_id", ondelete="SET NULL"), nullable=True
    )
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    min_salary: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    results_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    candidate: Mapped["CandidateProfile"] = relationship("CandidateProfile")
    domain: Mapped["Domain | None"] = relationship("Domain", lazy="joined")


class JobNotification(Base):
    """Bảng 28: job_notifications."""

    __tablename__ = "job_notifications"

    notification_id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=True
    )
    candidate_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("candidate_profiles.candidate_id", ondelete="CASCADE"),
        nullable=False,
    )
    job_post_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("job_posts.job_post_id", ondelete="CASCADE"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    read_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    email_sent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    candidate: Mapped["CandidateProfile"] = relationship("CandidateProfile")
    job_post: Mapped["JobPost"] = relationship("JobPost", lazy="joined")


class Resume(Base):
    """Bảng 17: resumes."""

    __tablename__ = "resumes"

    resume_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    candidate_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("candidate_profiles.candidate_id", ondelete="CASCADE"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_url: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    candidate: Mapped["CandidateProfile"] = relationship("CandidateProfile")
    skills: Mapped[list["ResumeSkill"]] = relationship(
        "ResumeSkill", back_populates="resume", cascade="all, delete-orphan"
    )
    analyses: Mapped[list["CVAnalysis"]] = relationship(
        "CVAnalysis", back_populates="resume", cascade="all, delete-orphan"
    )


class ResumeSkill(Base):
    """Bảng 18: resume_skills."""

    __tablename__ = "resume_skills"

    resume_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("resumes.resume_id", ondelete="CASCADE"),
        primary_key=True,
    )
    skill_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("skills.skill_id", ondelete="RESTRICT"),
        primary_key=True,
    )
    years_experience: Mapped[Decimal | None] = mapped_column(
        Numeric(3, 1), nullable=True
    )
    proficiency_level: Mapped[str] = mapped_column(
        String(20), nullable=False, default="MEDIUM"
    )
    confidence_score: Mapped[Decimal] = mapped_column(
        Numeric(4, 3), nullable=False, default=Decimal("1.000")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    resume: Mapped["Resume"] = relationship("Resume", back_populates="skills")
    skill: Mapped["Skill"] = relationship("Skill", lazy="joined")


class CVAnalysis(Base):
    """Bảng 23: cv_analyses."""

    __tablename__ = "cv_analyses"

    analysis_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    resume_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("resumes.resume_id", ondelete="CASCADE"),
        nullable=False,
    )
    target_position_title: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )
    target_city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    target_domain_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("domains.domain_id", ondelete="SET NULL"), nullable=True
    )
    target_job_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    target_workplace_type: Mapped[str | None] = mapped_column(
        String(20), nullable=True
    )
    target_min_salary: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    target_experience_years: Mapped[Decimal | None] = mapped_column(
        Numeric(3, 1), nullable=True
    )
    target_job_level: Mapped[str | None] = mapped_column(String(30), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="PENDING")
    total_jobs_scanned: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    matched_jobs_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    execution_time_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    evaluation: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    resume: Mapped["Resume"] = relationship("Resume", back_populates="analyses")
    target_domain: Mapped["Domain | None"] = relationship("Domain", lazy="joined")
    matched_results: Mapped[list["MatchedResult"]] = relationship(
        "MatchedResult", back_populates="analysis", cascade="all, delete-orphan"
    )


class MatchedResult(Base):
    """Bảng 24: matched_results."""

    __tablename__ = "matched_results"
    __table_args__ = (
        UniqueConstraint("analysis_id", "job_post_id", name="uq_matched_results"),
    )

    match_id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=True
    )
    analysis_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("cv_analyses.analysis_id", ondelete="CASCADE"),
        nullable=False,
    )
    job_post_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("job_posts.job_post_id", ondelete="CASCADE"),
        nullable=False,
    )
    overall_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    skill_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    experience_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    education_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    missing_skills: Mapped[list | dict | None] = mapped_column(JSONB, nullable=True)
    ai_feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    analysis: Mapped["CVAnalysis"] = relationship(
        "CVAnalysis", back_populates="matched_results"
    )
    job_post: Mapped["JobPost"] = relationship("JobPost", lazy="joined")

