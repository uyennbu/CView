-- =============================================================================
-- File: job_service_final.sql
-- Mô tả: Phiên bản chuẩn nhất (Batch Insert UNNEST, Atomic UPDATE, giữ bộ lọc động)
--        Kết hợp từ job_service.sql và job_service_2_opt.sql
-- Hệ quản trị CSDL: PostgreSQL
-- =============================================================================


-- =============================================================================
-- HÀM 1: create_job_post(db, account_id, payload)
-- =============================================================================
-- [1.1] Lấy thông tin nhà tuyển dụng
SELECT recruiter_id, company_id
FROM recruiter_profiles
WHERE account_id = :account_id
LIMIT 1;

-- [1.2] Tạo mới địa chỉ làm việc (nếu payload.address được truyền)
INSERT INTO addresses (street_address, ward, city, country)
VALUES (:street_address, :ward, :city, :country)
RETURNING address_id;

-- [1.3] Thêm mới tin tuyển dụng vào bảng job_posts
INSERT INTO job_posts (
    recruiter_id, company_id, position, title, job_description, requirements,
    benefits, job_type, workplace_type, address_id, salary_min, salary_max,
    is_salary_negotiable, experience_years_min, required_education, approval_status, deadline
)
VALUES (
    :recruiter_id, :company_id, :position, :title, :job_description, :requirements,
    :benefits, :job_type, :workplace_type, :address_id, :salary_min, :salary_max,
    :is_salary_negotiable, :experience_years_min, :required_education, 'PENDING', :deadline_dt
)
RETURNING job_post_id;

-- [1.4] Batch Insert kỹ năng / chứng chỉ / lĩnh vực bằng UNNEST (1 round-trip mỗi bảng)
INSERT INTO job_skills (job_post_id, skill_id, requirement_type, min_years_experience)
SELECT :job_post_id, u.skill_id, u.requirement_type, u.min_years_experience
FROM UNNEST(
    :skill_ids::INT[],
    :requirement_types::TEXT[],
    :min_years::NUMERIC[]
) AS u(skill_id, requirement_type, min_years_experience);

INSERT INTO job_certificates (job_post_id, certificate_id, is_mandatory)
SELECT :job_post_id, u.certificate_id, u.is_mandatory
FROM UNNEST(
    :certificate_ids::INT[],
    :is_mandatory_flags::BOOLEAN[]
) AS u(certificate_id, is_mandatory);

INSERT INTO job_domains (job_post_id, domain_id)
SELECT :job_post_id, u.domain_id
FROM UNNEST(:domain_ids::INT[]) AS u(domain_id);


-- =============================================================================
-- HÀM 2: get_recruiter_jobs(db, account_id, approval_status=None, page=1, limit=20)
-- =============================================================================
SELECT recruiter_id
FROM recruiter_profiles
WHERE account_id = :account_id
LIMIT 1;

SELECT
    job_post_id,
    title,
    position,
    job_type,
    workplace_type,
    salary_min,
    salary_max,
    is_salary_negotiable,
    approval_status,
    rejection_reason,
    deadline,
    created_at,
    COUNT(*) OVER() AS total_count
FROM job_posts
WHERE recruiter_id = :recruiter_id
  -- AND approval_status = :status_normalized
ORDER BY created_at DESC
LIMIT :limit OFFSET :offset;


-- =============================================================================
-- HÀM 3: get_job_detail(db, job_id, token_payload=None)
-- =============================================================================
SELECT
    jp.job_post_id, jp.recruiter_id, jp.company_id, jp.position, jp.title,
    jp.job_description, jp.requirements, jp.benefits, jp.job_type, jp.workplace_type,
    jp.salary_min, jp.salary_max, jp.is_salary_negotiable, jp.experience_years_min,
    jp.required_education, jp.approval_status, jp.rejection_reason, jp.deadline, jp.created_at,
    c.name AS company_name, c.logo_url, c.website, c.industry, c.verification_status,
    a.street_address, a.ward, a.city, a.country
FROM job_posts jp
JOIN companies c ON c.company_id = jp.company_id
LEFT JOIN addresses a ON a.address_id = jp.address_id
WHERE jp.job_post_id = :job_id;


