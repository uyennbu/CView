-- =============================================================================
-- File: job_service.sql
-- Mô tả: Tổng hợp toàn bộ các câu truy vấn SQL (bao gồm SQL thuần và SQL tương đương từ SQLAlchemy ORM) từ job_service.py
-- Hệ quản trị CSDL: PostgreSQL
-- =============================================================================


-- =============================================================================
-- HÀM 1: _format_job_post_response(post, db)
-- Mô tả: Chuyển đổi đối tượng ORM JobPost sang JobPostResponse (lazy-load nếu thiếu relation)
-- =============================================================================

-- [_format_job_post_response] 1.1: Lấy thông tin địa chỉ (nếu post.address chưa load và có post.address_id)
SELECT *
FROM addresses
WHERE address_id = :address_id;

-- [_format_job_post_response] 1.2: Lấy thông tin công ty (nếu post.company chưa load và có post.company_id)
SELECT *
FROM companies
WHERE company_id = :company_id;

-- [_format_job_post_response] 1.3: Truy cập các quan hệ skills, certificates, domains (SQLAlchemy lazy-load nếu chưa eager-load)
SELECT * FROM job_skills WHERE job_post_id = :job_post_id;
SELECT * FROM job_certificates WHERE job_post_id = :job_post_id;
SELECT * FROM job_domains WHERE job_post_id = :job_post_id;


-- =============================================================================
-- HÀM 2: create_job_post(db, account_id, payload)
-- Mô tả: Tạo mới tin tuyển dụng gắn kèm kỹ năng, chứng chỉ và lĩnh vực hoạt động
-- =============================================================================

-- [create_job_post] 2.1: Lấy hồ sơ nhà tuyển dụng theo account_id
SELECT *
FROM recruiter_profiles
WHERE account_id = :account_id
LIMIT 1;

-- [create_job_post] 2.2: Lấy thông tin công ty của nhà tuyển dụng (db.get(Company, recruiter.company_id))
SELECT *
FROM companies
WHERE company_id = :company_id;

-- [create_job_post] 2.3: Tạo mới địa chỉ làm việc (nếu payload.address được truyền)
INSERT INTO addresses (street_address, ward, city, country)
VALUES (:street_address, :ward, :city, :country)
RETURNING address_id;

-- [create_job_post] 2.4: Kiểm tra địa chỉ tồn tại (nếu chỉ truyền payload.address_id)
SELECT *
FROM addresses
WHERE address_id = :address_id;

-- [create_job_post] 2.5: Kiểm tra địa chỉ có thuộc bài đăng cũ của công ty không (nếu address_id != company.address_id)
SELECT job_post_id
FROM job_posts
WHERE company_id = :company_id
  AND address_id = :address_id
LIMIT 1;

-- [create_job_post] 2.6: Kiểm tra từng kỹ năng có tồn tại (chạy trong vòng lặp payload.skills)
SELECT *
FROM skills
WHERE skill_id = :skill_id;

-- [create_job_post] 2.7: Kiểm tra từng chứng chỉ có tồn tại (chạy trong vòng lặp payload.certificates)
SELECT *
FROM certificates
WHERE certificate_id = :certificate_id;

-- [create_job_post] 2.8: Kiểm tra từng lĩnh vực có tồn tại (chạy trong vòng lặp payload.domain_ids)
SELECT *
FROM domains
WHERE domain_id = :domain_id;

-- [create_job_post] 2.9: Thêm mới tin tuyển dụng vào bảng job_posts
INSERT INTO job_posts (
    recruiter_id,
    company_id,
    position,
    title,
    job_description,
    requirements,
    benefits,
    job_type,
    workplace_type,
    address_id,
    salary_min,
    salary_max,
    is_salary_negotiable,
    experience_years_min,
    required_education,
    approval_status,
    deadline
)
VALUES (
    :recruiter_id,
    :company_id,
    :position,
    :title,
    :job_description,
    :requirements,
    :benefits,
    :job_type,
    :workplace_type,
    :address_id,
    :salary_min,
    :salary_max,
    :is_salary_negotiable,
    :experience_years_min,
    :required_education,
    'PENDING',
    :deadline_dt
)
RETURNING job_post_id;

