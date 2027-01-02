# HƯỚNG DẪN SỬ DỤNG BỘ POSTMAN COLLECTION CVIEW

Tài liệu này hướng dẫn thiết lập và thực thi bộ kiểm thử tự động Postman (API Testing) cho dự án **CView**, bao gồm các luồng nghiệp vụ qua 2 giai đoạn phát triển:

- **Sprint 1 (Hạ tầng Auth & Session):** Kiểm thử luồng Xác thực (Auth), Quản lý phiên (Session Lifecycle) và Phân quyền cho cả 3 vai trò (`CANDIDATE`, `RECRUITER`, `ADMIN`).
- **Sprint 2 (Nghiệp vụ cốt lõi):** Kiểm thử luồng Đăng nhập 2 cổng (Ứng viên / Nhà tuyển dụng), Đăng bài tuyển dụng, Kiểm duyệt bài đăng và Tìm kiếm việc làm theo từ khóa/bộ lọc.
- **Email, Ứng tuyển & Khôi phục mật khẩu:** Kiểm thử gửi mã xác minh, chống dò email khi quên mật khẩu, quyền ứng tuyển, đơn trùng lặp và token reset chỉ sử dụng một lần.

> **Phạm vi:** Các collection trong thư mục này tự động hóa những API nêu trên.
> Các luồng Sprint 3-8 (CV/Matching, thông báo, thống kê, concurrency,
> backup/restore, pentest và stress test) được thực hiện bằng pytest,
> công cụ CSDL hoặc kiểm thử thủ công theo [`docs/TEST_PLAN.md`](../docs/TEST_PLAN.md).

---

## 1. Danh mục tài liệu trong thư mục này
1. **`CView_Auth_RBAC_Session.postman_collection.json`**: Tập hợp 34 requests tự động hóa kiểm thử các kịch bản:
   - **Luồng Ứng viên (Candidate Flow):** Đăng ký tài khoản động, duplicate email (409), input không hợp lệ (422), đăng nhập chính tài khoản vừa tạo và lấy profile (`/auth/me`).
   - **Luồng Nhà tuyển dụng (Recruiter Flow):** Đăng ký tài khoản động kèm công ty (`companies`) & MST, duplicate MST (409), đăng nhập chính tài khoản vừa tạo, đăng bài (`POST /jobs`) và xác minh `PENDING` chưa xuất hiện trong tìm kiếm.
   - **Luồng Quản trị viên (Admin Flow):** Đăng nhập Admin, phê duyệt bài đăng (`APPROVED`) hoặc từ chối (`REJECTED`) kèm lý do qua `PATCH /jobs/{id}/moderation`.
   - **Tìm việc (Candidate Flow):** Tìm theo từ khóa; lọc địa điểm, lĩnh vực, loại việc, hình thức làm việc, mức lương và phân trang; kiểm tra filter sai/limit vượt mức (`422`) và chuỗi SQL injection được xử lý như dữ liệu.
   - **Kiểm thử API Security:** So sánh lỗi login để phát hiện user enumeration, từ chối JWT bị sửa, chặn truy cập sai role (`403`), kiểm tra mass assignment không cấp quyền hoặc tự duyệt tin.
   - **Negative Auth:** Sai mật khẩu (`401`), tài khoản `SUSPENDED` (`403`), gọi thiếu token (`401`).
   - **Quản lý Phiên làm việc (Session Lifecycle):** Xoay vòng Refresh Token (Token Rotation), phát hiện và chặn sử dụng lại token cũ (Reuse Detection), đăng xuất thu hồi session (`is_revoked = True`).
2. **`CView_Email_Application_PasswordReset.postman_collection.json`**: Tập hợp 14 requests kiểm thử gửi email xác minh, quên/đặt lại mật khẩu, chống User Enumeration, tải CV, ứng tuyển, quyền truy cập và ngăn nộp đơn trùng.
3. **`CView_Local_Environment.postman_environment.json`**: Environment dùng chung, chứa `base_url` và các biến lưu tự động tài khoản/token cho các request nối tiếp.

---

## 2. Cách chạy bằng ứng dụng Postman (GUI)

**Điều kiện trước khi chạy:**

1. Backend CView đang chạy và có thể truy cập được qua `http://localhost:8000/api/v1` hoặc địa chỉ API đã cấu hình. `base_url` luôn phải có hậu tố `/api/v1` và không được có dấu `/` cuối.
2. PostgreSQL đang hoạt động, dữ liệu seed cho tài khoản Admin và Candidate `SUSPENDED` đã được nạp.
3. Tài khoản test cần có sẵn trong DB local/test:
   - **Admin:** `admin@cview.vn` (username: `admin_system`)
   - **Candidate (`SUSPENDED`):** `candidate046@gmail.com`

    Vì `02_seed_data_demo.py` lưu sẵn chuỗi `password_hash` (bcrypt 60 ký tự hợp lệ) nhưng chưa ghi nhận mật khẩu plaintext gốc (và không khớp `Password@123`), hãy liên hệ người phụ trách **Backend/CSDL** (Bích Uyên / Thương) để nhận mật khẩu đã thống nhất hoặc nhờ đặt lại mật khẩu cho hai tài khoản trên ở môi trường local/test. Sau đó điền vào `admin_password` và `suspended_candidate_password` bằng Postman **Current Value** (hoặc truyền qua `--env-var` khi chạy Newman). Không lưu mật khẩu thật vào file JSON hay commit lên Git.

