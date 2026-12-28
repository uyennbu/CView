-- =============================================================================
-- File: statistics_admin_users_service.sql
-- Mô tả: Tổng hợp toàn bộ các câu truy vấn SQL từ file statistics_admin_users_service.py
-- Hệ quản trị CSDL: PostgreSQL
-- =============================================================================


-- =============================================================================
-- HÀM 1: admin_list_candidates(db, search, account_status, cv_filter, sort_by, limit, offset)
-- Mô tả: Lấy KPI tổng quan và danh sách quản lý thông tin ứng viên (/admin/candidates)
-- =============================================================================

-- [admin_list_candidates] 1.1: Lấy KPI tổng quan ứng viên
SELECT
    COUNT(DISTINCT cp.candidate_id) AS total_candidates,
    COUNT(DISTINCT cp.candidate_id) FILTER (WHERE a.status = 'ACTIVE') AS active_candidates,
    COUNT(DISTINCT cp.candidate_id) FILTER (WHERE a.status = 'SUSPENDED') AS locked_candidates,
    (
        SELECT COUNT(*)
        FROM cv_analyses ca
        JOIN resumes r ON r.resume_id = ca.resume_id
    ) AS total_cv_analyses
FROM candidate_profiles cp
JOIN accounts a ON a.account_id = cp.account_id;

-- [admin_list_candidates] 1.2: Đếm tổng số ứng viên thỏa điều kiện lọc
-- (Biến động {where_clause}: lọc theo search, account_status, cv_filter)
WITH cv_stat AS (
    SELECT
        r.candidate_id,
        COUNT(DISTINCT r.resume_id) AS resumes_count,
        COUNT(DISTINCT ca.analysis_id) AS analyzed_cv_count
    FROM resumes r
    LEFT JOIN cv_analyses ca ON ca.resume_id = r.resume_id
    GROUP BY r.candidate_id
),
saved_stat AS (
    SELECT
        candidate_id,
        COUNT(*) AS saved_jobs_count
    FROM saved_jobs
    GROUP BY candidate_id
),
activity_stat AS (
    SELECT
        s.account_id,
        MAX(al.created_at) AS last_activity_at
    FROM sessions s
    JOIN activity_logs al ON al.sessions_id = s.session_id
    WHERE s.account_id IS NOT NULL
    GROUP BY s.account_id
)
SELECT COUNT(*)
FROM candidate_profiles cp
JOIN accounts a ON a.account_id = cp.account_id
LEFT JOIN cv_stat ON cv_stat.candidate_id = cp.candidate_id
WHERE 1=1
  -- AND (cp.full_name ILIKE :kw OR a.email ILIKE :kw OR a.username ILIKE :kw OR CAST(cp.candidate_id AS TEXT) ILIKE :kw OR CAST(a.account_id AS TEXT) ILIKE :kw)
  -- AND a.status = :acc_status  (hoặc a.status = 'SUSPENDED' khi account_status = 'LOCKED')
  -- AND COALESCE(cv_stat.resumes_count, 0) > 0  (HAS_CV) | = 0 (NO_CV) | COALESCE(cv_stat.analyzed_cv_count, 0) > 0 (ANALYZED)
;

