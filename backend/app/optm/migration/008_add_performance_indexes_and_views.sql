-- =============================================================================
-- File: 003_add_performance_indexes_and_views.sql
-- Mô tả: Migration tối ưu hiệu năng cho cả 7 file SQL (Index, Partial Index,
--        GIN Trigram Index, Materialized View và mẫu truy vấn đã viết lại).
-- Hệ quản trị CSDL: PostgreSQL
-- Lưu ý:
--   - Chạy CREATE INDEX   NGOÀI block transaction (BEGIN...COMMIT)
--     trên môi trường Production để tránh khóa ghi (write lock) trên bảng lớn.
--   - Đảm bảo extension pg_trgm đã được bật nếu dùng tìm kiếm ILIKE '%...%'.
-- =============================================================================


-- =============================================================================
-- PHẦN 1: EXTENSION & CHỈ MỤC (INDEXES)
-- =============================================================================

-- Bật extension hỗ trợ tìm kiếm chuỗi con ILIKE '%...%' bằng GIN Trigram Index
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- -----------------------------------------------------------------------------
-- 1.1. Cho auth_service & statistics_admin_overview (bảng auth_logs ~50.000 dòng)
-- -----------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_auth_logs_failed_ip_time
ON auth_logs (ip_address, created_at DESC)
WHERE event_type = 'LOGIN_FAILED';

CREATE INDEX   IF NOT EXISTS idx_auth_logs_failed_acc_time
ON auth_logs (account_id, created_at DESC)
WHERE event_type = 'LOGIN_FAILED';

-- -----------------------------------------------------------------------------
-- 1.2. Cho bảng sessions (~20.000 dòng): đếm phiên active & thu hồi phiên nhanh
-- -----------------------------------------------------------------------------
CREATE INDEX   IF NOT EXISTS idx_sessions_active_account
ON sessions (account_id, expires_at)
WHERE is_revoked = FALSE;

-- -----------------------------------------------------------------------------
-- 1.3. Cho job_posts (~10.000 dòng): search_jobs, get_pending_jobs, kiểm duyệt
-- -----------------------------------------------------------------------------
CREATE INDEX   IF NOT EXISTS idx_job_posts_approved_created
ON job_posts (created_at DESC, job_type, workplace_type)
WHERE approval_status = 'APPROVED';

CREATE INDEX   IF NOT EXISTS idx_job_posts_pending_created
ON job_posts (created_at DESC)
WHERE approval_status = 'PENDING';

CREATE INDEX   IF NOT EXISTS idx_job_posts_recruiter_status_created
ON job_posts (recruiter_id, approval_status, created_at DESC);

CREATE INDEX   IF NOT EXISTS idx_job_posts_status_approved_at
ON job_posts (approval_status, COALESCE(approved_at, created_at) DESC);

-- GIN Trigram Index cho tìm kiếm từ khóa ILIKE '%...%'
CREATE INDEX   IF NOT EXISTS idx_job_posts_title_trgm
ON job_posts USING GIN (title gin_trgm_ops);

CREATE INDEX   IF NOT EXISTS idx_job_posts_position_trgm
ON job_posts USING GIN (position gin_trgm_ops);

CREATE INDEX   IF NOT EXISTS idx_addresses_city_trgm
ON addresses USING GIN (city gin_trgm_ops);

-- -----------------------------------------------------------------------------
-- 1.4. Cho notification_service (job_notifications & other_notifications)
-- -----------------------------------------------------------------------------
CREATE INDEX   IF NOT EXISTS idx_other_notif_unread
ON other_notifications (account_id, created_at DESC)
WHERE is_read = FALSE;

CREATE INDEX   IF NOT EXISTS idx_job_notif_unread
ON job_notifications (candidate_id, created_at DESC)
WHERE is_read = FALSE;

CREATE INDEX   IF NOT EXISTS idx_other_notif_account_created
ON other_notifications (account_id, created_at DESC);

CREATE INDEX   IF NOT EXISTS idx_job_notif_cand_created
ON job_notifications (candidate_id, created_at DESC);

-- -----------------------------------------------------------------------------
-- 1.5. Cho matched_results (>= 100.000 dòng) & cv_analyses (~10.000 dòng)
-- -----------------------------------------------------------------------------
CREATE INDEX   IF NOT EXISTS idx_matched_results_created_score
ON matched_results (created_at DESC, overall_score);

