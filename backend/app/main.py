from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.middlewares import ActivityAndSystemErrorLoggingMiddleware, RateLimitMiddleware
from app.routers import auth, candidate, chatbot, jobs, notifications, recruiter, resumes, statistics, pdfs
from app.services.matching_engine import get_matching_engine
from app.services.storage_service import ensure_bucket_exists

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


_FIELD_LABELS_VI = {
    "identifier": "Email hoặc tên đăng nhập",
    "email": "Email",
    "work_email": "Email công việc",
    "username": "Tên đăng nhập",
    "password": "Mật khẩu",
    "full_name": "Họ và tên",
    "phone": "Số điện thoại",
    "phone_number": "Số điện thoại",
    "title": "Tiêu đề",
    "position": "Vị trí",
    "message": "Nội dung",
    "content": "Nội dung",
    "company_name": "Tên công ty",
    "tax_code": "Mã số thuế",
    "deadline": "Hạn nộp",
    "reason": "Lý do",
    "file": "Tệp tải lên",
}


def _format_single_validation_error(err: dict) -> str:
    """Chuyển một lỗi Pydantic 422 sang thông báo tiếng Việt thân thiện, không lộ dữ liệu thô."""
    loc = [str(part) for part in err.get("loc", []) if part not in ("body", "query", "path")]
    field_key = loc[-1] if loc else ""
    field_label = _FIELD_LABELS_VI.get(field_key, "Thông tin")
    err_type = err.get("type", "")
    ctx = err.get("ctx") or {}

    if err_type == "missing":
        return f"Vui lòng nhập {field_label.lower()}."
    if err_type == "string_too_short":
        min_len = ctx.get("min_length")
        if min_len:
            return f"{field_label} phải có ít nhất {min_len} ký tự."
        return f"{field_label} quá ngắn."
    if err_type == "string_too_long":
        max_len = ctx.get("max_length")
        if max_len:
            return f"{field_label} không được vượt quá {max_len} ký tự."
        return f"{field_label} vượt quá độ dài cho phép."
    if err_type in ("value_error", "string_pattern_mismatch"):
        if field_key == "username":
            return "Tên đăng nhập phải từ 6–50 ký tự, chỉ gồm chữ cái, số và dấu gạch dưới (_)."
        if field_key == "password":
            return "Mật khẩu phải bao gồm chữ in hoa, chữ in thường, số và ký tự đặc biệt."
        return f"{field_label} không đúng định dạng yêu cầu."
    if err_type in ("int_parsing", "float_parsing", "uuid_parsing"):
        return f"{field_label} không đúng định dạng hợp lệ."
    if err_type in ("greater_than_equal", "greater_than"):
        return f"{field_label} có giá trị nhỏ hơn mức cho phép."
    if err_type in ("less_than_equal", "less_than"):
        return f"{field_label} có giá trị lớn hơn mức cho phép."

    return f"{field_label} không hợp lệ. Vui lòng kiểm tra lại."


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError):
    """Chuẩn hóa lỗi 422 về thông báo tiếng Việt, tránh trả về input nhạy cảm và log kỹ thuật."""
    sanitized_errors = [
        {
            "loc": list(err.get("loc", ())),
            "msg": _format_single_validation_error(err),
        }
        for err in exc.errors()
    ]
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={"detail": sanitized_errors},
    )


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """Bổ sung HTTP security headers chống XSS, clickjacking, MIME sniffing (OWASP / CHECK_LIST.md)."""
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
    if request.url.path not in ("/docs", "/redoc", "/openapi.json"):
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: blob:; font-src 'self' data:; connect-src 'self'; "
            "object-src 'none'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'",
        )
    return response

app.add_middleware(ActivityAndSystemErrorLoggingMiddleware)
app.add_middleware(RateLimitMiddleware)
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
app.include_router(pdfs.router, prefix=settings.API_V1_PREFIX)
app.include_router(chatbot.router, prefix=settings.API_V1_PREFIX)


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

