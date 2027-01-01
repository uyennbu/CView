-- =============================================================================
-- File: recruiter_service_v2.sql
-- Mô tả: Các câu truy vấn đã cập nhật/refactor từ recruiter_service.sql (khớp với test_all_services-v2.py)
-- Hệ quản trị CSDL: PostgreSQL
-- =============================================================================

-- [get_recruiter_profile] 1.x (REFACTOR: JOIN)
SELECT a.account_id, a.username, a.email, rp.recruiter_id, rp.full_name,
       c.company_id, c.name AS company_name, addr.city
FROM accounts a
JOIN recruiter_profiles rp ON rp.account_id = a.account_id
JOIN companies c ON c.company_id = rp.company_id
LEFT JOIN addresses addr ON addr.address_id = c.address_id
WHERE a.account_id = :account_id;

-- [get_recruiter_statistics] 3.2a (REFACTOR: Materialized View)
SELECT log_date, cnt
FROM mv_daily_recruiter_activity
WHERE recruiter_id = :recruiter_id
  AND log_date >= (NOW() AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE - INTERVAL '190 days'
ORDER BY log_date ASC;

-- [get_recruiter_statistics] 3.2b (REFACTOR: CTE ép kiểu trước khi JOIN)
WITH recruiter_jobs AS (
    SELECT job_post_id::VARCHAR AS job_id_str
    FROM job_posts
    WHERE recruiter_id = :recruiter_id
)
SELECT DATE(al.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh') AS log_date, COUNT(*) AS cnt
FROM activity_logs al
JOIN recruiter_jobs rj ON al.target_id = rj.job_id_str
WHERE al.target_entity = 'JOB_POST'
  AND al.action_type IN ('VIEW_JOB', 'SAVE_JOB', 'APPLY_JOB')
  AND al.created_at >= NOW() - INTERVAL '190 days'
GROUP BY log_date;