CREATE INDEX   IF NOT EXISTS idx_matched_results_job_created
ON matched_results (job_post_id, created_at DESC);

CREATE INDEX   IF NOT EXISTS idx_matched_results_missing_skills_gin
ON matched_results USING GIN (missing_skills);

CREATE INDEX   IF NOT EXISTS idx_cv_analyses_created_exec
ON cv_analyses (created_at DESC)
WHERE execution_time_ms IS NOT NULL;

-- -----------------------------------------------------------------------------
-- 1.6. Cho activity_logs (>= 100.000 dòng), system_error_logs, search_history
-- -----------------------------------------------------------------------------
CREATE INDEX   IF NOT EXISTS idx_activity_logs_job_stats
ON activity_logs (target_entity, target_id, action_type, created_at DESC)
WHERE target_entity = 'JOB_POST';

CREATE INDEX   IF NOT EXISTS idx_system_error_logs_created_sev
ON system_error_logs (created_at DESC, severity, service_name);

CREATE INDEX   IF NOT EXISTS idx_search_history_created_at
ON search_history (created_at DESC);

CREATE INDEX   IF NOT EXISTS idx_search_history_keyword_trgm
ON search_history USING GIN (keyword gin_trgm_ops);

CREATE INDEX   IF NOT EXISTS idx_search_history_domain_city
ON search_history (domain_id, city);

-- -----------------------------------------------------------------------------
-- 1.7. Cho bảng phụ thường xuyên JOIN / COUNT
-- -----------------------------------------------------------------------------
CREATE INDEX   IF NOT EXISTS idx_saved_jobs_cand_created
ON saved_jobs (candidate_id, created_at DESC);

CREATE INDEX   IF NOT EXISTS idx_resumes_cand_created
ON resumes (candidate_id, created_at DESC);


-- =============================================================================
-- PHẦN 2: MATERIALIZED VIEW CHO THỐNG KÊ KHOẢNG TRỐNG KỸ NĂNG
-- Mục đích: Giảm chi phí giải nén JSONB missing_skills trên >= 100.000 dòng
-- =============================================================================

