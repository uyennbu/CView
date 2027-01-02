-- =============================================================================
-- File: candidate_service_v2.sql
-- Mô tả: Các câu truy vấn đã cập nhật/refactor từ candidate_service.sql (khớp với test_all_services-v2.py)
-- Hệ quản trị CSDL: PostgreSQL
-- =============================================================================

-- [get_candidate_profile] 1.x (REFACTOR: JOIN)
SELECT a.account_id, a.username, a.email, a.phone_number, a.status,
       cp.candidate_id, cp.full_name, cp.current_job_title,
       addr.city, addr.country
FROM accounts a
LEFT JOIN candidate_profiles cp ON cp.account_id = a.account_id
LEFT JOIN addresses addr ON addr.address_id = cp.address_id
WHERE a.account_id = :account_id;

-- [get_candidate_saved_jobs] 3.2 & 3.3 (REFACTOR: WINDOW COUNT)
SELECT jp.job_post_id, jp.title, c.name AS company_name, a.city,
       sj.created_at AS saved_at, COUNT(*) OVER() AS total_count
FROM saved_jobs sj
JOIN job_posts jp ON sj.job_post_id = jp.job_post_id
JOIN companies c ON jp.company_id = c.company_id
LEFT JOIN addresses a ON jp.address_id = a.address_id
WHERE sj.candidate_id = :candidate_id
ORDER BY sj.created_at DESC
LIMIT :limit OFFSET :offset;
