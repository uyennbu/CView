import json
import sys
import psycopg2

# ==============================================================================
# CẤU HÌNH KẾT NỐI POSTGRESQL (database Cview trên local)
# ==============================================================================
DB_URL = "postgresql://postgres:T1234567890a%40@localhost:5432/cv"

# Tự động lấy dữ liệu mẫu thực tế từ database Cview
SAMPLE_SQL = {
    "role_name": "SELECT role_name FROM roles LIMIT 1;",
    "account_id": "SELECT account_id FROM accounts LIMIT 1;",
    "username": "SELECT username FROM accounts WHERE username IS NOT NULL LIMIT 1;",
    "email": "SELECT LOWER(email) FROM accounts WHERE email IS NOT NULL LIMIT 1;",
    "phone_number": "SELECT phone_number FROM accounts WHERE phone_number IS NOT NULL LIMIT 1;",
    "candidate_id": "SELECT candidate_id FROM candidate_profiles LIMIT 1;",
    "recruiter_id": "SELECT recruiter_id FROM recruiter_profiles LIMIT 1;",
    "company_id": "SELECT company_id FROM companies LIMIT 1;",
    "company_name": "SELECT name FROM companies LIMIT 1;",
    "tax_code": "SELECT tax_code FROM companies WHERE tax_code IS NOT NULL LIMIT 1;",
    "work_email": "SELECT LOWER(work_email) FROM recruiter_profiles WHERE work_email IS NOT NULL LIMIT 1;",
    "address_id": "SELECT address_id FROM addresses LIMIT 1;",
    "job_post_id": "SELECT job_post_id FROM job_posts LIMIT 1;",
    "resume_id": "SELECT resume_id FROM resumes LIMIT 1;",
    "skill_id": "SELECT skill_id FROM skills LIMIT 1;",
    "certificate_id": "SELECT certificate_id FROM certificates LIMIT 1;",
    "domain_id": "SELECT domain_id FROM domains LIMIT 1;",
    "ip_address": "SELECT ip_address FROM auth_logs WHERE ip_address IS NOT NULL LIMIT 1;",
    "refresh_token_hash": "SELECT refresh_token_hash FROM sessions WHERE refresh_token_hash IS NOT NULL LIMIT 1;",
    "other_notif_id": "SELECT notification_id FROM other_notifications LIMIT 1;",
    "job_notif_id": "SELECT notification_id FROM job_notifications LIMIT 1;",
    "error_id": "SELECT error_id FROM system_error_logs LIMIT 1;",
}


