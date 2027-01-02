-- =============================================================================
-- File: auth_service.sql
-- Mô tả: Tổng hợp toàn bộ các câu truy vấn SQL tương đương từ SQLAlchemy ORM trong auth_service.py
-- Hệ quản trị CSDL: PostgreSQL
-- Lưu ý: Các câu lệnh được chuyển đổi từ SQLAlchemy ORM (select, db.get, db.add, update qua ORM).
-- =============================================================================


-- =============================================================================
-- HÀM 1: _get_or_create_role(db, role_name, description)
-- Mô tả: Tìm role theo tên, nếu chưa có thì tạo mới
-- =============================================================================

-- [_get_or_create_role] 1.1: Kiểm tra role đã tồn tại chưa
SELECT *
FROM roles
WHERE role_name = :role_name
LIMIT 1;

-- [_get_or_create_role] 1.2: Tạo mới role nếu chưa tồn tại
INSERT INTO roles (role_name, description)
VALUES (:role_name, :description)
RETURNING role_id;


-- =============================================================================
-- HÀM 2: _get_account_roles(db, account_id)
-- Mô tả: Lấy danh sách tên vai trò (role_name) của một tài khoản
-- =============================================================================

-- [_get_account_roles] 2.1: Lấy các role của account_id
SELECT r.role_name
FROM roles r
JOIN account_roles ar ON ar.role_id = r.role_id
WHERE ar.account_id = :account_id;


-- =============================================================================
-- HÀM 3: register_candidate_account(db, payload)
-- Mô tả: Đăng ký Ứng viên, gán role CANDIDATE và tạo candidate_profiles trong 1 transaction
-- =============================================================================

-- [register_candidate_account] 3.1: Kiểm tra trùng username hoặc email
SELECT *
FROM accounts
WHERE username = :username
   OR email = :email_lower
LIMIT 1;

-- [register_candidate_account] 3.2: Kiểm tra trùng số điện thoại (nếu có truyền phone_number)
SELECT *
FROM accounts
WHERE phone_number = :phone_number
LIMIT 1;

-- [register_candidate_account] 3.3: Gọi _get_or_create_role(db, 'CANDIDATE', 'Ứng viên tìm kiếm việc làm')
-- (Xem câu truy vấn 1.1 và 1.2)

-- [register_candidate_account] 3.4: Tạo tài khoản mới trong bảng accounts
INSERT INTO accounts (username, email, password_hash, phone_number, status)
VALUES (:username, :email_lower, :password_hash, :phone_number, 'ACTIVE')
RETURNING account_id, created_at;

-- [register_candidate_account] 3.5: Gán role CANDIDATE vào bảng account_roles
INSERT INTO account_roles (account_id, role_id)
VALUES (:account_id, :role_id);

-- [register_candidate_account] 3.6: Tạo hồ sơ ứng viên trong bảng candidate_profiles
INSERT INTO candidate_profiles (account_id, full_name)
VALUES (:account_id, :full_name)
RETURNING candidate_id;

-- [register_candidate_account] 3.7: Làm mới thông tin account sau khi commit (db.refresh(account))
SELECT *
FROM accounts
WHERE account_id = :account_id;


-- =============================================================================
-- HÀM 4: register_recruiter_account(db, payload)
-- Mô tả: Đăng ký Nhà tuyển dụng, tạo addresses, companies và recruiter_profiles trong 1 transaction
-- =============================================================================

-- [register_recruiter_account] 4.1: Kiểm tra trùng username hoặc email
SELECT *
FROM accounts
WHERE username = :username
   OR email = :email_lower
LIMIT 1;

-- [register_recruiter_account] 4.2: Kiểm tra trùng số điện thoại (nếu có truyền phone_number)
SELECT *
FROM accounts
WHERE phone_number = :phone_number
LIMIT 1;

-- [register_recruiter_account] 4.3: Kiểm tra trùng tên doanh nghiệp hoặc mã số thuế
SELECT *
FROM companies
WHERE name = :company_name
   OR tax_code = :tax_code
LIMIT 1;

-- [register_recruiter_account] 4.4: Kiểm tra trùng email công vụ (work_email)
SELECT *
FROM recruiter_profiles
WHERE work_email = :work_email_lower
LIMIT 1;

