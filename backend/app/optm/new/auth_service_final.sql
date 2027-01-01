-- =============================================================================
-- File: auth_service_final.sql
-- Mô tả: Phiên bản chuẩn nhất (tối ưu hiệu năng + giữ đầy đủ nghiệp vụ & audit log)
--        Kết hợp từ auth_service.sql và auth_service_3_opt.sql
-- Hệ quản trị CSDL: PostgreSQL
-- Lưu ý schema: Cần View v_account_auth_context và Unique Index trên
--               roles(role_name), accounts(username), accounts(email),
--               companies(name), companies(tax_code)
-- =============================================================================


-- =============================================================================
-- HÀM 1: _get_or_create_role(db, role_name, description)
-- =============================================================================
-- [1.1] Kiểm tra role đã tồn tại chưa
SELECT role_id, role_name, description
FROM roles
WHERE role_name = :role_name
LIMIT 1;

-- [1.2] Tạo mới role an toàn đồng thời nếu chưa tồn tại
INSERT INTO roles (role_name, description)
VALUES (:role_name, :description)
ON CONFLICT (role_name) DO NOTHING
RETURNING role_id;


-- =============================================================================
-- HÀM 2: _get_account_roles(db, account_id)
-- =============================================================================
SELECT r.role_name
FROM roles r
JOIN account_roles ar ON ar.role_id = r.role_id
WHERE ar.account_id = :account_id;


-- =============================================================================
-- HÀM 3: register_candidate_account(db, payload)
-- =============================================================================
-- [3.1] Tách điều kiện OR thành UNION ALL để tận dụng 2 Unique Index
SELECT account_id, username, email
FROM accounts
WHERE username = :username
UNION ALL
SELECT account_id, username, email
FROM accounts
WHERE email = :email_lower
  AND username <> :username
LIMIT 1;

-- [3.2] Kiểm tra trùng số điện thoại (nếu có truyền phone_number)
SELECT account_id
FROM accounts
WHERE phone_number = :phone_number
LIMIT 1;

-- [3.3] Gọi _get_or_create_role(db, 'CANDIDATE', 'Ứng viên tìm kiếm việc làm')

-- [3.4] Tạo tài khoản mới trong bảng accounts
INSERT INTO accounts (username, email, password_hash, phone_number, status)
VALUES (:username, :email_lower, :password_hash, :phone_number, 'ACTIVE')
RETURNING account_id, created_at;

-- [3.5] Gán role CANDIDATE vào bảng account_roles
INSERT INTO account_roles (account_id, role_id)
VALUES (:account_id, :role_id);

-- [3.6] Tạo hồ sơ ứng viên trong bảng candidate_profiles
INSERT INTO candidate_profiles (account_id, full_name)
VALUES (:account_id, :full_name)
RETURNING candidate_id;


-- =============================================================================
-- HÀM 4: register_recruiter_account(db, payload)
-- =============================================================================
-- [4.1] Tách điều kiện OR thành UNION ALL (username / email)
SELECT account_id, username, email
FROM accounts
WHERE username = :username
UNION ALL
SELECT account_id, username, email
FROM accounts
WHERE email = :email_lower
  AND username <> :username
LIMIT 1;

-- [4.2] Kiểm tra trùng số điện thoại (nếu có truyền phone_number)
SELECT account_id
FROM accounts
WHERE phone_number = :phone_number
LIMIT 1;

-- [4.3] Tách điều kiện OR thành UNION ALL (company name / tax_code)
SELECT company_id, name, tax_code
FROM companies
WHERE name = :company_name
UNION ALL
SELECT company_id, name, tax_code
FROM companies
WHERE tax_code = :tax_code
  AND name <> :company_name
LIMIT 1;

-- [4.4] Kiểm tra trùng email công vụ (work_email)
SELECT recruiter_id
FROM recruiter_profiles
WHERE work_email = :work_email_lower
LIMIT 1;

-- [4.5] Gọi _get_or_create_role(db, 'RECRUITER', 'Nhà tuyển dụng doanh nghiệp')

-- [4.6] Tạo tài khoản mới trong bảng accounts
INSERT INTO accounts (username, email, password_hash, phone_number, status)
VALUES (:username, :email_lower, :password_hash, :phone_number, 'ACTIVE')
RETURNING account_id, created_at;

-- [4.7] Gán role RECRUITER vào bảng account_roles
INSERT INTO account_roles (account_id, role_id)
VALUES (:account_id, :role_id);

-- [4.8] Tạo địa chỉ trụ sở doanh nghiệp trong bảng addresses
INSERT INTO addresses (street_address, ward, city)
VALUES (:street_address, :ward, :city)
RETURNING address_id;

-- [4.9] Tạo doanh nghiệp mới trong bảng companies
INSERT INTO companies (name, address_id, tax_code, website, industry, verification_status)
VALUES (:company_name, :address_id, :tax_code, :website, :industry, 'PENDING')
RETURNING company_id;

-- [4.10] Tạo hồ sơ nhà tuyển dụng trong bảng recruiter_profiles
INSERT INTO recruiter_profiles (account_id, company_id, full_name, job_title, work_email, phone_number)
VALUES (:account_id, :company_id, :full_name, :job_title, :work_email_lower, :phone_number)
RETURNING recruiter_id;


