-- =============================================================================
-- File: statistics_admin_overview_service_final.sql
-- Mô tả: Phiên bản chuẩn nhất (đầy đủ 11 hàm + tối ưu MV & CTE từ bản _opt)
--        Kết hợp từ statistics_admin_overview_service.sql và ..._2_opt.sql
-- Hệ quản trị CSDL: PostgreSQL
-- Lưu ý schema: Cần Materialized View mv_daily_skill_gaps (có lịch refresh định kỳ)
-- =============================================================================


-- =============================================================================
-- HÀM 1: admin_moderation_statistics(db, days=30, sla_hours=24)
-- =============================================================================
SELECT
    COUNT(*) AS pending_total,
    COUNT(*) FILTER (WHERE created_at < NOW() - (:sla_hours * INTERVAL '1 hour')) AS overdue_sla
FROM job_posts
WHERE approval_status = 'PENDING';

SELECT
    COUNT(*) FILTER (WHERE approval_status = 'APPROVED') AS approved_count,
    COUNT(*) FILTER (WHERE approval_status = 'REJECTED') AS rejected_count
FROM job_posts
WHERE approval_status IN ('APPROVED', 'REJECTED')
  AND COALESCE(approved_at, created_at) >= NOW() - (:days * INTERVAL '1 day');

SELECT
    COALESCE(
        NULLIF(SUBSTRING(rejection_reason FROM '^\[([^\]]+)\]'), ''),
        NULLIF(TRIM(rejection_reason), ''),
        'Lý do khác'
    ) AS reason_label,
    COUNT(*) AS cnt
FROM job_posts
WHERE approval_status = 'REJECTED'
  AND COALESCE(approved_at, created_at) >= NOW() - (:days * INTERVAL '1 day')
GROUP BY reason_label
ORDER BY cnt DESC
LIMIT 5;


-- =============================================================================
-- HÀM 2: admin_statistics(db, start_date, end_date, only_overdue, queue_limit, sla_hours)
-- =============================================================================
-- [2.1] SLA & Pending jobs KPI
SELECT
    COUNT(*) AS total,
    COUNT(*) FILTER (WHERE created_at < NOW() - (:sla_hours * INTERVAL '1 hour')) AS overdue_24h
FROM job_posts
WHERE approval_status = 'PENDING';

-- [2.2] Users KPI (Số tài khoản ACTIVE theo vai trò)
SELECT
    COUNT(DISTINCT a.account_id) AS total_active_accounts,
    COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'CANDIDATE') AS candidates_count,
    COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'RECRUITER') AS recruiters_count
FROM accounts a
JOIN account_roles ar ON ar.account_id = a.account_id
JOIN roles r ON r.role_id = ar.role_id
WHERE a.status = 'ACTIVE'
  AND r.role_name IN ('CANDIDATE', 'RECRUITER');

-- [2.3] Tổng số lượt phân tích CV
SELECT COUNT(*) AS total_analyses
FROM cv_analyses
WHERE created_at BETWEEN :start_dt AND :end_dt;

-- [2.4] Chất lượng ghép cặp (Matching Quality)
SELECT
    COUNT(*) AS total_pairs,
    COALESCE(ROUND(AVG(overall_score), 1), 0.0) AS avg_score,
    COUNT(*) FILTER (WHERE overall_score < 50) AS below_50,
    COUNT(*) FILTER (WHERE overall_score >= 50 AND overall_score < 70) AS from_50_to_70,
    COUNT(*) FILTER (WHERE overall_score >= 70 AND overall_score <= 85) AS from_70_to_85,
    COUNT(*) FILTER (WHERE overall_score > 85) AS above_85
FROM matched_results
WHERE created_at BETWEEN :start_dt AND :end_dt;

-- [2.5] Độ trễ trung bình phân tích CV trong 24h
SELECT COALESCE(ROUND(AVG(execution_time_ms)), 0)
FROM cv_analyses
WHERE created_at >= NOW() - INTERVAL '24 hours'
  AND execution_time_ms IS NOT NULL;

-- [2.6] Tổng hợp sự cố hệ thống trong 24h
SELECT
    COUNT(*) FILTER (WHERE severity = 'CRITICAL') AS critical,
    COUNT(*) FILTER (WHERE severity = 'ERROR') AS error,
    COUNT(*) FILTER (WHERE severity = 'WARNING') AS warning
FROM system_error_logs
WHERE created_at >= NOW() - INTERVAL '24 hours';

-- [2.7] Top 5 sự cố hệ thống gần nhất trong 24h
SELECT
    error_id,
    TO_CHAR(created_at AT TIME ZONE 'Asia/Ho_Chi_Minh', 'HH24:MI') AS time,
    service_name,
    error_code,
    severity,
    created_at
FROM system_error_logs
WHERE created_at >= NOW() - INTERVAL '24 hours'
ORDER BY created_at DESC
LIMIT 5;

-- [2.8] Hàng đợi ưu tiên kiểm duyệt (Priority Queue)
SELECT
    jp.job_post_id, jp.title, jp.salary_min, jp.salary_max, jp.is_salary_negotiable,
    jp.created_at,
    EXTRACT(EPOCH FROM (NOW() - jp.created_at))::INT / 60 AS waiting_minutes,
    (jp.created_at < NOW() - (:sla_hours * INTERVAL '1 hour')) AS is_sla_overdue,
    c.company_id, c.name AS company_name, c.verification_status
