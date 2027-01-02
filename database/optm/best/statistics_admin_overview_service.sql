-- =============================================================================
-- File: statistics_admin_overview_service.sql
-- Mô tả: Tổng hợp toàn bộ các câu truy vấn SQL từ file statistics_admin_overview_service.py
-- Hệ quản trị CSDL: PostgreSQL
-- =============================================================================


-- =============================================================================
-- HÀM 1: admin_moderation_statistics(db, days=30, sla_hours=24)
-- Mô tả: Thống kê hàng đợi kiểm duyệt, tỷ lệ duyệt/từ chối và top lý do từ chối
-- =============================================================================

-- [admin_moderation_statistics] 1.1: Thống kê số tin chờ duyệt & quá hạn SLA
SELECT
    COUNT(*) AS pending_total,
    COUNT(*) FILTER (WHERE created_at < NOW() - (:sla_hours * INTERVAL '1 hour')) AS overdue_sla
FROM job_posts
WHERE approval_status = 'PENDING';

-- [admin_moderation_statistics] 1.2: Thống kê số tin đã duyệt và từ chối
-- (Biến động {cutoff_filter}: nếu có tham số days sẽ thêm:
--  AND COALESCE(approved_at, created_at) >= NOW() - (:days * INTERVAL '1 day'))
SELECT
    COUNT(*) FILTER (WHERE approval_status = 'APPROVED') AS approved_count,
    COUNT(*) FILTER (WHERE approval_status = 'REJECTED') AS rejected_count
FROM job_posts
WHERE approval_status IN ('APPROVED', 'REJECTED')
  AND COALESCE(approved_at, created_at) >= NOW() - (:days * INTERVAL '1 day');

-- [admin_moderation_statistics] 1.3: Top 5 lý do từ chối tin tuyển dụng
-- (Biến động {cutoff_filter}: nếu có tham số days sẽ thêm:
--  AND COALESCE(approved_at, created_at) >= NOW() - (:days * INTERVAL '1 day'))
SELECT
    COALESCE(
        NULLIF(SUBSTRING(rejection_reason FROM '^\[([^\]]+)\]'), ''),
        NULLIF(TRIM(rejection_reason), ''),
        'Lý do khác'
    ) AS reason_label,
    COUNT(*) AS cnt
FROM job_posts
WHERE approval_status = 'REJECTED'
  AND COALESCE(approved_at, created_at) >= NOW() - (:days * INTERVAL '1 day')
GROUP BY reason_label
ORDER BY cnt DESC
LIMIT 5;


-- =============================================================================
-- HÀM 2: admin_statistics(db, start_date, end_date, only_overdue, queue_limit, sla_hours)
-- Mô tả: Thống kê lịch sử hoạt động và tương tác toàn hệ thống (Trang Tổng quan Admin Console)
-- =============================================================================

-- [admin_statistics] 2.1: SLA & Pending jobs KPI
SELECT
    COUNT(*) AS total,
    COUNT(*) FILTER (WHERE created_at < NOW() - (:sla_hours * INTERVAL '1 hour')) AS overdue_24h
FROM job_posts
WHERE approval_status = 'PENDING';

-- [admin_statistics] 2.2: Users KPI (Số tài khoản ACTIVE theo vai trò)
SELECT
    COUNT(DISTINCT a.account_id) AS total_active_accounts,
    COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'CANDIDATE') AS candidates_count,
    COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'RECRUITER') AS recruiters_count
FROM accounts a
JOIN account_roles ar ON ar.account_id = a.account_id
JOIN roles r ON r.role_id = ar.role_id
WHERE a.status = 'ACTIVE'
  AND r.role_name IN ('CANDIDATE', 'RECRUITER');

-- [admin_statistics] 2.3: Tổng số lượt phân tích CV trong khoảng thời gian
SELECT
    COUNT(*) AS total_analyses
FROM cv_analyses
WHERE created_at BETWEEN :start_dt AND :end_dt;

-- [admin_statistics] 2.4: Chất lượng ghép cặp (Matching Quality)
SELECT
    COUNT(*) AS total_pairs,
    COALESCE(ROUND(AVG(overall_score), 1), 0.0) AS avg_score,
    COUNT(*) FILTER (WHERE overall_score < 50) AS below_50,
    COUNT(*) FILTER (WHERE overall_score >= 50 AND overall_score < 70) AS from_50_to_70,
    COUNT(*) FILTER (WHERE overall_score >= 70 AND overall_score <= 85) AS from_70_to_85,
    COUNT(*) FILTER (WHERE overall_score > 85) AS above_85
