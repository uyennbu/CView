-- =============================================================================
-- File: rollback_009_auth_service_optimization.sql
-- Mô tả: Rollback cho 009_auth_service_optimization.sql
--        Xóa View và các Index đã tạo (chạy trực tiếp được trong pgAdmin 4 / DBeaver)
-- Hệ quản trị CSDL: PostgreSQL
-- =============================================================================

-- =============================================================================
-- PHẦN 1: XÓA VIEW TỔNG HỢP
-- =============================================================================

DROP VIEW IF EXISTS v_account_auth_context;

-- =============================================================================
-- PHẦN 2: XÓA CÁC CHỈ MỤC (INDEXES)
-- =============================================================================

-- 1.7. Partial Index cho auth_logs & sessions
DROP INDEX IF EXISTS idx_sessions_active_account;
DROP INDEX IF EXISTS idx_auth_logs_failed_acc_time;
DROP INDEX IF EXISTS idx_auth_logs_failed_ip_time;

-- 1.6. Partial Unique Index cho mã số thuế doanh nghiệp
DROP INDEX IF EXISTS idx_companies_tax_code;

-- 1.5. Covering Index cho account_roles
DROP INDEX IF EXISTS idx_account_roles_account_role;

-- 1.4. Index tra cứu hồ sơ theo account_id
DROP INDEX IF EXISTS idx_recruiter_profiles_account_id;
DROP INDEX IF EXISTS idx_candidate_profiles_account_id;

-- 1.3. Functional Unique Index cho work_email nhà tuyển dụng
DROP INDEX IF EXISTS idx_recruiter_profiles_lower_work_email;

-- 1.2. Partial Unique Index cho số điện thoại
DROP INDEX IF EXISTS idx_accounts_phone_not_null;

-- 1.1. Functional Unique Index cho email không phân biệt hoa/thường
DROP INDEX IF EXISTS idx_accounts_lower_email;

-- =============================================================================
-- PHẦN 3: CẬP NHẬT THỐNG KÊ CHO POSTGRESQL QUERY PLANNER
-- =============================================================================

ANALYZE;
