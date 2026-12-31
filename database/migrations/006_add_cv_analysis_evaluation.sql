-- =============================================================================
-- Migration 006: Lưu kết quả nhận xét tổng quan LLM trên cv_analyses
-- =============================================================================

BEGIN;

ALTER TABLE cv_analyses
    ADD COLUMN IF NOT EXISTS evaluation JSONB;

COMMIT;
