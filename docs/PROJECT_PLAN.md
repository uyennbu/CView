# Kế Hoạch Triển Khai Đồ Án CView (8 Tuần - Mô Hình Scrum)

**Đề tài:** CView - Doanh nghiệp nào cần bạn?  
**Công nghệ:** PostgreSQL, Python/FastAPI, React, Git/GitHub, Docker (Kiến trúc 3 VMs)  
**Nhóm nhân sự (4 thành viên):**
1. **Nguyễn Bích Uyên (Thành viên 1):** Trưởng nhóm (Scrum Master / Product Owner); Backend chính; Tích hợp và phát hành (Release/Integration Owner).
2. **Lê Thị Hoài Thương (Thành viên 2):** Chuyên trách Cơ sở dữ liệu (Database Architect), Backend, Nghiệp vụ dữ liệu.
3. **Trần Tiến Đạt (Thành viên 3):** Frontend Người dùng (Ứng viên & Nhà tuyển dụng); Thiết kế giao diện (UI/UX).
4. **Nguyễn Thị Thu Uyên (Thành viên 4):** Frontend Quản trị & Thống kê; Kiểm thử (QA/Testing); Đầu mối triển khai hạ tầng (DevOps - 3 VMs).

---

## 📌 Ghi chú
- **Yêu cầu**
  - Yêu cầu cho project xem ở `docs/REQUIREMENT.md`
- **Tài liệu**
  - Cấu trúc database: `docs/DESIGN.md`
  - Cấu trúc backend: ``docs/BACKEND.md``
- **Quản lý Mã nguồn:** Đã khởi tạo Repository chung, cấu hình nhánh `main`, `develop`, và quy tắc làm việc (`Issue -> Branch feature/* -> Commit -> Pull Request -> Review chéo -> Merge`).
  - Phân công review: Bích Uyên - Hoài Thương, Thu Uyên - Tiến Đạt
---

## 📅 Kế Hoạch Chi Tiết Theo Từng Sprint (8 Tuần)

> **Lưu ý về tính năng cộng điểm (Chatbot):** Cuối **Tuần 6 (Sprint 6 Review)** là cột mốc đánh giá tiến độ (Decision Gate). Nếu toàn bộ nghiệp vụ cốt lõi, 5 phần trong `docs/DESIGN.md` và hạ tầng 3 VMs đã ổn thỏa, nhóm sẽ kích hoạt **Phương án A (Triển khai Chatbot AI tư vấn CV & gợi ý việc làm)** ở Tuần 7. Nếu cần thêm thời gian củng cố hệ thống lõi, nhóm theo **Phương án B (Tối ưu hóa & Kiểm thử chuyên sâu)**.

---

### 🏃 Sprint 1 (Tuần 1): Khởi tạo CSDL 29 Bảng, Kiến trúc Backend Auth/RBAC, Dựng Homepage & Quy trình Kiểm thử

#### 🎯 1. Mục tiêu của sprint
* Chuyển hóa 29 bảng từ `docs/DESIGN.md` thành DDL SQL thực tế có đầy đủ ràng buộc toàn vẹn.
* Xây dựng hệ thống Backend Auth & Granular RBAC tách biệt 2 cổng (Ứng viên & Nhà tuyển dụng/Admin), cơ chế xoay vòng Refresh Token trên bảng `sessions` và ghi nhận `auth_logs`.
* Dựng chuẩn Navigation Bar & Homepage bám sát bản thiết kế Canva; khởi tạo môi trường kiểm thử Postman và hạ tầng Docker local.
* **Sự kiện Scrum:**
  * *Sprint Planning:* Tạo GitHub Issues tuần 1 theo 29 bảng & luồng UI Navbar.
  * *Daily Standup:* Đồng bộ kiểu dữ liệu PK/FK và API Auth cho 2 cổng đăng nhập (Candidate vs Recruiter).
  * *Sprint Review & Retro:* Nghiệm thu 29 bảng trên PostgreSQL, API Auth và giao diện Navbar + Homepage + luồng Auth.

