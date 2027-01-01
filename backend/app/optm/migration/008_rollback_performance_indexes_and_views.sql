-- =============================================================================
-- Rollback Migration: 003_rollback_performance_indexes_and_views.sql
-- Mô tả: Hoàn tác (xóa) toàn bộ Index và Materialized View đã tạo bởi
--        003_add_performance_indexes_and_views.sql để quay về trạng thái cũ.
-- Hệ quản trị CSDL: PostgreSQL
-- Lưu ý triển khai:
--   - Chạy DROP INDEX   NGOÀI block transaction (BEGIN...COMMIT).
--   - Nếu công cụ migration tự động bọc transaction, hãy tắt transaction
--     cho riêng file này (hoặc bỏ từ khóa   trên môi trường dev/staging).
-- =============================================================================


-- =============================================================================
-- PHẦN 1: XÓA MATERIALIZED VIEW
-- =============================================================================

DROP MATERIALIZED VIEW IF EXISTS mv_daily_skill_gaps;
-- (UNIQUE INDEX idx_mv_daily_skill_gaps sẽ tự động bị xóa kèm Materialized View)


-- =============================================================================
-- PHẦN 2: XÓA CÁC CHỈ MỤC (INDEXES)
-- =============================================================================

-- 2.1. Cho auth_logs
DROP INDEX   IF EXISTS idx_auth_logs_failed_ip_time;
DROP INDEX   IF EXISTS idx_auth_logs_failed_acc_time;

-- 2.2. Cho sessions
DROP INDEX   IF EXISTS idx_sessions_active_account;

-- 2.3. Cho job_posts & addresses
DROP INDEX   IF EXISTS idx_job_posts_approved_created;
DROP INDEX   IF EXISTS idx_job_posts_pending_created;
DROP INDEX   IF EXISTS idx_job_posts_recruiter_status_created;
DROP INDEX   IF EXISTS idx_job_posts_status_approved_at;
DROP INDEX   IF EXISTS idx_job_posts_title_trgm;
DROP INDEX   IF EXISTS idx_job_posts_position_trgm;
DROP INDEX   IF EXISTS idx_addresses_city_trgm;

-- 2.4. Cho job_notifications & other_notifications
DROP INDEX   IF EXISTS idx_other_notif_unread;
DROP INDEX   IF EXISTS idx_job_notif_unread;
DROP INDEX   IF EXISTS idx_other_notif_account_created;
DROP INDEX   IF EXISTS idx_job_notif_cand_created;

-- 2.5. Cho matched_results & cv_analyses
DROP INDEX   IF EXISTS idx_matched_results_created_score;
DROP INDEX   IF EXISTS idx_matched_results_job_created;
DROP INDEX   IF EXISTS idx_matched_results_missing_skills_gin;
DROP INDEX   IF EXISTS idx_cv_analyses_created_exec;

-- 2.6. Cho activity_logs, system_error_logs, search_history
DROP INDEX   IF EXISTS idx_activity_logs_job_stats;
DROP INDEX   IF EXISTS idx_system_error_logs_created_sev;
DROP INDEX   IF EXISTS idx_search_history_created_at;
DROP INDEX   IF EXISTS idx_search_history_keyword_trgm;
DROP INDEX   IF EXISTS idx_search_history_domain_city;

-- 2.7. Cho bảng phụ
DROP INDEX   IF EXISTS idx_saved_jobs_cand_created;
DROP INDEX   IF EXISTS idx_resumes_cand_created;

-- (Tùy chọn) Gỡ bỏ extension pg_trgm nếu hệ thống không còn dùng ở bất kỳ nơi nào khác:
-- DROP EXTENSION IF EXISTS pg_trgm;