-- [admin_list_candidates] 1.3: Lấy danh sách phân trang ứng viên
-- (Biến động {where_clause} và {order_clause}: newest | oldest | last_active | most_analyses)
WITH cv_stat AS (
    SELECT
        r.candidate_id,
        COUNT(DISTINCT r.resume_id) AS resumes_count,
        COUNT(DISTINCT ca.analysis_id) AS analyzed_cv_count
    FROM resumes r
    LEFT JOIN cv_analyses ca ON ca.resume_id = r.resume_id
    GROUP BY r.candidate_id
),
saved_stat AS (
    SELECT
        candidate_id,
        COUNT(*) AS saved_jobs_count
    FROM saved_jobs
    GROUP BY candidate_id
),
activity_stat AS (
    SELECT
        s.account_id,
        MAX(al.created_at) AS last_activity_at
    FROM sessions s
    JOIN activity_logs al ON al.sessions_id = s.session_id
    WHERE s.account_id IS NOT NULL
    GROUP BY s.account_id
)
SELECT
    cp.candidate_id,
    a.account_id,
    a.username,
    cp.full_name,
    a.email,
    a.phone_number,
    a.status AS raw_status,
    a.last_login_at,
    a.created_at AS joined_at,
    COALESCE(NULLIF(TRIM(cp.current_job_title), ''), 'Không xác định') AS target_position,
    cp.years_of_experience,
    cp.education_level,
    COALESCE(NULLIF(TRIM(addr.city), ''), 'Không xác định') AS city,
    COALESCE(cv_stat.resumes_count, 0) AS resumes_count,
    COALESCE(cv_stat.analyzed_cv_count, 0) AS analyzed_cv_count,
    COALESCE(saved_stat.saved_jobs_count, 0) AS saved_jobs_count,
    COALESCE(activity_stat.last_activity_at, a.last_login_at, a.created_at) AS last_active_at
FROM candidate_profiles cp
JOIN accounts a ON a.account_id = cp.account_id
LEFT JOIN addresses addr ON addr.address_id = cp.address_id
LEFT JOIN cv_stat ON cv_stat.candidate_id = cp.candidate_id
LEFT JOIN saved_stat ON saved_stat.candidate_id = cp.candidate_id
LEFT JOIN activity_stat ON activity_stat.account_id = a.account_id
WHERE 1=1
ORDER BY a.created_at DESC
LIMIT :limit OFFSET :offset;


-- =============================================================================
-- HÀM 2: admin_get_candidate_detail(candidate_id, db)
-- Mô tả: Xem chi tiết hồ sơ ứng viên, CV, kỹ năng trích xuất, lịch sử phân tích AI, việc làm đã lưu và đơn ứng tuyển
-- =============================================================================

-- [admin_get_candidate_detail] 2.1: Lấy thông tin hồ sơ cá nhân ứng viên
SELECT
    cp.candidate_id,
    a.account_id,
    a.username,
    cp.full_name,
    a.email,
    a.phone_number,
    cp.date_of_birth,
    cp.gender,
    cp.current_job_title,
    cp.years_of_experience,
    cp.education_level,
    a.status AS raw_status,
    a.last_login_at,
    a.created_at AS joined_at,
    addr.address_id,
    addr.street_address,
    addr.ward,
    addr.city,
    addr.country
FROM candidate_profiles cp
JOIN accounts a ON a.account_id = cp.account_id
LEFT JOIN addresses addr ON addr.address_id = cp.address_id
WHERE cp.candidate_id = :candidate_id;

-- [admin_get_candidate_detail] 2.2: Lấy danh sách CV (resumes) của ứng viên
SELECT
    r.resume_id,
    r.title,
    r.file_name,
    r.file_url,
    r.file_size_bytes,
    r.created_at,
    COUNT(DISTINCT ca.analysis_id) AS analyses_count
FROM resumes r
LEFT JOIN cv_analyses ca ON ca.resume_id = r.resume_id
WHERE r.candidate_id = :candidate_id
GROUP BY r.resume_id
ORDER BY r.created_at DESC;

-- [admin_get_candidate_detail] 2.3: Lấy danh sách kỹ năng trích xuất từ CV (resume_skills)
SELECT
    rs.resume_id,
    r.title AS resume_title,
    s.skill_id,
    s.skill_name,
    s.category,
    rs.years_experience,
    rs.proficiency_level,
    rs.confidence_score
FROM resume_skills rs
JOIN resumes r ON r.resume_id = rs.resume_id
JOIN skills s ON s.skill_id = rs.skill_id
WHERE r.candidate_id = :candidate_id
ORDER BY rs.confidence_score DESC, rs.years_experience DESC NULLS LAST;

