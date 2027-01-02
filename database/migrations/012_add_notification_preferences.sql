-- Migration 012: Tùy chọn thông báo trên web/email cho Ứng viên và Nhà tuyển dụng
ALTER TABLE public.candidate_profiles
    ADD COLUMN IF NOT EXISTS web_job_alerts_enabled BOOLEAN NOT NULL DEFAULT TRUE;

ALTER TABLE public.recruiter_profiles
    ADD COLUMN IF NOT EXISTS notify_job_approval BOOLEAN NOT NULL DEFAULT TRUE,
    ADD COLUMN IF NOT EXISTS notify_company_verification BOOLEAN NOT NULL DEFAULT TRUE,
    ADD COLUMN IF NOT EXISTS notify_new_applications BOOLEAN NOT NULL DEFAULT TRUE;