4. Khi kiểm thử trên hạ tầng 3 VM, dùng `base_url` có hậu tố `/api/v1` và không có dấu `/` cuối:
   - Local: `http://localhost:8000/api/v1`
   - Qua Nginx VM1: `http://<IP_VM1>/api/v1`
   - Trực tiếp VM2: `http://<IP_VM2>:8000/api/v1`
5. Chỉ chạy trên môi trường local/staging cô lập; không chạy trên production.

> **Lưu ý khi gặp lỗi do dữ liệu seed hoặc thiếu biến:** README này không yêu cầu người chạy Postman sửa database. Nếu gặp một trong các lỗi sau trên DB local/test, dừng các request bị ảnh hưởng (ghi nhận trạng thái **Blocked** trong báo cáo kiểm thử nếu thiếu điều kiện dữ liệu) và báo người phụ trách Backend/CSDL xử lý:
> - `UniqueViolation` ở cột ID tự tăng sau khi nạp seed → cần đồng bộ lại sequence.
> - `422 Unprocessable Content` (`string_too_short`) ở `3.1` hoặc `5.4` → kiểm tra lại đã điền `admin_password` / `suspended_candidate_password` chưa.
> - `401 Unauthorized` ở `3.1` (kéo theo `3.2`, `3.3` fail) hoặc `5.4` do mật khẩu chưa khớp `password_hash` trong seed → nhờ Backend/CSDL chốt hoặc đặt lại mật khẩu test cho hai tài khoản trên.

**Quy trình chạy:**
1. Mở Postman → Chọn nút **Import** ở góc trên bên trái.
2. Kéo thả các file collection muốn chạy cùng `CView_Local_Environment.postman_environment.json` vào Postman:
   - `CView_Auth_RBAC_Session.postman_collection.json`
   - `CView_Email_Application_PasswordReset.postman_collection.json`
   - `CView_Local_Environment.postman_environment.json`
3. Ở góc trên bên phải, chọn môi trường active là **"CView - Local / VM2 Environment"**, mở môi trường đó và điền `admin_password`, `suspended_candidate_password` vào cột **Current Value** rồi lưu lại (`Ctrl + S`).
4. Chọn collection muốn chạy → Bấm nút **Run Collection** (hoặc Runner).
5. Với collection Auth/RBAC cũ, chạy tuần tự các thư mục từ **1 đến 6** để các token và mã bài đăng được lưu, dùng ở các request tiếp theo.

> **Cập nhật environment trong Postman:** Postman không tự đồng bộ khi file JSON trên máy được sửa. Nếu đã import environment trước đó, hãy import lại file mới và chọn environment vừa cập nhật, hoặc thêm các biến còn thiếu thủ công trong **Environments → CView - Local / VM2 Environment → Edit → Save**. Import lại có thể tạo environment thứ hai; kiểm tra environment đang được chọn trước khi chạy.

### Collection Email, Ứng tuyển & Khôi phục mật khẩu

Collection mới dùng chung environment ở trên nhưng có điều kiện dữ liệu riêng:

- **Thư xác minh (`1.1`):** Có thể để `email_verification_test_email` trống để kiểm tra response API; request sẽ tạo địa chỉ `example.com`. Muốn nhận email thật, điền một địa chỉ email bạn kiểm soát và đảm bảo SMTP đã cấu hình. OTP được gửi bất đồng bộ, không trả về trong response API.
- **Quên mật khẩu (`2.1`–`2.2`):** `2.1` mặc định dùng `candidate_dynamic_email` được tạo bởi collection Auth/RBAC; nếu dùng tài khoản ACTIVE khác, điền `test_active_email`. Chạy `2.1` trước `2.2` để lưu thông báo so sánh chống User Enumeration. Muốn nhận token cho `4.3`–`4.4`, hãy dùng `test_active_email` có hộp thư bạn truy cập được.
- **Ứng tuyển (`3.1`–`3.6`):** Cần `candidate_dynamic_email` của Candidate có mật khẩu `Password@123` và `created_job_id` của tin đã duyệt. Request `3.3` tải lên CV PDF mẫu trong `postman/fixtures/`; `3.4` tạo đơn ứng tuyển; chạy lại để `3.5` kiểm tra đơn trùng. Cần `recruiter_access_token` hợp lệ để chạy kiểm tra Recruiter bị từ chối ở `3.6`.
- **Đặt lại mật khẩu (`4.1`–`4.4`):** `4.1` và `4.2` là kiểm tra lỗi, chạy độc lập được. Để chạy thành công, trước tiên gọi `2.1`, lấy giá trị `reset_token` trong liên kết email và điền vào `password_reset_token`, sau đó điền `password_reset_new_password` rồi chạy `4.3` và ngay sau đó `4.4`. Mật khẩu mới cần ít nhất 8 ký tự, gồm chữ hoa, chữ thường, số và ký tự đặc biệt. `4.3` đổi mật khẩu thật của tài khoản test.

