-- =============================================================================
-- File: 004_auth_service_optimization.sql
-- Mô tả: Tối ưu toàn diện cho auth_service_2.sql (Index, View, Xử lý Race Condition,
--        Tối ưu Transaction). Bản không dùng CONCURRENTLY để chạy trực tiếp trong
--        pgAdmin 4 / DBeaver (nhấn F5) mà không bị lỗi transaction block (25001).
-- Hệ quản trị CSDL: PostgreSQL
-- =============================================================================


-- =============================================================================
-- PHẦN 1: CHỈ MỤC (INDEXES) CHO AUTH_SERVICE
-- =============================================================================

-- 1.1. Functional Unique Index cho email không phân biệt hoa/thường (3.1, 4.1, 5.1)
CREATE UNIQUE INDEX IF NOT EXISTS idx_accounts_lower_email
ON accounts (LOWER(email));

-- 1.2. Partial Unique Index cho số điện thoại (3.2, 4.2) — bỏ qua dòng NULL
CREATE UNIQUE INDEX IF NOT EXISTS idx_accounts_phone_not_null
ON accounts (phone_number)
WHERE phone_number IS NOT NULL;

-- 1.3. Functional Unique Index cho work_email nhà tuyển dụng (4.4)
CREATE UNIQUE INDEX IF NOT EXISTS idx_recruiter_profiles_lower_work_email
ON recruiter_profiles (LOWER(work_email));

-- 1.4. Index tra cứu hồ sơ theo account_id (8.3, 8.4)
CREATE INDEX IF NOT EXISTS idx_candidate_profiles_account_id
ON candidate_profiles (account_id);

CREATE INDEX IF NOT EXISTS idx_recruiter_profiles_account_id
ON recruiter_profiles (account_id);

-- 1.5. Covering Index cho account_roles (2.1) — hỗ trợ Index-Only Scan
CREATE INDEX IF NOT EXISTS idx_account_roles_account_role
ON account_roles (account_id, role_id);

-- 1.6. Partial Unique Index cho mã số thuế doanh nghiệp (4.3)
CREATE UNIQUE INDEX IF NOT EXISTS idx_companies_tax_code
ON companies (tax_code)
WHERE tax_code IS NOT NULL;

-- 1.7. Partial Index cho auth_logs (5.2, 5.3) & sessions (6.1, 7.1)
CREATE INDEX IF NOT EXISTS idx_auth_logs_failed_ip_time
ON auth_logs (ip_address, created_at DESC)
WHERE event_type = 'LOGIN_FAILED';

CREATE INDEX IF NOT EXISTS idx_auth_logs_failed_acc_time
ON auth_logs (account_id, created_at DESC)
WHERE event_type = 'LOGIN_FAILED';

CREATE INDEX IF NOT EXISTS idx_sessions_active_account
ON sessions (account_id, expires_at)
WHERE is_revoked = FALSE;


-- =============================================================================
-- PHẦN 2: VIEW TỔNG HỢP CHO ĐĂNG NHẬP & GET_CURRENT_ACCOUNT_INFO
-- Mục đích: Gộp 4 câu SELECT rời rạc (8.1 -> 8.4) thành 1 round-trip duy nhất
-- =============================================================================

CREATE OR REPLACE VIEW v_account_auth_context AS
SELECT
    a.account_id,
    a.username,
    a.email,
    a.password_hash,
    a.phone_number,
    a.status,
    a.last_login_at,
    COALESCE(
        ARRAY_AGG(r.role_name) FILTER (WHERE r.role_name IS NOT NULL),
        '{}'
    ) AS roles,
    cp.candidate_id,
    cp.full_name AS candidate_full_name,
    rp.recruiter_id,
    rp.company_id,
    rp.full_name AS recruiter_full_name
FROM accounts a
LEFT JOIN account_roles ar ON ar.account_id = a.account_id
LEFT JOIN roles r ON r.role_id = ar.role_id
LEFT JOIN candidate_profiles cp ON cp.account_id = a.account_id
LEFT JOIN recruiter_profiles rp ON rp.account_id = a.account_id
GROUP BY
    a.account_id,
    cp.candidate_id, cp.full_name,
    rp.recruiter_id, rp.company_id, rp.full_name;


-- =============================================================================
-- PHẦN 3: CẬP NHẬT THỐNG KÊ CHO POSTGRESQL QUERY PLANNER
-- =============================================================================

ANALYZE;


-- =============================================================================
-- PHẦN 4: MẪU TRUY VẤN XỬ LÝ RACE CONDITION & TỐI ƯU TRANSACTION
-- (Lưu dạng comment để tránh chạy lỗi tham số khi execute cả file)
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 4.1. [get_current_account_info] Lấy trọn gói thông tin qua View (1 round-trip)
-- -----------------------------------------------------------------------------
/*
SELECT *
FROM v_account_auth_context
WHERE account_id = :account_id;
*/

-- -----------------------------------------------------------------------------
-- 4.2. [refresh_session_token] Chống race condition khi 2 request refresh cùng lúc
--      Cách 1: Khóa dòng bằng FOR UPDATE khi đọc
-- -----------------------------------------------------------------------------
/*
SELECT *
FROM sessions
WHERE refresh_token_hash = :token_hash
FOR UPDATE;
*/

-- -----------------------------------------------------------------------------
-- 4.3. [refresh_session_token] Chống race condition
--      Cách 2: Conditional Atomic UPDATE (không cần SELECT trước)
-- -----------------------------------------------------------------------------
/*
UPDATE sessions
SET refresh_token_hash = :new_hash,
    expires_at = :new_expires_at,
    ip_address = :ip_address,
    user_agent = :user_agent
WHERE refresh_token_hash = :old_token_hash
  AND is_revoked = FALSE
  AND expires_at > NOW()
RETURNING session_id, account_id;
*/

-- -----------------------------------------------------------------------------
-- 4.4. [logout_session] Gộp SELECT + UPDATE thành 1 câu lệnh duy nhất
-- -----------------------------------------------------------------------------
/*
UPDATE sessions
SET is_revoked = TRUE
WHERE refresh_token_hash = :token_hash
  AND is_revoked = FALSE
RETURNING session_id, account_id;
*/

-- -----------------------------------------------------------------------------
-- 4.5. [register_candidate / register_recruiter] Ghi chú tối ưu Transaction
--   - Hash mật khẩu (bcrypt/argon2) TRƯỚC KHI mở transaction DB.
--   - Dựa vào UNIQUE INDEX + bắt lỗi UniqueViolation (SQL state 23505)
--     thay vì chỉ kiểm tra SELECT trước khi INSERT.
--   - Dùng INSERT ... RETURNING account_id, created_at; và bỏ db.refresh(account).
--   - Đẩy ghi log LOGIN_FAILED (5.4) sang BackgroundTasks hoặc transaction độc lập.
-- -----------------------------------------------------------------------------