-- [create_job_post] 2.10: Gắn kỹ năng cho tin tuyển dụng (chạy trong vòng lặp payload.skills)
INSERT INTO job_skills (job_post_id, skill_id, requirement_type, min_years_experience)
VALUES (:job_post_id, :skill_id, :requirement_type, :min_years_experience);

-- [create_job_post] 2.11: Gắn chứng chỉ cho tin tuyển dụng (chạy trong vòng lặp payload.certificates)
INSERT INTO job_certificates (job_post_id, certificate_id, is_mandatory)
VALUES (:job_post_id, :certificate_id, :is_mandatory);

-- [create_job_post] 2.12: Gắn lĩnh vực cho tin tuyển dụng (chạy trong vòng lặp payload.domain_ids)
INSERT INTO job_domains (job_post_id, domain_id)
VALUES (:job_post_id, :domain_id);

-- [create_job_post] 2.13: Làm mới bản ghi job_post sau khi commit (db.refresh(job_post))
SELECT *
FROM job_posts
WHERE job_post_id = :job_post_id;


-- =============================================================================
-- HÀM 3: get_recruiter_jobs(db, account_id, approval_status=None, page=1, limit=20)
-- Mô tả: Lấy danh sách tin tuyển dụng do nhà tuyển dụng đăng tải kèm trạng thái duyệt
-- =============================================================================

-- [get_recruiter_jobs] 3.1: Lấy hồ sơ nhà tuyển dụng theo account_id
SELECT *
FROM recruiter_profiles
WHERE account_id = :account_id
LIMIT 1;

-- [get_recruiter_jobs] 3.2: Đếm tổng số tin tuyển dụng của nhà tuyển dụng
-- (Biến động: nếu có approval_status thì thêm AND approval_status = :status_normalized)
SELECT COUNT(job_post_id)
FROM job_posts
WHERE recruiter_id = :recruiter_id
  -- AND approval_status = :status_normalized
;

-- [get_recruiter_jobs] 3.3: Lấy danh sách phân trang tin tuyển dụng của nhà tuyển dụng
-- (Biến động: nếu có approval_status thì thêm AND approval_status = :status_normalized)
SELECT *
FROM job_posts
WHERE recruiter_id = :recruiter_id
  -- AND approval_status = :status_normalized
ORDER BY created_at DESC
LIMIT :limit OFFSET :offset;


-- =============================================================================
-- HÀM 4: get_job_detail(db, job_id, token_payload=None)
-- Mô tả: Xem chi tiết bài đăng tuyển dụng theo ID (tin chưa duyệt chỉ ADMIN hoặc chính chủ)
-- =============================================================================

-- [get_job_detail] 4.1: Lấy thông tin bài đăng tuyển dụng theo job_id (db.get(JobPost, job_id))
SELECT *
FROM job_posts
WHERE job_post_id = :job_id;

-- [get_job_detail] 4.2: Kiểm tra chính chủ nếu bài đăng chưa duyệt và user có role RECRUITER
SELECT *
FROM recruiter_profiles
WHERE account_id = :account_uuid
LIMIT 1;


-- =============================================================================
-- HÀM 5: save_job_for_candidate(db, account_id, job_id)
-- Mô tả: Lưu tin tuyển dụng đã duyệt vào bảng saved_jobs của ứng viên
-- =============================================================================

-- [save_job_for_candidate] 5.1: Lấy hồ sơ ứng viên theo account_id
SELECT *
FROM candidate_profiles
WHERE account_id = :account_id
LIMIT 1;

-- [save_job_for_candidate] 5.2: Lấy thông tin tin tuyển dụng để kiểm tra tồn tại và trạng thái APPROVED
SELECT *
FROM job_posts
WHERE job_post_id = :job_id;

-- [save_job_for_candidate] 5.3: Lưu tin tuyển dụng vào bảng saved_jobs (SQL thuần)
INSERT INTO saved_jobs (candidate_id, job_post_id)
VALUES (:candidate_id, :job_post_id)
ON CONFLICT (candidate_id, job_post_id) DO NOTHING;