-- [admin_get_candidate_detail] 2.4: Lấy 20 lượt phân tích CV gần nhất
SELECT
    ca.analysis_id,
    ca.resume_id,
    r.title AS resume_title,
    ca.target_city,
    d.domain_name AS target_domain,
    ca.target_job_type,
    ca.target_workplace_type,
    ca.target_min_salary,
    ca.target_experience_years,
    ca.target_job_level,
    ca.status,
    ca.total_jobs_scanned,
    ca.matched_jobs_count,
    ca.execution_time_ms,
    ca.created_at
FROM cv_analyses ca
JOIN resumes r ON r.resume_id = ca.resume_id
LEFT JOIN domains d ON d.domain_id = ca.target_domain_id
WHERE r.candidate_id = :candidate_id
ORDER BY ca.created_at DESC
LIMIT 20;

-- [admin_get_candidate_detail] 2.5: Lấy 20 việc làm đã lưu gần nhất
SELECT
    sj.job_post_id,
    jp.title AS job_title,
    c.name AS company_name,
    sj.notes,
    sj.created_at AS saved_at
FROM saved_jobs sj
JOIN job_posts jp ON jp.job_post_id = sj.job_post_id
JOIN companies c ON c.company_id = jp.company_id
WHERE sj.candidate_id = :candidate_id
ORDER BY sj.created_at DESC
LIMIT 20;

-- [admin_get_candidate_detail] 2.6: Lấy 20 đơn ứng tuyển gần nhất
SELECT
    ja.application_id,
    ja.status,
    ja.applied_at,
    ja.resume_id,
    r.title AS resume_title,
    jp.job_post_id,
    jp.title AS job_title,
    c.name AS company_name
FROM job_applications ja
JOIN job_posts jp ON jp.job_post_id = ja.job_post_id
JOIN companies c ON c.company_id = jp.company_id
JOIN resumes r ON r.resume_id = ja.resume_id
WHERE ja.candidate_id = :candidate_id
ORDER BY ja.applied_at DESC
LIMIT 20;


-- =============================================================================
-- HÀM 3: admin_lock_candidate_account(candidate_id, db, reason)
-- Mô tả: Khóa tài khoản ứng viên (SUSPENDED), thu hồi phiên và gửi thông báo
-- =============================================================================

-- [admin_lock_candidate_account] 3.1: Cập nhật trạng thái tài khoản thành SUSPENDED
UPDATE accounts a
SET status = 'SUSPENDED'
FROM candidate_profiles cp
WHERE cp.candidate_id = :candidate_id
  AND cp.account_id = a.account_id
RETURNING a.account_id, cp.full_name;

-- [admin_lock_candidate_account] 3.2: Thu hồi các phiên đăng nhập đang hoạt động
UPDATE sessions
SET is_revoked = TRUE
WHERE account_id = :account_id AND is_revoked = FALSE;

-- [admin_lock_candidate_account] 3.3: Gửi thông báo khóa tài khoản
INSERT INTO other_notifications (account_id, notification_type, title, message)
VALUES (:account_id, 'ACCOUNT_SECURITY', :title, :message);


-- =============================================================================
-- HÀM 4: admin_unlock_candidate_account(candidate_id, db)
-- Mô tả: Mở khóa tài khoản ứng viên (ACTIVE), thu hồi phiên cũ và gửi thông báo
-- =============================================================================

-- [admin_unlock_candidate_account] 4.1: Cập nhật trạng thái tài khoản thành ACTIVE
UPDATE accounts a
SET status = 'ACTIVE'
FROM candidate_profiles cp
WHERE cp.candidate_id = :candidate_id
  AND cp.account_id = a.account_id
RETURNING a.account_id, cp.full_name;