def get_all_queries(p):
    """
    Tổng hợp toàn bộ truy vấn SELECT đại diện từ 7 file SQL gốc
    KÈM nhóm truy vấn refactored từ 006_query_refactoring_all.sql để so sánh trực tiếp.
    (Đã bổ sung các truy vấn SELECT còn thiếu từ 7 file .sql, bỏ qua các truy vấn đã có.)
    """
    return {
        # --- 1. auth_service.sql ---
        "auth_1.1_roles_by_name": (
            "SELECT * FROM roles WHERE role_name = %(role_name)s LIMIT 1;",
            p,
        ),

        "auth_2.1_account_roles_join": (
            """
            SELECT r.role_name
            FROM roles r
            JOIN account_roles ar ON ar.role_id = r.role_id
            WHERE ar.account_id = %(account_id)s;
            """,
            p,
        ),
        "auth_3.1_accounts_user_or_email": (
            """
            SELECT * FROM accounts
            WHERE username = %(username)s OR email = %(email)s
            LIMIT 1;
            """,
            p,
        ),
        "auth_3.1_REFACTOR_union_all": (
            """
            SELECT account_id, username, email, password_hash, phone_number, status, last_login_at
            FROM accounts
            WHERE username = %(username)s
            UNION ALL
            SELECT account_id, username, email, password_hash, phone_number, status, last_login_at
            FROM accounts
            WHERE email = %(email)s
              AND username <> %(username)s
            LIMIT 1;
            """,
            p,
        ),
        "auth_3.2_accounts_phone": (
            "SELECT * FROM accounts WHERE phone_number = %(phone_number)s LIMIT 1;",
            p,
        ),
        "auth_3.7_accounts_by_id": (
            "SELECT * FROM accounts WHERE account_id = %(account_id)s;",
            p,
        ),
        "auth_4.3_companies_name_or_tax": (
            """
            SELECT * FROM companies
            WHERE name = %(company_name)s OR tax_code = %(tax_code)s
            LIMIT 1;
            """,
            p,
        ),
        "auth_4.4_recruiter_work_email": (
            "SELECT * FROM recruiter_profiles WHERE work_email = %(work_email)s LIMIT 1;",
            p,
        ),
        "auth_5.2_auth_logs_failed_ip": (
            """
            SELECT COUNT(log_id)
            FROM auth_logs
            WHERE event_type = 'LOGIN_FAILED'
              AND ip_address = %(ip_address)s
              AND created_at >= NOW() - INTERVAL '15 minutes';
            """,
            p,
        ),
        "auth_5.3_auth_logs_failed_acc": (
            """
            SELECT COUNT(log_id)
            FROM auth_logs
            WHERE account_id = %(account_id)s
              AND event_type = 'LOGIN_FAILED'
              AND created_at >= NOW() - INTERVAL '15 minutes';
            """,
            p,
        ),
        "auth_6.1_session_by_token": (
            "SELECT * FROM sessions WHERE refresh_token_hash = %(refresh_token_hash)s LIMIT 1;",
            p,
        ),
        "auth_8.3_candidate_by_account": (
            "SELECT * FROM candidate_profiles WHERE account_id = %(account_id)s LIMIT 1;",
            p,
        ),
        "auth_8.4_recruiter_by_account": (
            "SELECT * FROM recruiter_profiles WHERE account_id = %(account_id)s LIMIT 1;",
            p,
        ),
        "auth_8.x_REFACTOR_view_context": (
            """
            SELECT account_id, username, email, phone_number, status, roles,
                   candidate_id, candidate_full_name, recruiter_id, company_id, recruiter_full_name
            FROM v_account_auth_context
            WHERE account_id = %(account_id)s;
            """,
            p,
        ),
        # --- 2. candidate_service.sql ---
        "cand_1.4_profile_by_id": (
            "SELECT * FROM candidate_profiles WHERE candidate_id = %(candidate_id)s;",
            p,
        ),
        "cand_1.5_address_by_id": (
            "SELECT * FROM addresses WHERE address_id = %(address_id)s;",
            p,
        ),
        "cand_1.x_REFACTOR_profile_join": (
            """
            SELECT a.account_id, a.username, a.email, a.phone_number, a.status,
                   cp.candidate_id, cp.full_name, cp.current_job_title,
                   addr.city, addr.country
            FROM accounts a
            LEFT JOIN candidate_profiles cp ON cp.account_id = a.account_id
            LEFT JOIN addresses addr ON addr.address_id = cp.address_id
            WHERE a.account_id = %(account_id)s;
            """,
            p,
        ),
        "cand_2.4_phone_other_account": (
            """
            SELECT * FROM accounts
            WHERE phone_number = %(phone_number)s
              AND account_id != %(account_id)s
            LIMIT 1;
            """,
            p,
        ),
        "cand_3.2_saved_jobs_cnt": (
            "SELECT COUNT(*) FROM saved_jobs WHERE candidate_id = %(candidate_id)s;",
            p,
        ),
        "cand_3.3_saved_jobs_list": (
            """
            SELECT jp.job_post_id, jp.title, c.name AS company_name, a.city, sj.created_at
            FROM saved_jobs sj
            JOIN job_posts jp ON sj.job_post_id = jp.job_post_id
            JOIN companies c ON jp.company_id = c.company_id
            LEFT JOIN addresses a ON jp.address_id = a.address_id
            WHERE sj.candidate_id = %(candidate_id)s
            ORDER BY sj.created_at DESC
            LIMIT 10 OFFSET 0;
            """,
            p,
        ),
        "cand_3.3_REFACTOR_window_count": (
            """
            SELECT jp.job_post_id, jp.title, c.name AS company_name, a.city,
                   sj.created_at AS saved_at, COUNT(*) OVER() AS total_count
            FROM saved_jobs sj
            JOIN job_posts jp ON sj.job_post_id = jp.job_post_id
            JOIN companies c ON jp.company_id = c.company_id
            LEFT JOIN addresses a ON jp.address_id = a.address_id
            WHERE sj.candidate_id = %(candidate_id)s
            ORDER BY sj.created_at DESC
            LIMIT 10 OFFSET 0;
            """,
            p,
        ),
        # --- 3. job_service.sql ---
        "job_1.2_company_by_id": (
            "SELECT * FROM companies WHERE company_id = %(company_id)s;",
            p,
        ),
        "job_1.3a_job_skills_by_post": (
            "SELECT * FROM job_skills WHERE job_post_id = %(job_post_id)s;",
            p,
        ),
        "job_1.3b_job_certs_by_post": (
            "SELECT * FROM job_certificates WHERE job_post_id = %(job_post_id)s;",
            p,
        ),
        "job_1.3c_job_domains_by_post": (
            "SELECT * FROM job_domains WHERE job_post_id = %(job_post_id)s;",
            p,
        ),
        "job_2.5_company_address_used": (
            """
            SELECT job_post_id FROM job_posts
            WHERE company_id = %(company_id)s
              AND address_id = %(address_id)s
            LIMIT 1;
            """,
            p,
        ),
        "job_2.6_skill_by_id": (
            "SELECT * FROM skills WHERE skill_id = %(skill_id)s;",
            p,
        ),
        "job_2.7_certificate_by_id": (
            "SELECT * FROM certificates WHERE certificate_id = %(certificate_id)s;",
            p,
        ),
        "job_2.8_domain_by_id": (
            "SELECT * FROM domains WHERE domain_id = %(domain_id)s;",
            p,
        ),
        "job_2.13_job_post_by_id": (
            "SELECT * FROM job_posts WHERE job_post_id = %(job_post_id)s;",
            p,
        ),
        "job_3.2_recruiter_jobs_cnt": (
            "SELECT COUNT(job_post_id) FROM job_posts WHERE recruiter_id = %(recruiter_id)s;",
            p,
        ),
        "job_3.3_recruiter_jobs_list": (
            """
            SELECT * FROM job_posts
            WHERE recruiter_id = %(recruiter_id)s
            ORDER BY created_at DESC
            LIMIT 20 OFFSET 0;
            """,
            p,
        ),
        "job_6.3a_resume_by_id": (
            "SELECT * FROM resumes WHERE resume_id = %(resume_id)s;",
            p,
        ),
        "job_6.3b_latest_resume_cand": (
            """
            SELECT * FROM resumes
            WHERE candidate_id = %(candidate_id)s
            ORDER BY created_at DESC
            LIMIT 1;
            """,
            p,
        ),
        "job_7.1_skills_catalog": (
            "SELECT * FROM skills ORDER BY skill_name ASC;",
            {},
        ),
        "job_8.1_certificates_catalog": (
            "SELECT * FROM certificates ORDER BY certificate_name ASC;",
            {},
        ),
        "job_9.1_domains_catalog": (
            "SELECT * FROM domains ORDER BY domain_name ASC;",
            {},
        ),
        "job_10.3_recruiter_by_id": (
            "SELECT * FROM recruiter_profiles WHERE recruiter_id = %(recruiter_id)s;",
            p,
        ),
        "job_11.1_pending_jobs_cnt": (
            "SELECT COUNT(job_post_id) FROM job_posts WHERE approval_status = 'PENDING';",
            {},
        ),
        "job_11.2_pending_jobs_list": (
            """
            SELECT * FROM job_posts
            WHERE approval_status = 'PENDING'
            ORDER BY created_at DESC
            LIMIT 20 OFFSET 0;
            """,
            {},
        ),
        "job_12.2_search_jobs_cnt": (
            """
            SELECT COUNT(*)
            FROM (
                SELECT jp.*
                FROM job_posts jp
                WHERE jp.approval_status = 'APPROVED'
                  AND (jp.deadline IS NULL OR jp.deadline > NOW())
            ) AS anon_1;
            """,
            {},
        ),
        "job_12.3_search_jobs_approved": (
            """
            SELECT jp.* FROM job_posts jp
            WHERE jp.approval_status = 'APPROVED'
              AND (jp.deadline IS NULL OR jp.deadline > NOW())
            ORDER BY jp.created_at DESC
            LIMIT 20 OFFSET 0;
            """,
            {},
        ),
        "job_12.3_REFACTOR_search_window": (
            """
-- Câu 1: Đếm tổng số dòng
        SELECT
    jp.job_post_id, jp.title, jp.position, jp.job_type, jp.workplace_type,
    jp.salary_min, jp.salary_max, jp.is_salary_negotiable, jp.deadline, jp.created_at,
    c.name AS company_name, c.logo_url, a.city
FROM job_posts jp
JOIN companies c ON c.company_id = jp.company_id
LEFT JOIN addresses a ON a.address_id = jp.address_id
WHERE jp.approval_status = 'APPROVED'
  AND (jp.deadline IS NULL OR jp.deadline > NOW())
ORDER BY jp.created_at DESC
LIMIT 20 OFFSET 0;
            """,
            {},
        ),
        "job_12.3_search_title_ilike": (
            """
            SELECT jp.job_post_id, jp.title
            FROM job_posts jp
            WHERE jp.approval_status = 'APPROVED'
              AND jp.title ILIKE '%%developer%%'
            LIMIT 20;
            """,
            {},
        ),
        # --- 4. notification_service.sql ---
        "notif_3.1_other_list": (
            """
            SELECT * FROM other_notifications
            WHERE account_id = %(account_id)s
            ORDER BY created_at DESC
            LIMIT 50 OFFSET 0;
            """,
            p,
        ),
        "notif_4.1_job_list": (
            """
            SELECT * FROM job_notifications
            WHERE candidate_id = %(candidate_id)s
            ORDER BY created_at DESC
            LIMIT 50 OFFSET 0;
            """,
            p,
        ),
        "notif_5.2_job_cnt": (
            """
            SELECT COUNT(*) FROM (
                SELECT * FROM job_notifications
                WHERE candidate_id = %(candidate_id)s
            ) AS anon_1;
            """,
            p,
        ),
        "notif_5.3_other_cnt": (
            """
            SELECT COUNT(*) FROM (
                SELECT * FROM other_notifications
                WHERE account_id = %(account_id)s
            ) AS anon_2;
            """,
            p,
        ),
        "notif_6.1_other_unread_cnt": (
            """
            SELECT COUNT(notification_id)
            FROM other_notifications
            WHERE account_id = %(account_id)s AND is_read IS FALSE;
            """,
            p,
        ),
        "notif_6.3_job_unread_cnt": (
            """
            SELECT COUNT(notification_id)
            FROM job_notifications
            WHERE candidate_id = %(candidate_id)s AND is_read IS FALSE;
            """,
            p,
        ),
        "notif_6.x_REFACTOR_total_unread": (
            """
            SELECT
                (SELECT COUNT(*) FROM other_notifications o
                 WHERE o.account_id = %(account_id)s AND o.is_read IS FALSE)
              + (SELECT COUNT(*) FROM job_notifications j
                 JOIN candidate_profiles cp ON cp.candidate_id = j.candidate_id
                 WHERE cp.account_id = %(account_id)s AND j.is_read IS FALSE) AS total_unread;
            """,
            p,
        ),
        "notif_7.1_other_by_id": (
            "SELECT * FROM other_notifications WHERE notification_id = %(other_notif_id)s;",
            p,
        ),
        "notif_7.5_job_by_id": (
            "SELECT * FROM job_notifications WHERE notification_id = %(job_notif_id)s;",
            p,
        ),
        "notif_10.5_search_history_match": (
            """
            SELECT DISTINCT candidate_id
            FROM search_history
            WHERE (
                domain_id IN (%(domain_id)s)
                OR city ILIKE '%%ha noi%%'
                OR keyword ILIKE '%%developer%%'
            )
            LIMIT 100;
            """,
            p,
        ),
        "notif_10.6_job_notif_dup_check": (
            """
            SELECT * FROM job_notifications
            WHERE candidate_id = %(candidate_id)s
              AND job_post_id = %(job_post_id)s
            LIMIT 1;
            """,
            p,
        ),
        # --- 5. recruiter_service.sql ---
        "rec_1.x_REFACTOR_profile_join": (
            """
            SELECT a.account_id, a.username, a.email, rp.recruiter_id, rp.full_name,
                   c.company_id, c.name AS company_name, addr.city
            FROM accounts a
            JOIN recruiter_profiles rp ON rp.account_id = a.account_id
            JOIN companies c ON c.company_id = rp.company_id
            LEFT JOIN addresses addr ON addr.address_id = c.address_id
            WHERE a.account_id = %(account_id)s;
            """,
            p,
        ),
        "rec_2.5_work_email_other": (
            """
            SELECT * FROM recruiter_profiles
            WHERE work_email = %(work_email)s
              AND recruiter_id != %(recruiter_id)s
            LIMIT 1;
            """,
            p,
        ),
        "rec_2.7_company_name_other": (
            """
            SELECT * FROM companies
            WHERE name = %(company_name)s
              AND company_id != %(company_id)s
            LIMIT 1;
            """,
            p,
        ),
        "rec_2.8_company_tax_other": (
            """
            SELECT * FROM companies
            WHERE tax_code = %(tax_code)s
              AND company_id != %(company_id)s
            LIMIT 1;
            """,
            p,
        ),
        "rec_3.1_recruiter_id_by_account": (
            "SELECT recruiter_id FROM recruiter_profiles WHERE account_id = %(account_id)s;",
            p,
        ),
        "rec_3.2_activity_stats_190d": (
            """
            SELECT log_date, cnt
FROM mv_daily_recruiter_activity
WHERE recruiter_id = (SELECT recruiter_id FROM mv_daily_recruiter_activity LIMIT 1)
  AND log_date >= (NOW() AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE - INTERVAL '190 days'
ORDER BY log_date ASC;
            """,
            p,
        ),
        "rec_3.2_REFACTOR_cte_jobs": (
            """
            WITH recruiter_jobs AS (
                SELECT job_post_id::VARCHAR AS job_id_str
                FROM job_posts
                WHERE recruiter_id = %(recruiter_id)s
            )
            SELECT DATE(al.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh') AS log_date, COUNT(*) AS cnt
            FROM activity_logs al
            JOIN recruiter_jobs rj ON al.target_id = rj.job_id_str
            WHERE al.target_entity = 'JOB_POST'
              AND al.action_type IN ('VIEW_JOB', 'SAVE_JOB', 'APPLY_JOB')
              AND al.created_at >= NOW() - INTERVAL '190 days'
            GROUP BY log_date;
            """,
            p,
        ),
        # --- 6. statistics_admin_overview_service.sql ---
        "ov_1.1_pending_sla_kpi": (
            """
            SELECT
                COUNT(*) AS pending_total,
                COUNT(*) FILTER (WHERE created_at < NOW() - (24 * INTERVAL '1 hour')) AS overdue_sla
            FROM job_posts
            WHERE approval_status = 'PENDING';
            """,
            {},
        ),
        "ov_1.2_approved_rejected_30d": (
            """
            SELECT
                COUNT(*) FILTER (WHERE approval_status = 'APPROVED') AS approved_count,
                COUNT(*) FILTER (WHERE approval_status = 'REJECTED') AS rejected_count
            FROM job_posts
            WHERE approval_status IN ('APPROVED', 'REJECTED')
              AND COALESCE(approved_at, created_at) >= NOW() - (30 * INTERVAL '1 day');
            """,
            {},
        ),
        "ov_1.3_top_rejection_reasons": (
            """
            SELECT
                COALESCE(
                    NULLIF(SUBSTRING(rejection_reason FROM '^\[([^\]]+)\]'), ''),
                    NULLIF(TRIM(rejection_reason), ''),
                    'Lý do khác'
                ) AS reason_label,
                COUNT(*) AS cnt
            FROM job_posts
            WHERE approval_status = 'REJECTED'
              AND COALESCE(approved_at, created_at) >= NOW() - (30 * INTERVAL '1 day')
            GROUP BY reason_label
            ORDER BY cnt DESC
            LIMIT 5;
            """,
            {},
        ),
        "ov_2.2_active_users_kpi": (
            """
            SELECT
                COUNT(DISTINCT a.account_id) AS total_active_accounts,
                COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'CANDIDATE') AS candidates_count,
                COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'RECRUITER') AS recruiters_count
            FROM accounts a
            JOIN account_roles ar ON ar.account_id = a.account_id
            JOIN roles r ON r.role_id = ar.role_id
            WHERE a.status = 'ACTIVE'
              AND r.role_name IN ('CANDIDATE', 'RECRUITER');
            """,
            {},
        ),
        "ov_2.3_cv_analyses_30d": (
            """
            SELECT COUNT(*) AS total_analyses
            FROM cv_analyses
            WHERE created_at BETWEEN NOW() - INTERVAL '30 days' AND NOW();
            """,
            {},
        ),
        "ov_2.4_matching_quality_30d": (
            """
            SELECT
                COALESCE(SUM(total_pairs), 0) AS total_pairs,
                COALESCE(ROUND(SUM(sum_score) / NULLIF(SUM(total_pairs), 0), 2), 0.0) AS avg_score,
                COALESCE(SUM(below_50), 0) AS below_50,
                COALESCE(SUM(from_50_to_70), 0) AS from_50_to_70,
                COALESCE(SUM(from_70_to_85), 0) AS from_70_to_85,
                COALESCE(SUM(above_85), 0) AS above_85
            FROM mv_daily_matching_quality
            WHERE stat_date >= (NOW() AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE - INTERVAL '30 days';
            """,
            {},
        ),
        "ov_2.5_cv_avg_latency_24h": (
            """
            SELECT COALESCE(ROUND(AVG(execution_time_ms)), 0)
            FROM cv_analyses
            WHERE created_at >= NOW() - INTERVAL '24 hours'
              AND execution_time_ms IS NOT NULL;
            """,
            {},
        ),
        "ov_2.6_sys_errors_summary_24h": (
            """
            SELECT
                COUNT(*) FILTER (WHERE severity = 'CRITICAL') AS critical,
                COUNT(*) FILTER (WHERE severity = 'ERROR') AS error,
                COUNT(*) FILTER (WHERE severity = 'WARNING') AS warning
            FROM system_error_logs
            WHERE created_at >= NOW() - INTERVAL '24 hours';
            """,
            {},
        ),
        "ov_2.7_top5_sys_errors_24h": (
            """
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
            """,
            {},
        ),
        "ov_2.8_priority_queue": (
            """
            SELECT
                jp.job_post_id,
                jp.title,
                jp.salary_min,
                jp.salary_max,
                jp.is_salary_negotiable,
                jp.created_at,
                EXTRACT(EPOCH FROM (NOW() - jp.created_at))::INT / 60 AS waiting_minutes,
                (jp.created_at < NOW() - (24 * INTERVAL '1 hour')) AS is_sla_overdue,
                c.company_id,
                c.name AS company_name,
                c.verification_status
            FROM job_posts jp
            JOIN companies c ON c.company_id = jp.company_id
            WHERE jp.approval_status = 'PENDING'
            ORDER BY jp.created_at ASC
            LIMIT 20;
            """,
            {},
        ),
        "ov_2.9_account_growth_daily": (
            """
            SELECT
                DATE(a.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh') AS reg_date,
                COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'CANDIDATE') AS candidates,
                COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'RECRUITER') AS recruiters
            FROM accounts a
            JOIN account_roles ar ON ar.account_id = a.account_id
            JOIN roles r ON r.role_id = ar.role_id
            WHERE a.created_at BETWEEN NOW() - INTERVAL '30 days' AND NOW()
              AND r.role_name IN ('CANDIDATE', 'RECRUITER')
            GROUP BY reg_date
            ORDER BY reg_date ASC;
            """,
            {},
        ),
        "ov_2.10_resumes_uploaded_30d": (
            "SELECT COUNT(*) FROM resumes WHERE created_at BETWEEN NOW() - INTERVAL '30 days' AND NOW();",
            {},
        ),
        "ov_2.11_new_job_posts_30d": (
            "SELECT COUNT(*) FROM job_posts WHERE created_at BETWEEN NOW() - INTERVAL '30 days' AND NOW();",
            {},
        ),
        "ov_2.12_skill_gaps_30d": (
            """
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
                WHERE mr.created_at BETWEEN NOW() - INTERVAL '30 days' AND NOW()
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
            """,
            {},
        ),
        "ov_2.12_REFACTOR_mv_skill_gaps": (
            """
            SELECT skill_id, skill_name, SUM(required_pairs) AS required_pairs,
                   SUM(missing_pairs) AS missing_pairs,
                   COALESCE(ROUND(SUM(missing_pairs) * 100.0 / NULLIF(SUM(required_pairs), 0), 1), 0.0) AS missing_rate_pct
            FROM mv_daily_skill_gaps
            WHERE stat_date >= (NOW() - INTERVAL '30 days')::DATE
              AND requirement_type = 'MANDATORY'
            GROUP BY skill_id, skill_name
            ORDER BY missing_pairs DESC
            LIMIT 5;
            """,
            {},
        ),
        "ov_2.13_suspicious_ips_5_24h": (
            """
            SELECT ip_address, COUNT(*) AS failed_attempts, MAX(created_at) AS last_attempt_at
            FROM auth_logs
            WHERE event_type = 'LOGIN_FAILED'
              AND created_at >= NOW() - INTERVAL '24 hours'
            GROUP BY ip_address
            HAVING COUNT(*) >= 5
            ORDER BY failed_attempts DESC
            LIMIT 5;
            """,
            {},
        ),
        "ov_3.1_growth_role_kpi": (
            """
            SELECT
                COUNT(DISTINCT a.account_id) AS total_users,
                COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'CANDIDATE') AS candidates,
                COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'RECRUITER') AS recruiters,
                COUNT(DISTINCT a.account_id) FILTER (WHERE a.created_at BETWEEN NOW() - INTERVAL '30 days' AND NOW()) AS new_accounts
            FROM accounts a
            JOIN account_roles ar ON ar.account_id = a.account_id
            JOIN roles r ON r.role_id = ar.role_id
            WHERE r.role_name IN ('CANDIDATE', 'RECRUITER');
            """,
            {},
        ),
        "ov_3.2_companies_kpi": (
            """
            SELECT
                COUNT(*) AS total_companies,
                COUNT(*) FILTER (WHERE verification_status = 'VERIFIED') AS verified_companies
            FROM companies;
            """,
            {},
        ),
        "ov_3.3_growth_by_week": (
            """
            SELECT
                DATE_TRUNC('week', a.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE AS period_start,
                COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'CANDIDATE') AS candidates,
                COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'RECRUITER') AS recruiters
            FROM accounts a
            JOIN account_roles ar ON ar.account_id = a.account_id
            JOIN roles r ON r.role_id = ar.role_id
            WHERE a.created_at BETWEEN NOW() - INTERVAL '30 days' AND NOW()
              AND r.role_name IN ('CANDIDATE', 'RECRUITER')
            GROUP BY period_start
            ORDER BY period_start ASC;
            """,
            {},
        ),
        "ov_3.6_account_status_dist": (
            """
            SELECT a.status, COUNT(DISTINCT a.account_id) AS cnt
            FROM accounts a
            JOIN account_roles ar ON ar.account_id = a.account_id
            JOIN roles r ON r.role_id = ar.role_id
            WHERE r.role_name IN ('CANDIDATE', 'RECRUITER')
            GROUP BY a.status;
            """,
            {},
        ),
        "ov_3.7_top_companies_30d": (
            """
            SELECT
                c.company_id,
                c.name AS company_name,
                COUNT(DISTINCT jp.job_post_id) AS new_job_posts_count,
                COUNT(DISTINCT ja.application_id) AS applications_count
            FROM companies c
            LEFT JOIN job_posts jp
                ON jp.company_id = c.company_id
               AND jp.created_at BETWEEN NOW() - INTERVAL '30 days' AND NOW()
            LEFT JOIN job_applications ja
                ON ja.job_post_id = jp.job_post_id
               AND ja.applied_at BETWEEN NOW() - INTERVAL '30 days' AND NOW()
            GROUP BY c.company_id, c.name
            ORDER BY new_job_posts_count DESC
            LIMIT 10;
            """,
            {},
        ),
        "ov_3.8_weekly_production": (
            """
            WITH weeks AS (
                SELECT generate_series(
                    DATE_TRUNC('week', (NOW() - INTERVAL '30 days') AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE,
                    DATE_TRUNC('week', NOW() AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE,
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
            """,
            {},
        ),
        "ov_4.3_matching_scores_30d": (
            """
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
            WHERE created_at BETWEEN NOW() - INTERVAL '30 days' AND NOW();
            """,
            {},
        ),
        "ov_4.4_skill_gaps_by_domain": (
            """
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
               AND mr.created_at BETWEEN NOW() - INTERVAL '30 days' AND NOW()
            WHERE 1=1
              AND js.requirement_type = 'MANDATORY'
            GROUP BY s.skill_id, s.skill_name, d.domain_id, d.domain_name
            ORDER BY missing_pairs_count DESC, mandatory_jobs_count DESC
            LIMIT 10;
            """,
            {},
        ),
        "ov_5.1_activity_logs_30d": (
            "SELECT COUNT(*) FROM activity_logs WHERE created_at BETWEEN NOW() - INTERVAL '30 days' AND NOW();",
            {},
        ),
        "ov_5.2_search_history_30d": (
            "SELECT COUNT(*) FROM search_history WHERE created_at BETWEEN NOW() - INTERVAL '30 days' AND NOW();",
            {},
        ),
        "ov_5.3_conversion_funnel_30d": (
            """
            SELECT
                COUNT(DISTINCT s.account_id) FILTER (WHERE al.action_type = 'SEARCH_JOB') AS step1_search,
                COUNT(DISTINCT s.account_id) FILTER (WHERE al.action_type = 'VIEW_JOB') AS step2_view,
                COUNT(DISTINCT s.account_id) FILTER (WHERE al.action_type IN ('UPLOAD_RESUME', 'ANALYZE_CV')) AS step3_cv,
                COUNT(DISTINCT s.account_id) FILTER (WHERE al.action_type = 'SAVE_JOB') AS step4_save,
                COUNT(DISTINCT s.account_id) FILTER (WHERE al.action_type = 'APPLY_JOB') AS step5_apply
            FROM activity_logs al
            JOIN sessions s ON s.session_id = al.sessions_id
            WHERE al.created_at BETWEEN NOW() - INTERVAL '30 days' AND NOW()
              AND s.account_id IS NOT NULL;
            """,
            {},
        ),
        "ov_5.4_job_notif_read_rate_30d": (
            """
            SELECT
                COUNT(*) AS total_sent,
                COUNT(*) FILTER (WHERE is_read = TRUE) AS read_count,
                COUNT(*) FILTER (WHERE is_read = FALSE) AS unread_count
            FROM job_notifications
            WHERE created_at BETWEEN NOW() - INTERVAL '30 days' AND NOW();
            """,
            {},
        ),
        "ov_5.5_search_history_window": (
            "SELECT COUNT(*) FROM search_history WHERE created_at >= NOW() - INTERVAL '30 days';",
            {},
        ),
        "ov_5.6_top_search_keywords": (
            """
            SELECT TRIM(keyword) AS keyword, COUNT(*) AS search_count
            FROM search_history
            WHERE created_at >= NOW() - INTERVAL '30 days'
              AND keyword IS NOT NULL AND TRIM(keyword) <> ''
            GROUP BY TRIM(keyword)
            ORDER BY search_count DESC
            LIMIT 10;
            """,
            {},
        ),
        "ov_5.7_top5_search_cities": (
            """
            SELECT COALESCE(NULLIF(TRIM(city), ''), 'Khác') AS city, COUNT(*) AS search_count
            FROM search_history
            WHERE created_at >= NOW() - INTERVAL '30 days'
            GROUP BY 1
            ORDER BY search_count DESC
            LIMIT 5;
            """,
            {},
        ),
        "ov_5.8_top5_search_domains": (
            """
            SELECT
                sh.domain_id,
                COALESCE(d.domain_name, 'Khác') AS domain_name,
                COUNT(*) AS search_count
            FROM search_history sh
            LEFT JOIN domains d ON d.domain_id = sh.domain_id
            WHERE sh.created_at >= NOW() - INTERVAL '30 days'
            GROUP BY sh.domain_id, d.domain_name
            ORDER BY search_count DESC
            LIMIT 5;
            """,
            {},
        ),
        "ov_5.9_search_salary_dist": (
            """
            SELECT
                COUNT(*) FILTER (WHERE min_salary IS NOT NULL AND min_salary < 10000000) AS under_10m,
                COUNT(*) FILTER (WHERE min_salary >= 10000000 AND min_salary < 20000000) AS from_10m_to_20m,
                COUNT(*) FILTER (WHERE min_salary >= 20000000 AND min_salary < 30000000) AS from_20m_to_30m,
                COUNT(*) FILTER (WHERE min_salary >= 30000000) AS above_30m,
                COUNT(*) FILTER (WHERE min_salary IS NOT NULL) AS total_with_salary
            FROM search_history
            WHERE created_at >= NOW() - INTERVAL '30 days';
            """,
            {},
        ),
        "ov_6.1_job_notif_history_cnt": (
            "SELECT COUNT(*) FROM job_notifications jn;",
            {},
        ),
        "ov_6.2_job_notif_history_list": (
            """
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
            ORDER BY jn.created_at DESC
            LIMIT 20 OFFSET 0;
            """,
            {},
        ),
        "ov_7.1_quick_view_job_detail": (
            """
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
            WHERE jp.job_post_id = %(job_post_id)s;
            """,
            p,
        ),
        "ov_7.2_quick_view_job_skills": (
            """
            SELECT s.skill_id, s.skill_name, s.category, js.requirement_type, js.min_years_experience
            FROM job_skills js
            JOIN skills s ON s.skill_id = js.skill_id
            WHERE js.job_post_id = %(job_post_id)s;
            """,
            p,
        ),
        "ov_7.3_quick_view_job_certs": (
            """
            SELECT c.certificate_id, c.certificate_name, c.issuer, c.score, jc.is_mandatory
            FROM job_certificates jc
            JOIN certificates c ON c.certificate_id = jc.certificate_id
            WHERE jc.job_post_id = %(job_post_id)s;
            """,
            p,
        ),
        "ov_7.4_quick_view_job_domains": (
            """
            SELECT d.domain_id, d.domain_name
            FROM job_domains jd
            JOIN domains d ON d.domain_id = jd.domain_id
            WHERE jd.job_post_id = %(job_post_id)s;
            """,
            p,
        ),
        "ov_10.1_sessions_active_cnt": (
            "SELECT COUNT(*) FROM sessions WHERE is_revoked = FALSE AND expires_at > NOW();",
            {},
        ),
        "ov_10.2_auth_logs_30d": (
            """
            SELECT
                COUNT(*) FILTER (WHERE event_type = 'LOGIN_SUCCESS') AS ok_cnt,
                COUNT(*) FILTER (WHERE event_type = 'LOGIN_FAILED') AS fail_cnt,
                COUNT(*) FILTER (WHERE event_type = 'LOGIN_FAILED' AND failure_reason = 'ACCOUNT_LOCKED') AS lock_cnt
            FROM auth_logs
            WHERE created_at >= NOW() - INTERVAL '30 days';
            """,
            {},
        ),
        "ov_10.3_cv_latency_p95_30d": (
            """
            SELECT
                COALESCE(ROUND(AVG(execution_time_ms)), 0) AS avg_ms,
                COALESCE(ROUND(PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY execution_time_ms)), 0) AS p95_ms
            FROM cv_analyses
            WHERE created_at >= NOW() - INTERVAL '30 days'
              AND execution_time_ms IS NOT NULL;
            """,
            {},
        ),
        "ov_10.4_suspicious_ips_24h": (
            """
            SELECT ip_address, COUNT(*) AS failed_attempts, MAX(created_at) AS last_attempt_at
            FROM auth_logs
            WHERE event_type = 'LOGIN_FAILED'
              AND created_at >= NOW() - INTERVAL '24 hours'
            GROUP BY ip_address
            HAVING COUNT(*) >= 3
            ORDER BY failed_attempts DESC
            LIMIT 10;
            """,
            {},
        ),
        "ov_10.5_sys_errors_by_svc_30d": (
            """
            SELECT
                service_name,
                COUNT(*) FILTER (WHERE severity = 'WARNING') AS warning_cnt,
                COUNT(*) FILTER (WHERE severity = 'ERROR') AS error_cnt,
                COUNT(*) FILTER (WHERE severity = 'CRITICAL') AS critical_cnt
            FROM system_error_logs
            WHERE created_at >= NOW() - INTERVAL '30 days'
            GROUP BY service_name
            ORDER BY critical_cnt DESC, error_cnt DESC;
            """,
            {},
        ),
        "ov_10.6_latest_30_sys_errors": (
            """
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
            """,
            {},
        ),
        "ov_11.1_sys_error_detail": (
            """
            SELECT error_id, service_name, severity, error_code, message, stack_trace, created_at
            FROM system_error_logs
            WHERE error_id = %(error_id)s;
            """,
            p,
        ),
        # --- 7. statistics_admin_users_service.sql ---
        "usr_1.1_candidates_kpi": (
            """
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
            """,
            {},
        ),
        "usr_1.2_candidates_cnt": (
            """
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
                SELECT candidate_id, COUNT(*) AS saved_jobs_count
                FROM saved_jobs
                GROUP BY candidate_id
            ),
            activity_stat AS (
                SELECT s.account_id, MAX(al.created_at) AS last_activity_at
                FROM sessions s
                JOIN activity_logs al ON al.sessions_id = s.session_id
                WHERE s.account_id IS NOT NULL
                GROUP BY s.account_id
            )
            SELECT COUNT(*)
            FROM candidate_profiles cp
            JOIN accounts a ON a.account_id = cp.account_id
            LEFT JOIN cv_stat ON cv_stat.candidate_id = cp.candidate_id
            WHERE 1=1;
            """,
            {},
        ),
        "usr_1.3_candidates_list": (
            """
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
                SELECT candidate_id, COUNT(*) AS saved_jobs_count
                FROM saved_jobs
                GROUP BY candidate_id
            ),
            activity_stat AS (
                SELECT s.account_id, MAX(al.created_at) AS last_activity_at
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
            LIMIT 20 OFFSET 0;
            """,
            {},
        ),
        "usr_1.3_REFACTOR_lateral_cand": (
            """
            WITH page_candidates AS (
                SELECT cp.candidate_id, a.account_id, a.username, cp.full_name, a.email,
                       a.status AS raw_status, a.created_at AS joined_at, cp.address_id,
                       COUNT(*) OVER() AS total_count
                FROM candidate_profiles cp
                JOIN accounts a ON a.account_id = cp.account_id
                ORDER BY a.created_at DESC
                LIMIT 20 OFFSET 0
            )
            SELECT pc.candidate_id, pc.full_name, COALESCE(cv.resumes_count, 0) AS resumes_count,
                   COALESCE(sv.saved_jobs_count, 0) AS saved_jobs_count, pc.total_count
            FROM page_candidates pc
            LEFT JOIN LATERAL (
                SELECT COUNT(DISTINCT r.resume_id) AS resumes_count
                FROM resumes r WHERE r.candidate_id = pc.candidate_id
            ) cv ON TRUE
            LEFT JOIN LATERAL (
                SELECT COUNT(*) AS saved_jobs_count
                FROM saved_jobs sj WHERE sj.candidate_id = pc.candidate_id
            ) sv ON TRUE
            ORDER BY pc.joined_at DESC;
            """,
            {},
        ),
        "usr_2.1_candidate_detail": (
            """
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
            WHERE cp.candidate_id = %(candidate_id)s;
            """,
            p,
        ),
        "usr_2.2_candidate_resumes": (
            """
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
            WHERE r.candidate_id = %(candidate_id)s
            GROUP BY r.resume_id
            ORDER BY r.created_at DESC;
            """,
            p,
        ),
        "usr_2.3_candidate_resume_skills": (
            """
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
            WHERE r.candidate_id = %(candidate_id)s
            ORDER BY rs.confidence_score DESC, rs.years_experience DESC NULLS LAST;
            """,
            p,
        ),
        "usr_2.4_candidate_cv_analyses": (
            """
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
            WHERE r.candidate_id = %(candidate_id)s
            ORDER BY ca.created_at DESC
            LIMIT 20;
            """,
            p,
        ),
        "usr_2.5_candidate_saved_20": (
            """
            SELECT
                sj.job_post_id,
                jp.title AS job_title,
                c.name AS company_name,
                sj.notes,
                sj.created_at AS saved_at
            FROM saved_jobs sj
            JOIN job_posts jp ON jp.job_post_id = sj.job_post_id
            JOIN companies c ON c.company_id = jp.company_id
            WHERE sj.candidate_id = %(candidate_id)s
            ORDER BY sj.created_at DESC
            LIMIT 20;
            """,
            p,
        ),
        "usr_2.6_candidate_apps_20": (
            """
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
            WHERE ja.candidate_id = %(candidate_id)s
            ORDER BY ja.applied_at DESC
            LIMIT 20;
            """,
            p,
        ),
        "usr_5.1_recruiters_kpi": (
            """
            SELECT
                COUNT(DISTINCT rp.recruiter_id) AS total_recruiters,
                COUNT(DISTINCT rp.recruiter_id) FILTER (WHERE c.verification_status = 'VERIFIED') AS verified_tax_count,
                COUNT(DISTINCT rp.recruiter_id) FILTER (WHERE c.verification_status = 'PENDING') AS pending_tax_count,
                COUNT(DISTINCT rp.recruiter_id) FILTER (WHERE a.status = 'SUSPENDED') AS locked_accounts_count
            FROM recruiter_profiles rp
            JOIN companies c ON c.company_id = rp.company_id
            JOIN accounts a ON a.account_id = rp.account_id;
            """,
            {},
        ),
        "usr_5.2_recruiters_cnt": (
            """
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
            WHERE 1=1;
            """,
            {},
        ),
        "usr_5.3_recruiters_list": (
            """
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
            LIMIT 20 OFFSET 0;
            """,
            {},
        ),
        "usr_6.1_recruiter_detail": (
            """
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
            WHERE rp.recruiter_id = %(recruiter_id)s;
            """,
            p,
        ),
        "usr_6.2_recruiter_jobs_30": (
            """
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
            WHERE jp.recruiter_id = %(recruiter_id)s
            GROUP BY jp.job_post_id
            ORDER BY jp.created_at DESC
            LIMIT 30;
            """,
            p,
        ),
        "usr_7.2_recruiter_accounts_by_co": (
            "SELECT account_id FROM recruiter_profiles WHERE company_id = %(company_id)s;",
            p,
        ),
    }


