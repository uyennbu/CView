-- =============================================================================
-- File: job_service_v2.sql
-- Mô tả: Các câu truy vấn đã cập nhật/refactor từ job_service.sql (khớp với test_all_services-v2.py)
-- Hệ quản trị CSDL: PostgreSQL
-- =============================================================================

-- [search_jobs] 12.3 (REFACTOR: Chọn cột cần thiết + JOIN sẵn)
SELECT
    jp.job_post_id, jp.title, jp.position, jp.job_type, jp.workplace_type,
    jp.salary_min, jp.salary_max, jp.is_salary_negotiable, jp.deadline, jp.created_at,
    c.name AS company_name, c.logo_url, a.city
FROM job_posts jp
JOIN companies c ON c.company_id = jp.company_id
LEFT JOIN addresses a ON a.address_id = jp.address_id
WHERE jp.approval_status = 'APPROVED'
  AND (jp.deadline IS NULL OR jp.deadline > NOW())
ORDER BY jp.created_at DESC
LIMIT :limit OFFSET :offset;

-- [search_jobs] 12.3b (Tìm kiếm theo tiêu đề)
SELECT jp.job_post_id, jp.title
FROM job_posts jp
WHERE jp.approval_status = 'APPROVED'
  AND jp.title ILIKE :kw_pattern
LIMIT :limit;
