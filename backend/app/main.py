from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.middlewares import ActivityAndSystemErrorLoggingMiddleware
from app.routers import auth, candidate, jobs, notifications, recruiter, resumes, statistics
from app.services.matching_engine import get_matching_engine


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Khởi tạo singleton SkillKnowledgeGraphEngine 1 lần khi app start."""
    if settings.APP_ENV != "testing":
        get_matching_engine()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description="CView - Doanh nghiệp nào cần bạn",
    version="1.0.0",
    lifespan=lifespan,
)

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