-- [admin_unlock_candidate_account] 4.2: Thu hồi các phiên đăng nhập cũ
UPDATE sessions
SET is_revoked = TRUE
WHERE account_id = :account_id AND is_revoked = FALSE;

-- [admin_unlock_candidate_account] 4.3: Gửi thông báo mở khóa tài khoản
INSERT INTO other_notifications (account_id, notification_type, title, message)
VALUES (:account_id, 'ACCOUNT_SECURITY', :title, :message);


-- =============================================================================
-- HÀM 5: admin_list_recruiters(db, search, verification_status, account_status, sort_by, limit, offset)
-- Mô tả: Lấy KPI tổng quan và danh sách nhà tuyển dụng & doanh nghiệp (/admin/recruiters)
-- =============================================================================

-- [admin_list_recruiters] 5.1: Lấy KPI tổng quan nhà tuyển dụng & doanh nghiệp
SELECT
    COUNT(DISTINCT rp.recruiter_id) AS total_recruiters,
    COUNT(DISTINCT rp.recruiter_id) FILTER (WHERE c.verification_status = 'VERIFIED') AS verified_tax_count,
    COUNT(DISTINCT rp.recruiter_id) FILTER (WHERE c.verification_status = 'PENDING') AS pending_tax_count,
    COUNT(DISTINCT rp.recruiter_id) FILTER (WHERE a.status = 'SUSPENDED') AS locked_accounts_count
FROM recruiter_profiles rp
JOIN companies c ON c.company_id = rp.company_id
JOIN accounts a ON a.account_id = rp.account_id;

-- [admin_list_recruiters] 5.2: Đếm tổng số nhà tuyển dụng thỏa điều kiện lọc
-- (Biến động {where_clause}: lọc theo search, verification_status, account_status)
WITH job_stat AS (
    SELECT
        recruiter_id,
        COUNT(*) AS total_jobs_count,
        COUNT(*) FILTER (WHERE approval_status = 'APPROVED') AS approved_jobs_count,
        COUNT(*) FILTER (WHERE approval_status = 'PENDING') AS pending_jobs_count,
        COUNT(*) FILTER (WHERE approval_status = 'REJECTED') AS rejected_jobs_count
    FROM job_posts
    GROUP BY recruiter_id
)
SELECT COUNT(*)
FROM recruiter_profiles rp
JOIN companies c ON c.company_id = rp.company_id
JOIN accounts a ON a.account_id = rp.account_id
WHERE 1=1
  -- AND (c.name ILIKE :kw OR c.tax_code ILIKE :kw OR rp.full_name ILIKE :kw OR rp.work_email ILIKE :kw OR a.email ILIKE :kw)
  -- AND c.verification_status = :ver_status
  -- AND a.status = :acc_status  (hoặc a.status = 'SUSPENDED' khi account_status = 'LOCKED')
;

-- [admin_list_recruiters] 5.3: Lấy danh sách phân trang nhà tuyển dụng & doanh nghiệp
-- (Biến động {where_clause} và {order_clause}: pending_verification_first | newest | oldest | most_jobs)
WITH job_stat AS (
    SELECT
        recruiter_id,
        COUNT(*) AS total_jobs_count,
        COUNT(*) FILTER (WHERE approval_status = 'APPROVED') AS approved_jobs_count,
        COUNT(*) FILTER (WHERE approval_status = 'PENDING') AS pending_jobs_count,
        COUNT(*) FILTER (WHERE approval_status = 'REJECTED') AS rejected_jobs_count
    FROM job_posts
    GROUP BY recruiter_id
)
SELECT
    rp.recruiter_id,
    a.account_id,
    rp.full_name AS recruiter_name,
    rp.job_title AS recruiter_job_title,
    rp.work_email,
    rp.phone_number AS recruiter_phone,
    rp.created_at AS recruiter_created_at,
    a.status AS raw_account_status,
    a.last_login_at,
    c.company_id,
    c.name AS company_name,
    c.tax_code,
    c.website,
    c.logo_url,
    c.industry,
    c.verification_status,
    c.created_at AS company_created_at,
    COALESCE(NULLIF(TRIM(addr.city), ''), 'Không xác định') AS city,
    COALESCE(js.total_jobs_count, 0) AS total_jobs_count,
    COALESCE(js.approved_jobs_count, 0) AS approved_jobs_count,
    COALESCE(js.pending_jobs_count, 0) AS pending_jobs_count,
    COALESCE(js.rejected_jobs_count, 0) AS rejected_jobs_count
