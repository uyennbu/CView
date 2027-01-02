-- Rollback 012: Xóa các cột tùy chọn thông báo
ALTER TABLE public.candidate_profiles
    DROP COLUMN IF EXISTS web_job_alerts_enabled;

ALTER TABLE public.recruiter_profiles
    DROP COLUMN IF EXISTS notify_job_approval,
    DROP COLUMN IF EXISTS notify_company_verification,
    DROP COLUMN IF EXISTS notify_new_applications;
