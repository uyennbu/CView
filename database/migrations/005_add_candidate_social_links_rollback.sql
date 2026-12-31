-- =============================================================================
-- Rollback Migration 005: Xóa cột social_links trên candidate_profiles
-- =============================================================================

BEGIN;

ALTER TABLE candidate_profiles
    DROP COLUMN IF EXISTS social_links;

COMMIT;
