-- =============================================================================
-- File: recruiter_service_final.sql
-- Mô tả: Phiên bản chuẩn nhất (gộp JOIN profile, CTE ép kiểu, giữ đầy đủ update)
--        Kết hợp từ recruiter_service.sql và recruiter_service_2_opt.sql
-- Hệ quản trị CSDL: PostgreSQL
-- =============================================================================


-- =============================================================================
-- HÀM 1: get_recruiter_profile(db, account_id)
-- Mô tả: Gộp 4 câu SELECT thành 1 JOIN duy nhất
-- =============================================================================
SELECT
    a.account_id,
    a.username,
    a.email,
    a.phone_number AS account_phone,
    a.status,
    rp.recruiter_id,
    rp.full_name,
    rp.job_title,
    rp.work_email,
    rp.phone_number AS recruiter_phone,
    c.company_id,
    c.name AS company_name,
    c.tax_code,
    c.website,
    c.logo_url,
    c.industry,
    c.verification_status,
    addr.address_id,
    addr.street_address,
    addr.ward,
    addr.city,
    addr.country
FROM accounts a
JOIN recruiter_profiles rp ON rp.account_id = a.account_id
JOIN companies c ON c.company_id = rp.company_id
LEFT JOIN addresses addr ON addr.address_id = c.address_id
WHERE a.account_id = :account_id;


-- =============================================================================
-- HÀM 2: update_recruiter_profile(db, account_id, payload)
-- =============================================================================
-- [2.1] Kiểm tra trùng email công vụ (work_email) với nhà tuyển dụng khác
SELECT recruiter_id
FROM recruiter_profiles
WHERE work_email = :work_email_clean
  AND recruiter_id != :recruiter_id
LIMIT 1;

-- [2.2] Kiểm tra trùng số điện thoại trên bảng accounts
SELECT account_id
FROM accounts
WHERE phone_number = :phone_clean
  AND account_id != :account_id
LIMIT 1;

-- [2.3] Kiểm tra trùng tên doanh nghiệp / mã số thuế với công ty khác
SELECT company_id, name, tax_code
FROM companies
WHERE (name = :cname OR tax_code = :tcode)
  AND company_id != :company_id
LIMIT 1;

-- [2.4] Cập nhật hoặc tạo mới địa chỉ trụ sở
UPDATE addresses
SET street_address = :street_address,
    ward = :ward,
    city = :city,
    country = :country
WHERE address_id = :address_id;

INSERT INTO addresses (street_address, ward, city, country)
VALUES (:street_address, :ward, :city, :country)
RETURNING address_id;

-- [2.5] Cập nhật số điện thoại trên bảng accounts (nếu không trùng)
UPDATE accounts
SET phone_number = :phone_clean
WHERE account_id = :account_id;

-- [2.6] Cập nhật hồ sơ nhà tuyển dụng (RETURNING bỏ db.refresh dư thừa)
UPDATE recruiter_profiles
SET full_name = :full_name,
    job_title = :job_title,
    work_email = :work_email,
    phone_number = :phone_number
WHERE recruiter_id = :recruiter_id
RETURNING recruiter_id, full_name, job_title, work_email, phone_number;

-- [2.7] Cập nhật doanh nghiệp (đặt verification_status = 'PENDING' nếu đổi name hoặc tax_code)
UPDATE companies
SET name = :name,
    tax_code = :tax_code,
    website = :website,
    logo_url = :logo_url,
    industry = :industry,
    verification_status = :verification_status,
    address_id = :address_id
WHERE company_id = :company_id
RETURNING company_id, name, tax_code, website, logo_url, industry, verification_status, address_id;


-- =============================================================================
-- HÀM 3: get_recruiter_statistics(db, account_id)
-- Mô tả: Gom & ép kiểu job_post_id::VARCHAR trong CTE trước khi JOIN với activity_logs
-- =============================================================================
SELECT recruiter_id
FROM recruiter_profiles
WHERE account_id = :account_id;

WITH recruiter_jobs AS (
    SELECT job_post_id::VARCHAR AS job_id_str
    FROM job_posts
    WHERE recruiter_id = :recruiter_id
)
SELECT
    DATE(al.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh') AS log_date,
    COUNT(*) AS cnt
FROM activity_logs al
JOIN recruiter_jobs rj ON al.target_id = rj.job_id_str
WHERE al.target_entity = 'JOB_POST'
  AND al.action_type IN ('VIEW_JOB', 'SAVE_JOB', 'APPLY_JOB')
  AND al.created_at >= NOW() - INTERVAL '190 days'
GROUP BY log_date;
