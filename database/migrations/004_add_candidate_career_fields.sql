-- =============================================================================
-- Migration 004: Bổ sung ngành học, trường và kỹ năng trên candidate_profiles
-- =============================================================================

BEGIN;

ALTER TABLE candidate_profiles
    ADD COLUMN IF NOT EXISTS education_major VARCHAR(150),
    ADD COLUMN IF NOT EXISTS education_school VARCHAR(200),
    ADD COLUMN IF NOT EXISTS skills JSONB;

COMMIT;