FROM job_posts jp
JOIN companies c ON c.company_id = jp.company_id
WHERE jp.approval_status = 'PENDING'
  -- AND jp.created_at < NOW() - (:sla_hours * INTERVAL '1 hour')
ORDER BY jp.created_at ASC
LIMIT :queue_limit;

-- [2.9] Chuỗi dữ liệu tăng trưởng tài khoản theo ngày
SELECT
    DATE(a.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh') AS reg_date,
    COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'CANDIDATE') AS candidates,
    COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'RECRUITER') AS recruiters
FROM accounts a
JOIN account_roles ar ON ar.account_id = a.account_id
JOIN roles r ON r.role_id = ar.role_id
WHERE a.created_at BETWEEN :start_dt AND :end_dt
  AND r.role_name IN ('CANDIDATE', 'RECRUITER')
GROUP BY reg_date
ORDER BY reg_date ASC;

-- [2.10 & 2.11] Số lượng CV tải lên & tin tuyển dụng mới
SELECT COUNT(*) FROM resumes WHERE created_at BETWEEN :start_dt AND :end_dt;
SELECT COUNT(*) FROM job_posts WHERE created_at BETWEEN :start_dt AND :end_dt;

-- [2.12] TỐI ƯU: Top 5 khoảng trống kỹ năng từ Materialized View mv_daily_skill_gaps
SELECT
    skill_id,
    skill_name,
    SUM(required_pairs) AS required_pairs,
    SUM(missing_pairs) AS missing_pairs,
    COALESCE(ROUND(SUM(missing_pairs) * 100.0 / NULLIF(SUM(required_pairs), 0), 1), 0.0) AS missing_rate_pct
FROM mv_daily_skill_gaps
WHERE stat_date BETWEEN (:start_dt AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE
                    AND (:end_dt AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE
  AND requirement_type = 'MANDATORY'
GROUP BY skill_id, skill_name
ORDER BY missing_pairs DESC
LIMIT 5;

-- [2.13] Top 5 IP đăng nhập thất bại bất thường trong 24h (>= 5 lần)
SELECT ip_address, COUNT(*) AS failed_attempts, MAX(created_at) AS last_attempt_at
FROM auth_logs
WHERE event_type = 'LOGIN_FAILED'
  AND created_at >= NOW() - INTERVAL '24 hours'
GROUP BY ip_address
HAVING COUNT(*) >= 5
ORDER BY failed_attempts DESC
LIMIT 5;


-- =============================================================================
-- HÀM 3: admin_growth_statistics(db, start_date, end_date, granularity, company_sort_by, top_companies_limit)
-- =============================================================================
-- [3.8] TỐI ƯU: Sản lượng theo tuần (CTE + LEFT JOIN thay vì 4 correlated subqueries)
WITH weeks AS (
    SELECT generate_series(
        DATE_TRUNC('week', :start_dt AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE,
        DATE_TRUNC('week', :end_dt AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE,
        INTERVAL '1 week'
    )::DATE AS week_start
),
acc_weekly AS (
    SELECT
        DATE_TRUNC('week', a.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE AS week_start,
        COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'CANDIDATE') AS new_candidates,
        COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'RECRUITER') AS new_recruiters
    FROM accounts a
    JOIN account_roles ar ON ar.account_id = a.account_id
    JOIN roles r ON r.role_id = ar.role_id
    WHERE a.created_at BETWEEN :start_dt AND :end_dt
      AND r.role_name IN ('CANDIDATE', 'RECRUITER')
    GROUP BY 1
),
res_weekly AS (
    SELECT
        DATE_TRUNC('week', created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE AS week_start,
        COUNT(*) AS resumes_uploaded
    FROM resumes
    WHERE created_at BETWEEN :start_dt AND :end_dt
    GROUP BY 1
),
job_weekly AS (
    SELECT
        DATE_TRUNC('week', created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE AS week_start,
        COUNT(*) AS new_job_posts
    FROM job_posts
    WHERE created_at BETWEEN :start_dt AND :end_dt
    GROUP BY 1
)
SELECT
    w.week_start,
    TO_CHAR(w.week_start, 'DD/MM') AS label,
    COALESCE(aw.new_candidates, 0) AS new_candidates,
    COALESCE(aw.new_recruiters, 0) AS new_recruiters,
    COALESCE(rw.resumes_uploaded, 0) AS resumes_uploaded,
    COALESCE(jw.new_job_posts, 0) AS new_job_posts
FROM weeks w
LEFT JOIN acc_weekly aw ON aw.week_start = w.week_start
LEFT JOIN res_weekly rw ON rw.week_start = w.week_start
LEFT JOIN job_weekly jw ON jw.week_start = w.week_start
ORDER BY w.week_start ASC;


-- =============================================================================
-- HÀM 8 & 9: admin_approve_job_post / admin_reject_job_post (Atomic UPDATE)
-- =============================================================================
UPDATE job_posts jp
SET approval_status = :new_status, -- 'APPROVED' | 'REJECTED'
    approved_at = NOW(),
    rejection_reason = :rejection_reason
FROM recruiter_profiles rp
WHERE jp.job_post_id = :job_post_id
  AND jp.recruiter_id = rp.recruiter_id
  AND jp.approval_status = 'PENDING'
RETURNING jp.job_post_id, jp.title, rp.account_id AS recruiter_account_id;

INSERT INTO other_notifications (account_id, notification_type, title, message)
VALUES (:account_id, 'JOB_APPROVAL_STATUS', :title, :message);