-- =============================================================================
-- HÀM 6: apply_job_for_candidate(db, account_id, job_id, resume_id=None)
-- Mô tả: Nộp đơn ứng tuyển vào bảng job_applications của ứng viên
-- =============================================================================

-- [apply_job_for_candidate] 6.1: Lấy hồ sơ ứng viên theo account_id
SELECT *
FROM candidate_profiles
WHERE account_id = :account_id
LIMIT 1;

-- [apply_job_for_candidate] 6.2: Lấy thông tin tin tuyển dụng để kiểm tra APPROVED và deadline
SELECT *
FROM job_posts
WHERE job_post_id = :job_id;

-- [apply_job_for_candidate] 6.3a: Lấy CV theo resume_id (nếu có truyền resume_id)
SELECT *
FROM resumes
WHERE resume_id = :resume_id;

-- [apply_job_for_candidate] 6.3b: Lấy CV mới nhất của ứng viên (nếu không truyền resume_id)
SELECT *
FROM resumes
WHERE candidate_id = :candidate_id
ORDER BY created_at DESC
LIMIT 1;

-- [apply_job_for_candidate] 6.4: Tạo đơn ứng tuyển vào bảng job_applications (SQL thuần)
INSERT INTO job_applications (job_post_id, candidate_id, resume_id, status)
VALUES (:job_post_id, :candidate_id, :resume_id, 'SUBMITTED')
ON CONFLICT (job_post_id, candidate_id) DO NOTHING
RETURNING application_id;


-- =============================================================================
-- HÀM 7: get_skills_catalog(db, category=None)
-- Mô tả: Lấy danh mục các kỹ năng chuẩn hóa hệ thống
-- =============================================================================

-- [get_skills_catalog] 7.1: Lấy danh sách kỹ năng (có thể lọc theo category)
SELECT *
FROM skills
-- WHERE category = :category
ORDER BY skill_name ASC;


-- =============================================================================
-- HÀM 8: get_certificates_catalog(db, category=None)
-- Mô tả: Lấy danh mục các chứng chỉ chuẩn hóa hệ thống
-- =============================================================================

-- [get_certificates_catalog] 8.1: Lấy danh sách chứng chỉ (có thể lọc theo category)
SELECT *
FROM certificates
-- WHERE category = :category
ORDER BY certificate_name ASC;


-- =============================================================================
-- HÀM 9: get_domains_catalog(db)
-- Mô tả: Lấy danh mục các lĩnh vực chuẩn hóa hệ thống
-- =============================================================================

-- [get_domains_catalog] 9.1: Lấy toàn bộ danh sách lĩnh vực
SELECT *
FROM domains
ORDER BY domain_name ASC;


-- =============================================================================
-- HÀM 10: moderate_job_post(db, job_id, admin_account_id, approval_status, rejection_reason=None)
-- Mô tả: Admin duyệt hoặc từ chối bài đăng tuyển dụng và tự động gửi thông báo tới nhà tuyển dụng
-- =============================================================================

-- [moderate_job_post] 10.1: Lấy thông tin tin tuyển dụng theo job_id
SELECT *
FROM job_posts
WHERE job_post_id = :job_id;

-- [moderate_job_post] 10.2: Cập nhật trạng thái kiểm duyệt trên job_posts (khi commit)
UPDATE job_posts
SET approval_status = :status_upper,
    approved_by = :admin_account_id,
    approved_at = :now_utc,
    rejection_reason = :rejection_reason_clean
WHERE job_post_id = :job_id;

-- [moderate_job_post] 10.3: Lấy thông tin nhà tuyển dụng để gửi thông báo
SELECT *
FROM recruiter_profiles
WHERE recruiter_id = :recruiter_id;

-- [moderate_job_post] 10.4: Ghi nhận thông báo kiểm duyệt (thông qua notification_service.create_other_notification)
-- INSERT INTO other_notifications (account_id, notification_type, title, message) ...

-- [moderate_job_post] 10.5: Sinh thông báo việc làm cho ứng viên nếu APPROVED (thông qua notification_service.auto_generate_job_notifications_for_post)

-- [moderate_job_post] 10.6: Làm mới bản ghi job_post sau khi commit (db.refresh(job_post))
SELECT *
FROM job_posts
WHERE job_post_id = :job_post_id;


