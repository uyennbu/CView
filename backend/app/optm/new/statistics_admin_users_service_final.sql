-- =============================================================================
-- File: statistics_admin_users_service_final.sql
-- Mô tả: Phiên bản chuẩn nhất (Pagination-first CTE + LATERAL, giữ đầy đủ
--        bộ lọc, cột last_active_at và Batch Insert thông báo MST)
--        Kết hợp từ statistics_admin_users_service.sql và ..._2_opt.sql
-- Hệ quản trị CSDL: PostgreSQL
-- =============================================================================


-- =============================================================================
-- HÀM 1: admin_list_candidates(db, search, account_status, cv_filter, sort_by, limit, offset)
-- =============================================================================
-- [1.1] KPI tổng quan ứng viên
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

-- [1.2] TỐI ƯU: Pagination-first CTE + LEFT JOIN LATERAL
--       (Giữ lại đầy đủ bộ lọc search / account_status / cv_filter và cột last_active_at)
WITH page_candidates AS (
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
        cp.current_job_title,
        cp.years_of_experience,
        cp.education_level,
        cp.address_id,
        COUNT(*) OVER() AS total_count
    FROM candidate_profiles cp
    JOIN accounts a ON a.account_id = cp.account_id
    WHERE 1=1
      -- AND (cp.full_name ILIKE :kw OR a.email ILIKE :kw OR a.username ILIKE :kw OR CAST(cp.candidate_id AS TEXT) ILIKE :kw OR CAST(a.account_id AS TEXT) ILIKE :kw)
      -- AND a.status = :acc_status  (hoặc 'SUSPENDED' khi account_status = 'LOCKED')
      -- AND EXISTS (SELECT 1 FROM resumes r WHERE r.candidate_id = cp.candidate_id)                                   -- HAS_CV
      -- AND NOT EXISTS (SELECT 1 FROM resumes r WHERE r.candidate_id = cp.candidate_id)                               -- NO_CV
      -- AND EXISTS (SELECT 1 FROM resumes r JOIN cv_analyses ca ON ca.resume_id = r.resume_id WHERE r.candidate_id = cp.candidate_id) -- ANALYZED
    ORDER BY a.created_at DESC
    LIMIT :limit OFFSET :offset
)
SELECT
    pc.candidate_id,
    pc.account_id,
    pc.username,
    pc.full_name,
    pc.email,
    pc.phone_number,
    pc.raw_status,
    pc.last_login_at,
    pc.joined_at,
    COALESCE(NULLIF(TRIM(pc.current_job_title), ''), 'Không xác định') AS target_position,
    pc.years_of_experience,
    pc.education_level,
    COALESCE(NULLIF(TRIM(addr.city), ''), 'Không xác định') AS city,
    COALESCE(cv.resumes_count, 0) AS resumes_count,
    COALESCE(cv.analyzed_cv_count, 0) AS analyzed_cv_count,
    COALESCE(sv.saved_jobs_count, 0) AS saved_jobs_count,
    COALESCE(act.last_activity_at, pc.last_login_at, pc.joined_at) AS last_active_at,
    pc.total_count
FROM page_candidates pc
LEFT JOIN addresses addr ON addr.address_id = pc.address_id
LEFT JOIN LATERAL (
    SELECT
        COUNT(DISTINCT r.resume_id) AS resumes_count,
        COUNT(DISTINCT ca.analysis_id) AS analyzed_cv_count
    FROM resumes r
    LEFT JOIN cv_analyses ca ON ca.resume_id = r.resume_id
    WHERE r.candidate_id = pc.candidate_id
) cv ON TRUE
LEFT JOIN LATERAL (
    SELECT COUNT(*) AS saved_jobs_count
    FROM saved_jobs sj
    WHERE sj.candidate_id = pc.candidate_id
) sv ON TRUE
LEFT JOIN LATERAL (
    SELECT MAX(al.created_at) AS last_activity_at
    FROM sessions s
    JOIN activity_logs al ON al.sessions_id = s.session_id
    WHERE s.account_id = pc.account_id
) act ON TRUE
ORDER BY pc.joined_at DESC;


-- =============================================================================
-- HÀM 2: admin_verify_company_tax_code / admin_reject_company_tax_code
-- Mô tả: TỐI ƯU gộp UPDATE companies + Batch Insert thông báo cho tất cả recruiter
-- =============================================================================
WITH updated_company AS (
    UPDATE companies
    SET verification_status = :new_status  -- 'VERIFIED' hoặc 'REJECTED'
    WHERE company_id = :company_id
      AND verification_status <> :new_status
    RETURNING company_id, name, tax_code
)
INSERT INTO other_notifications (account_id, notification_type, title, message)
SELECT rp.account_id, 'SYSTEM_ANNOUNCEMENT', :title, :message
FROM recruiter_profiles rp
JOIN updated_company uc ON uc.company_id = rp.company_id;
