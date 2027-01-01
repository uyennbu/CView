from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.middlewares import ActivityAndSystemErrorLoggingMiddleware
from app.routers import auth, candidate, jobs, notifications, recruiter, resumes, statistics, pdfs
from app.services.matching_engine import get_matching_engine
from app.services.storage import ensure_bucket_exists

@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Khởi tạo singleton SkillKnowledgeGraphEngine 1 lần khi app start và kiểm tra cấu hình bảo mật."""
    if settings.APP_ENV == "production":
        if settings.SECRET_KEY == "change-this-secret-key-in-production" or len(settings.SECRET_KEY) < 32:
            raise RuntimeError("SECRET_KEY không an toàn cho môi trường production.")
        if settings.DEBUG:
            logging.getLogger(__name__).warning("DEBUG đang bật trong môi trường production.")
    if settings.APP_ENV != "testing":
        get_matching_engine()
        try:
            ensure_bucket_exists()
        except Exception as exc:
            logging.getLogger(__name__).warning("MinIO chưa sẵn sàng khi startup: %s", exc)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description="CView - Doanh nghiệp nào cần bạn",
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None if settings.APP_ENV == "production" else "/docs",
    redoc_url=None if settings.APP_ENV == "production" else "/redoc",
    openapi_url=None if settings.APP_ENV == "production" else "/openapi.json",
    
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """Bổ sung HTTP security headers chống clickjacking, MIME sniffing (OWASP / CHECK_LIST.md)."""
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
    return response

app.add_middleware(ActivityAndSystemErrorLoggingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix=settings.API_V1_PREFIX)
app.include_router(candidate.router, prefix=settings.API_V1_PREFIX)
app.include_router(recruiter.router, prefix=settings.API_V1_PREFIX)
app.include_router(jobs.router, prefix=settings.API_V1_PREFIX)
app.include_router(resumes.router, prefix=settings.API_V1_PREFIX)
app.include_router(notifications.router, prefix=settings.API_V1_PREFIX)
app.include_router(statistics.router, prefix=settings.API_V1_PREFIX)
# 3. Gắn router cùng prefix API v1
app.include_router(pdfs.router, prefix=settings.API_V1_PREFIX)


@app.get("/", tags=["Root"])
def root():
    """Root page"""
    return {
        "message": "status ok",
    }


@app.get("/health", tags=["Health Check"])
def health_check():
    """Kiểm tra trạng thái hoạt động của Backend trên VM2."""
    return {"status": "ok", "service": settings.APP_NAME, "environment": settings.APP_ENV}