CREATE MATERIALIZED VIEW IF NOT EXISTS mv_daily_skill_gaps AS
SELECT
    DATE(mr.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh') AS stat_date,
    js.skill_id,
    s.skill_name,
    js.requirement_type,
    COUNT(*) AS required_pairs,
    COUNT(*) FILTER (
        WHERE mr.missing_skills IS NOT NULL
          AND jsonb_typeof(mr.missing_skills) = 'array'
          AND EXISTS (
              SELECT 1
              FROM jsonb_array_elements(mr.missing_skills) elem
              WHERE (
                  jsonb_typeof(elem) = 'object'
                  AND (elem->>'skill_id') ~ '^[0-9]+$'
                  AND (elem->>'skill_id')::INT = js.skill_id
              ) OR (
                  jsonb_typeof(elem) = 'string'
                  AND LOWER(TRIM(elem #>> '{}')) = LOWER(TRIM(s.skill_name))
              )
          )
    ) AS missing_pairs
FROM matched_results mr
JOIN job_skills js ON js.job_post_id = mr.job_post_id
JOIN skills s ON s.skill_id = js.skill_id
GROUP BY stat_date, js.skill_id, s.skill_name, js.requirement_type;

-- Bắt buộc có UNIQUE INDEX để dùng được REFRESH MATERIALIZED VIEW  
CREATE UNIQUE INDEX IF NOT EXISTS idx_mv_daily_skill_gaps
ON mv_daily_skill_gaps (stat_date, skill_id, requirement_type);

-- Lệnh làm mới định kỳ (chạy qua cron / background worker mỗi 10-15 phút):
-- REFRESH MATERIALIZED VIEW   mv_daily_skill_gaps;


-- =============================================================================
-- PHẦN 3: CÁC TRUY VẤN ĐÃ ĐƯỢC TỐIƯU (DÙNG THAY THẾ TRONG SERVICE LAYER)
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 3.1. [statistics_admin_overview_service] admin_growth_statistics (3.8)
--      Thay 4 subquery lồng nhau bằng GROUP BY 1 lần + LEFT JOIN với CTE weeks
-- -----------------------------------------------------------------------------
/*
WITH weeks AS (
    SELECT generate_series(
        DATE_TRUNC('week', :start_dt AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE,
        DATE_TRUNC('week', :end_dt AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE,
        INTERVAL '1 week'
    )::DATE AS week_start
),
acc_stats AS (
    SELECT
        DATE_TRUNC('week', a.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE AS week_start,
        COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'CANDIDATE') AS new_candidates,
        COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'RECRUITER') AS new_recruiters
    FROM accounts a
    JOIN account_roles ar ON ar.account_id = a.account_id
    JOIN roles r ON r.role_id = ar.role_id
    WHERE a.created_at >= :start_dt
      AND a.created_at < :end_dt
      AND r.role_name IN ('CANDIDATE', 'RECRUITER')
    GROUP BY week_start
),
res_stats AS (
    SELECT
        DATE_TRUNC('week', created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE AS week_start,
        COUNT(*) AS resumes_uploaded
    FROM resumes
    WHERE created_at >= :start_dt
      AND created_at < :end_dt
    GROUP BY week_start
),
job_stats AS (
    SELECT
        DATE_TRUNC('week', created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE AS week_start,
        COUNT(*) AS new_job_posts
    FROM job_posts
    WHERE created_at >= :start_dt
      AND created_at < :end_dt
    GROUP BY week_start
)
SELECT
    w.week_start,
    TO_CHAR(w.week_start, 'DD/MM') AS label,
    COALESCE(a.new_candidates, 0) AS new_candidates,
    COALESCE(a.new_recruiters, 0) AS new_recruiters,
    COALESCE(r.resumes_uploaded, 0) AS resumes_uploaded,
    COALESCE(j.new_job_posts, 0) AS new_job_posts
FROM weeks w
LEFT JOIN acc_stats a ON a.week_start = w.week_start
LEFT JOIN res_stats r ON r.week_start = w.week_start
LEFT JOIN job_stats j ON j.week_start = w.week_start
ORDER BY w.week_start ASC;
*/

-- -----------------------------------------------------------------------------
-- 3.2. [statistics_admin_users_service] admin_list_candidates (1.2 - COUNT)
--      Bỏ 2 CTE thừa (saved_stat, activity_stat) vì câu COUNT(*) không dùng tới
-- -----------------------------------------------------------------------------
/*
WITH cv_stat AS (
    SELECT
        r.candidate_id,
        COUNT(DISTINCT r.resume_id) AS resumes_count,
        COUNT(DISTINCT ca.analysis_id) AS analyzed_cv_count
    FROM resumes r
    LEFT JOIN cv_analyses ca ON ca.resume_id = r.resume_id
    GROUP BY r.candidate_id
)
SELECT COUNT(*)
FROM candidate_profiles cp
JOIN accounts a ON a.account_id = cp.account_id
LEFT JOIN cv_stat ON cv_stat.candidate_id = cp.candidate_id
WHERE 1=1
  -- AND (cp.full_name ILIKE :kw OR a.email ILIKE :kw OR a.username ILIKE :kw)
  -- AND a.status = :acc_status
  -- AND COALESCE(cv_stat.resumes_count, 0) > 0
;
*/

-- -----------------------------------------------------------------------------
-- 3.3. [statistics_admin_users_service] admin_list_recruiters (5.2 - COUNT)
--      Bỏ CTE thừa job_stat vì câu COUNT(*) không dùng tới
-- -----------------------------------------------------------------------------
/*
SELECT COUNT(*)
FROM recruiter_profiles rp
JOIN companies c ON c.company_id = rp.company_id
JOIN accounts a ON a.account_id = rp.account_id
WHERE 1=1
  -- AND (c.name ILIKE :kw OR c.tax_code ILIKE :kw OR rp.full_name ILIKE :kw OR rp.work_email ILIKE :kw OR a.email ILIKE :kw)
  -- AND c.verification_status = :ver_status
  -- AND a.status = :acc_status
;
*/

-- -----------------------------------------------------------------------------
-- 3.4. [statistics_admin_users_service] Batch Insert other_notifications
--      Thay vòng lặp INSERT ở admin_verify_company_tax_code / admin_reject_company_tax_code
-- -----------------------------------------------------------------------------
/*
INSERT INTO other_notifications (account_id, notification_type, title, message)
SELECT account_id, 'SYSTEM_ANNOUNCEMENT', :title, :message
FROM recruiter_profiles
WHERE company_id = :company_id;
*/