#### 👥 2. Phân công chi tiết
| Thành viên 1: Nguyễn Bích Uyên<br>*(Leader / Backend Chính / Integration)* | Thành viên 2: Lê Thị Hoài Thương<br>*(CSDL / Backend / Nghiệp vụ dữ liệu)* | Thành viên 3: Trần Tiến Đạt<br>*(Frontend Người dùng / Thiết kế UI)* | Thành viên 4: Nguyễn Thị Thu Uyên<br>*(Frontend Admin & Thống kê / QA / Hạ tầng 3 VMs)* |
| :--- | :--- | :--- | :--- |
| - Thiết lập GitHub Project Board (Scrum), tạo Issue Template, PR Template và giao Issue Tuần 1 cho 4 thành viên.<br>- Khởi tạo kiến trúc thư mục `backend/` (FastAPI: `core`, `models`, `schemas`, `routers`, `services`, `middlewares`).<br>- Xây dựng hệ thống **Auth & Granular RBAC** khớp với 7 bảng hệ thống đầu tiên trong `DESIGN.md` và phục vụ đúng 2 luồng đăng nhập trên UI:<br>  - API Đăng ký/Đăng nhập cho **Ứng viên** (`role_name = 'CANDIDATE'`) từ nút *Đăng nhập / Đăng ký* trên Navbar.<br>  - API Đăng ký/Đăng nhập dành riêng cho **Nhà tuyển dụng** (`role_name = 'RECRUITER'`, khởi tạo kèm thông tin `companies` & `recruiter_profiles`) từ nút *Tuyển dụng* trên Navbar, và cổng đăng nhập cho **Admin** (`'ADMIN'`).<br>  - Quản lý phiên đăng nhập & Refresh Token (SHA-256) trên bảng `sessions` (`is_revoked`, `expires_at`, `ip_address`, `user_agent`) và tự động ghi bảng `auth_logs`. | - Rà soát và chuẩn hóa các chi tiết kỹ thuật trong Mục 1 `docs/DESIGN.md` khi viết script DDL `database/01_init_schema.sql` cho **29 bảng**:<br>  - Chuẩn hóa các khóa chính kiểu `INTEGER`/`BIGINT` (ở các bảng `roles`, `permissions`, `domains`, `skills`, `certificates`, `auth_logs`, `activity_logs`, `system_error_logs`, `matched_results`, `search_history`, `job_notifications`, `other_notifications`) từ ghi chú `gen_random_uuid()` sang `GENERATED ALWAYS AS IDENTITY` / `SERIAL` / `BIGSERIAL` chuẩn PostgreSQL.<br>  - Thống nhất kiểu dữ liệu trường vị trí công việc (`position VARCHAR(100)` hoặc bảng `positions`) giữa bảng `job_posts` và `cv_analyses`.<br>- Hiện thực hóa toàn bộ ràng buộc `PRIMARY KEY`, `FOREIGN KEY` (`ON DELETE CASCADE / RESTRICT / SET NULL`), `UNIQUE`, `CHECK` (regex email/SĐT/mã số thuế, tuổi $\ge 16$, lương `salary_max >= salary_min`, điểm `0.00 - 100.00`, file $\le 10\text{MB}$).<br>- Cấu hình công cụ quản lý phiên bản schema (**Alembic** / SQL migrations). | - Xây dựng bộ UI Kit / Design System trên React (TailwindCSS) bám sát bản thiết kế **Canva Homepage** (bảng màu xanh CView `#1E5631`/`#4CAF50`, đỏ hồng `#FF4B6E`, đen `#1A241E`, bo góc pill button).<br>- Code hoàn thiện **Navigation Bar** chuẩn theo đúng thiết kế:<br>  - Menu trái/giữa: Logo `CVIEW` + **Trang chủ** + **Phân tích CV** + **Tìm việc** (có gạch chân xanh lá ở tab đang active).<br>  - Cụm phải (khi chưa login): Nút `Đăng nhập` (viền), nút `Đăng ký` (đỏ hồng), nút `Tuyển dụng` (đen).<br>  - Cụm phải (khi Ứng viên đã login): Hiển thị **Hình/Icon Account** để bấm vào trang quản lý tài khoản ứng viên.<br>- Code hoàn thiện trang **Trang chủ (Homepage)** giới thiệu toàn bộ dự án (Hero banner linh vật tắc kè hoa, nút CTA *"BẮT ĐẦU PHÂN TÍCH CV $\rightarrow$"* điều hướng sang `/cv-analysis`, các section giới thiệu *Chấm điểm - Góp ý - Đề xuất việc làm*).<br>- Code giao diện **Đăng nhập / Đăng ký Ứng viên** và trang **Đăng nhập / Đăng ký Nhà tuyển dụng** (mở ra khi bấm nút `Tuyển dụng`). | - Thiết kế wireframe cho **Admin Portal** (Quản lý người dùng, Kiểm duyệt bài đăng, Thống kê hệ thống) và khung giao diện **Theo dõi thống kê** trong UI Nhà tuyển dụng.<br>- Viết `Dockerfile` và `docker-compose.dev.yml` dựng môi trường local gồm 3 containers: `cview-frontend`, `cview-backend`, `cview-postgres`.<br>- Khởi tạo kế hoạch kiểm thử (**Master Test Plan**) và bộ Postman Collection kiểm thử luồng Auth/Session cho cả 3 vai trò (`CANDIDATE`, `RECRUITER`, `ADMIN`).<br>- Thiết lập môi trường **03 Máy ảo (VM1: Frontend, VM2: Backend, VM3: DB + Storage)** và cấu hình kết nối mạng nội bộ giữa 3 VMs. |