FROM matched_results
WHERE created_at BETWEEN :start_dt AND :end_dt;

-- [admin_statistics] 2.5: Độ trễ trung bình phân tích CV trong 24h (System Health)
SELECT COALESCE(ROUND(AVG(execution_time_ms)), 0)
FROM cv_analyses
WHERE created_at >= NOW() - INTERVAL '24 hours'
  AND execution_time_ms IS NOT NULL;

-- [admin_statistics] 2.6: Tổng hợp sự cố hệ thống trong 24h theo mức độ
SELECT
    COUNT(*) FILTER (WHERE severity = 'CRITICAL') AS critical,
    COUNT(*) FILTER (WHERE severity = 'ERROR') AS error,
    COUNT(*) FILTER (WHERE severity = 'WARNING') AS warning
FROM system_error_logs
WHERE created_at >= NOW() - INTERVAL '24 hours';

-- [admin_statistics] 2.7: Top 5 sự cố hệ thống gần nhất trong 24h
SELECT
    error_id,
    TO_CHAR(created_at AT TIME ZONE 'Asia/Ho_Chi_Minh', 'HH24:MI') AS time,
    service_name,
    error_code,
    severity,
    created_at
FROM system_error_logs
WHERE created_at >= NOW() - INTERVAL '24 hours'
ORDER BY created_at DESC
LIMIT 5;

-- [admin_statistics] 2.8: Hàng đợi ưu tiên kiểm duyệt (Priority Queue)
-- (Biến động {overdue_filter}: nếu only_overdue=True sẽ thêm:
--  AND jp.created_at < NOW() - (:sla_hours * INTERVAL '1 hour'))
SELECT
    jp.job_post_id,
    jp.title,
    jp.salary_min,
    jp.salary_max,
    jp.is_salary_negotiable,
    jp.created_at,
    EXTRACT(EPOCH FROM (NOW() - jp.created_at))::INT / 60 AS waiting_minutes,
    (jp.created_at < NOW() - (:sla_hours * INTERVAL '1 hour')) AS is_sla_overdue,
    c.company_id,
    c.name AS company_name,
    c.verification_status
FROM job_posts jp
JOIN companies c ON c.company_id = jp.company_id
WHERE jp.approval_status = 'PENDING'
  -- AND jp.created_at < NOW() - (:sla_hours * INTERVAL '1 hour')
ORDER BY jp.created_at ASC
LIMIT :queue_limit;

-- [admin_statistics] 2.9: Chuỗi dữ liệu tăng trưởng tài khoản theo ngày
SELECT
    DATE(a.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh') AS reg_date,
    COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'CANDIDATE') AS candidates,
    COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'RECRUITER') AS recruiters
FROM accounts a
JOIN account_roles ar ON ar.account_id = a.account_id
JOIN roles r ON r.role_id = ar.role_id
WHERE a.created_at BETWEEN :start_dt AND :end_dt
  AND r.role_name IN ('CANDIDATE', 'RECRUITER')
GROUP BY reg_date
ORDER BY reg_date ASC;

-- [admin_statistics] 2.10: Số lượng CV tải lên trong khoảng thời gian
SELECT COUNT(*) FROM resumes WHERE created_at BETWEEN :start_dt AND :end_dt;

-- [admin_statistics] 2.11: Số lượng tin tuyển dụng mới trong khoảng thời gian
SELECT COUNT(*) FROM job_posts WHERE created_at BETWEEN :start_dt AND :end_dt;

