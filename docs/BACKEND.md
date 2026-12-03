# TÀI LIỆU KIẾN TRÚC, CẤU TRÚC & LOGIC BACKEND (CVIEW API)

## 1. Tổng quan

Backend của dự án **CView** được xây dựng bằng **Python / FastAPI** theo kiến trúc phân tầng (**Layered Architecture**), tách biệt rõ ràng giữa định tuyến API (`routers`), kiểm tra dữ liệu (`schemas`), xử lý nghiệp vụ (`services`), ghi nhận log (`middlewares`) và ánh xạ cơ sở dữ liệu PostgreSQL (`models`).

- **Framework chính:** FastAPI `>=0.115.0` + Uvicorn `>=0.30.6` ([`backend/requirements.txt`](../backend/requirements.txt))
- **ORM & Database:** SQLAlchemy `>=2.0.35` + `psycopg2-binary` + Alembic (kết nối PostgreSQL 29 bảng từ [`database/01_init_schema.sql`](../database/01_init_schema.sql))
- **Bảo mật & Phân quyền:** `bcrypt==4.0.1`, `PyJWT>=2.9.0` (Access Token + Refresh Token) và RBAC 3 vai trò (`CANDIDATE`, `RECRUITER`, `ADMIN`)
- **Xử lý PDF & Tiện ích:** `pdfplumber`, `pydantic[email]`, `pydantic-settings`, `httpx`
- **Kiểm thử:** `pytest>=8.3.3` ([`backend/tests/`](../backend/tests))

---

## 2. Sơ đồ Cấu trúc Thư mục `backend/`

```text
backend/
├── .env.example                           # Mẫu biến môi trường (Database, JWT, CORS, Upload)
├── Dockerfile                             # Đóng gói container Backend
├── requirements.txt                       # Danh sách thư viện Python
│
├── app/
│   ├── __init__.py
│   ├── main.py                            # Khởi tạo FastAPI, gắn CORS, Logging Middleware & 7 Routers (/api/v1)
│   │
│   ├── core/                              # TẦNG CẤU HÌNH LÕI & BẢO MẬT
│   │   ├── config.py                      # Đọc biến môi trường từ .env (Settings)
│   │   ├── database.py                    # Khởi tạo SQLAlchemy engine, SessionLocal, Base, get_db()
│   │   ├── security.py                    # Hash/Verify mật khẩu (bcrypt), tạo/giải mã JWT
│   │   └── dependencies.py                # Xác thực JWT (bắt buộc / tùy chọn) & kiểm tra quyền RBAC (require_roles)
│   │
│   ├── middlewares/                       # TẦNG TRUNG GIAN (LOGGING & ERROR TRACKING)
│   │   ├── __init__.py                    # Export ActivityAndSystemErrorLoggingMiddleware
│   │   ├── logging_middleware.py          # Bắt mọi request/exception để ghi activity_logs & system_error_logs
│   │   └── logger_utils.py                # Suy luận action_type, target_entity, trích xuất IP/User-Agent/session_id
│   │
│   ├── models/                            # TẦNG DỮ LIỆU (SQLALCHEMY ORM MODELS)
│   │   ├── system.py                      # Bảng hệ thống: accounts, roles, permissions, sessions, auth_logs, activity_logs, system_error_logs...
│   │   └── business.py                    # Bảng nghiệp vụ: candidates, recruiters, companies, job_posts, skills, domains, notifications...
│   │
│   ├── schemas/                           # TẦNG KIỂM TRA DỮ LIỆU PYDANTIC (REQUEST / RESPONSE)
│   │   ├── auth.py                        # Đăng ký/Đăng nhập Ứng viên & NTD, TokenResponse, CurrentAccountResponse
│   │   ├── candidate.py                   # Hồ sơ Ứng viên (GET/PUT)
│   │   ├── recruiter.py                   # Hồ sơ Nhà tuyển dụng & Công ty (GET/PUT)
│   │   ├── jobs.py                        # Tìm kiếm Job, Đăng tin, Kiểm duyệt, Catalogs (skills/certificates/domains)
│   │   └── notifications.py               # Danh sách thông báo, đếm chưa đọc, đánh dấu đã đọc, tạo thông báo
│   │
│   ├── routers/                           # TẦNG ĐỊNH TUYẾN API (PREFIX /api/v1)
│   │   ├── auth.py                        # /api/v1/auth/*
│   │   ├── candidate.py                   # /api/v1/candidate/*
│   │   ├── recruiter.py                   # /api/v1/recruiter/*
│   │   ├── jobs.py                        # /api/v1/jobs/*
│   │   ├── notifications.py               # /api/v1/notifications/*
│   │   ├── resumes.py                     # /api/v1/resumes/* (hiện ở mức endpoint khung/demo)
│   │   └── statistics.py                  # /api/v1/statistics/* (hiện trả khung summary rỗng)
│   │
│   ├── services/                          # TẦNG XỬ LÝ NGHIỆP VỤ (BUSINESS LOGIC)
│   │   ├── auth_service.py                # Đăng ký, đăng nhập, quản lý sessions, refresh token, logout, auth_logs
│   │   ├── candidate_service.py           # Đọc/cập nhật thông tin ứng viên
│   │   ├── recruiter_service.py           # Đọc/cập nhật thông tin nhà tuyển dụng & công ty
│   │   ├── job_service.py                 # Tìm kiếm, lọc, đăng tin, lưu việc, ứng tuyển, kiểm duyệt JD
│   │   ├── notification_service.py        # Quản lý thông báo & tự động gửi thông báo khi có Job mới được duyệt
│   │   ├── pdf_parser.py                  # Đọc file PDF CV và bóc tách kỹ năng
│   │   └── matching_engine.py             # Thuật toán đối chiếu/chấm điểm CV - Job
│   │
│   └── utils/                             # Hàm tiện ích dùng chung
│
├── uploads/
│   └── resumes/                           # Lưu file CV PDF tải lên
│
└── tests/                                 # BỘ KIỂM THỬ PYTEST
    ├── conftest.py
    ├── test_candidate_profile.py
    ├── test_recruiter_profile.py
    ├── test_job_posting.py
    ├── test_job_search.py
    ├── test_job_moderation.py
    ├── test_notifications.py
    ├── test_logging_middleware.py
    └── test_logging_utils.py
```