#### ✅ 3. Kết quả đạt được
- [x] Khởi tạo kiến trúc thư mục chuẩn `backend/` (FastAPI: `core`, `models`, `schemas`, `routers`, `services`, `middlewares`).
- [x] Hoàn thiện hệ thống Auth & Granular RBAC (`auth_service.py`, `routers/auth.py`) với đầy đủ logic cho Ứng viên, Nhà tuyển dụng và Admin.
- [x] Quản lý phiên làm việc bảng `sessions` (băm SHA-256 token, kiểm tra hết hạn, xoay vòng Refresh Token) và ghi nhật ký tự động vào `auth_logs`.
- [x] Hoàn thành DDL script `database/01_init_schema.sql` khởi tạo đủ **29 bảng CSDL** với **87 ràng buộc toàn vẹn** (`PK`, `FK`, `CHECK`, `UNIQUE`, `ON DELETE CASCADE / RESTRICT / SET NULL`).
- [x] Viết 4 script nạp dữ liệu mẫu mini trong `database/demomini/` phục vụ kiểm thử cục bộ.
- [x] Dựng hoàn thiện giao diện Trang chủ (`Homepage`) bằng React + TailwindCSS theo bản Canva (Hero Section, linh vật tắc kè hoa, các trụ cột tính năng).
- [x] Dựng Navigation Bar chuẩn có nhận diện phiên đăng nhập: hiển thị Avatar + Tên thật từ CSDL khi đã login, nút Đăng xuất hoạt động thật.
- [x] Xây dựng khung giao diện Đăng nhập / Đăng ký cho Ứng viên (`/login`, `/register`) và Nhà tuyển dụng (`/recruiter/login`, `/recruiter/register`) kết nối trực tiếp với Backend API và PostgreSQL.
- [x] Cấu hình điều hướng React Router DOM (`/`, `/cv-analysis`, `/jobs`, `/login`, `/register`, `/recruiter/login`, `/recruiter/register`, `/recruiter/dashboard`, `/candidate/account`).
- [x] Hoàn thiện tài liệu Kế hoạch kiểm thử tổng thể (`docs/TEST_PLAN.md`) và Thiết kế giao diện quản trị (`docs/WIREFRAMES.md`).
- [x] Xây dựng bộ kịch bản kiểm thử tự động Postman/Newman gồm 18 requests và 34 assertions (`postman/CView_Auth_RBAC_Session.postman_collection.json`).
- [x] Cấu hình Docker Compose môi trường dev (`docker-compose.dev.yml`) cho PostgreSQL và FastAPI Backend.
- [ ] Cấu hình công cụ quản lý phiên bản CSDL Alembic (chuyển sang Sprint 3).
- [x] Ghép nối container `cview-frontend` vào `docker-compose.dev.yml` và hoàn thiện mạng nội bộ 3 VMs (hoàn thành ở Sprint 2).

#### 📝 4. Review
- Cần check lại cách handle lỗi và báo lại với người dùng (phần login/ register)

---

### 🏃 Sprint 2 (Tuần 2): Tập Trung 2 Nhiệm Vụ Chính: Trang Tìm Việc & Đăng Bài Tuyển Dụng

#### 🎯 1. Mục tiêu của sprint
* **Tập trung vào 02 nghiệp vụ cốt lõi:**
  1. **Nghiệp vụ Tìm việc (`/jobs`):** Hoàn thiện trải nghiệm tìm kiếm, bộ lọc đa tiêu chí trên CSDL PostgreSQL và giao diện Job Cards.
  2. **Nghiệp vụ Đăng bài tuyển dụng & Kiểm duyệt:** Xây dựng luồng tạo tin tuyển dụng từ Nhà tuyển dụng và màn hình kiểm duyệt tin của Admin.
* Sinh 2 bộ dữ liệu: Bộ dữ liệu Demo nghiệp vụ và Bộ dữ liệu Lớn ($\ge 100.000$ dòng ở `matched_results` và `activity_logs`).
* Trau chuốt lại giao diện Homepage cho đẹp mắt, cấu hình Responsive co giãn tự động phù hợp với mọi kích thước màn hình (đặc biệt tối ưu trên điện thoại / mobile).
* Bổ sung container Frontend vào Docker Compose (`docker-compose.dev.yml`).
* **Sự kiện Scrum:**
  * *Sprint Planning:* Giao Issue cho trang Tìm việc, UI Đăng bài của Nhà tuyển dụng & Script Seed Data.
  * *Daily Standup:* Thống nhất format dữ liệu API tìm việc và quy chuẩn duyệt tin (`PENDING` $\rightarrow$ `APPROVED` / `REJECTED`).
  * *Sprint Review:* Demo bấm nút *Tuyển dụng* $\rightarrow$ Đăng nhập NTD $\rightarrow$ Đăng bài mới $\rightarrow$ Admin duyệt bài $\rightarrow$ Ứng viên vào tab *Tìm việc* tìm kiếm theo từ khóa; Chạy kiểm thử tự động Postman/Newman cho các API mới của Sprint 2.

