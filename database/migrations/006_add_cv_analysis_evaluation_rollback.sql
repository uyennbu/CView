-- =============================================================================
-- Rollback Migration 006: Xóa cột evaluation trên cv_analyses
-- =============================================================================

BEGIN;

ALTER TABLE cv_analyses
    DROP COLUMN IF EXISTS evaluation;

COMMIT;