def fetch_sample_params(cur):
    params = {}
    for key, q in SAMPLE_SQL.items():
        try:
            cur.execute(q)
            row = cur.fetchone()
            params[key] = row[0] if row else None
        except Exception:
            params[key] = None
    return params


def find_scan_nodes(plan_node):
    scans = []
    node_type = plan_node.get("Node Type", "")
    if "Scan" in node_type:
        rel = plan_node.get("Relation Name", "")
        idx = plan_node.get("Index Name", "")
        if idx:
            scans.append(f"{node_type}({idx})")
        elif rel:
            scans.append(f"{node_type}({rel})")
        else:
            scans.append(node_type)
    for child in plan_node.get("Plans", []):
        scans.extend(find_scan_nodes(child))
    return scans


def measure_query(cur, sql, params, runs=2):
    explain_sql = "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + sql
    last_time = None
    scan_summary = ""
    for _ in range(runs):
        cur.execute(explain_sql, params)
        data = cur.fetchone()[0][0]
        last_time = float(data["Execution Time"])
        scans = find_scan_nodes(data["Plan"])
        scan_summary = " + ".join(scans) if scans else data["Plan"].get("Node Type", "")
    return last_time, scan_summary


def run_benchmark(label):
    conn = psycopg2.connect(DB_URL)
    conn.autocommit = True
    cur = conn.cursor()

    params = fetch_sample_params(cur)
    queries = get_all_queries(params)

    results = {}
    print(f"\n=== Đang đo TOÀN BỘ 7 FILE SQL + BẢN REFACTORED | Chế độ: {label.upper()} ===")
    for name, (sql, q_params) in queries.items():
        try:
            exec_ms, scan_info = measure_query(cur, sql, q_params, runs=2)
            results[name] = {"ms": round(exec_ms, 3), "scan": scan_info}
            print(f"  {name:34s}: {exec_ms:8.3f} ms  | {scan_info}")
        except Exception as e:
            results[name] = {"ms": None, "scan": f"ERROR: {e}"}
            print(f"  {name:34s}: ERROR ({e})")

    out_file = f"benchmark_all_{label}.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"-> Đã lưu kết quả vào {out_file}")

    cur.close()
    conn.close()