#### 👥 2. Phân công chi tiết
| Thành viên 1: Nguyễn Bích Uyên<br>*(Leader / Backend Chính / Integration)* | Thành viên 2: Lê Thị Hoài Thương<br>*(CSDL / Backend / Nghiệp vụ dữ liệu)* | Thành viên 3: Trần Tiến Đạt<br>*(Frontend Người dùng / Thiết kế UI)* | Thành viên 4: Nguyễn Thị Thu Uyên<br>*(Frontend Admin & Thống kê / QA / Hạ tầng 3 VMs)* |
| :--- | :--- | :--- | :--- |
| - Xây dựng Middleware ghi nhận tự động hành vi người dùng vào bảng `activity_logs` (`action_type`, `target_entity`, `target_id`, `details JSONB` gắn với `sessions_id`) và ghi lỗi vào `system_error_logs`.<br>- Xây dựng API cho trang **Account Ứng viên** (`GET/PUT /candidate/profile` cập nhật `candidate_profiles`, `addresses`) và **Hồ sơ Nhà tuyển dụng** (`companies`, `recruiter_profiles`).<br>- Xây dựng API cho phân hệ **Đăng bài của Nhà tuyển dụng (`job_posts`)**: Tạo bài tuyển dụng mới, gắn kỹ năng (`job_skills`: `'MANDATORY'`/`'PREFERRED'`), chứng chỉ (`job_certificates`), lĩnh vực (`job_domains`), xem danh sách bài đã đăng và trạng thái duyệt (`'PENDING'`, `'APPROVED'`, `'REJECTED'`).<br>- Xây dựng API **Kiểm duyệt và Đăng tuyển** cho Admin: Duyệt hoặc từ chối bài đăng (`approval_status`, `approved_by`, `approved_at`, `rejection_reason`) và gửi thông báo vào `other_notifications`. | - Viết script sinh dữ liệu tự động có thể tái tạo (`database/02_seed_data.py`) bám sát đúng quy mô trong `DESIGN.md`:<br>  1. **Bộ dữ liệu Demo gọn:** ~100 `accounts`, 20 `companies`, 60 `recruiter_profiles`, 50 `candidate_profiles`, 20 `domains`, 100 `skills`, 30 `certificates`, 50 `resumes`, 50 `job_posts`, 1.000 `matched_results`, 2.000 `activity_logs`.<br>  2. **Bộ dữ liệu Lớn (Đánh giá hiệu năng):**<br>     - **Các bảng $\ge 10.000$ bản ghi:** `accounts` (15k), `addresses` (15k), `candidate_profiles` (10k), `resumes` (10k), `resume_skills` (40k), `job_posts` (10k), `job_skills` (40k), `search_history` (30k), `job_notifications` (30k), `job_applications` (15k).<br>     - **02 bảng siêu lớn $\ge 100.000$ bản ghi:** `matched_results` (200.000 - 500.000 bản ghi) và `activity_logs` ($\ge 100.000$ bản ghi).<br>- Xây dựng API **Danh mục** (`domains`, `skills`, `certificates`) và API cho trang **Tìm việc theo từ khóa** (`GET /jobs/search` lọc theo `keyword`, `city`, `domain_id`, `job_type`, `workplace_type`, `salary_min`, phân trang) đồng thời tự động ghi vết vào bảng `search_history`.<br>- **Cấu hình Quản lý phiên bản CSDL (Alembic Database Migration) - Giải pháp quản lý & giảm thiểu rủi ro (Mitigation):**<br>  - Khởi tạo môi trường Alembic, cấu hình kết nối trực tiếp với các model SQLAlchemy trong `backend/app/models/`.<br>  - Tạo bản ghi migration đầu tiên (baseline migration cho 29 bảng) và thiết lập lệnh `alembic upgrade head` để đảm bảo việc nâng cấp schema trên các máy và VM3 đồng bộ, an toàn, không bị mất dữ liệu hay lỗi xung đột cấu trúc bảng khi phát triển song song. | - **Tập trung vào nghiệp vụ Tìm việc (`/jobs`):**<br>  - Thanh nhập từ khóa tìm kiếm công việc trực tiếp trên CSDL kèm bộ lọc nhanh (Địa điểm `city`, Lĩnh vực `domain`, Hình thức `FULL_TIME`/`PART_TIME`, `ON_SITE`/`REMOTE`, Mức lương).<br>  - Danh sách thẻ công việc (Job Cards), phân trang và Modal/Trang xem chi tiết JD, nút Lưu việc làm (`saved_jobs`).<br>- **Trau chuốt lại trang Homepage:**<br>  - Sửa lại giao diện Homepage cho đẹp mắt, căn chỉnh typography, hình ảnh linh vật tắc kè hoa.<br>  - **Tối ưu Responsive:** Thay đổi để xem được web trên cả điện thoại (tự động tinh chỉnh phù hợp kích thước cửa sổ màn hình Mobile / Tablet / Desktop).<br>- *(Nếu kịp tiến độ)*: Làm thêm giao diện trang **Account Ứng viên** (`/candidate/account`) để quản lý thông tin cá nhân và danh sách CV đã tải lên. | - **Bổ sung container cho Frontend vào Docker:** Thêm service `cview-frontend` vào `docker-compose.dev.yml` để hoàn thiện bộ 3 container local (`cview-frontend`, `cview-backend`, `cview-postgres`).<br>- **Tập trung vào nghiệp vụ Đăng bài tuyển dụng:**<br>  - **Phân hệ Nhà tuyển dụng:**<br>    - Giao diện cơ bản sau khi đăng nhập (chính là **Dashboard thống kê**: tạo khung template hiển thị các chỉ số tuyển dụng tổng quan).<br>    - Nút **"Đăng tuyển"** rõ ràng, trực quan.<br>    - Giao diện **Đăng bài tuyển dụng (Form)**: Nhập thông tin việc làm, gắn kỹ năng, chứng chỉ, ngành nghề, mức lương, địa điểm.<br>    - Bảng **Theo dõi trạng thái các bài đăng tuyển**: Danh sách tin đã đăng, ngày đăng, trạng thái (`Chờ duyệt - PENDING`, `Đã duyệt - APPROVED`, `Bị từ chối - REJECTED`).<br>  - **Phân hệ Admin:**<br>    - Giao diện cơ bản của Admin cho phép **Kiểm duyệt bài tuyển dụng** (duyệt sang `APPROVED` hoặc từ chối kèm lý do `REJECTED`).<br>    - Các phần thống kê, báo cáo khác của Admin chưa cần làm đến ở tuần này (chỉ cần tạo template khung hoặc để trống).<br>- Dựng **VM3 (DB + Storage)**: Triển khai PostgreSQL container với persistent volume, khởi tạo 29 bảng và nạp thử dữ liệu từ script của Thương.<br>- Viết bổ sung kịch bản kiểm thử Postman cho các API mới của Sprint 2: Luồng Đăng bài tuyển dụng (NTD), Kiểm duyệt bài đăng (Admin), và Tìm kiếm việc làm theo từ khóa/bộ lọc (Ứng viên). |

