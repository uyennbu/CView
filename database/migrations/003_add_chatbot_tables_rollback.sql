-- =============================================================================
-- Migration Rollback: 003_add_chatbot_tables_rollback.sql
-- Mục đích: Hoàn tác migration 003_add_chatbot_tables.sql
--           Xóa bảng chatbot_messages, chatbot_conversations, trigger, function và index.
-- =============================================================================

BEGIN;

DROP TRIGGER IF EXISTS trg_chatbot_conv_updated_at ON chatbot_conversations;
DROP FUNCTION IF EXISTS fn_set_chatbot_updated_at();

DROP INDEX IF EXISTS idx_chatbot_msg_conv_created;
DROP INDEX IF EXISTS idx_chatbot_conv_account_updated;

DROP TABLE IF EXISTS chatbot_messages CASCADE;
DROP TABLE IF EXISTS chatbot_conversations CASCADE;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.tables
        WHERE table_schema = 'public' AND table_name = 'schema_migrations'
    ) THEN
        DELETE FROM schema_migrations WHERE version IN ('003', '003_add_chatbot_tables');
    END IF;
END $$;

COMMIT;