-- =============================================================================
-- HÀM 4 & 5: save_job_for_candidate / apply_job_for_candidate
-- =============================================================================
INSERT INTO saved_jobs (candidate_id, job_post_id)
VALUES (:candidate_id, :job_post_id)
ON CONFLICT (candidate_id, job_post_id) DO NOTHING;

INSERT INTO job_applications (job_post_id, candidate_id, resume_id, status)
VALUES (:job_post_id, :candidate_id, :resume_id, 'SUBMITTED')
ON CONFLICT (job_post_id, candidate_id) DO NOTHING
RETURNING application_id;


-- =============================================================================
-- HÀM 6: get_skills_catalog / get_certificates_catalog / get_domains_catalog
-- =============================================================================
SELECT skill_id, skill_name, category
FROM skills
-- WHERE category = :category
ORDER BY skill_name ASC;

SELECT certificate_id, certificate_name, category, issuer, score
FROM certificates
-- WHERE category = :category
ORDER BY certificate_name ASC;

SELECT domain_id, domain_name
FROM domains
ORDER BY domain_name ASC;


-- =============================================================================
-- HÀM 7: moderate_job_post(db, job_id, admin_account_id, approval_status, rejection_reason)
-- =============================================================================
-- Conditional Atomic UPDATE — chỉ cập nhật khi đang PENDING
UPDATE job_posts jp
SET approval_status = :status_upper,
    approved_by = :admin_account_id,
    approved_at = NOW(),
    rejection_reason = :rejection_reason_clean
FROM recruiter_profiles rp
WHERE jp.job_post_id = :job_id
  AND jp.recruiter_id = rp.recruiter_id
  AND jp.approval_status = 'PENDING'
RETURNING jp.job_post_id, jp.title, rp.account_id AS recruiter_account_id;


-- =============================================================================
-- HÀM 8: get_pending_jobs(db, page=1, limit=20)
-- =============================================================================
SELECT
    job_post_id, title, position, company_id, recruiter_id,
    salary_min, salary_max, is_salary_negotiable, deadline, created_at,
    COUNT(*) OVER() AS total_count
FROM job_posts
WHERE approval_status = 'PENDING'
ORDER BY created_at DESC
LIMIT :limit OFFSET :offset;


-- =============================================================================
-- HÀM 9: search_jobs(...)
-- Mô tả: Tìm kiếm việc làm kèm bộ lọc động + COUNT(*) OVER() + bỏ SELECT *
-- =============================================================================
SELECT
    jp.job_post_id,
    jp.title,
    jp.position,
    jp.job_type,
    jp.workplace_type,
    jp.salary_min,
    jp.salary_max,
    jp.is_salary_negotiable,
    jp.deadline,
    jp.created_at,
    c.name AS company_name,
    c.logo_url,
    a.city,
    COUNT(*) OVER() AS total_count
FROM job_posts jp
JOIN companies c ON c.company_id = jp.company_id
LEFT JOIN addresses a ON a.address_id = jp.address_id
WHERE jp.approval_status = 'APPROVED'
  AND (jp.deadline IS NULL OR jp.deadline > NOW())
  -- AND (jp.title ILIKE :kw OR jp.position ILIKE :kw OR jp.job_description ILIKE :kw OR jp.requirements ILIKE :kw OR c.name ILIKE :kw)
  -- AND (a.city ILIKE :city_variant)
  -- AND EXISTS (SELECT 1 FROM job_domains jd WHERE jd.job_post_id = jp.job_post_id AND jd.domain_id = :domain_id)
  -- AND jp.job_type = :job_type
  -- AND jp.workplace_type = :workplace_type
  -- AND (jp.salary_max >= :salary_min OR jp.salary_min >= :salary_min OR jp.is_salary_negotiable IS TRUE)
  -- AND (jp.is_salary_negotiable IS FALSE AND ((jp.salary_min IS NOT NULL AND jp.salary_min <= :salary_max) OR (jp.salary_min IS NULL AND jp.salary_max IS NOT NULL AND jp.salary_max <= :salary_max)))
ORDER BY jp.created_at DESC
LIMIT :limit OFFSET :offset;

-- Ghi lịch sử tìm kiếm (nếu có current_account_id là ứng viên)
INSERT INTO search_history (candidate_id, keyword, domain_id, city, min_salary, results_count)
VALUES (:candidate_id, :keyword, :valid_domain_id, :city, :salary_min, :total_count);