#### ✅ 3. Kết quả đạt được
- [x] Bổ sung container `cview-frontend` vào `docker-compose.dev.yml` và khởi chạy thành công bộ 3 containers local.
- [x] Script sinh dữ liệu tự động `database/02_seed_data.py` (Bộ Demo & Bộ Lớn $\ge 100.000$ dòng `matched_results`, `activity_logs`).
- [ ] Cấu hình môi trường Alembic Migration và tạo bản ghi migration baseline cho 29 bảng CSDL (chuyển sang Sprint 3).
- [x] API Danh mục (`domains`, `skills`, `certificates`) và API Tìm việc `GET /jobs/search` tự động ghi bảng `search_history`.
- [x] Giao diện hoàn chỉnh trang **Tìm việc** (`/jobs`): Thanh search, bộ lọc, thẻ Job Cards, phân trang, Modal xem chi tiết JD.
- [x] Tối ưu giao diện Homepage đẹp mắt và Responsive mượt mà trên cả điện thoại di động (Mobile) lẫn Desktop.
- [ ] Giao diện cơ bản Nhà tuyển dụng: Đã hoàn thiện Wireframe & Prototype trên Figma (`docs/figma_links.md`); phần code React chuyển sang Sprint 3 ghép nối API.
- [ ] Giao diện cơ bản Admin: Đã hoàn thiện Wireframe & Prototype duyệt tin trên Figma (`docs/figma_links.md`); phần code React chuyển sang Sprint 3 ghép nối API.
- [ ] Giao diện trang **Account Ứng viên** (`/candidate/account`) hiển thị thông tin cá nhân (chuyển sang Sprint 3).
- [x] Middleware tự động ghi vết `activity_logs` và bắt ngoại lệ ghi `system_error_logs`.
- [x] Triển khai VM3 (DB + Storage) trên hạ tầng máy ảo thực tế và bộ test Postman Sprint 2.

#### 📝 4. Review
- *Ghi chú / Lưu ý điều chỉnh:* 
  - Các nghiệp vụ cốt lõi Backend (API Đăng bài tuyển dụng, Kiểm duyệt bài đăng, Danh mục chuẩn hóa, Tìm kiếm việc làm, Middleware Log hoạt động/lỗi hệ thống), CSDL (Bộ seed data Demo & Big Benchmark data), Hạ tầng Docker Compose 3 containers, VM3 và Bộ kiểm thử Postman Sprint 2 đã hoàn thành đúng tiến độ.
  - Phân hệ Frontend trang Tìm việc (`/jobs`) và tối ưu Homepage Responsive đa thiết bị đã hoàn thành mượt mà.
  - Phân hệ Frontend cho Nhà tuyển dụng (Form đăng tin, Dashboard) và Admin (Kiểm duyệt tin) đã hoàn thành thiết kế & Prototype tương tác trên Figma (`docs/figma_links.md`), chuyển tiếp sang Sprint 3 để lập trình Component React kết nối trực tiếp với Backend API đã sẵn sàng.
  - Nhiệm vụ cấu hình Alembic Database Migration và trang `/candidate/account` chuyển sang thực hiện trong Sprint 3.

---

### ⏸️ Tạm nghỉ 1 tuần sau Sprint 2 & Thực trạng Sprint 3 (Tuần 3)

* **Ghi nhận tiến độ thực tế:** Sau khi hoàn thành Sprint 2, nhóm tạm dừng **1 tuần** và tiếp tục triển khai Sprint 3 với trọng tâm là Thông báo, UI Đăng tuyển, UI Phân tích CV (demo) và bước đầu dựng cổng Admin. Tuy nhiên, do thời gian gấp và khối lượng xử lý AI/Matching lớn nên Sprint 3 **chưa đạt hết toàn bộ yêu cầu đề ra**.
* **Hiện trạng đã đạt được sau Sprint 3:**
  - [x] Hệ thống API **Thông báo** (`GET/PATCH/POST/DELETE /api/v1/notifications`).
  - [x] Giao diện trang **Phân tích CV (`/cv-analysis`)** mức Demo UI (kèm nút toggle *Phân tích chi tiết* và modal *Xem chi tiết công việc*).
  - [x] Trang **Đăng bài tuyển dụng riêng (`/recruiter/post-job`)** tách riêng Kỹ năng & Chứng chỉ (tên + điểm), đồng bộ Navbar Nhà tuyển dụng & Dashboard (`/recruiter/dashboard`).
  - [x] Đăng nhập dùng chung (`/login` tự nhận diện Ứng viên / Admin) và khung **Admin Dashboard** (`/admin/dashboard`) duyệt/từ chối tin chờ duyệt.
  - [x] Cập nhật bộ tài liệu kỹ thuật (`docs/BACKEND.md`, `docs/FRONTEND.md`, `docs/DATABASE.md`, `docs/CHECK_LIST_DETAIL.md`).
