-- =============================================================================
-- Migration 008: Bật/tắt email gợi ý việc làm cho ứng viên & theo dõi email đã gửi
-- =============================================================================

BEGIN;

ALTER TABLE candidate_profiles
    ADD COLUMN IF NOT EXISTS email_job_alerts_enabled BOOLEAN NOT NULL DEFAULT TRUE;

ALTER TABLE job_notifications
    ADD COLUMN IF NOT EXISTS email_sent_at TIMESTAMP WITH TIME ZONE;

CREATE INDEX IF NOT EXISTS idx_candidate_profiles_email_alerts
    ON candidate_profiles (candidate_id)
    WHERE email_job_alerts_enabled = TRUE;

CREATE INDEX IF NOT EXISTS idx_search_history_domain_created
    ON search_history (domain_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_cv_analyses_domain_created
    ON cv_analyses (target_domain_id, created_at DESC);

COMMIT;
