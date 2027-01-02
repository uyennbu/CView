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
    Tổng hợp toàn bộ truy vấn SELECT từ 7 file *_final_2.sql:
    1. auth_service_final_2.sql
    2. candidate_service_final_2.sql
    3. job_service_final_2.sql
    4. notification_service_final_2.sql (giữ nguyên query để phát hiện lỗi nếu có)
    5. recruiter_service_final_2.sql (rec_3.2 dùng CTE ép kiểu job_post_id::VARCHAR)
    6. statistics_admin_overview_service_final_2.sql (ov_2.4 dùng matched_results,
       ov_2.12 dùng MV mv_daily_skill_gaps, ov_3.8 dùng CTE + LEFT JOIN)
    7. statistics_admin_users_service_final_2.sql (usr_1.2 dùng Pagination-first CTE + LATERAL)
    """
    return {
        # --- 1. auth_service_final_2.sql ---
        "auth_1.1_roles_by_name": (
            """
            SELECT role_id, role_name, description
            FROM roles
            WHERE role_name = %(role_name)s
            LIMIT 1;
            """,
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
        "auth_3.1_union_username_email": (
            """
            SELECT account_id, username, email
            FROM accounts
            WHERE username = %(username)s
            UNION ALL
            SELECT account_id, username, email
            FROM accounts
            WHERE email = %(email)s
              AND username <> %(username)s
            LIMIT 1;
            """,
            p,
        ),
        "auth_3.2_accounts_phone": (
            """
            SELECT account_id
            FROM accounts
            WHERE phone_number = %(phone_number)s
            LIMIT 1;
            """,
            p,
        ),
        "auth_4.3_union_company_name_tax": (
            """
            SELECT company_id, name, tax_code
            FROM companies
            WHERE name = %(company_name)s
            UNION ALL
            SELECT company_id, name, tax_code
            FROM companies
            WHERE tax_code = %(tax_code)s
              AND name <> %(company_name)s
            LIMIT 1;
            """,
            p,
        ),
        "auth_4.4_recruiter_work_email": (
            """
            SELECT recruiter_id
            FROM recruiter_profiles
            WHERE work_email = %(work_email)s
            LIMIT 1;
            """,
            p,
        ),
        "auth_5.1_login_union_all": (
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
        "auth_8.1_view_account_context": (
            """
            SELECT
                account_id,
                username,
                email,
                phone_number,
                status,
                roles,
                candidate_id,
                candidate_full_name,
                recruiter_id,
                company_id,
                recruiter_full_name
            FROM v_account_auth_context
            WHERE account_id = %(account_id)s;
            """,
            p,
        ),

        # --- 2. candidate_service_final_2.sql ---
        "cand_1.1_profile_left_join": (
            """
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
            WHERE a.account_id = %(account_id)s;
            """,
            p,
        ),
        "cand_2.1_phone_other_account": (
            """
            SELECT account_id
            FROM accounts
            WHERE phone_number = %(phone_number)s
              AND account_id != %(account_id)s
            LIMIT 1;
            """,
            p,
        ),
        "cand_3.1_candidate_id_by_acc": (
            """
            SELECT candidate_id
            FROM candidate_profiles
            WHERE account_id = %(account_id)s
            LIMIT 1;
            """,
            p,
        ),
        "cand_3.2_saved_jobs_window": (
            """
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
            WHERE sj.candidate_id = %(candidate_id)s
            ORDER BY sj.created_at DESC
            LIMIT 10 OFFSET 0;
            """,
            p,
        ),

        # --- 3. job_service_final_2.sql ---
        "job_1.1_recruiter_by_acc": (
            """
            SELECT recruiter_id, company_id
            FROM recruiter_profiles
            WHERE account_id = %(account_id)s
            LIMIT 1;
            """,
            p,
        ),
        "job_2.2_recruiter_jobs_window": (
            """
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
            WHERE recruiter_id = %(recruiter_id)s
            ORDER BY created_at DESC
            LIMIT 20 OFFSET 0;
            """,
            p,
        ),
        "job_3.1_job_detail_join": (
            """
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
            WHERE jp.job_post_id = %(job_post_id)s;
            """,
            p,
        ),
        "job_6.1_skills_catalog": (
            """
            SELECT skill_id, skill_name, category
            FROM skills
            ORDER BY skill_name ASC;
            """,
            {},
        ),
        "job_6.2_certificates_catalog": (
            """
            SELECT certificate_id, certificate_name, category, issuer, score
            FROM certificates
            ORDER BY certificate_name ASC;
            """,
            {},
        ),
        "job_6.3_domains_catalog": (
            """
            SELECT domain_id, domain_name
            FROM domains
            ORDER BY domain_name ASC;
            """,
            {},
        ),
        "job_8.1_pending_jobs_count": (
            """
            SELECT COUNT(job_post_id)
            FROM job_posts
            WHERE approval_status = 'PENDING';
            """,
            {},
        ),
        "job_8.2_pending_jobs_list": (
            """
            SELECT *
            FROM job_posts
            WHERE approval_status = 'PENDING'
            ORDER BY created_at DESC
            LIMIT 20 OFFSET 0;
            """,
            {},
        ),
        "job_9.2_search_jobs_count": (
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
        "job_9.3_search_jobs_list": (
            """
            SELECT jp.*
            FROM job_posts jp
            WHERE jp.approval_status = 'APPROVED'
              AND (jp.deadline IS NULL OR jp.deadline > NOW())
            ORDER BY jp.created_at DESC
            LIMIT 20 OFFSET 0;
            """,
            {},
        ),
        "job_9.4_candidate_by_acc": (
            """
            SELECT *
            FROM candidate_profiles
            WHERE account_id = %(account_id)s
            LIMIT 1;
            """,
            p,
        ),

        # --- 4. notification_service_final_2.sql ---
        "notif_3.1_job_notifs_window": (
            """
            SELECT notification_id, title, content, is_read, read_at, created_at, job_post_id,
                   COUNT(*) OVER() AS total_count
            FROM job_notifications jn
            JOIN candidate_profiles cp ON cp.candidate_id = jn.candidate_id
            WHERE cp.account_id = %(account_id)s
            ORDER BY jn.created_at DESC
            LIMIT 20 OFFSET 0;
            """,
            p,
        ),
        "notif_3.2_other_notifs_window": (
            """
            SELECT notification_id, notification_type, title, message, is_read, read_at, created_at,
                   COUNT(*) OVER() AS total_count
            FROM other_notifications
            WHERE account_id = %(account_id)s
            ORDER BY created_at DESC
            LIMIT 20 OFFSET 0;
            """,
            p,
        ),
        "notif_4.1_total_unread": (
            """
            SELECT
                (
                    SELECT COUNT(*)
                    FROM other_notifications o
                    WHERE o.account_id = %(account_id)s
                      AND o.is_read IS FALSE
                ) + (
                    SELECT COUNT(*)
                    FROM job_notifications j
                    JOIN candidate_profiles cp ON cp.candidate_id = j.candidate_id
                    WHERE cp.account_id = %(account_id)s
                      AND j.is_read IS FALSE
                ) AS total_unread;
            """,
            p,
        ),

        # --- 5. recruiter_service_final_2.sql ---
        "rec_1.1_profile_join": (
            """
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
            WHERE a.account_id = %(account_id)s;
            """,
            p,
        ),
        "rec_2.1_work_email_other": (
            """
            SELECT recruiter_id
            FROM recruiter_profiles
            WHERE work_email = %(work_email)s
              AND recruiter_id != %(recruiter_id)s
            LIMIT 1;
            """,
            p,
        ),
        "rec_2.2_phone_other_account": (
            """
            SELECT account_id
            FROM accounts
            WHERE phone_number = %(phone_number)s
              AND account_id != %(account_id)s
            LIMIT 1;
            """,
            p,
        ),
        "rec_2.3_company_name_tax_other": (
            """
            SELECT company_id, name, tax_code
            FROM companies
            WHERE (name = %(company_name)s OR tax_code = %(tax_code)s)
              AND company_id != %(company_id)s
            LIMIT 1;
            """,
            p,
        ),
        "rec_3.1_recruiter_id_by_account": (
            """
            SELECT recruiter_id
            FROM recruiter_profiles
            WHERE account_id = %(account_id)s;
            """,
            p,
        ),
        "rec_3.2_activity_stats_cte": (
            """
            WITH recruiter_jobs AS (
                SELECT job_post_id::VARCHAR AS job_id_str
                FROM job_posts
                WHERE recruiter_id = %(recruiter_id)s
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
            """,
            p,
        ),

        # --- 6. statistics_admin_overview_service_final_2.sql ---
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
                    NULLIF(SUBSTRING(rejection_reason FROM '^\\[([^\\]]+)\\]'), ''),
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
                COUNT(*) AS total_pairs,
                COALESCE(ROUND(AVG(overall_score), 1), 0.0) AS avg_score,
                COUNT(*) FILTER (WHERE overall_score < 50) AS below_50,
                COUNT(*) FILTER (WHERE overall_score >= 50 AND overall_score < 70) AS from_50_to_70,
                COUNT(*) FILTER (WHERE overall_score >= 70 AND overall_score <= 85) AS from_70_to_85,
                COUNT(*) FILTER (WHERE overall_score > 85) AS above_85
            FROM matched_results
            WHERE created_at BETWEEN NOW() - INTERVAL '30 days' AND NOW();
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
                jp.job_post_id, jp.title, jp.salary_min, jp.salary_max, jp.is_salary_negotiable,
                jp.created_at,
                EXTRACT(EPOCH FROM (NOW() - jp.created_at))::INT / 60 AS waiting_minutes,
                (jp.created_at < NOW() - (24 * INTERVAL '1 hour')) AS is_sla_overdue,
                c.company_id, c.name AS company_name, c.verification_status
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
        "ov_2.12_mv_skill_gaps": (
            """
            SELECT
                skill_id,
                skill_name,
                SUM(required_pairs) AS required_pairs,
                SUM(missing_pairs) AS missing_pairs,
                COALESCE(ROUND(SUM(missing_pairs) * 100.0 / NULLIF(SUM(required_pairs), 0), 1), 0.0) AS missing_rate_pct
            FROM mv_daily_skill_gaps
            WHERE stat_date BETWEEN ((NOW() - INTERVAL '30 days') AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE
                                AND (NOW() AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE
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
        "ov_3.8_weekly_production_cte": (
            """
            WITH weeks AS (
                SELECT generate_series(
                    DATE_TRUNC('week', (NOW() - INTERVAL '30 days') AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE,
                    DATE_TRUNC('week', NOW() AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE,
                    INTERVAL '1 week'
                )::DATE AS week_start
            ),
            acc_weekly AS (
                SELECT
                    DATE_TRUNC('week', a.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE AS week_start,
                    COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'CANDIDATE') AS new_candidates,
                    COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'RECRUITER') AS new_recruiters
                FROM accounts a
                JOIN account_roles ar ON ar.account_id = a.account_id
                JOIN roles r ON r.role_id = ar.role_id
                WHERE a.created_at BETWEEN NOW() - INTERVAL '30 days' AND NOW()
                  AND r.role_name IN ('CANDIDATE', 'RECRUITER')
                GROUP BY 1
            ),
            res_weekly AS (
                SELECT
                    DATE_TRUNC('week', created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE AS week_start,
                    COUNT(*) AS resumes_uploaded
                FROM resumes
                WHERE created_at BETWEEN NOW() - INTERVAL '30 days' AND NOW()
                GROUP BY 1
            ),
            job_weekly AS (
                SELECT
                    DATE_TRUNC('week', created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE AS week_start,
                    COUNT(*) AS new_job_posts
                FROM job_posts
                WHERE created_at BETWEEN NOW() - INTERVAL '30 days' AND NOW()
                GROUP BY 1
            )
            SELECT
                w.week_start,
                TO_CHAR(w.week_start, 'DD/MM') AS label,
                COALESCE(aw.new_candidates, 0) AS new_candidates,
                COALESCE(aw.new_recruiters, 0) AS new_recruiters,
                COALESCE(rw.resumes_uploaded, 0) AS resumes_uploaded,
                COALESCE(jw.new_job_posts, 0) AS new_job_posts
            FROM weeks w
            LEFT JOIN acc_weekly aw ON aw.week_start = w.week_start
            LEFT JOIN res_weekly rw ON rw.week_start = w.week_start
            LEFT JOIN job_weekly jw ON jw.week_start = w.week_start
            ORDER BY w.week_start ASC;
            """,
            {},
        ),

        # --- 7. statistics_admin_users_service_final_2.sql ---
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
        "usr_1.2_candidates_lateral": (
            """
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
                ORDER BY a.created_at DESC
                LIMIT 20 OFFSET 0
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
            """,
            {},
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


def measure_query(cur, sql, params, runs=5):
    """Chạy warm-up 1 lần đầu (bỏ qua nhiễu cache), lấy trung bình các lần sau."""
    explain_sql = "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + sql
    times = []
    scan_summary = ""
    for i in range(runs):
        cur.execute(explain_sql, params)
        data = cur.fetchone()[0][0]
        if i > 0:
            times.append(float(data["Execution Time"]))
        scans = find_scan_nodes(data["Plan"])
        scan_summary = " + ".join(scans) if scans else data["Plan"].get("Node Type", "")
    avg_time = sum(times) / len(times) if times else 0.0
    return avg_time, scan_summary


def run_benchmark(label):
    conn = psycopg2.connect(DB_URL)
    conn.autocommit = True
    cur = conn.cursor()

    params = fetch_sample_params(cur)
    queries = get_all_queries(params)

    results = {}
    print(f"\n=== Đang đo TOÀN BỘ 7 FILE *_final_2.sql | Chế độ: {label.upper()} ===")
    for name, (sql, q_params) in queries.items():
        try:
            exec_ms, scan_info = measure_query(cur, sql, q_params, runs=5)
            results[name] = {"ms": round(exec_ms, 3), "scan": scan_info}
            print(f"  {name:34s}: {exec_ms:8.3f} ms  | {scan_info}")
        except Exception as e:
            results[name] = {"ms": None, "scan": f"ERROR: {e}"}
            print(f"  {name:34s}: ERROR ({e})")

    out_file = f"benchmark_final2_{label}.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"-> Đã lưu kết quả vào {out_file}")

    cur.close()
    conn.close()


def compare_results(before_file="benchmark_final2_before.json", after_file="benchmark_final2_after.json"):
    with open(before_file, "r", encoding="utf-8") as f:
        before = json.load(f)
    with open(after_file, "r", encoding="utf-8") as f:
        after = json.load(f)

    header = f"| {'Truy vấn':<34} | {'Trước (ms)':>10} | {'Sau (ms)':>10} | {'Cải thiện':>10} | {'Scan trước -> sau'} |"
    sep = f"|{'-'*36}|{'-'*12}|{'-'*12}|{'-'*12}|{'-'*40}|"
    print("\n" + header)
    print(sep)

    for name in after:
        a = after[name]["ms"]
        ascan = after[name].get("scan", "")
        b = before.get(name, {}).get("ms")
        bs = before.get(name, {}).get("scan", "N/A")
        if b is not None and a is not None and b > 0:
            pct = ((b - a) / b) * 100.0
            print(f"| {name:<34} | {b:10.3f} | {a:10.3f} | {pct:9.1f}% | {bs} -> {ascan} |")
        else:
            print(f"| {name:<34} | {str(b):>10} | {str(a):>10} | {'N/A':>10} | {bs} -> {ascan} |")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "after"
    if mode in ("before", "after"):
        run_benchmark(mode)
    elif mode == "compare":
        compare_results()
    else:
        print("Cách dùng: python test_final_2.py [before | after | compare]")
