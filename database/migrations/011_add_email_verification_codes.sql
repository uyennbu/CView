-- Migration 011: Bảng lưu mã OTP xác thực email khi đăng ký tài khoản
CREATE TABLE IF NOT EXISTS public.email_verification_codes (
    code_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) NOT NULL,
    code_hash VARCHAR(64) NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    used_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_email_verification_codes_email
    ON public.email_verification_codes (lower(email), expires_at);
