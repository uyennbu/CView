-- =============================================================================
-- File: statistics_admin_users_service_v2.sql
-- Mô tả: Các câu truy vấn đã cập nhật/refactor từ statistics_admin_users_service.sql (khớp với test_all_services-v2.py)
-- Hệ quản trị CSDL: PostgreSQL
-- =============================================================================

-- [admin_list_candidates] 1.2 & 1.3 (REFACTOR: Phân trang trước + LATERAL JOIN)
WITH page_candidates AS (
    SELECT cp.candidate_id, a.account_id, a.username, cp.full_name, a.email,
           a.status AS raw_status, a.created_at AS joined_at, cp.address_id,
           COUNT(*) OVER() AS total_count
    FROM candidate_profiles cp
    JOIN accounts a ON a.account_id = cp.account_id
    ORDER BY a.created_at DESC
    LIMIT :limit OFFSET :offset
)
SELECT pc.candidate_id, pc.full_name, COALESCE(cv.resumes_count, 0) AS resumes_count,
       COALESCE(sv.saved_jobs_count, 0) AS saved_jobs_count, pc.total_count
FROM page_candidates pc
LEFT JOIN LATERAL (
    SELECT COUNT(DISTINCT r.resume_id) AS resumes_count
    FROM resumes r WHERE r.candidate_id = pc.candidate_id
) cv ON TRUE
LEFT JOIN LATERAL (
    SELECT COUNT(*) AS saved_jobs_count
    FROM saved_jobs sj WHERE sj.candidate_id = pc.candidate_id
) sv ON TRUE
ORDER BY pc.joined_at DESC;