def compare_results(before_file="benchmark_all_before.json", after_file="benchmark_all_after.json"):
    with open(before_file, "r", encoding="utf-8") as f:
        before = json.load(f)
    with open(after_file, "r", encoding="utf-8") as f:
        after = json.load(f)

    header = f"| {'Truy vấn':<34} | {'Trước (ms)':>10} | {'Sau (ms)':>10} | {'Cải thiện':>10} | {'Scan trước -> sau'} |"
    sep = f"|{'-'*36}|{'-'*12}|{'-'*12}|{'-'*12}|{'-'*40}|"
    print("\n" + header)
    print(sep)

    for name in before:
        b = before[name]["ms"]
        a = after.get(name, {}).get("ms")
        bs = before[name].get("scan", "")
        ascan = after.get(name, {}).get("scan", "")
        if b is not None and a is not None and b > 0:
            pct = ((b - a) / b) * 100.0
            print(f"| {name:<34} | {b:10.3f} | {a:10.3f} | {pct:9.1f}% | {bs} -> {ascan} |")
        else:
            print(f"| {name:<34} | {str(b):>10} | {str(a):>10} | {'N/A':>10} | {bs} -> {ascan} |")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "compare"
    if mode in ("before", "after"):
        run_benchmark(mode)
    elif mode == "compare":
        compare_results()
    else:
        print("Cách dùng: python test_all_services-v3.py [before | after | compare]")