Các biến `unknown_password_reset_email`, `password_reset_known_message` và `application_id` được collection tự tạo/cập nhật; không cần điền trước. Chỉ chạy trên local/staging cô lập, không dùng tài khoản cá nhân hoặc production.

> **OTP khi đăng ký:** Backend mặc định bật `EMAIL_VERIFICATION_REQUIRED`; các request đăng ký Candidate/Recruiter trong collection Auth/RBAC chưa gửi `verification_code`, và API gửi mã không trả OTP trong response. Với Postman GUI hoặc môi trường giữ cấu hình mặc định, cần xác minh email riêng trước khi tiếp tục. Chỉ trên `.env` local/test mới tắt cờ theo hướng dẫn Newman bên dưới; không tắt xác minh email trên production.

**Lưu ý thứ tự phụ thuộc:**

- `2.5` dùng `candidate_access_token` được tạo tại `1.4`.
- `3.2` và `3.3` dùng `created_job_id` và `rejected_job_id` được tạo lần lượt tại `2.3` và `2.4`.
- `3.2` và `3.3` cần `admin_access_token` từ `3.1`.
- `5.6` so sánh thông báo đăng nhập với `generic_login_error` được lưu tại `5.3`.
- `5.7` dùng `dynamic_tax_code` được tạo tại `2.1`.
- `5.1`, `5.2`, `5.8`, `5.9` cần `candidate_access_token` từ `1.4`. Chạy lại `1.4` độc lập chỉ hợp lệ nếu `1.1` đã lưu `candidate_dynamic_email` trong cùng environment.
- `5.3` cần `candidate_dynamic_email` từ `1.1`.
- `5.11` cần `recruiter_access_token` từ `2.2`.
- Các request `6.1-6.4` liên tiếp xoay vòng hoặc thu hồi `candidate_refresh_token`. Muốn chạy lại folder 6 độc lập, chạy lại từ `1.4`; muốn chạy lại folder 1-5, bắt đầu lại từ `1.1`.

`job_dynamic_title` có khoảng trắng; Postman/Newman tự mã hóa URL khi thay biến vào query string.

> **Điều kiện dữ liệu và an toàn:** Các request đăng nhập Admin, tài khoản `SUSPENDED`, và tìm kiếm cần dữ liệu demo tương ứng trong backend. Tài khoản Candidate/Recruiter và tin tuyển dụng thử được tạo mới mỗi lần chạy, không tự xóa sau đó. Chỉ chạy trên database local/test có thể làm sạch; không chạy trên production.
>
> Collection chỉ tự động hóa phần API phù hợp. Các kiểm thử giao diện, cấu hình máy chủ/TLS/CORS/headers, file upload, dependency audit, logging trong DB và tải/rate limit cần chạy riêng theo [`docs/TEST_PLAN.md`](../docs/TEST_PLAN.md) và [`docs/CHECK_LIST_DETAIL.md`](../docs/CHECK_LIST_DETAIL.md). Không chạy stress/brute-force không giới hạn bằng Collection Runner.

---

## 3. Cách chạy bằng dòng lệnh (Newman CLI / CI-CD)

Chạy bằng dòng lệnh nếu muốn chạy tự động trên terminal hoặc tích hợp vào pipeline kiểm thử hạ tầng 3 VMs.

Trước khi chạy Newman, backend và dữ liệu seed phải đáp ứng các điều kiện đã nêu ở mục 2. Trong file `.env` của backend **local/test**, đặt `EMAIL_VERIFICATION_REQUIRED=False` và `RATE_LIMIT_ENABLED=False` để collection chạy liền mạch. Không áp dụng các thiết lập này lên production.

> **Thư mục chạy lệnh:** Toàn bộ lệnh dưới đây dùng đường dẫn tương đối `postman/...`, vì vậy hãy đứng ở **thư mục gốc repository (`CView/`)** khi chạy. Nếu đang đứng sẵn trong thư mục `postman/`, bỏ tiền tố `postman/` ở các đường dẫn file.
>
> **Lưu ý về `suspended_candidate_email`:** Environment đã điền email tài khoản `SUSPENDED` là `candidate046@gmail.com`. Chỉ ghi đè biến này nếu email seed trong DB khác.

