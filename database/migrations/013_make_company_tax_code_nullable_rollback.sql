-- Rollback 013: Khôi phục ràng buộc NOT NULL cho tax_code của doanh nghiệp
ALTER TABLE public.companies
    DROP CONSTRAINT IF EXISTS chk_companies_verified_requires_tax_code;

ALTER TABLE public.companies
    DROP CONSTRAINT IF EXISTS chk_companies_tax_code;

ALTER TABLE public.companies
    ADD CONSTRAINT chk_companies_tax_code
    CHECK (tax_code ~ '^[0-9]{10}(-[0-9]{3})?$');

ALTER TABLE public.companies
    ALTER COLUMN tax_code SET NOT NULL;