-- =============================================================================
-- HÀM 11: get_pending_jobs(db, page=1, limit=20)
-- Mô tả: Lấy danh sách các tin tuyển dụng đang chờ kiểm duyệt (approval_status = 'PENDING')
-- =============================================================================

-- [get_pending_jobs] 11.1: Đếm tổng số tin đang chờ kiểm duyệt
SELECT COUNT(job_post_id)
FROM job_posts
WHERE approval_status = 'PENDING';

-- [get_pending_jobs] 11.2: Lấy danh sách phân trang các tin đang chờ kiểm duyệt
SELECT *
FROM job_posts
WHERE approval_status = 'PENDING'
ORDER BY created_at DESC
LIMIT :limit OFFSET :offset;


-- =============================================================================
-- HÀM 12: search_jobs(db, keyword, city, domain_id, job_type, workplace_type, salary_min, salary_max, page=1, limit=20, current_account_id=None)
-- Mô tả: Tìm kiếm việc làm đã phê duyệt và còn hạn nộp hồ sơ theo từ khóa/tiêu chí, tự động ghi search_history
-- =============================================================================

-- [search_jobs] 12.1: Kiểm tra domain_id có tồn tại không (nếu có truyền domain_id)
SELECT *
FROM domains
WHERE domain_id = :domain_id;

-- [search_jobs] 12.2: Đếm tổng số tin tuyển dụng thỏa điều kiện tìm kiếm
-- (Biến động theo các tham số lọc: keyword, city, domain_id, job_type, workplace_type, salary_min, salary_max)
SELECT COUNT(*)
FROM (
    SELECT jp.*
    FROM job_posts jp
    -- LEFT OUTER JOIN companies c ON jp.company_id = c.company_id    -- khi có keyword
    -- JOIN addresses a ON jp.address_id = a.address_id               -- khi có city
    WHERE jp.approval_status = 'APPROVED'
      AND (jp.deadline IS NULL OR jp.deadline > NOW())
      -- AND (jp.title ILIKE :kw OR jp.position ILIKE :kw OR jp.job_description ILIKE :kw OR jp.requirements ILIKE :kw OR c.name ILIKE :kw)
      -- AND (a.city ILIKE :city_variant ...)
      -- AND EXISTS (SELECT 1 FROM job_domains jd WHERE jd.job_post_id = jp.job_post_id AND jd.domain_id = :domain_id)
      -- AND jp.job_type = :job_type
      -- AND jp.workplace_type = :workplace_type
      -- AND (jp.salary_max >= :salary_min OR jp.salary_min >= :salary_min OR jp.is_salary_negotiable IS TRUE)
      -- AND (jp.is_salary_negotiable IS FALSE AND ((jp.salary_min IS NOT NULL AND jp.salary_min <= :salary_max) OR (jp.salary_min IS NULL AND jp.salary_max IS NOT NULL AND jp.salary_max <= :salary_max)))
) AS anon_1;

-- [search_jobs] 12.3: Lấy danh sách phân trang tin tuyển dụng thỏa điều kiện tìm kiếm
SELECT jp.*
FROM job_posts jp
-- LEFT OUTER JOIN companies c ON jp.company_id = c.company_id    -- khi có keyword
-- JOIN addresses a ON jp.address_id = a.address_id               -- khi có city
WHERE jp.approval_status = 'APPROVED'
  AND (jp.deadline IS NULL OR jp.deadline > NOW())
ORDER BY jp.created_at DESC
LIMIT :limit OFFSET :offset;

-- [search_jobs] 12.4: Lấy hồ sơ ứng viên để ghi lịch sử tìm kiếm (nếu có current_account_id)
SELECT *
FROM candidate_profiles
WHERE account_id = :current_account_id
LIMIT 1;

-- [search_jobs] 12.5: Ghi vết lịch sử tìm kiếm vào bảng search_history (nếu là ứng viên)
INSERT INTO search_history (candidate_id, keyword, domain_id, city, min_salary, results_count)
VALUES (:candidate_id, :keyword, :valid_domain_id, :city, :salary_min, :total);