-- [admin_statistics] 2.12: Top 5 khoảng trống kỹ năng (Skill Gaps)
WITH mandatory_counts AS (
    SELECT js.skill_id, s.skill_name, COUNT(DISTINCT js.job_post_id) AS mandatory_jobs_count
    FROM job_skills js
    JOIN skills s ON s.skill_id = js.skill_id
    WHERE js.requirement_type = 'MANDATORY'
    GROUP BY js.skill_id, s.skill_name
),
pair_stats AS (
    SELECT
        js.skill_id,
        COUNT(*) AS required_pairs,
        COUNT(*) FILTER (
            WHERE mr.missing_skills IS NOT NULL
              AND jsonb_typeof(mr.missing_skills) = 'array'
              AND EXISTS (
                  SELECT 1
                  FROM jsonb_array_elements(mr.missing_skills) elem
                  WHERE (
                      jsonb_typeof(elem) = 'object'
                      AND (elem->>'skill_id') ~ '^[0-9]+$'
                      AND (elem->>'skill_id')::INT = js.skill_id
                  ) OR (
                      jsonb_typeof(elem) = 'string'
                      AND LOWER(TRIM(elem #>> '{}')) = LOWER(TRIM(s.skill_name))
                  )
              )
        ) AS missing_pairs
    FROM matched_results mr
    JOIN job_skills js ON js.job_post_id = mr.job_post_id
    JOIN skills s ON s.skill_id = js.skill_id
    WHERE mr.created_at BETWEEN :start_dt AND :end_dt
      AND js.requirement_type = 'MANDATORY'
    GROUP BY js.skill_id
)
SELECT
    mc.skill_id,
    mc.skill_name,
    mc.mandatory_jobs_count,
    COALESCE(ROUND(ps.missing_pairs * 100.0 / NULLIF(ps.required_pairs, 0), 1), 0.0) AS missing_rate_pct
FROM mandatory_counts mc
LEFT JOIN pair_stats ps ON ps.skill_id = mc.skill_id
ORDER BY mc.mandatory_jobs_count DESC
LIMIT 5;

-- [admin_statistics] 2.13: Top 5 IP đăng nhập thất bại bất thường trong 24h (>= 5 lần)
SELECT
    ip_address,
    COUNT(*) AS failed_attempts,
    MAX(created_at) AS last_attempt_at
FROM auth_logs
WHERE event_type = 'LOGIN_FAILED'
  AND created_at >= NOW() - INTERVAL '24 hours'
GROUP BY ip_address
HAVING COUNT(*) >= 5
ORDER BY failed_attempts DESC
LIMIT 5;


-- =============================================================================
-- HÀM 3: admin_growth_statistics(db, start_date, end_date, granularity, company_sort_by, top_companies_limit)
-- Mô tả: Thống kê Tăng trưởng người dùng, doanh nghiệp, vai trò, trạng thái và sản lượng theo tuần
-- =============================================================================

-- [admin_growth_statistics] 3.1: KPIs & Phân bổ vai trò (Candidate / Recruiter)
SELECT
    COUNT(DISTINCT a.account_id) AS total_users,
    COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'CANDIDATE') AS candidates,
    COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'RECRUITER') AS recruiters,
    COUNT(DISTINCT a.account_id) FILTER (WHERE a.created_at BETWEEN :start_dt AND :end_dt) AS new_accounts
FROM accounts a
JOIN account_roles ar ON ar.account_id = a.account_id
JOIN roles r ON r.role_id = ar.role_id
WHERE r.role_name IN ('CANDIDATE', 'RECRUITER');

-- [admin_growth_statistics] 3.2: Thống kê doanh nghiệp (tổng & đã xác thực)
SELECT
    COUNT(*) AS total_companies,
    COUNT(*) FILTER (WHERE verification_status = 'VERIFIED') AS verified_companies
FROM companies;

-- [admin_growth_statistics] 3.3: Chuỗi dữ liệu tăng trưởng tài khoản theo kỳ (day / week / month)
-- (Biến động {trunc_unit}: nhận giá trị 'day', 'week' hoặc 'month')
SELECT
    DATE_TRUNC('week', a.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE AS period_start,
    COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'CANDIDATE') AS candidates,
    COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'RECRUITER') AS recruiters
FROM accounts a
JOIN account_roles ar ON ar.account_id = a.account_id
JOIN roles r ON r.role_id = ar.role_id
WHERE a.created_at BETWEEN :start_dt AND :end_dt
  AND r.role_name IN ('CANDIDATE', 'RECRUITER')
GROUP BY period_start
ORDER BY period_start ASC;

-- [admin_growth_statistics] 3.4: Số lượng CV tải lên trong khoảng thời gian
SELECT COUNT(*) FROM resumes WHERE created_at BETWEEN :start_dt AND :end_dt;

