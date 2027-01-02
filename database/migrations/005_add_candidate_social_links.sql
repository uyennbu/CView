-- =============================================================================
-- Migration 005: Bổ sung liên kết mạng xã hội trên candidate_profiles
-- =============================================================================

BEGIN;

ALTER TABLE candidate_profiles
    ADD COLUMN IF NOT EXISTS social_links JSONB;

COMMIT;
