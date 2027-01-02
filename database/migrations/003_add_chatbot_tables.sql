-- =============================================================================
-- Migration 003: Thêm bảng lưu lịch sử hội thoại Chatbot — chatbot_conversations, chatbot_messages
-- Mục đích: Lưu lịch sử hỏi đáp chatbot và gợi ý cá nhân hóa cho người dùng đã đăng nhập.
-- =============================================================================

BEGIN;

CREATE TABLE IF NOT EXISTS chatbot_conversations (
    conversation_id UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    account_id      UUID            NOT NULL,
    title           VARCHAR(150)    NOT NULL DEFAULT 'Cuộc trò chuyện mới',
    created_at      TIMESTAMPTZ     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMPTZ     NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_chatbot_conv_account
        FOREIGN KEY (account_id) REFERENCES accounts(account_id) ON DELETE CASCADE,
    CONSTRAINT chk_chatbot_conv_dates
        CHECK (updated_at >= created_at)
);

CREATE INDEX IF NOT EXISTS idx_chatbot_conv_account_updated
    ON chatbot_conversations (account_id, updated_at DESC);

CREATE OR REPLACE FUNCTION fn_set_chatbot_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_chatbot_conv_updated_at ON chatbot_conversations;
CREATE TRIGGER trg_chatbot_conv_updated_at
    BEFORE UPDATE ON chatbot_conversations
    FOR EACH ROW
    EXECUTE FUNCTION fn_set_chatbot_updated_at();

CREATE TABLE IF NOT EXISTS chatbot_messages (
    message_id          BIGSERIAL       PRIMARY KEY,
    conversation_id     UUID            NOT NULL,
    sender              VARCHAR(20)     NOT NULL,
    content             TEXT            NOT NULL,
    intent              VARCHAR(50),
    suggested_actions   JSONB,
    suggested_jobs      JSONB,
    created_at          TIMESTAMPTZ     NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_chatbot_msg_conversation
        FOREIGN KEY (conversation_id) REFERENCES chatbot_conversations(conversation_id) ON DELETE CASCADE,
    CONSTRAINT chk_chatbot_msg_sender
        CHECK (sender IN ('USER', 'ASSISTANT'))
);

CREATE INDEX IF NOT EXISTS idx_chatbot_msg_conv_created
    ON chatbot_messages (conversation_id, created_at ASC, message_id ASC);

COMMIT;