FROM recruiter_profiles rp
JOIN companies c ON c.company_id = rp.company_id
JOIN accounts a ON a.account_id = rp.account_id
LEFT JOIN addresses addr ON addr.address_id = c.address_id
LEFT JOIN job_stat js ON js.recruiter_id = rp.recruiter_id
WHERE 1=1
ORDER BY
    CASE c.verification_status
        WHEN 'PENDING' THEN 1
        WHEN 'UNVERIFIED' THEN 2
        WHEN 'REJECTED' THEN 3
        WHEN 'VERIFIED' THEN 4
        ELSE 5
    END ASC,
    c.created_at DESC
LIMIT :limit OFFSET :offset;


-- =============================================================================
-- HÀM 6: admin_get_recruiter_detail(recruiter_id, db)
-- Mô tả: Xem chi tiết nhà tuyển dụng, pháp nhân doanh nghiệp, địa chỉ trụ sở và danh sách tin tuyển dụng
-- =============================================================================

-- [admin_get_recruiter_detail] 6.1: Lấy thông tin chi tiết nhà tuyển dụng, công ty và địa chỉ
SELECT
    rp.recruiter_id,
    a.account_id,
    a.username,
    a.email AS account_email,
    a.phone_number AS account_phone,
    a.status AS raw_account_status,
    a.last_login_at,
    a.created_at AS account_created_at,
    rp.full_name AS recruiter_name,
    rp.job_title AS recruiter_job_title,
    rp.work_email,
    rp.phone_number AS recruiter_phone,
    rp.created_at AS recruiter_created_at,
    c.company_id,
    c.name AS company_name,
    c.tax_code,
    c.website,
    c.logo_url,
    c.industry,
    c.verification_status,
    c.created_at AS company_created_at,
    addr.address_id,
    addr.street_address,
    addr.ward,
    addr.city,
    addr.country
FROM recruiter_profiles rp
JOIN companies c ON c.company_id = rp.company_id
JOIN accounts a ON a.account_id = rp.account_id
LEFT JOIN addresses addr ON addr.address_id = c.address_id
WHERE rp.recruiter_id = :recruiter_id;

-- [admin_get_recruiter_detail] 6.2: Lấy 30 tin tuyển dụng gần nhất của nhà tuyển dụng
SELECT
    jp.job_post_id,
    jp.title,
    jp.position,
    jp.job_type,
    jp.workplace_type,
    jp.salary_min,
    jp.salary_max,
    jp.is_salary_negotiable,
    jp.approval_status,
    jp.rejection_reason,
    jp.deadline,
    jp.created_at,
    COUNT(DISTINCT ja.application_id) AS applications_count
FROM job_posts jp
LEFT JOIN job_applications ja ON ja.job_post_id = jp.job_post_id
WHERE jp.recruiter_id = :recruiter_id
GROUP BY jp.job_post_id
ORDER BY jp.created_at DESC
LIMIT 30;


-- =============================================================================
-- HÀM 7: admin_verify_company_tax_code(company_id, db)
-- Mô tả: Phê duyệt xác thực mã số thuế doanh nghiệp (VERIFIED) và gửi thông báo cho các Recruiter
-- =============================================================================

-- [admin_verify_company_tax_code] 7.1: Cập nhật trạng thái xác thực doanh nghiệp thành VERIFIED
UPDATE companies
SET verification_status = 'VERIFIED'
WHERE company_id = :company_id
RETURNING company_id, name, tax_code;