* **Các phần chưa hoàn thành ở Sprint 3 (chuyển sang 4 tuần cuối):**
  - [ ] Backend xử lý **Phân tích CV PDF thật** (`POST /resumes/upload`, `POST /resumes/analyze`, `pdf_parser.py`, `matching_engine.py`) và kết nối vào UI Phân tích CV.
  - [ ] Backend API **Thống kê** (`GET /statistics/candidate`, `/recruiter`, `/admin`).
  - [ ] Trang **Account** đầy đủ cho Ứng viên (`/candidate/account`) và hồ sơ doanh nghiệp cho Nhà tuyển dụng.
  - [ ] Hoàn thiện giao diện **Admin Dashboard** đầy đủ (thống kê, xem chi tiết JD, quản lý).

---

## 🎯 Kế Hoạch 4 Tuần Cuối (Tăng Tốc Về Đích)

> **Mục tiêu tổng quát:** Hoàn thiện toàn bộ website cơ bản trong **Tuần 1**, tối ưu & kiểm thử bảo mật (Pentest) + nghiên cứu Chatbot trong **Tuần 2**, hoàn thiện Chatbot trong **Tuần 3**, và kiểm thử hiệu năng + chống DDoS + rà soát Checklist lần cuối trong **Tuần 4**.

---

### 🏃 Tuần 1 / 4 Tuần Cuối (Sprint 4): Hoàn Thiện Toàn Bộ Web Cơ Bản

#### 🎯 1. Mục tiêu của tuần
* Chốt toàn bộ các chức năng cốt lõi còn thiếu để website vận hành khép kín End-to-End cho cả 3 vai trò (`CANDIDATE`, `RECRUITER`, `ADMIN`).
* Kết nối đầy đủ Frontend với Backend API & PostgreSQL (không còn dữ liệu demo ở các luồng chính).

#### 👥 2. Phân công chi tiết
| Thành viên 1: Nguyễn Bích Uyên<br>*(Backend Phân tích CV)* | Thành viên 2: Lê Thị Hoài Thương<br>*(Backend Thống kê & CSDL)* | Thành viên 3: Trần Tiến Đạt<br>*(Frontend Account Ứng viên & NTD)* | Thành viên 4: Nguyễn Thị Thu Uyên<br>*(Frontend Admin Dashboard)* |
| :--- | :--- | :--- | :--- |
| - Hoàn thiện Backend cho luồng **Phân tích CV PDF** (`/api/v1/resumes/upload`, `/api/v1/resumes/analyze`).<br>- Hoàn thiện `pdf_parser.py` (kiểm tra magic bytes `%PDF-`, dung lượng $\\le 10\\text{MB}$, đổi tên file `UUID`, trích xuất `resume_skills`).<br>- Hoàn thiện `matching_engine.py` tính điểm so khớp (`overall_score`, `skill_score`, `experience_score`, `education_score`, `missing_skills`, `ai_feedback`) trong Transaction ACID có Rollback.<br>- Phối hợp nối API Phân tích CV thật vào `CVAnalysisPage.jsx`. | - Xây dựng hoàn chỉnh tầng truy vấn & API **Thống kê** (`backend/app/routers/statistics.py`):<br>  - `GET /api/v1/statistics/candidate`: Thống kê lịch sử phân tích CV, việc làm đã lưu/ứng tuyển, điểm matching trung bình.<br>  - `GET /api/v1/statistics/recruiter`: Thống kê hiệu quả tin đăng, trạng thái duyệt, lượt xem/ứng tuyển.<br>  - `GET /api/v1/statistics/admin`: Thống kê người dùng, tin tuyển dụng, lượt truy cập & log lỗi toàn hệ thống.<br>- Gắn phân quyền RBAC (`require_roles`) chặt chẽ cho từng endpoint thống kê. | - Hoàn thiện **Account Page cho Ứng viên** (`/candidate/account`):<br>  - Xem & cập nhật hồ sơ cá nhân (`GET/PUT /api/v1/candidate/...`).<br>  - Danh sách việc đã lưu, việc đã ứng tuyển và lịch sử phân tích CV.<br>  - Hiển thị biểu đồ/chỉ số thống kê cá nhân từ `/statistics/candidate`.<br>- Bổ sung phần **Account / Hồ sơ doanh nghiệp cho Nhà tuyển dụng**:<br>  - Xem & cập nhật thông tin công ty (`GET/PUT /api/v1/recruiter/...`) và số liệu thống kê từ `/statistics/recruiter`. | - Hoàn thiện **Frontend Admin Dashboard** (`/admin/dashboard`):<br>  - Hiển thị các thẻ & biểu đồ thống kê toàn hệ thống nối từ `GET /api/v1/statistics/admin`.<br>  - Nâng cấp bảng kiểm duyệt tin tuyển dụng: xem chi tiết đầy đủ nội dung JD (kỹ năng, chứng chỉ, mô tả, yêu cầu, quyền lợi) trước khi bấm Duyệt / Từ chối.<br>  - Bổ sung quản lý danh sách tài khoản / theo dõi log hệ thống cơ bản. |

