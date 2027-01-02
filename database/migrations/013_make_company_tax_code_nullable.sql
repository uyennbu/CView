-- Migration 013: Cho phép mã số thuế (tax_code) của doanh nghiệp có thể để trống khi đăng ký,
-- nhưng bắt buộc có tax_code khi trạng thái xác thực là VERIFIED
ALTER TABLE public.companies
    ALTER COLUMN tax_code DROP NOT NULL;

ALTER TABLE public.companies
    DROP CONSTRAINT IF EXISTS chk_companies_tax_code;

ALTER TABLE public.companies
    ADD CONSTRAINT chk_companies_tax_code
    CHECK (tax_code IS NULL OR tax_code ~ '^[0-9]{10}(-[0-9]{3})?$');

ALTER TABLE public.companies
    DROP CONSTRAINT IF EXISTS chk_companies_verified_requires_tax_code;

ALTER TABLE public.companies
    ADD CONSTRAINT chk_companies_verified_requires_tax_code
    CHECK (verification_status <> 'VERIFIED' OR tax_code IS NOT NULL);
