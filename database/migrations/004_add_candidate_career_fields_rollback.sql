-- =============================================================================
-- Rollback Migration 004: Xóa các cột ngành, trường và kỹ năng trên candidate_profiles
-- =============================================================================

BEGIN;

ALTER TABLE candidate_profiles
    DROP COLUMN IF EXISTS skills,
    DROP COLUMN IF EXISTS education_school,
    DROP COLUMN IF EXISTS education_major;

COMMIT;