-- =============================================================================
-- HÀM 5: authenticate_and_login(db, payload, required_role, ip_address, user_agent)
-- =============================================================================
-- [5.1] Tách điều kiện OR (username / email) thành UNION ALL
SELECT account_id, username, email, password_hash, phone_number, status, last_login_at
FROM accounts
WHERE username = :identifier
UNION ALL
SELECT account_id, username, email, password_hash, phone_number, status, last_login_at
FROM accounts
WHERE email = :identifier_lower
  AND username <> :identifier
LIMIT 1;

-- [5.2] Đếm số lần đăng nhập thất bại theo IP trong 15 phút gần nhất
SELECT COUNT(log_id)
FROM auth_logs
WHERE event_type = 'LOGIN_FAILED'
  AND ip_address = :ip_address
  AND created_at >= :window_start;

-- [5.3] Đếm số lần đăng nhập thất bại theo account_id trong 15 phút (nếu tìm thấy account)
SELECT COUNT(log_id)
FROM auth_logs
WHERE account_id = :account_id
  AND event_type = 'LOGIN_FAILED'
  AND created_at >= :window_start;

-- [5.4] Ghi log đăng nhập thất bại
-- (failure_reason: 'INVALID_CREDENTIALS' hoặc 'ACCOUNT_LOCKED'; account_id = NULL nếu không tìm thấy account)
INSERT INTO auth_logs (account_id, event_type, ip_address, user_agent, failure_reason)
VALUES (:account_id, 'LOGIN_FAILED', :ip_address, :user_agent, :failure_reason);

-- [5.5] Lấy danh sách roles của tài khoản (gọi _get_account_roles)

-- [5.6] Cập nhật thời gian đăng nhập gần nhất (last_login_at)
UPDATE accounts
SET last_login_at = :now_utc
WHERE account_id = :account_id;

-- [5.7] Lưu phiên đăng nhập mới vào bảng sessions
INSERT INTO sessions (account_id, refresh_token_hash, ip_address, user_agent, is_revoked, expires_at)
VALUES (:account_id, :refresh_hash, :ip_address, :user_agent, FALSE, :expires_at)
RETURNING session_id;

-- [5.8] Ghi log đăng nhập thành công vào auth_logs
INSERT INTO auth_logs (account_id, event_type, ip_address, user_agent)
VALUES (:account_id, 'LOGIN_SUCCESS', :ip_address, :user_agent);


-- =============================================================================
-- HÀM 6: refresh_session_token(db, refresh_token, ip_address, user_agent)
-- =============================================================================
-- [6.1] Conditional Atomic UPDATE — chống race condition & giảm round-trip
UPDATE sessions
SET refresh_token_hash = :new_hash,
    expires_at = :new_expires_at,
    ip_address = :ip_address,
    user_agent = :user_agent
WHERE refresh_token_hash = :old_token_hash
  AND is_revoked = FALSE
  AND expires_at > NOW()
RETURNING session_id, account_id;

-- [6.2] Ghi log làm mới token thành công
INSERT INTO auth_logs (account_id, event_type, ip_address, user_agent)
VALUES (:account_id, 'TOKEN_REFRESH', :ip_address, :user_agent);

-- [6.3] AUDIT FALLBACK: Nếu [6.1] không trả về dòng nào (token không hợp lệ/hết hạn/đã thu hồi)
-- Thu hồi nếu còn sót bản ghi và ghi log lỗi TOKEN_EXPIRED hoặc ACCOUNT_LOCKED
UPDATE sessions
SET is_revoked = TRUE
WHERE refresh_token_hash = :old_token_hash
  AND is_revoked = FALSE
RETURNING session_id, account_id;

INSERT INTO auth_logs (account_id, event_type, ip_address, user_agent, failure_reason)
VALUES (:account_id, 'TOKEN_REFRESH', :ip_address, :user_agent, :failure_reason); -- 'TOKEN_EXPIRED' | 'ACCOUNT_LOCKED'


-- =============================================================================
-- HÀM 7: logout_session(db, refresh_token, ip_address, user_agent)
-- =============================================================================
-- [7.1] Gộp SELECT + UPDATE thành 1 câu lệnh duy nhất
UPDATE sessions
SET is_revoked = TRUE
WHERE refresh_token_hash = :token_hash
  AND is_revoked = FALSE
RETURNING session_id, account_id;

-- [7.2] Ghi log đăng xuất vào auth_logs (nếu [7.1] có RETURNING)
INSERT INTO auth_logs (account_id, event_type, ip_address, user_agent)
VALUES (:account_id, 'LOGOUT', :ip_address, :user_agent);


-- =============================================================================
-- HÀM 8: get_current_account_info(db, account_id_str)
-- =============================================================================
-- [8.1] Gộp 4 câu SELECT thành 1 round-trip qua View v_account_auth_context
SELECT
    account_id,
    username,
    email,
    phone_number,
    status,
    roles,
    candidate_id,
    candidate_full_name,
    recruiter_id,
    company_id,
    recruiter_full_name
FROM v_account_auth_context
WHERE account_id = :account_uuid;