-- [admin_growth_statistics] 3.5: Số lượng tin tuyển dụng mới trong khoảng thời gian
SELECT COUNT(*) FROM job_posts WHERE created_at BETWEEN :start_dt AND :end_dt;

-- [admin_growth_statistics] 3.6: Thống kê trạng thái tài khoản
SELECT a.status, COUNT(DISTINCT a.account_id) AS cnt
FROM accounts a
JOIN account_roles ar ON ar.account_id = a.account_id
JOIN roles r ON r.role_id = ar.role_id
WHERE r.role_name IN ('CANDIDATE', 'RECRUITER')
GROUP BY a.status;

-- [admin_growth_statistics] 3.7: Top doanh nghiệp nổi bật trong khoảng thời gian
-- (Biến động {order_col}: 'new_job_posts_count' nếu company_sort_by='job_posts', ngược lại 'applications_count')
SELECT
    c.company_id,
    c.name AS company_name,
    COUNT(DISTINCT jp.job_post_id) AS new_job_posts_count,
    COUNT(DISTINCT ja.application_id) AS applications_count
FROM companies c
LEFT JOIN job_posts jp
    ON jp.company_id = c.company_id
   AND jp.created_at BETWEEN :start_dt AND :end_dt
LEFT JOIN job_applications ja
    ON ja.job_post_id = jp.job_post_id
   AND ja.applied_at BETWEEN :start_dt AND :end_dt
GROUP BY c.company_id, c.name
ORDER BY new_job_posts_count DESC
LIMIT :limit;

