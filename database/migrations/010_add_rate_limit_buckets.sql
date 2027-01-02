-- Migration 010: Shared PostgreSQL rate limit buckets across workers/restarts
CREATE TABLE IF NOT EXISTS public.rate_limit_buckets (
    bucket_key TEXT PRIMARY KEY,
    window_start TIMESTAMPTZ NOT NULL,
    request_count INTEGER NOT NULL DEFAULT 1
);

CREATE INDEX IF NOT EXISTS idx_rate_limit_buckets_window_start
    ON public.rate_limit_buckets (window_start);
