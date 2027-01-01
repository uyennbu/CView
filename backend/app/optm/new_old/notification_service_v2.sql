-- =============================================================================
-- File: notification_service_v2.sql
-- Mô tả: Các câu truy vấn đã cập nhật/refactor từ notification_service.sql (khớp với test_all_services-v2.py)
-- Hệ quản trị CSDL: PostgreSQL
-- =============================================================================

-- [get_unread_count] 6.1, 6.2, 6.3 (REFACTOR: Gộp 1 query)
SELECT
    (SELECT COUNT(*) FROM other_notifications o
     WHERE o.account_id = :account_id AND o.is_read IS FALSE)
  + (SELECT COUNT(*) FROM job_notifications j
     JOIN candidate_profiles cp ON cp.candidate_id = j.candidate_id
     WHERE cp.account_id = :account_id AND j.is_read IS FALSE) AS total_unread;