-- [admin_growth_statistics] 3.8: Sản lượng theo từng tuần (Weekly Production)
WITH weeks AS (
    SELECT generate_series(
        DATE_TRUNC('week', :start_dt AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE,
        DATE_TRUNC('week', :end_dt AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE,
        INTERVAL '1 week'
    )::DATE AS week_start
)
SELECT
    w.week_start,
    TO_CHAR(w.week_start, 'DD/MM') AS label,
    (
        SELECT COUNT(DISTINCT a.account_id)
        FROM accounts a
        JOIN account_roles ar ON ar.account_id = a.account_id
        JOIN roles r ON r.role_id = ar.role_id
        WHERE r.role_name = 'CANDIDATE'
          AND DATE_TRUNC('week', a.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE = w.week_start
    ) AS new_candidates,
    (
        SELECT COUNT(DISTINCT a.account_id)
        FROM accounts a
        JOIN account_roles ar ON ar.account_id = a.account_id
        JOIN roles r ON r.role_id = ar.role_id
        WHERE r.role_name = 'RECRUITER'
          AND DATE_TRUNC('week', a.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE = w.week_start
    ) AS new_recruiters,
    (
        SELECT COUNT(*) FROM resumes res
        WHERE DATE_TRUNC('week', res.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE = w.week_start
    ) AS resumes_uploaded,
    (
        SELECT COUNT(*) FROM job_posts jp
        WHERE DATE_TRUNC('week', jp.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE = w.week_start
    ) AS new_job_posts
FROM weeks w
ORDER BY w.week_start ASC;


-- =============================================================================
-- HÀM 4: admin_ai_matching_statistics(db, start_date, end_date, domain_id, top_skills_limit, requirement_type)
-- Mô tả: Thống kê AI & Matching, 3 điểm thành phần và khoảng trống kỹ năng theo lĩnh vực
-- =============================================================================

-- [admin_ai_matching_statistics] 4.1: Tổng số lượt phân tích CV
SELECT COUNT(*) FROM cv_analyses WHERE created_at BETWEEN :start_dt AND :end_dt;

-- [admin_ai_matching_statistics] 4.2: Tổng số CV tải lên
SELECT COUNT(*) FROM resumes WHERE created_at BETWEEN :start_dt AND :end_dt;

-- [admin_ai_matching_statistics] 4.3: Điểm ghép cặp trung bình, 3 điểm thành phần và phân phối điểm
SELECT
    COUNT(*) AS total_pairs,
    COALESCE(ROUND(AVG(overall_score), 1), 0.0) AS avg_overall_score,
    COALESCE(ROUND(AVG(skill_score), 1), 0.0) AS avg_skill_score,
    COALESCE(ROUND(AVG(experience_score), 1), 0.0) AS avg_experience_score,
    COALESCE(ROUND(AVG(education_score), 1), 0.0) AS avg_education_score,
    COUNT(*) FILTER (WHERE overall_score < 50) AS below_50,
    COUNT(*) FILTER (WHERE overall_score >= 50 AND overall_score < 70) AS from_50_to_70,
    COUNT(*) FILTER (WHERE overall_score >= 70 AND overall_score <= 85) AS from_70_to_85,
    COUNT(*) FILTER (WHERE overall_score > 85) AS above_85
FROM matched_results
WHERE created_at BETWEEN :start_dt AND :end_dt;

-- [admin_ai_matching_statistics] 4.4: Phân tích khoảng trống kỹ năng theo lĩnh vực (domain)
-- (Biến động {req_filter}: nếu requirement_type != 'ALL' thì thêm AND js.requirement_type = :req_type)
-- (Biến động {domain_filter}: nếu domain_id IS NOT NULL thì thêm AND jd.domain_id = :domain_id)
SELECT
    s.skill_id,
    s.skill_name,
    d.domain_id,
    COALESCE(d.domain_name, 'Khác') AS domain_name,
    COUNT(DISTINCT js.job_post_id) AS mandatory_jobs_count,
    COUNT(mr.match_id) AS required_pairs_count,
    COUNT(mr.match_id) FILTER (
        WHERE mr.missing_skills IS NOT NULL
          AND jsonb_typeof(mr.missing_skills) = 'array'
          AND EXISTS (
              SELECT 1
              FROM jsonb_array_elements(mr.missing_skills) elem
              WHERE (
                  jsonb_typeof(elem) = 'object'
                  AND (elem->>'skill_id') ~ '^[0-9]+$'
                  AND (elem->>'skill_id')::INT = s.skill_id
              ) OR (
                  jsonb_typeof(elem) = 'string'
                  AND LOWER(TRIM(elem #>> '{}')) = LOWER(TRIM(s.skill_name))
              )
          )
    ) AS missing_pairs_count
FROM job_skills js
JOIN skills s ON s.skill_id = js.skill_id
LEFT JOIN job_domains jd ON jd.job_post_id = js.job_post_id
LEFT JOIN domains d ON d.domain_id = jd.domain_id
LEFT JOIN matched_results mr
    ON mr.job_post_id = js.job_post_id
   AND mr.created_at BETWEEN :start_dt AND :end_dt
WHERE 1=1
  AND js.requirement_type = :req_type
  -- AND jd.domain_id = :domain_id
GROUP BY s.skill_id, s.skill_name, d.domain_id, d.domain_name
ORDER BY missing_pairs_count DESC, mandatory_jobs_count DESC
LIMIT :limit;


-- =============================================================================
-- HÀM 5: admin_candidate_behavior_statistics(db, start_date, end_date, search_window_days, top_keywords_limit)
-- Mô tả: Thống kê hành vi ứng viên, phễu chuyển đổi, thông báo gợi ý và xu hướng tìm kiếm
-- =============================================================================

-- [admin_candidate_behavior_statistics] 5.1: Tổng số sự kiện hoạt động (activity_logs)
SELECT COUNT(*) FROM activity_logs WHERE created_at BETWEEN :start_dt AND :end_dt;

-- [admin_candidate_behavior_statistics] 5.2: Tổng số lượt tìm kiếm (search_history)
SELECT COUNT(*) FROM search_history WHERE created_at BETWEEN :start_dt AND :end_dt;

-- [admin_candidate_behavior_statistics] 5.3: Phễu chuyển đổi ứng viên (Conversion Funnel)
SELECT
    COUNT(DISTINCT s.account_id) FILTER (WHERE al.action_type = 'SEARCH_JOB') AS step1_search,
    COUNT(DISTINCT s.account_id) FILTER (WHERE al.action_type = 'VIEW_JOB') AS step2_view,
    COUNT(DISTINCT s.account_id) FILTER (WHERE al.action_type IN ('UPLOAD_RESUME', 'ANALYZE_CV')) AS step3_cv,
    COUNT(DISTINCT s.account_id) FILTER (WHERE al.action_type = 'SAVE_JOB') AS step4_save,
    COUNT(DISTINCT s.account_id) FILTER (WHERE al.action_type = 'APPLY_JOB') AS step5_apply
FROM activity_logs al
JOIN sessions s ON s.session_id = al.sessions_id
WHERE al.created_at BETWEEN :start_dt AND :end_dt
  AND s.account_id IS NOT NULL;

-- [admin_candidate_behavior_statistics] 5.4: Tỷ lệ đọc gợi ý việc làm tự động (job_notifications)
SELECT
    COUNT(*) AS total_sent,
    COUNT(*) FILTER (WHERE is_read = TRUE) AS read_count,
    COUNT(*) FILTER (WHERE is_read = FALSE) AS unread_count
FROM job_notifications
WHERE created_at BETWEEN :start_dt AND :end_dt;

-- [admin_candidate_behavior_statistics] 5.5: Tổng số lượt tìm kiếm trong khung thời gian tìm kiếm (search_window_days)
SELECT COUNT(*) FROM search_history WHERE created_at >= :search_start_dt;

-- [admin_candidate_behavior_statistics] 5.6: Top từ khóa tìm kiếm phổ biến
SELECT TRIM(keyword) AS keyword, COUNT(*) AS search_count
FROM search_history
WHERE created_at >= :search_start_dt
  AND keyword IS NOT NULL AND TRIM(keyword) <> ''
GROUP BY TRIM(keyword)
ORDER BY search_count DESC
LIMIT :limit;

-- [admin_candidate_behavior_statistics] 5.7: Top 5 thành phố được tìm kiếm nhiều nhất
SELECT COALESCE(NULLIF(TRIM(city), ''), 'Khác') AS city, COUNT(*) AS search_count
FROM search_history
WHERE created_at >= :search_start_dt
GROUP BY 1
ORDER BY search_count DESC
LIMIT 5;

-- [admin_candidate_behavior_statistics] 5.8: Top 5 lĩnh vực (domains) được tìm kiếm nhiều nhất
SELECT
    sh.domain_id,
    COALESCE(d.domain_name, 'Khác') AS domain_name,
    COUNT(*) AS search_count
FROM search_history sh
LEFT JOIN domains d ON d.domain_id = sh.domain_id
WHERE sh.created_at >= :search_start_dt
GROUP BY sh.domain_id, d.domain_name
ORDER BY search_count DESC
LIMIT 5;

-- [admin_candidate_behavior_statistics] 5.9: Phân phối mức lương tối thiểu ứng viên tìm kiếm
SELECT
    COUNT(*) FILTER (WHERE min_salary IS NOT NULL AND min_salary < 10000000) AS under_10m,
    COUNT(*) FILTER (WHERE min_salary >= 10000000 AND min_salary < 20000000) AS from_10m_to_20m,
    COUNT(*) FILTER (WHERE min_salary >= 20000000 AND min_salary < 30000000) AS from_20m_to_30m,
    COUNT(*) FILTER (WHERE min_salary >= 30000000) AS above_30m,
    COUNT(*) FILTER (WHERE min_salary IS NOT NULL) AS total_with_salary
FROM search_history
WHERE created_at >= :search_start_dt;


-- =============================================================================
-- HÀM 6: admin_get_job_notification_history(db, is_read, limit, offset)
-- Mô tả: Xem chi tiết danh sách lịch sử thông báo gợi ý việc làm tự động
-- =============================================================================

-- [admin_get_job_notification_history] 6.1: Đếm tổng số thông báo gợi ý việc làm
-- (Biến động {read_filter}: nếu is_read IS NOT NULL thì thêm WHERE jn.is_read = :is_read)
SELECT COUNT(*) FROM job_notifications jn
-- WHERE jn.is_read = :is_read
;

-- [admin_get_job_notification_history] 6.2: Lấy danh sách phân trang thông báo gợi ý việc làm
-- (Biến động {read_filter}: nếu is_read IS NOT NULL thì thêm WHERE jn.is_read = :is_read)
SELECT
    jn.notification_id,
    jn.candidate_id,
    cp.full_name AS candidate_name,
    jn.job_post_id,
    jp.title AS job_title,
    jn.title,
    jn.content,
    jn.is_read,
    jn.read_at,
    jn.created_at
FROM job_notifications jn
JOIN candidate_profiles cp ON cp.candidate_id = jn.candidate_id
JOIN job_posts jp ON jp.job_post_id = jn.job_post_id
-- WHERE jn.is_read = :is_read
ORDER BY jn.created_at DESC
LIMIT :limit OFFSET :offset;


-- =============================================================================
-- HÀM 7: admin_quick_view_job_post(job_post_id, db)
-- Mô tả: Xem nhanh chi tiết nội dung JD, thông tin công ty, kỹ năng, chứng chỉ và lĩnh vực trước khi duyệt
-- =============================================================================

-- [admin_quick_view_job_post] 7.1: Lấy thông tin chi tiết bài đăng, công ty, recruiter và địa chỉ
SELECT
    jp.job_post_id,
    jp.title,
    jp.position,
    jp.job_description,
    jp.requirements,
    jp.benefits,
    jp.job_type,
    jp.workplace_type,
    jp.salary_min,
    jp.salary_max,
    jp.is_salary_negotiable,
    jp.experience_years_min,
    jp.required_education,
    jp.approval_status,
    jp.rejection_reason,
    jp.deadline,
    jp.created_at,
    c.company_id,
    c.name AS company_name,
    c.tax_code,
    c.website,
    c.logo_url,
    c.industry,
    c.verification_status,
    rp.recruiter_id,
    rp.full_name AS recruiter_name,
    rp.job_title AS recruiter_job_title,
    rp.work_email AS recruiter_email,
    a.street_address,
    a.ward,
    a.city,
    a.country
FROM job_posts jp
JOIN companies c ON c.company_id = jp.company_id
JOIN recruiter_profiles rp ON rp.recruiter_id = jp.recruiter_id
LEFT JOIN addresses a ON a.address_id = jp.address_id
WHERE jp.job_post_id = :job_post_id;

-- [admin_quick_view_job_post] 7.2: Lấy danh sách kỹ năng yêu cầu của bài đăng
SELECT s.skill_id, s.skill_name, s.category, js.requirement_type, js.min_years_experience
FROM job_skills js
JOIN skills s ON s.skill_id = js.skill_id
WHERE js.job_post_id = :job_post_id;

-- [admin_quick_view_job_post] 7.3: Lấy danh sách chứng chỉ yêu cầu của bài đăng
SELECT c.certificate_id, c.certificate_name, c.issuer, c.score, jc.is_mandatory
FROM job_certificates jc
JOIN certificates c ON c.certificate_id = jc.certificate_id
WHERE jc.job_post_id = :job_post_id;

-- [admin_quick_view_job_post] 7.4: Lấy danh sách lĩnh vực (domains) của bài đăng
SELECT d.domain_id, d.domain_name
FROM job_domains jd
JOIN domains d ON d.domain_id = jd.domain_id
WHERE jd.job_post_id = :job_post_id;


-- =============================================================================
-- HÀM 8: admin_approve_job_post(job_post_id, db, admin_account_id)
-- Mô tả: Phê duyệt tin tuyển dụng (fallback SQL khi không truyền admin_account_id)
-- =============================================================================

-- [admin_approve_job_post] 8.1: Cập nhật trạng thái phê duyệt thành APPROVED
UPDATE job_posts jp
SET approval_status = 'APPROVED',
    approved_at = NOW(),
    rejection_reason = NULL
FROM recruiter_profiles rp
WHERE jp.job_post_id = :job_post_id
  AND jp.recruiter_id = rp.recruiter_id
RETURNING jp.job_post_id, jp.title, rp.account_id AS recruiter_account_id;

-- [admin_approve_job_post] 8.2: Gửi thông báo phê duyệt cho nhà tuyển dụng
INSERT INTO other_notifications (account_id, notification_type, title, message)
VALUES (:account_id, 'JOB_APPROVAL_STATUS', :title, :message);


-- =============================================================================
-- HÀM 9: admin_reject_job_post(job_post_id, rejection_reason, db, admin_account_id)
-- Mô tả: Từ chối tin tuyển dụng kèm lý do (fallback SQL khi không truyền admin_account_id)
-- =============================================================================

-- [admin_reject_job_post] 9.1: Cập nhật trạng thái phê duyệt thành REJECTED kèm lý do
UPDATE job_posts jp
SET approval_status = 'REJECTED',
    approved_at = NOW(),
    rejection_reason = :rejection_reason
FROM recruiter_profiles rp
WHERE jp.job_post_id = :job_post_id
  AND jp.recruiter_id = rp.recruiter_id
RETURNING jp.job_post_id, jp.title, rp.account_id AS recruiter_account_id;

-- [admin_reject_job_post] 9.2: Gửi thông báo từ chối duyệt cho nhà tuyển dụng
INSERT INTO other_notifications (account_id, notification_type, title, message)
VALUES (:account_id, 'JOB_APPROVAL_STATUS', :title, :message);


-- =============================================================================
-- HÀM 10: admin_security_overview(db)
-- Mô tả: Thống kê an ninh, phiên đăng nhập, IP bất thường và nhật ký sự cố hệ thống
-- =============================================================================

-- [admin_security_overview] 10.1: Số phiên đăng nhập đang hoạt động
SELECT COUNT(*) FROM sessions WHERE is_revoked = FALSE AND expires_at > NOW();

-- [admin_security_overview] 10.2: Thống kê đăng nhập thành công / thất bại / bị khóa trong 30 ngày
SELECT
    COUNT(*) FILTER (WHERE event_type = 'LOGIN_SUCCESS') AS ok_cnt,
    COUNT(*) FILTER (WHERE event_type = 'LOGIN_FAILED') AS fail_cnt,
    COUNT(*) FILTER (WHERE event_type = 'LOGIN_FAILED' AND failure_reason = 'ACCOUNT_LOCKED') AS lock_cnt
FROM auth_logs
WHERE created_at >= NOW() - INTERVAL '30 days';

-- [admin_security_overview] 10.3: Độ trễ trung bình & P95 của phân tích CV trong 30 ngày
SELECT
    COALESCE(ROUND(AVG(execution_time_ms)), 0) AS avg_ms,
    COALESCE(ROUND(PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY execution_time_ms)), 0) AS p95_ms
FROM cv_analyses
WHERE created_at >= NOW() - INTERVAL '30 days'
  AND execution_time_ms IS NOT NULL;

-- [admin_security_overview] 10.4: Top 10 IP đáng ngờ đăng nhập thất bại >= 3 lần trong 24h
SELECT
    ip_address,
    COUNT(*) AS failed_attempts,
    MAX(created_at) AS last_attempt_at
FROM auth_logs
WHERE event_type = 'LOGIN_FAILED'
  AND created_at >= NOW() - INTERVAL '24 hours'
GROUP BY ip_address
HAVING COUNT(*) >= 3
ORDER BY failed_attempts DESC
LIMIT 10;

-- [admin_security_overview] 10.5: Thống kê lỗi hệ thống theo từng service trong 30 ngày
SELECT
    service_name,
    COUNT(*) FILTER (WHERE severity = 'WARNING') AS warning_cnt,
    COUNT(*) FILTER (WHERE severity = 'ERROR') AS error_cnt,
    COUNT(*) FILTER (WHERE severity = 'CRITICAL') AS critical_cnt
FROM system_error_logs
WHERE created_at >= NOW() - INTERVAL '30 days'
GROUP BY service_name
ORDER BY critical_cnt DESC, error_cnt DESC;

-- [admin_security_overview] 10.6: Lấy 30 nhật ký sự cố hệ thống mới nhất
SELECT
    error_id,
    service_name,
    severity,
    error_code,
    message,
    stack_trace,
    TO_CHAR(created_at AT TIME ZONE 'Asia/Ho_Chi_Minh', 'HH24:MI') AS time_str,
    TO_CHAR(created_at AT TIME ZONE 'Asia/Ho_Chi_Minh', 'DD/MM') AS date_str,
    created_at
FROM system_error_logs
ORDER BY created_at DESC
LIMIT 30;


-- =============================================================================
-- HÀM 11: admin_get_system_error_detail(error_id, db)
-- Mô tả: Xem chi tiết thông báo lỗi và stack_trace từ bảng system_error_logs
-- =============================================================================

-- [admin_get_system_error_detail] 11.1: Lấy chi tiết một bản ghi lỗi hệ thống theo error_id
SELECT error_id, service_name, severity, error_code, message, stack_trace, created_at
FROM system_error_logs
WHERE error_id = :error_id;