-- [admin_verify_company_tax_code] 7.2: Lấy danh sách tài khoản recruiter thuộc doanh nghiệp
SELECT account_id FROM recruiter_profiles WHERE company_id = :company_id;

-- [admin_verify_company_tax_code] 7.3: Gửi thông báo xác thực thành công (chạy trong vòng lặp cho từng recruiter)
INSERT INTO other_notifications (account_id, notification_type, title, message)
VALUES (:account_id, 'SYSTEM_ANNOUNCEMENT', :title, :message);


-- =============================================================================
-- HÀM 8: admin_reject_company_tax_code(company_id, db, reason)
-- Mô tả: Từ chối xác thực mã số thuế doanh nghiệp (REJECTED) và gửi thông báo cho các Recruiter
-- =============================================================================

-- [admin_reject_company_tax_code] 8.1: Cập nhật trạng thái xác thực doanh nghiệp thành REJECTED
UPDATE companies
SET verification_status = 'REJECTED'
WHERE company_id = :company_id
RETURNING company_id, name, tax_code;

-- [admin_reject_company_tax_code] 8.2: Lấy danh sách tài khoản recruiter thuộc doanh nghiệp
SELECT account_id FROM recruiter_profiles WHERE company_id = :company_id;

-- [admin_reject_company_tax_code] 8.3: Gửi thông báo từ chối xác thực (chạy trong vòng lặp cho từng recruiter)
INSERT INTO other_notifications (account_id, notification_type, title, message)
VALUES (:account_id, 'SYSTEM_ANNOUNCEMENT', :title, :message);


-- =============================================================================
-- HÀM 9: admin_lock_recruiter_account(recruiter_id, db, reason)
-- Mô tả: Khóa tài khoản nhà tuyển dụng (SUSPENDED), thu hồi phiên và gửi thông báo
-- =============================================================================

-- [admin_lock_recruiter_account] 9.1: Cập nhật trạng thái tài khoản thành SUSPENDED
UPDATE accounts a
SET status = 'SUSPENDED'
FROM recruiter_profiles rp
WHERE rp.recruiter_id = :recruiter_id
  AND rp.account_id = a.account_id
RETURNING a.account_id, rp.full_name;

-- [admin_lock_recruiter_account] 9.2: Thu hồi các phiên đăng nhập đang hoạt động
UPDATE sessions
SET is_revoked = TRUE
WHERE account_id = :account_id AND is_revoked = FALSE;

-- [admin_lock_recruiter_account] 9.3: Gửi thông báo khóa tài khoản
INSERT INTO other_notifications (account_id, notification_type, title, message)
VALUES (:account_id, 'ACCOUNT_SECURITY', :title, :message);


-- =============================================================================
-- HÀM 10: admin_unlock_recruiter_account(recruiter_id, db)
-- Mô tả: Mở khóa tài khoản nhà tuyển dụng (ACTIVE), thu hồi phiên cũ và gửi thông báo
-- =============================================================================

-- [admin_unlock_recruiter_account] 10.1: Cập nhật trạng thái tài khoản thành ACTIVE
UPDATE accounts a
SET status = 'ACTIVE'
FROM recruiter_profiles rp
WHERE rp.recruiter_id = :recruiter_id
  AND rp.account_id = a.account_id
RETURNING a.account_id, rp.full_name;

-- [admin_unlock_recruiter_account] 10.2: Thu hồi các phiên đăng nhập cũ
UPDATE sessions
SET is_revoked = TRUE
WHERE account_id = :account_id AND is_revoked = FALSE;

-- [admin_unlock_recruiter_account] 10.3: Gửi thông báo mở khóa tài khoản
INSERT INTO other_notifications (account_id, notification_type, title, message)
VALUES (:account_id, 'ACCOUNT_SECURITY', :title, :message);
