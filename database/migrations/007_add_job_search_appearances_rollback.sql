-- =============================================================================
-- Rollback Migration 007: Xóa cột search_appearances_count trên job_posts
-- =============================================================================

BEGIN;

ALTER TABLE job_posts
    DROP COLUMN IF EXISTS search_appearances_count;

COMMIT;