---

## 3. Luồng Xử lý một Request trong Backend

```mermaid
flowchart LR
    FE["Frontend React / Client"] --> MAIN["app/main.py<br>(CORSMiddleware)"]
    MAIN --> MW["ActivityAndSystemErrorLoggingMiddleware<br>(Trích xuất session_id, bắt lỗi 5xx)"]
    MW --> ROUTER["app/routers/<br>(Định tuyến /api/v1/*)"]
    ROUTER --> DEP["app/core/dependencies.py<br>(JWT & RBAC: require_roles)"]
    ROUTER --> SCHEMA["app/schemas/<br>(Validate Pydantic)"]
    DEP --> SERVICE["app/services/<br>(Business Logic & Transaction)"]
    SCHEMA --> SERVICE
    SERVICE --> MODEL["app/models/ + database.py<br>(SQLAlchemy ORM)"]
    MODEL --> DB[("PostgreSQL (cview_db)<br>29 Bảng dữ liệu")]
```

1. **Khởi tạo & CORS ([`app/main.py`](../backend/app/main.py)):** Cho phép danh sách origin trong `CORS_ORIGINS`, gắn `ActivityAndSystemErrorLoggingMiddleware` và 7 router dưới prefix `settings.API_V1_PREFIX` (`/api/v1`). Ngoài ra có `GET /` và `GET /health`.
2. **Middleware Logging ([`app/middlewares/logging_middleware.py`](../backend/app/middlewares/logging_middleware.py)):**
   - Tự động lấy `session_id` từ `request.state`, header `x-session-id` hoặc giải mã Bearer JWT.
   - Ghi hành vi hợp lệ vào bảng `activity_logs` (loại trừ các đường dẫn không cần log như `/health`, `/docs`...).
   - Nếu xảy ra exception chưa bắt hoặc HTTP `5xx`, tự động ghi chi tiết stacktrace vào `system_error_logs` và trả JSON lỗi chuẩn.
3. **Xác thực & RBAC ([`app/core/dependencies.py`](../backend/app/core/dependencies.py)):**
   - `get_current_token_payload`: Giải mã Bearer JWT, trả `401` nếu thiếu token, hết hạn hoặc sai chữ ký.
   - `get_optional_token_payload`: Giải mã JWT nếu có (dùng cho API công khai có cá nhân hóa như xem/tìm việc).
   - `require_roles(*allowed_roles)`: Kiểm tra `payload["roles"]` có thuộc `CANDIDATE`, `RECRUITER` hoặc `ADMIN`, nếu không trả `403`.

---

## 4. Chi tiết Logic từng Module / Router

### 4.1. Authentication & RBAC (`/api/v1/auth` — `routers/auth.py`, `services/auth_service.py`)
- `POST /auth/candidate/register`: Tạo tài khoản ứng viên mới, gán role `CANDIDATE` và tạo bản ghi hồ sơ ứng viên.
- `POST /auth/recruiter/register`: Tạo tài khoản nhà tuyển dụng kèm thông tin doanh nghiệp (`company_name`, `tax_code`, `industry`, địa chỉ...), gán role `RECRUITER`.
- `POST /auth/candidate/login`, `POST /auth/recruiter/login`, `POST /auth/admin/login`: Kiểm tra mật khẩu bằng `bcrypt`, xác nhận đúng vai trò cổng đăng nhập, tạo phiên mới trong bảng `sessions`, ghi `auth_logs` và cấp cặp `access_token` + `refresh_token`.
- `GET /auth/me`: Trả thông tin tài khoản hiện tại (`CurrentAccountResponse`) kèm danh sách `roles`.
- `POST /auth/refresh` & `POST /auth/logout`: Làm mới token hoặc thu hồi phiên đăng nhập.

