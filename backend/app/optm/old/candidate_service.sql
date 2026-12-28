-- =============================================================================
-- File: candidate_service.sql
-- Mô tả: Tổng hợp toàn bộ các câu truy vấn SQL (bao gồm SQL thuần và SQL tương đương từ SQLAlchemy ORM) từ candidate_service.py
-- Hệ quản trị CSDL: PostgreSQL
-- =============================================================================


-- =============================================================================
-- HÀM 1: get_candidate_profile(db, account_id)
-- Mô tả: Lấy chi tiết hồ sơ cá nhân và địa chỉ cư trú của Ứng viên theo account_id
-- =============================================================================

-- [get_candidate_profile] 1.1: Lấy thông tin tài khoản (db.get(Account, account_id))
SELECT *
FROM accounts
WHERE account_id = :account_id;

-- [get_candidate_profile] 1.2: Lấy hồ sơ ứng viên theo account_id
SELECT *
FROM candidate_profiles
WHERE account_id = :account_id
LIMIT 1;

-- [get_candidate_profile] 1.3: Tự động khởi tạo hồ sơ mặc định nếu tài khoản chưa có bản ghi candidate_profiles
INSERT INTO candidate_profiles (account_id, full_name, years_of_experience, education_level)
VALUES (:account_id, :username, 0.0, 'BACHELOR')
RETURNING candidate_id, created_at;

-- [get_candidate_profile] 1.4: Làm mới thông tin hồ sơ sau khi commit (db.refresh(profile))
SELECT *
FROM candidate_profiles
WHERE candidate_id = :candidate_id;

-- [get_candidate_profile] 1.5: Lấy địa chỉ cư trú của ứng viên (nếu profile.address_id IS NOT NULL)
SELECT *
FROM addresses
WHERE address_id = :address_id;


-- =============================================================================
-- HÀM 2: update_candidate_profile(db, account_id, payload)
-- Mô tả: Cập nhật hồ sơ cá nhân (candidate_profiles), số điện thoại (accounts) và địa chỉ (addresses) trong 1 transaction
-- =============================================================================

-- [update_candidate_profile] 2.1: Lấy thông tin tài khoản (db.get(Account, account_id))
SELECT *
FROM accounts
WHERE account_id = :account_id;

-- [update_candidate_profile] 2.2: Lấy hồ sơ ứng viên theo account_id
SELECT *
FROM candidate_profiles
WHERE account_id = :account_id
LIMIT 1;

-- [update_candidate_profile] 2.3: Khởi tạo hồ sơ mặc định nếu chưa tồn tại (db.add + db.flush)
INSERT INTO candidate_profiles (account_id, full_name, years_of_experience, education_level)
VALUES (:account_id, :username, 0.0, 'BACHELOR')
RETURNING candidate_id;

-- [update_candidate_profile] 2.4: Kiểm tra trùng số điện thoại với tài khoản khác (khi payload.phone_number thay đổi)
SELECT *
FROM accounts
WHERE phone_number = :phone_clean
  AND account_id != :account_id
LIMIT 1;

-- [update_candidate_profile] 2.5: Cập nhật số điện thoại trên bảng accounts (khi commit nếu có thay đổi)
UPDATE accounts
SET phone_number = :phone_clean
WHERE account_id = :account_id;

-- [update_candidate_profile] 2.6: Kiểm tra địa chỉ hiện tại (nếu profile.address_id IS NOT NULL và payload.address IS NOT NULL)
SELECT *
FROM addresses
WHERE address_id = :address_id;

-- [update_candidate_profile] 2.7: Cập nhật địa chỉ hiện tại (nếu bản ghi address tồn tại)
UPDATE addresses
SET street_address = :street_address,
    ward = :ward,
    city = :city,
    country = :country
WHERE address_id = :address_id;

-- [update_candidate_profile] 2.8: Tạo mới địa chỉ (nếu chưa có profile.address_id hoặc bản ghi address không tồn tại)
INSERT INTO addresses (street_address, ward, city, country)
VALUES (:street_address, :ward, :city, :country)
RETURNING address_id;

-- [update_candidate_profile] 2.9: Cập nhật thông tin hồ sơ ứng viên trên bảng candidate_profiles (các trường được truyền trong payload)
UPDATE candidate_profiles
SET full_name = :full_name,
    date_of_birth = :date_of_birth,
    gender = :gender,
    current_job_title = :current_job_title,
    years_of_experience = :years_of_experience,
    education_level = :education_level,
    address_id = :address_id
WHERE candidate_id = :candidate_id;

-- [update_candidate_profile] 2.10: Làm mới thông tin profile và account sau khi commit (db.refresh)
SELECT *
FROM candidate_profiles
WHERE candidate_id = :candidate_id;

SELECT *
FROM accounts
WHERE account_id = :account_id;

-- [update_candidate_profile] 2.11: Lấy lại địa chỉ để trả về response (nếu profile.address_id IS NOT NULL)
SELECT *
FROM addresses
WHERE address_id = :address_id;


-- =============================================================================
-- HÀM 3: get_candidate_saved_jobs(db, account_id, page=1, limit=10)
-- Mô tả: Lấy danh sách việc làm đã lưu của Ứng viên (có phân trang)
-- =============================================================================

-- [get_candidate_saved_jobs] 3.1: Lấy candidate_id theo account_id (db.query(CandidateProfile))
SELECT *
FROM candidate_profiles
WHERE account_id = :account_id
LIMIT 1;

-- [get_candidate_saved_jobs] 3.2: Đếm tổng số việc làm đã lưu của ứng viên
SELECT COUNT(*)
FROM saved_jobs
WHERE candidate_id = :candidate_id;

-- [get_candidate_saved_jobs] 3.3: Lấy danh sách phân trang việc làm đã lưu
SELECT
    jp.job_post_id,
    jp.title,
    jp.position,
    c.name AS company_name,
    a.city,
    jp.job_type,
    jp.workplace_type,
    jp.salary_min,
    jp.salary_max,
    jp.is_salary_negotiable,
    sj.created_at AS saved_at
FROM saved_jobs sj
JOIN job_posts jp ON sj.job_post_id = jp.job_post_id
JOIN companies c ON jp.company_id = c.company_id
LEFT JOIN addresses a ON jp.address_id = a.address_id
WHERE sj.candidate_id = :candidate_id
ORDER BY sj.created_at DESC
LIMIT :limit OFFSET :offset;