#### ✅ 3. Tiêu chí hoàn thành Tuần 1
- [ ] Upload CV PDF thật $\\rightarrow$ trả về điểm chấm, điểm mạnh/yếu, lời khuyên & công việc phù hợp từ PostgreSQL.
- [ ] 3 API thống kê (`candidate`, `recruiter`, `admin`) hoạt động đúng phân quyền RBAC.
- [ ] Trang Account Ứng viên (`/candidate/account`) & hồ sơ Nhà tuyển dụng hoạt động đầy đủ.
- [ ] Admin Dashboard hiển thị đầy đủ thống kê và kiểm duyệt chi tiết JD.
- [ ] **Hoàn thành web cơ bản** (Core Feature Complete).

---

### 🏃 Tuần 2 / 4 Tuần Cuối (Sprint 5): Tối Ưu, Check Lỗi (Pentest) & Nghiên Cứu Chatbot

#### 🎯 1. Mục tiêu của tuần
* Rà soát, sửa toàn bộ lỗi phát sinh sau khi ghép nối các phân hệ ở Tuần 1.
* Kiểm thử bảo mật toàn hệ thống (Pentest) theo [`docs/CHECK_LIST.md`](./CHECK_LIST.md) & [`docs/CHECK_LIST_DETAIL.md`](./CHECK_LIST_DETAIL.md) (OWASP Top 10 2025).
* Nghiên cứu kiến trúc, prompt/context và thiết kế API cho **Chatbot AI CView**.

#### 👥 2. Phân công chi tiết
| Thành viên 1: Nguyễn Bích Uyên | Thành viên 2: Lê Thị Hoài Thương | Thành viên 3: Trần Tiến Đạt | Thành viên 4: Nguyễn Thị Thu Uyên |
| :--- | :--- | :--- | :--- |
| - Kiểm tra bảo mật tầng API & Auth: JWT, Refresh Token rotation, chống Mass Assignment, IDOR/BOLA, Rate Limiting login.<br>- Nghiên cứu tích hợp mô hình AI & thiết kế API `POST /api/v1/chatbot/ask`. | - Kiểm tra SQL Injection, tối ưu câu truy vấn chậm, thiết kế Index & Transaction/Concurrency (`SELECT FOR UPDATE`).<br>- Thiết kế tầng truy vấn ngữ cảnh (**Context Retriever SQL**) cho Chatbot. | - Rà soát & sửa lỗi UI/UX, Responsive trên toàn bộ các trang; kiểm tra chống XSS, Clickjacking, Open Redirect.<br>- Thiết kế giao diện khung **Floating Chatbot Widget** (tích hợp linh vật CView). | - Thực hiện **Check Pentest** toàn diện theo 18 mục trong `docs/CHECK_LIST_DETAIL.md`, chạy `npm audit`, `pip-audit`, kiểm tra Security Headers trên `nginx.conf`.<br>- Lập danh sách bug & lỗ hổng để cả nhóm xử lý dứt điểm. |

#### ✅ 3. Tiêu chí hoàn thành Tuần 2
- [ ] Khắc phục các lỗi chức năng và các lỗ hổng bảo mật phát hiện qua Pentest.
- [ ] Chốt thiết kế kỹ thuật (API, Context SQL, UI Wireframe) cho Chatbot AI.

---

### 🏃 Tuần 3 / 4 Tuần Cuối (Sprint 6): Bổ Sung & Hoàn Thiện Chatbot AI

#### 🎯 1. Mục tiêu của tuần
* Triển khai hoàn chỉnh tính năng **Chatbot AI Trợ lý CView** (hỗ trợ tư vấn cải thiện CV, giải thích điểm matching và gợi ý việc làm từ dữ liệu thật trong CSDL).
* Đảm bảo Chatbot an toàn trước các rủi ro bảo mật (XSS khi render câu trả lời, giới hạn độ dài input, Rate Limit).

#### 👥 2. Phân công chi tiết
| Thành viên 1: Nguyễn Bích Uyên | Thành viên 2: Lê Thị Hoài Thương | Thành viên 3: Trần Tiến Đạt | Thành viên 4: Nguyễn Thị Thu Uyên |
| :--- | :--- | :--- | :--- |
| - Xây dựng hoàn chỉnh Backend API Chatbot (`POST /api/v1/chatbot/ask`), xử lý timeout, giới hạn ký tự đầu vào & tích hợp ngữ cảnh CV/Job. | - Hoàn thiện truy vấn ngữ cảnh tốc độ cao lấy kỹ năng trong `resume_skills`, `matched_results` và Top việc làm phù hợp từ `job_posts`; ghi log tương tác. | - Xây dựng hoàn chỉnh UI **Floating Chatbot Widget** và tích hợp nút hỏi trợ lý ngay trên trang Kết quả Phân tích CV & Tìm việc (render text an toàn, không dùng `dangerouslySetInnerHTML`). | - Kiểm thử chức năng, độ chính xác ngữ cảnh & kiểm thử bảo mật cho Chatbot; cập nhật container mới lên môi trường Docker / 3 VMs. |