### 4.2. Hồ sơ Ứng viên & Nhà tuyển dụng (`/api/v1/candidate`, `/api/v1/recruiter`)
- **Ứng viên (`routers/candidate.py`, `services/candidate_service.py`):**
  - `GET /candidate/...` & `PUT /candidate/...`: Xem và cập nhật thông tin hồ sơ ứng viên (chỉ cho phép `CANDIDATE`).
- **Nhà tuyển dụng (`routers/recruiter.py`, `services/recruiter_service.py`):**
  - `GET /recruiter/...` & `PUT /recruiter/...`: Xem và cập nhật hồ sơ nhà tuyển dụng & thông tin công ty (chỉ cho phép `RECRUITER`).

### 4.3. Tuyển dụng, Tìm việc & Kiểm duyệt (`/api/v1/jobs` — `routers/jobs.py`, `services/job_service.py`)
- **Danh mục dùng chung (Công khai):**
  - `GET /jobs/catalogs/skills`
  - `GET /jobs/catalogs/certificates`
  - `GET /jobs/catalogs/domains`
- **Tìm kiếm & Xem chi tiết:**
  - `GET /jobs/search`: Lọc theo `keyword`, `city`, `domain_id`, `job_type`, `workplace_type`, `salary_min`, phân trang `page`/`limit`; hỗ trợ lưu lịch sử tìm kiếm khi có người dùng đăng nhập.
  - `GET /jobs/{job_id}`: Xem chi tiết tin tuyển dụng (kèm kỹ năng, chứng chỉ, ngành nghề, địa điểm).
- **Nghiệp vụ Nhà tuyển dụng (`RECRUITER`):**
  - `GET /jobs/my-jobs`: Lấy danh sách tin đã đăng của nhà tuyển dụng hiện tại, lọc theo `approval_status` (`PENDING`, `APPROVED`, `REJECTED`).
  - `POST /jobs`: Tạo tin tuyển dụng mới (mặc định trạng thái `PENDING` chờ Admin duyệt).
- **Nghiệp vụ Ứng viên (`CANDIDATE`):**
  - `POST /jobs/{job_id}/save`: Lưu / bỏ lưu tin tuyển dụng.
  - `POST /jobs/{job_id}/apply`: Nộp đơn ứng tuyển vào tin tuyển dụng.
- **Nghiệp vụ Kiểm duyệt (`ADMIN`):**
  - `GET /jobs/moderation/pending`: Lấy danh sách tin đang chờ duyệt.
  - `PATCH /jobs/{job_id}/moderation`: Duyệt (`APPROVED`) hoặc từ chối (`REJECTED` kèm lý do). Khi tin được duyệt, kích hoạt luồng quét/gửi thông báo việc làm mới phù hợp.

### 4.4. Thông báo (`/api/v1/notifications` — `routers/notifications.py`, `services/notification_service.py`)
- `GET /notifications`: Lấy danh sách thông báo của tài khoản hiện tại.
- `GET /notifications/unread-count`: Đếm số thông báo chưa đọc.
- `PATCH /notifications/read-all` & `PATCH /notifications/{notification_id}/read`: Đánh dấu đã đọc tất cả hoặc từng thông báo.
- `DELETE /notifications/{notification_id}`: Xóa thông báo.
- `POST /notifications/other` & `POST /notifications/job`: Tạo thông báo hệ thống hoặc thông báo việc làm mới.

### 4.5. Phân tích CV & Thống kê (`/api/v1/resumes`, `/api/v1/statistics`)
- `POST /resumes/upload` & `POST /resumes/analyze` (`routers/resumes.py`): Hiện là endpoint khung/demo trả về mã mẫu (`res-demo-001`, `anl-demo-001`), đang chờ nối hoàn chỉnh với `pdf_parser.py` và `matching_engine.py`.
- `GET /statistics/candidate`, `/statistics/recruiter`, `/statistics/admin` (`routers/statistics.py`): Hiện là endpoint khung trả về `{"summary": {}}`.

---

## 5. Hướng dẫn Chạy & Kiểm tra Backend

### 5.1. Chạy bằng Docker (Khuyến nghị — chạy kèm PostgreSQL)
```bash
docker compose -f docker-compose.dev.yml up --build -d
```
- Backend API: `http://localhost:8000`
- Swagger UI: `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/health`

### 5.2. Chạy trực tiếp ở Local (Python venv)
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

### 5.3. Kiểm tra Code & Logic Backend
- **Kiểm tra cú pháp Python toàn bộ `backend/app`:**
  ```bash
  python3 -m compileall backend/app
  ```
- **Chạy toàn bộ bộ test `pytest`:**
  ```bash
  pytest backend/tests -v
  ```
- **Kiểm tra API End-to-End bằng Postman Collection:**
  ```bash
  npx newman run postman/CView_Auth_RBAC_Session.postman_collection.json -e postman/CView_Local_Environment.postman_environment.json
  ```
