from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    APP_NAME: str = "CView Backend API"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    # PostgreSQL Database (VM3)
    POSTGRES_USER: str = "cview_user"
    POSTGRES_PASSWORD: str = "cview_password"
    POSTGRES_HOST: str = "127.0.0.1"
    POSTGRES_DB: str = "Cview"
    # POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    # POSTGRES_DB: str = "cview_db"
    DATABASE_URL: str | None = None

    # JWT Security
    SECRET_KEY: str = "change-this-secret-key-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    RATE_LIMIT_ENABLED: bool = True
    EMAIL_VERIFICATION_REQUIRED: bool = True
    COOKIE_SAMESITE: str = "lax"
    COOKIE_SECURE: bool | None = None

    # CORS Origins (comma-separated string)
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"

    # File Upload (Resumes PDF <= 10MB)
    UPLOAD_DIR: str = "uploads/resumes"
    MAX_UPLOAD_SIZE_BYTES: int = 10_485_760

    # AI Matching Engine & DeepSeek LLM
    ML_MODELS_DIR: str = "app/ml_models"
    DEEPSEEK_API_KEY: str = ""
    DEEPSEEK_BASE_URL: str = "https://api.deepseek.com"
    DEEPSEEK_MODEL: str = "deepseek-chat"

    # mini# MinIO / Object Storage (PDF upload & download)
    MINIO_ENDPOINT: str = "http://127.0.0.1:9000"
    MINIO_PUBLIC_ENDPOINT: str = ""
    MINIO_ACCESS_KEY: str = ""
    MINIO_SECRET_KEY: str = ""
    MINIO_BUCKET: str = "pdfs"
    MINIO_REGION: str = "us-east-1"
    MINIO_SECURE: bool = False
    MINIO_PRESIGNED_EXPIRES_IN: int = 120
    MAX_PDF_SIZE_BYTES: int = 20 * 1024 * 1024
    # Email / SMTP Notifications
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = "no-reply@cview.vn"
    SMTP_FROM_NAME: str = "CView"
    SMTP_USE_TLS: bool = True
    FRONTEND_BASE_URL: str = "http://localhost:5173"

    model_config = SettingsConfigDict(
        env_file=(".env", "backend/.env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @property
    def sqlalchemy_database_uri(self) -> str:
        if self.DATABASE_URL:
            return self.DATABASE_URL
        return (
            f"postgresql+psycopg2://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


settings = Settings()

