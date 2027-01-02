-- =============================================================================
-- File: statistics_admin_overview_service_v2.sql
-- Mô tả: Các câu truy vấn đã cập nhật/refactor từ statistics_admin_overview_service.sql (khớp với test_all_services-v2.py)
-- Hệ quản trị CSDL: PostgreSQL
-- =============================================================================

-- [admin_statistics] 2.4 (REFACTOR: Materialized View mv_daily_matching_quality)
SELECT
    COALESCE(SUM(total_pairs), 0) AS total_pairs,
    COALESCE(ROUND(SUM(sum_score) / NULLIF(SUM(total_pairs), 0), 2), 0.0) AS avg_score,
    COALESCE(SUM(below_50), 0) AS below_50,
    COALESCE(SUM(from_50_to_70), 0) AS from_50_to_70,
    COALESCE(SUM(from_70_to_85), 0) AS from_70_to_85,
    COALESCE(SUM(above_85), 0) AS above_85
FROM mv_daily_matching_quality
WHERE stat_date >= (NOW() AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE - INTERVAL '30 days';

-- [admin_statistics] 2.12 (REFACTOR: Materialized View mv_daily_skill_gaps)
SELECT skill_id, skill_name, SUM(required_pairs) AS required_pairs,
       SUM(missing_pairs) AS missing_pairs,
       COALESCE(ROUND(SUM(missing_pairs) * 100.0 / NULLIF(SUM(required_pairs), 0), 1), 0.0) AS missing_rate_pct
FROM mv_daily_skill_gaps
WHERE stat_date >= (NOW() - INTERVAL '30 days')::DATE
  AND requirement_type = 'MANDATORY'
GROUP BY skill_id, skill_name
ORDER BY missing_pairs DESC
LIMIT 5;