Nạp `QA_ADMIN_EMAIL` và `QA_ADMIN_PASSWORD` trong shell trước khi chạy; nạp thêm `QA_SUSPENDED_CANDIDATE_PASSWORD` cho tài khoản seed. Các lệnh truyền rõ `admin_email` và `admin_password`, không ghi mật khẩu trực tiếp vào lệnh hoặc file JSON. Sau khi chạy, xóa các biến shell nếu cần.

### macOS / Linux / Git Bash

```bash
# Cài đặt newman nếu chưa có
npm install -g newman

# Chạy test suite với môi trường local
newman run postman/CView_Auth_RBAC_Session.postman_collection.json \
  -e postman/CView_Local_Environment.postman_environment.json \
  --env-var "admin_email=$QA_ADMIN_EMAIL" \
  --env-var "admin_password=$QA_ADMIN_PASSWORD" \
  --env-var "suspended_candidate_password=$QA_SUSPENDED_CANDIDATE_PASSWORD" \
  --export-environment postman/CView_Local_Environment.run.postman_environment.json \
  --reporters cli,json \
  --reporter-json-export postman/test-results.json
```

Sau khi collection Auth/RBAC chạy xong, dùng environment đã export làm đầu vào cho collection Email để giữ lại `candidate_dynamic_email`, token và các ID được tạo tự động:

```bash
newman run postman/CView_Email_Application_PasswordReset.postman_collection.json \
  -e postman/CView_Local_Environment.run.postman_environment.json
```

### Windows PowerShell

```powershell
# Chạy Newman thông qua npx, không bắt buộc cài Newman toàn cục
npx --yes newman run `
  postman/CView_Auth_RBAC_Session.postman_collection.json `
  -e postman/CView_Local_Environment.postman_environment.json `
  --env-var "admin_email=$env:QA_ADMIN_EMAIL" `
  --env-var "admin_password=$env:QA_ADMIN_PASSWORD" `
  --env-var "suspended_candidate_password=$env:QA_SUSPENDED_CANDIDATE_PASSWORD" `
  --export-environment postman/CView_Local_Environment.run.postman_environment.json `
  --reporters cli,json `
  --reporter-json-export postman/test-results.json
```

Chạy collection Email sau collection Auth/RBAC, dùng file environment vừa export:

```powershell
npx --yes newman run `
  postman/CView_Email_Application_PasswordReset.postman_collection.json `
  -e postman/CView_Local_Environment.run.postman_environment.json
```

Chỉ chạy một folder bằng `--folder`, ví dụ:

```powershell
npx --yes newman run `
  postman/CView_Email_Application_PasswordReset.postman_collection.json `
  -e postman/CView_Local_Environment.postman_environment.json `
  --folder "2. Quên mật khẩu và chống dò tài khoản"
```

Trước khi chạy các folder ứng tuyển hoặc reset password, bảo đảm đã chuẩn bị dữ liệu/token/email theo mục **Collection Email, Ứng tuyển & Khôi phục mật khẩu** ở trên. Newman chỉ cập nhật environment trong phiên chạy; các giá trị được tạo tự động không tự ghi ngược vào file environment nếu không xuất environment.

### Ghi đè URL và credential khi chạy Newman

Không sửa file JSON environment để chứa mật khẩu thật. Các lệnh dưới đây dùng các biến shell đã nạp ở trên.

```powershell
npx --yes newman run `
  postman/CView_Auth_RBAC_Session.postman_collection.json `
  -e postman/CView_Local_Environment.postman_environment.json `
  --env-var "base_url=http://<IP_VM2>:8000/api/v1" `
  --env-var "admin_email=$env:QA_ADMIN_EMAIL" `
  --env-var "admin_password=$env:QA_ADMIN_PASSWORD" `
  --env-var "suspended_candidate_password=$env:QA_SUSPENDED_CANDIDATE_PASSWORD"
```

Khi truy cập qua Nginx trên VM1, dùng:

```powershell
npx --yes newman run `
  postman/CView_Auth_RBAC_Session.postman_collection.json `
  -e postman/CView_Local_Environment.postman_environment.json `
  --env-var "base_url=http://<IP_VM1>/api/v1" `
  --env-var "admin_email=$env:QA_ADMIN_EMAIL" `
  --env-var "admin_password=$env:QA_ADMIN_PASSWORD" `
  --env-var "suspended_candidate_password=$env:QA_SUSPENDED_CANDIDATE_PASSWORD"
```

Không commit `postman/test-results.json` hoặc `postman/CView_Local_Environment.run.postman_environment.json` lên Git: các file này có thể chứa JWT/token, email, mật khẩu và response body.

