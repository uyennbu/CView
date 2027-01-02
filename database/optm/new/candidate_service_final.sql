-- =============================================================================
-- File: candidate_service_final.sql
-- Mô tả: Phiên bản chuẩn nhất (tối ưu hiệu năng + giữ đầy đủ nghiệp vụ)
--        Kết hợp từ candidate_service.sql và candidate_service_2_opt.sql
-- Hệ quản trị CSDL: PostgreSQL
-- Lưu ý schema: Cần Unique Index/Constraint trên candidate_profiles(account_id)
-- =============================================================================


-- =============================================================================
-- HÀM 1: get_candidate_profile(db, account_id)
-- =============================================================================
-- [1.1] Gộp 3 câu SELECT (accounts, candidate_profiles, addresses) thành 1 LEFT JOIN
SELECT
    a.account_id,
    a.username,
    a.email,
    a.phone_number,
    a.status,
    cp.candidate_id,
    cp.full_name,
    cp.date_of_birth,
    cp.gender,
    cp.current_job_title,
    cp.years_of_experience,
    cp.education_level,
    cp.address_id,
    addr.street_address,
    addr.ward,
    addr.city,
    addr.country
FROM accounts a
LEFT JOIN candidate_profiles cp ON cp.account_id = a.account_id
LEFT JOIN addresses addr ON addr.address_id = cp.address_id
WHERE a.account_id = :account_id;

-- [1.2] Tự động khởi tạo hồ sơ mặc định nếu chưa có bản ghi candidate_profiles
INSERT INTO candidate_profiles (account_id, full_name, years_of_experience, education_level)
VALUES (:account_id, :username, 0.0, 'BACHELOR')
ON CONFLICT (account_id) DO NOTHING
RETURNING candidate_id, created_at;


-- =============================================================================
-- HÀM 2: update_candidate_profile(db, account_id, payload)
-- =============================================================================
-- [2.1] Kiểm tra trùng số điện thoại với tài khoản khác (khi payload.phone_number thay đổi)
SELECT account_id
FROM accounts
WHERE phone_number = :phone_clean
  AND account_id != :account_id
LIMIT 1;

-- [2.2] Cập nhật số điện thoại trên bảng accounts (nếu có thay đổi)
UPDATE accounts
SET phone_number = :phone_clean
WHERE account_id = :account_id;

-- [2.3] Cập nhật địa chỉ hiện tại (nếu đã có address_id)
UPDATE addresses
SET street_address = :street_address,
    ward = :ward,
    city = :city,
    country = :country
WHERE address_id = :address_id;

-- [2.4] Hoặc tạo mới địa chỉ (nếu chưa có address_id)
INSERT INTO addresses (street_address, ward, city, country)
VALUES (:street_address, :ward, :city, :country)
RETURNING address_id;

-- [2.5] Cập nhật hồ sơ ứng viên và RETURNING trực tiếp (bỏ db.refresh dư thừa)
UPDATE candidate_profiles
SET full_name = :full_name,
    date_of_birth = :date_of_birth,
    gender = :gender,
    current_job_title = :current_job_title,
    years_of_experience = :years_of_experience,
    education_level = :education_level,
    address_id = :address_id
WHERE candidate_id = :candidate_id
RETURNING
    candidate_id,
    full_name,
    date_of_birth,
    gender,
    current_job_title,
    years_of_experience,
    education_level,
    address_id;


-- =============================================================================
-- HÀM 3: get_candidate_saved_jobs(db, account_id, page=1, limit=10)
-- =============================================================================
-- [3.1] Lấy candidate_id theo account_id
SELECT candidate_id
FROM candidate_profiles
WHERE account_id = :account_id
LIMIT 1;

-- [3.2] Gộp COUNT(*) và SELECT phân trang bằng Window Function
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
    sj.created_at AS saved_at,
    COUNT(*) OVER() AS total_count
FROM saved_jobs sj
JOIN job_posts jp ON sj.job_post_id = jp.job_post_id
JOIN companies c ON jp.company_id = c.company_id
LEFT JOIN addresses a ON jp.address_id = a.address_id
WHERE sj.candidate_id = :candidate_id
ORDER BY sj.created_at DESC
LIMIT :limit OFFSET :offset;
