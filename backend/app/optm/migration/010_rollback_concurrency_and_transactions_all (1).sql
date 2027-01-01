-- =============================================================================
-- File: rollback_010_concurrency_and_transactions_all.sql
-- Mô tả: Rollback cho 010_concurrency_and_transactions_all.sql
--        Xóa các Unique Index chống race condition đã tạo (chạy trực tiếp
--        được trong pgAdmin 4 / DBeaver)
-- Hệ quản trị CSDL: PostgreSQL
-- =============================================================================

-- =============================================================================
-- PHẦN 1: XÓA CÁC RÀNG BUỘC DUY NHẤT (UNIQUE INDEX)
-- =============================================================================

-- 1.4. [notification_service_2]
DROP INDEX IF EXISTS uq_job_notifications_cand_job;

-- 1.3. [recruiter_service_2]
DROP INDEX IF EXISTS uq_recruiter_profiles_account_id;

-- 1.2. [candidate_service_2]
DROP INDEX IF EXISTS uq_candidate_profiles_account_id;

-- 1.1. [auth_service_3, candidate_service_2, recruiter_service_2]
DROP INDEX IF EXISTS uq_companies_tax_code_not_null;
DROP INDEX IF EXISTS uq_companies_lower_name;
DROP INDEX IF EXISTS uq_recruiter_profiles_lower_work_email;
DROP INDEX IF EXISTS uq_accounts_phone_not_null;
DROP INDEX IF EXISTS uq_accounts_username;
DROP INDEX IF EXISTS uq_accounts_lower_email;

-- =============================================================================
-- PHẦN 2: CẬP NHẬT THỐNG KÊ CHO POSTGRESQL QUERY PLANNER
-- =============================================================================

ANALYZE;
