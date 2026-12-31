-- =============================================================================
-- Migration 007: Thêm cột đếm số lượt xuất hiện khi tìm kiếm trên job_posts
-- =============================================================================

BEGIN;

ALTER TABLE job_posts
    ADD COLUMN IF NOT EXISTS search_appearances_count BIGINT NOT NULL DEFAULT 0;

COMMIT;