-- [register_recruiter_account] 4.5: Gọi _get_or_create_role(db, 'RECRUITER', 'Nhà tuyển dụng doanh nghiệp')
-- (Xem câu truy vấn 1.1 và 1.2)

-- [register_recruiter_account] 4.6: Tạo tài khoản mới trong bảng accounts
INSERT INTO accounts (username, email, password_hash, phone_number, status)
VALUES (:username, :email_lower, :password_hash, :phone_number, 'ACTIVE')
RETURNING account_id, created_at;

-- [register_recruiter_account] 4.7: Gán role RECRUITER vào bảng account_roles
INSERT INTO account_roles (account_id, role_id)
VALUES (:account_id, :role_id);

-- [register_recruiter_account] 4.8: Tạo địa chỉ trụ sở doanh nghiệp trong bảng addresses
INSERT INTO addresses (street_address, ward, city)
VALUES (:street_address, :ward, :city)
RETURNING address_id;

-- [register_recruiter_account] 4.9: Tạo doanh nghiệp mới trong bảng companies
INSERT INTO companies (name, address_id, tax_code, website, industry, verification_status)
VALUES (:company_name, :address_id, :tax_code, :website, :industry, 'PENDING')
RETURNING company_id;

-- [register_recruiter_account] 4.10: Tạo hồ sơ nhà tuyển dụng trong bảng recruiter_profiles
INSERT INTO recruiter_profiles (account_id, company_id, full_name, job_title, work_email, phone_number)
VALUES (:account_id, :company_id, :full_name, :job_title, :work_email_lower, :phone_number)
RETURNING recruiter_id;

-- [register_recruiter_account] 4.11: Làm mới thông tin account sau khi commit (db.refresh(account))
SELECT *
FROM accounts
WHERE account_id = :account_id;


-- =============================================================================
-- HÀM 5: authenticate_and_login(db, payload, required_role, ip_address, user_agent)
-- Mô tả: Xác thực đăng nhập theo vai trò, lưu phiên vào sessions và ghi nhật ký vào auth_logs
-- =============================================================================

-- [authenticate_and_login] 5.1: Tìm tài khoản theo username hoặc email
SELECT *
FROM accounts
WHERE username = :identifier
   OR email = :identifier_lower
LIMIT 1;

-- [authenticate_and_login] 5.2: Đếm số lần đăng nhập thất bại theo IP trong 15 phút gần nhất
SELECT COUNT(log_id)
FROM auth_logs
WHERE event_type = 'LOGIN_FAILED'
  AND ip_address = :ip_address
  AND created_at >= :window_start;

-- [authenticate_and_login] 5.3: Đếm số lần đăng nhập thất bại theo account_id trong 15 phút (nếu tìm thấy account)
SELECT COUNT(log_id)
FROM auth_logs
WHERE account_id = :account_id
  AND event_type = 'LOGIN_FAILED'
  AND created_at >= :window_start;

-- [authenticate_and_login] 5.4: Ghi log đăng nhập thất bại (không tìm thấy account / sai mật khẩu / tài khoản bị khóa)
-- (failure_reason: 'INVALID_CREDENTIALS' hoặc 'ACCOUNT_LOCKED'; account_id = NULL nếu không tìm thấy account)
INSERT INTO auth_logs (account_id, event_type, ip_address, user_agent, failure_reason)
VALUES (:account_id, 'LOGIN_FAILED', :ip_address, :user_agent, :failure_reason);

-- [authenticate_and_login] 5.5: Lấy danh sách roles của tài khoản (gọi _get_account_roles)
-- (Xem câu truy vấn 2.1)

-- [authenticate_and_login] 5.6: Cập nhật thời gian đăng nhập gần nhất (last_login_at)
UPDATE accounts
SET last_login_at = :now_utc
WHERE account_id = :account_id;

-- [authenticate_and_login] 5.7: Lưu phiên đăng nhập mới vào bảng sessions
INSERT INTO sessions (account_id, refresh_token_hash, ip_address, user_agent, is_revoked, expires_at)
VALUES (:account_id, :refresh_hash, :ip_address, :user_agent, FALSE, :expires_at)
RETURNING session_id;

-- [authenticate_and_login] 5.8: Ghi log đăng nhập thành công vào auth_logs
INSERT INTO auth_logs (account_id, event_type, ip_address, user_agent)
VALUES (:account_id, 'LOGIN_SUCCESS', :ip_address, :user_agent);


