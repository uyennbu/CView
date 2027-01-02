-- =============================================================================
-- Rollback Migration 008
-- =============================================================================

BEGIN;

DROP INDEX IF EXISTS idx_cv_analyses_domain_created;
DROP INDEX IF EXISTS idx_search_history_domain_created;
DROP INDEX IF EXISTS idx_candidate_profiles_email_alerts;

ALTER TABLE job_notifications
    DROP COLUMN IF EXISTS email_sent_at;

ALTER TABLE candidate_profiles
    DROP COLUMN IF EXISTS email_job_alerts_enabled;

COMMIT;