#### ✅ 3. Tiêu chí hoàn thành Tuần 3
- [ ] Chatbot AI hoạt động ổn định trên cả trang Phân tích CV và các trang chính.
- [ ] Kết nối dữ liệu thật từ PostgreSQL để trả lời đúng theo CV & tin tuyển dụng hiện có.

---

### 🏃 Tuần 4 / 4 Tuần Cuối (Sprint 7): Check Hiệu Năng, Chống DDoS & Checklist Lần Cuối

#### 🎯 1. Mục tiêu của tuần
* Kiểm thử hiệu năng toàn hệ thống (Frontend + Backend + PostgreSQL) trên bộ dữ liệu lớn ($\\ge 100.000$ bản ghi).
* Kiểm tra và cấu hình cơ chế chống flood / DDoS tầng ứng dụng (Rate Limiting trên Nginx & FastAPI).
* Rà soát [`docs/CHECK_LIST.md`](./CHECK_LIST.md) lần cuối, hoàn thiện báo cáo, backup/restore CSDL và diễn tập bảo vệ đồ án.

#### 👥 2. Phân công chi tiết
| Thành viên 1: Nguyễn Bích Uyên | Thành viên 2: Lê Thị Hoài Thương | Thành viên 3: Trần Tiến Đạt | Thành viên 4: Nguyễn Thị Thu Uyên |
| :--- | :--- | :--- | :--- |
| - Cấu hình Rate Limiting trên FastAPI, rà soát log lỗi `system_error_logs`, chuẩn bị kịch bản demo tổng thể & chốt release `v1.0.0`. | - Nạp bộ dữ liệu lớn (`02_seed_data_big.py`), chạy `EXPLAIN (ANALYZE, BUFFERS)` tối ưu Index, kiểm thử `pg_dump` / `pg_restore` và hoàn thiện `docs/DESIGN.md`. | - Kiểm tra hiệu năng Frontend (Lighthouse, kích thước bundle `vite build`), chạy kiểm thử toàn bộ luồng UI người dùng & quay video backup demo. | - Thực hiện **Load Test / Stress Test** (`autocannon` / `locust`) và kiểm thử chống DDoS (`limit_req_zone` trên `nginx.conf`).<br>- Chạy hồi quy `pytest`, `eslint`, Newman và ký xác nhận hoàn thành **18 mục `docs/CHECK_LIST.md`** lần cuối. |

#### ✅ 3. Tiêu chí hoàn thành Tuần 4
- [ ] Truy vấn trên bảng lớn $\\ge 100.000$ dòng đạt hiệu năng mục tiêu sau khi đánh Index.
- [ ] Có cấu hình Rate Limiting / chống DDoS hoạt động thực tế.
- [ ] Vượt qua 100% kiểm tra `eslint`, `vite build`, `pytest` và [`docs/CHECK_LIST.md`](./CHECK_LIST.md).
- [ ] Sẵn sàng bảo vệ đồ án.

---

## 🔄 Quy trình Phối hợp Scrum & Git Hàng Tuần
1. **Đầu mỗi Sprint (Thứ Hai):** Trưởng nhóm (**Bích Uyên**) tạo các **GitHub Issues** tương ứng với từng đầu việc của 4 thành viên trong bảng kế hoạch tuần đó, gán nhãn (`backend`, `database`, `frontend`, `infra`, `testing`) và gán người phụ trách (`Assignee`).
2. **Triển khai trong tuần:**
   - Mỗi thành viên từ Issue được giao tạo nhánh làm việc riêng từ `develop` theo cú pháp: `feature/<ten-ngan-gon>` (VD: `feature/fe-navbar-homepage`, `feature/fe-recruiter-portal`, `feature/fe-cv-analysis-page`, `feature/be-auth-candidate-recruiter`).
   - Thực hiện code, commit rõ ràng và tạo **Pull Request (PR)** về nhánh `develop`.
3. **Review chéo (Cross-Review):**
   - **Bích Uyên** và **Thương** review chéo code Backend, câu lệnh SQL, Transaction, Index và tài liệu `DESIGN.md` của nhau.
   - **Đạt** và **Thu Uyên** review chéo code Frontend React, Postman Tests và cấu hình Docker/VM của nhau.
   - **Bích Uyên** kiểm tra tích hợp tổng thể và thực hiện Merge khi PR đã được duyệt.
4. **Cuối mỗi Sprint (Chủ Nhật):** Cả nhóm họp **Sprint Review** (kiểm tra sản phẩm chạy thực tế trên nhánh `develop` / 3 VMs) và **Sprint Retrospective** để đánh giá kết quả đạt được, ghi nhận vào mục **Review** và điều chỉnh khối lượng công việc cho sprint kế tiếp.