-- =============================================================================
-- HÀM 6: refresh_session_token(db, refresh_token, ip_address, user_agent)
-- Mô tả: Làm mới Access Token và Refresh Token dựa trên bảng sessions, ghi TOKEN_REFRESH vào auth_logs
-- =============================================================================

-- [refresh_session_token] 6.1: Tìm phiên đăng nhập theo refresh_token_hash
SELECT *
FROM sessions
WHERE refresh_token_hash = :token_hash
LIMIT 1;

-- [refresh_session_token] 6.2: Thu hồi phiên và ghi log lỗi nếu token không hợp lệ/hết hạn (nếu có session_record)
UPDATE sessions
SET is_revoked = TRUE
WHERE session_id = :session_id;

INSERT INTO auth_logs (account_id, event_type, ip_address, user_agent, failure_reason)
VALUES (:account_id, 'TOKEN_REFRESH', :ip_address, :user_agent, 'TOKEN_EXPIRED');

-- [refresh_session_token] 6.3: Lấy thông tin tài khoản theo session_record.account_id (db.get)
SELECT *
FROM accounts
WHERE account_id = :account_id;

-- [refresh_session_token] 6.4: Thu hồi phiên và ghi log lỗi nếu tài khoản bị khóa/không hoạt động
UPDATE sessions
SET is_revoked = TRUE
WHERE session_id = :session_id;

INSERT INTO auth_logs (account_id, event_type, ip_address, user_agent, failure_reason)
VALUES (:account_id, 'TOKEN_REFRESH', :ip_address, :user_agent, 'ACCOUNT_LOCKED');

-- [refresh_session_token] 6.5: Lấy danh sách roles của tài khoản (gọi _get_account_roles)
-- (Xem câu truy vấn 2.1)

-- [refresh_session_token] 6.6: Cập nhật refresh_token_hash, expires_at, ip_address, user_agent mới cho phiên
UPDATE sessions
SET refresh_token_hash = :new_hash,
    expires_at = :new_expires_at,
    ip_address = :ip_address,
    user_agent = :user_agent
WHERE session_id = :session_id;

-- [refresh_session_token] 6.7: Ghi log làm mới token thành công vào auth_logs
INSERT INTO auth_logs (account_id, event_type, ip_address, user_agent)
VALUES (:account_id, 'TOKEN_REFRESH', :ip_address, :user_agent);


-- =============================================================================
-- HÀM 7: logout_session(db, refresh_token, ip_address, user_agent)
-- Mô tả: Thu hồi phiên trong bảng sessions (is_revoked=True) và ghi LOGOUT vào auth_logs
-- =============================================================================

-- [logout_session] 7.1: Tìm phiên đăng nhập theo refresh_token_hash
SELECT *
FROM sessions
WHERE refresh_token_hash = :token_hash
LIMIT 1;

-- [logout_session] 7.2: Thu hồi phiên đăng nhập (is_revoked = TRUE)
UPDATE sessions
SET is_revoked = TRUE
WHERE session_id = :session_id;

-- [logout_session] 7.3: Ghi log đăng xuất vào auth_logs
INSERT INTO auth_logs (account_id, event_type, ip_address, user_agent)
VALUES (:account_id, 'LOGOUT', :ip_address, :user_agent);


-- =============================================================================
-- HÀM 8: get_current_account_info(db, account_id_str)
-- Mô tả: Lấy thông tin tài khoản, roles và hồ sơ để Frontend điều hướng Navbar / Recruiter Portal
-- =============================================================================

-- [get_current_account_info] 8.1: Lấy thông tin tài khoản theo account_id (db.get)
SELECT *
FROM accounts
WHERE account_id = :account_uuid;

-- [get_current_account_info] 8.2: Lấy danh sách roles của tài khoản (gọi _get_account_roles)
-- (Xem câu truy vấn 2.1)

-- [get_current_account_info] 8.3: Lấy hồ sơ ứng viên (nếu có)
SELECT *
FROM candidate_profiles
WHERE account_id = :account_id
LIMIT 1;

-- [get_current_account_info] 8.4: Lấy hồ sơ nhà tuyển dụng (nếu có)
SELECT *
FROM recruiter_profiles
WHERE account_id = :account_id
LIMIT 1;
