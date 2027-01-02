-- =============================================================================
-- File: recruiter_service.sql
-- Mô tả: Tổng hợp toàn bộ các câu truy vấn SQL (bao gồm SQL thuần và SQL tương đương từ SQLAlchemy ORM) từ recruiter_service_2.py
-- Hệ quản trị CSDL: PostgreSQL
-- =============================================================================


-- =============================================================================
-- HÀM 1: get_recruiter_profile(db, account_id)
-- Mô tả: Lấy chi tiết hồ sơ Nhà tuyển dụng, thông tin pháp nhân Doanh nghiệp và địa chỉ trụ sở
-- =============================================================================

-- [get_recruiter_profile] 1.1: Lấy thông tin tài khoản (db.get(Account, account_id))
SELECT *
FROM accounts
WHERE account_id = :account_id;

-- [get_recruiter_profile] 1.2: Lấy hồ sơ nhà tuyển dụng theo account_id
SELECT *
FROM recruiter_profiles
WHERE account_id = :account_id
LIMIT 1;

-- [get_recruiter_profile] 1.3: Lấy thông tin doanh nghiệp (db.get(Company, recruiter.company_id))
SELECT *
FROM companies
WHERE company_id = :company_id;

-- [get_recruiter_profile] 1.4: Lấy địa chỉ trụ sở doanh nghiệp (nếu company.address_id IS NOT NULL)
SELECT *
FROM addresses
WHERE address_id = :address_id;


-- =============================================================================
-- HÀM 2: update_recruiter_profile(db, account_id, payload)
-- Mô tả: Cập nhật thông tin nhà tuyển dụng (recruiter_profiles), công ty (companies) và địa chỉ (addresses) trong 1 transaction
-- =============================================================================

-- [update_recruiter_profile] 2.1: Lấy thông tin tài khoản (db.get(Account, account_id))
SELECT *
FROM accounts
WHERE account_id = :account_id;

-- [update_recruiter_profile] 2.2: Lấy hồ sơ nhà tuyển dụng theo account_id
SELECT *
FROM recruiter_profiles
WHERE account_id = :account_id
LIMIT 1;

-- [update_recruiter_profile] 2.3: Lấy thông tin doanh nghiệp (db.get(Company, recruiter.company_id))
SELECT *
FROM companies
WHERE company_id = :company_id;

-- [update_recruiter_profile] 2.4: Lấy địa chỉ trụ sở hiện tại (nếu company.address_id IS NOT NULL)
SELECT *
FROM addresses
WHERE address_id = :address_id;

-- [update_recruiter_profile] 2.5: Kiểm tra trùng email công vụ (work_email) với nhà tuyển dụng khác
SELECT *
FROM recruiter_profiles
WHERE work_email = :work_email_clean
  AND recruiter_id != :recruiter_id
LIMIT 1;

-- [update_recruiter_profile] 2.6: Kiểm tra trùng số điện thoại trên bảng accounts (để đồng bộ phone_number)
SELECT *
FROM accounts
WHERE phone_number = :phone_clean
  AND account_id != :account_id
LIMIT 1;

-- [update_recruiter_profile] 2.7: Kiểm tra trùng tên doanh nghiệp với công ty khác
SELECT *
FROM companies
WHERE name = :cname
  AND company_id != :company_id
LIMIT 1;

-- [update_recruiter_profile] 2.8: Kiểm tra trùng mã số thuế (tax_code) với công ty khác
SELECT *
FROM companies
WHERE tax_code = :tcode
  AND company_id != :company_id
LIMIT 1;

-- [update_recruiter_profile] 2.9: Cập nhật địa chỉ trụ sở hiện tại (nếu đã có bản ghi address)
UPDATE addresses
SET street_address = :street_address,
    ward = :ward,
    city = :city,
    country = :country
WHERE address_id = :address_id;

-- [update_recruiter_profile] 2.10: Tạo mới địa chỉ trụ sở (nếu chưa có bản ghi address)
INSERT INTO addresses (street_address, ward, city, country)
VALUES (:street_address, :ward, :city, :country)
RETURNING address_id;

-- [update_recruiter_profile] 2.11: Cập nhật số điện thoại trên bảng accounts (nếu không bị trùng)
UPDATE accounts
SET phone_number = :phone_clean
WHERE account_id = :account_id;

-- [update_recruiter_profile] 2.12: Cập nhật thông tin hồ sơ nhà tuyển dụng (các trường thay đổi trong payload)
UPDATE recruiter_profiles
SET full_name = :full_name,
    job_title = :job_title,
    work_email = :work_email,
    phone_number = :phone_number
WHERE recruiter_id = :recruiter_id;

-- [update_recruiter_profile] 2.13: Cập nhật thông tin doanh nghiệp (đặt verification_status = 'PENDING' nếu đổi name hoặc tax_code)
UPDATE companies
SET name = :name,
    tax_code = :tax_code,
    website = :website,
    logo_url = :logo_url,
    industry = :industry,
    verification_status = :verification_status,
    address_id = :address_id
WHERE company_id = :company_id;

-- [update_recruiter_profile] 2.14: Làm mới recruiter, company và account sau khi commit (db.refresh)
SELECT *
FROM recruiter_profiles
WHERE recruiter_id = :recruiter_id;

SELECT *
FROM companies
WHERE company_id = :company_id;

SELECT *
FROM accounts
WHERE account_id = :account_id;

-- [update_recruiter_profile] 2.15: Lấy lại địa chỉ trụ sở để trả về response (nếu company.address_id IS NOT NULL)
SELECT *
FROM addresses
WHERE address_id = :address_id;


-- =============================================================================
-- HÀM 3: get_recruiter_statistics(db, account_id)
-- Mô tả: Thống kê lượt tiếp cận bài đăng theo ngày/tuần/tháng cho Nhà tuyển dụng
-- =============================================================================

-- [get_recruiter_statistics] 3.1: Lấy recruiter_id theo account_id (SQL thuần)
SELECT recruiter_id
FROM recruiter_profiles
WHERE account_id = :account_id;

-- [get_recruiter_statistics] 3.2: Thống kê lượt tương tác bài đăng (VIEW_JOB, SAVE_JOB, APPLY_JOB) theo ngày trong 190 ngày gần nhất (SQL thuần)
SELECT
    DATE(al.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh') AS log_date,
    COUNT(*) AS cnt
FROM activity_logs al
JOIN job_posts jp
  ON al.target_entity = 'JOB_POST'
 AND al.target_id = CAST(jp.job_post_id AS VARCHAR)
WHERE jp.recruiter_id = :recruiter_id
  AND al.action_type IN ('VIEW_JOB', 'SAVE_JOB', 'APPLY_JOB')
  AND al.created_at >= NOW() - INTERVAL '190 days'
GROUP BY log_date;
