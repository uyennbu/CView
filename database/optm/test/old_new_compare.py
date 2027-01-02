#!/usr/bin/env python3
"""
benchmark_sql_compare.py
So sánh tốc độ thực thi (EXPLAIN ANALYZE) giữa các truy vấn SQL bản gốc (*_service.sql)
và bản tối ưu (*_service_final.sql) trên PostgreSQL.

Cách chạy:
  pip install psycopg2-binary pandas openpyxl
  export DATABASE_URL="postgresql://user:password@localhost:5432/cview_db"
  python benchmark_sql_compare.py

Lưu ý an toàn:
  - Mọi câu lệnh INSERT / UPDATE / DELETE đều chạy bên trong transaction và ROLLBACK
    sau khi đo xong để KHÔNG làm thay đổi dữ liệu thật.
  - Script tự động lấy mẫu dữ liệu thật từ DB để làm tham số test (nếu bảng có dữ liệu).
"""

import os
import json
import time
import statistics
import psycopg2
from psycopg2.extras import RealDictCursor
import pandas as pd

# =============================================================================
# CẤU HÌNH KẾT NỐI & SỐ LẦN CHẠY LẶP
# =============================================================================

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:T1234567890a%40@localhost:5432/cv"
)
WARMUP_RUNS = 2
BENCHMARK_RUNS = 5
OUTPUT_XLSX = "sql_benchmark_comparison.xlsx"
OUTPUT_CSV = "sql_benchmark_comparison.csv"


def fetch_sample_params(conn):
    """Tự động lấy ID/giá trị mẫu từ DB thật để câu truy vấn chạy đúng ngữ cảnh."""
    params = {
        "account_id": None,
        "candidate_id": None,
        "recruiter_id": None,
        "company_id": None,
        "address_id": None,
        "job_post_id": None,
        "notification_id": None,
        "username": "nonexistent_user_bench",
        "email_lower": "nonexistent_bench@example.com",
        "company_name": "Nonexistent Company Bench",
        "tax_code": "0000000000",
        "token_hash": "0" * 64,
        "role_name": "CANDIDATE",
        "limit": 20,
        "offset": 0,
        "sla_hours": 24,
        "start_dt": "2026-01-01 00:00:00+07",
        "end_dt": "2027-01-01 23:59:59+07",
        "skill_ids": [1, 2],
        "requirement_types": ["MANDATORY", "OPTIONAL"],
        "min_years": [1, 0],
        "job_domain_ids": [1],
        "city_pattern": "%Hà Nội%",
        "kw_pattern": "%Python%",
        "title": "Bench Job Notification",
        "content": "Bench content",
        "new_status": "VERIFIED",
        "message": "Bench message",
    }

    queries = [
        ("SELECT account_id, username, LOWER(email) AS email FROM accounts LIMIT 1;", "account"),
        ("SELECT candidate_id, account_id FROM candidate_profiles LIMIT 1;", "candidate"),
        ("SELECT recruiter_id, account_id, company_id FROM recruiter_profiles LIMIT 1;", "recruiter"),
        ("SELECT company_id, name, tax_code, address_id FROM companies LIMIT 1;", "company"),
        ("SELECT job_post_id FROM job_posts WHERE approval_status = 'PENDING' LIMIT 1;", "pending_job"),
        ("SELECT job_post_id FROM job_posts LIMIT 1;", "job"),
        ("SELECT refresh_token_hash FROM sessions WHERE is_revoked = FALSE LIMIT 1;", "session"),
        ("SELECT notification_id FROM other_notifications LIMIT 1;", "other_notif"),
    ]

    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        for q, key in queries:
            try:
                cur.execute(q)
                row = cur.fetchone()
                if not row:
                    continue
                if key == "account":
                    params["account_id"] = row["account_id"]
                    params["username"] = row["username"] or params["username"]
                    params["email_lower"] = row["email"] or params["email_lower"]
                elif key == "candidate":
                    params["candidate_id"] = row["candidate_id"]
                    if not params["account_id"]:
                        params["account_id"] = row["account_id"]
                elif key == "recruiter":
                    params["recruiter_id"] = row["recruiter_id"]
                    params["company_id"] = row["company_id"]
                elif key == "company":
                    params["company_id"] = params["company_id"] or row["company_id"]
                    params["company_name"] = row["name"] or params["company_name"]
                    params["tax_code"] = row["tax_code"] or params["tax_code"]
                    params["address_id"] = row["address_id"]
                elif key == "pending_job":
                    params["job_post_id"] = row["job_post_id"]
                elif key == "job" and not params["job_post_id"]:
                    params["job_post_id"] = row["job_post_id"]
                elif key == "session":
                    params["token_hash"] = row["refresh_token_hash"]
                elif key == "other_notif":
                    params["notification_id"] = row["notification_id"]
            except Exception:
                conn.rollback()
    conn.rollback()
    return params


# =============================================================================
# DANH SÁCH CÁC CẶP TRUY VẤN SO SÁNH (BẢN GỐC vs BẢN FINAL)
# Mỗi phần tử: (service, case_name, old_sqls, new_sqls)
#   - old_sqls / new_sqls là list các câu SQL (với các trường hợp gộp N câu -> 1 câu)
# =============================================================================
def build_benchmark_cases():
    return [
        # ---------------- AUTH SERVICE ----------------
        (
            "auth_service",
            "3.1 Kiểm tra trùng username/email (OR vs UNION ALL)",
            [
                "SELECT * FROM accounts WHERE username = %(username)s OR email = %(email_lower)s LIMIT 1;"
            ],
            [
                """SELECT account_id, username, email FROM accounts WHERE username = %(username)s
                   UNION ALL
                   SELECT account_id, username, email FROM accounts WHERE email = %(email_lower)s AND username <> %(username)s
                   LIMIT 1;"""
            ],
        ),
        (
            "auth_service",
            "4.3 Kiểm tra trùng company name/tax_code (OR vs UNION ALL)",
            [
                "SELECT * FROM companies WHERE name = %(company_name)s OR tax_code = %(tax_code)s LIMIT 1;"
            ],
            [
                """SELECT company_id, name, tax_code FROM companies WHERE name = %(company_name)s
                   UNION ALL
                   SELECT company_id, name, tax_code FROM companies WHERE tax_code = %(tax_code)s AND name <> %(company_name)s
                   LIMIT 1;"""
            ],
        ),
        (
            "auth_service",
            "7.1-7.2 Logout session (SELECT+UPDATE vs Atomic UPDATE)",
            [
                "SELECT * FROM sessions WHERE refresh_token_hash = %(token_hash)s LIMIT 1;",
                "UPDATE sessions SET is_revoked = TRUE WHERE refresh_token_hash = %(token_hash)s AND is_revoked = FALSE;"
            ],
            [
                "UPDATE sessions SET is_revoked = TRUE WHERE refresh_token_hash = %(token_hash)s AND is_revoked = FALSE RETURNING session_id, account_id;"
            ],
        ),
        (
            "auth_service",
            "8.1 Lấy thông tin account hiện tại (4 SELECT vs View)",
            [
                "SELECT * FROM accounts WHERE account_id = %(account_id)s;",
                "SELECT r.role_name FROM roles r JOIN account_roles ar ON ar.role_id = r.role_id WHERE ar.account_id = %(account_id)s;",
                "SELECT * FROM candidate_profiles WHERE account_id = %(account_id)s LIMIT 1;",
                "SELECT * FROM recruiter_profiles WHERE account_id = %(account_id)s LIMIT 1;",
            ],
            [
                """SELECT account_id, username, email, phone_number, status, roles,
                          candidate_id, candidate_full_name, recruiter_id, company_id, recruiter_full_name
                   FROM v_account_auth_context
                   WHERE account_id = %(account_id)s;"""
            ],
        ),

        # ---------------- CANDIDATE SERVICE ----------------
        (
            "candidate_service",
            "1.1 Lấy hồ sơ ứng viên (3 SELECT vs 1 LEFT JOIN)",
            [
                "SELECT * FROM accounts WHERE account_id = %(account_id)s;",
                "SELECT * FROM candidate_profiles WHERE account_id = %(account_id)s LIMIT 1;",
                "SELECT * FROM addresses WHERE address_id = %(address_id)s;",
            ],
            [
                """SELECT a.account_id, a.username, a.email, a.phone_number, a.status,
                          cp.candidate_id, cp.full_name, cp.date_of_birth, cp.gender,
                          cp.current_job_title, cp.years_of_experience, cp.education_level, cp.address_id,
                          addr.street_address, addr.ward, addr.city, addr.country
                   FROM accounts a
                   LEFT JOIN candidate_profiles cp ON cp.account_id = a.account_id
                   LEFT JOIN addresses addr ON addr.address_id = cp.address_id
                   WHERE a.account_id = %(account_id)s;"""
            ],
        ),
        (
            "candidate_service",
            "3.2 Lấy việc làm đã lưu phân trang (COUNT+SELECT vs Window)",
            [
                "SELECT COUNT(*) FROM saved_jobs WHERE candidate_id = %(candidate_id)s;",
                """SELECT jp.job_post_id, jp.title, jp.position, c.name AS company_name, a.city,
                          jp.job_type, jp.workplace_type, jp.salary_min, jp.salary_max,
                          jp.is_salary_negotiable, sj.created_at AS saved_at
                   FROM saved_jobs sj
                   JOIN job_posts jp ON sj.job_post_id = jp.job_post_id
                   JOIN companies c ON jp.company_id = c.company_id
                   LEFT JOIN addresses a ON jp.address_id = a.address_id
                   WHERE sj.candidate_id = %(candidate_id)s
                   ORDER BY sj.created_at DESC
                   LIMIT %(limit)s OFFSET %(offset)s;"""
            ],
            [
                """SELECT jp.job_post_id, jp.title, jp.position, c.name AS company_name, a.city,
                          jp.job_type, jp.workplace_type, jp.salary_min, jp.salary_max,
                          jp.is_salary_negotiable, sj.created_at AS saved_at,
                          COUNT(*) OVER() AS total_count
                   FROM saved_jobs sj
                   JOIN job_posts jp ON sj.job_post_id = jp.job_post_id
                   JOIN companies c ON jp.company_id = c.company_id
                   LEFT JOIN addresses a ON jp.address_id = a.address_id
                   WHERE sj.candidate_id = %(candidate_id)s
                   ORDER BY sj.created_at DESC
                   LIMIT %(limit)s OFFSET %(offset)s;"""
            ],
        ),

        # ---------------- JOB SERVICE ----------------
        (
            "job_service",
            "8/11 Lấy tin chờ duyệt (SELECT * vs chỉ lấy cột cần thiết)",
            [
                "SELECT COUNT(job_post_id) FROM job_posts WHERE approval_status = 'PENDING';",
                "SELECT * FROM job_posts WHERE approval_status = 'PENDING' ORDER BY created_at DESC LIMIT %(limit)s OFFSET %(offset)s;",
            ],
            [
                "SELECT COUNT(*) AS total_count FROM job_posts WHERE approval_status = 'PENDING';",
                """SELECT job_post_id, title, position, company_id, recruiter_id,
                          salary_min, salary_max, is_salary_negotiable, deadline, created_at
                   FROM job_posts
                   WHERE approval_status = 'PENDING'
                   ORDER BY created_at DESC
                   LIMIT %(limit)s OFFSET %(offset)s;"""
            ],
        ),
        (
            "job_service",
            "9/12 Tìm kiếm việc làm APPROVED (bản cũ subquery vs tách COUNT+SELECT)",
            [
                """SELECT COUNT(*) FROM (
                       SELECT jp.* FROM job_posts jp
                       WHERE jp.approval_status = 'APPROVED' AND (jp.deadline IS NULL OR jp.deadline > NOW())
                   ) AS anon_1;""",
                """SELECT jp.* FROM job_posts jp
                   WHERE jp.approval_status = 'APPROVED' AND (jp.deadline IS NULL OR jp.deadline > NOW())
                   ORDER BY jp.created_at DESC LIMIT %(limit)s OFFSET %(offset)s;"""
            ],
            [
                """SELECT COUNT(*) AS total_count
                   FROM job_posts jp
                   JOIN companies c ON c.company_id = jp.company_id
                   LEFT JOIN addresses a ON a.address_id = jp.address_id
                   WHERE jp.approval_status = 'APPROVED'
                     AND (jp.deadline IS NULL OR jp.deadline > NOW());""",
                """SELECT jp.job_post_id, jp.title, jp.position, jp.job_type, jp.workplace_type,
                          jp.salary_min, jp.salary_max, jp.is_salary_negotiable, jp.deadline, jp.created_at,
                          c.name AS company_name, c.logo_url, a.city
                   FROM job_posts jp
                   JOIN companies c ON c.company_id = jp.company_id
                   LEFT JOIN addresses a ON a.address_id = jp.address_id
                   WHERE jp.approval_status = 'APPROVED'
                     AND (jp.deadline IS NULL OR jp.deadline > NOW())
                   ORDER BY jp.created_at DESC
                   LIMIT %(limit)s OFFSET %(offset)s;"""
            ],
        ),
        # ---------------- NOTIFICATION SERVICE ----------------
        (
            "notification_service",
            "4/6 Đếm thông báo chưa đọc (3 SELECT vs 1 SELECT)",
            [
                "SELECT COUNT(notification_id) FROM other_notifications WHERE account_id = %(account_id)s AND is_read IS FALSE;",
                "SELECT * FROM candidate_profiles WHERE account_id = %(account_id)s LIMIT 1;",
                "SELECT COUNT(notification_id) FROM job_notifications WHERE candidate_id = %(candidate_id)s AND is_read IS FALSE;",
            ],
            [
                """SELECT
                       (SELECT COUNT(*) FROM other_notifications o WHERE o.account_id = %(account_id)s AND o.is_read IS FALSE)
                     + (SELECT COUNT(*) FROM job_notifications j JOIN candidate_profiles cp ON cp.candidate_id = j.candidate_id
                        WHERE cp.account_id = %(account_id)s AND j.is_read IS FALSE) AS total_unread;"""
            ],
        ),
        (
            "notification_service",
            "5/7 Đánh dấu đã đọc 1 thông báo (SELECT+UPDATE+REFRESH vs Atomic UPDATE)",
            [
                "SELECT * FROM other_notifications WHERE notification_id = %(notification_id)s;",
                "UPDATE other_notifications SET is_read = TRUE, read_at = NOW() WHERE notification_id = %(notification_id)s;",
                "SELECT * FROM other_notifications WHERE notification_id = %(notification_id)s;",
            ],
            [
                """UPDATE other_notifications SET is_read = TRUE, read_at = NOW()
                   WHERE notification_id = %(notification_id)s AND account_id = %(account_id)s AND is_read = FALSE
                   RETURNING notification_id, is_read, read_at;"""
            ],
        ),

        # ---------------- RECRUITER SERVICE ----------------
        (
            "recruiter_service",
            "1.1 Lấy hồ sơ nhà tuyển dụng (4 SELECT vs 1 JOIN)",
            [
                "SELECT * FROM accounts WHERE account_id = %(account_id)s;",
                "SELECT * FROM recruiter_profiles WHERE account_id = %(account_id)s LIMIT 1;",
                "SELECT * FROM companies WHERE company_id = %(company_id)s;",
                "SELECT * FROM addresses WHERE address_id = %(address_id)s;",
            ],
            [
                """SELECT a.account_id, a.username, a.email, a.phone_number AS account_phone, a.status,
                          rp.recruiter_id, rp.full_name, rp.job_title, rp.work_email, rp.phone_number AS recruiter_phone,
                          c.company_id, c.name AS company_name, c.tax_code, c.website, c.logo_url, c.industry, c.verification_status,
                          addr.address_id, addr.street_address, addr.ward, addr.city, addr.country
                   FROM accounts a
                   JOIN recruiter_profiles rp ON rp.account_id = a.account_id
                   JOIN companies c ON c.company_id = rp.company_id
                   LEFT JOIN addresses addr ON addr.address_id = c.address_id
                   WHERE a.account_id = %(account_id)s;"""
            ],
        ),
        (
            "recruiter_service",
            "3.2 Thống kê tương tác 190 ngày (JOIN trực tiếp vs CTE ép kiểu)",
            [
                """SELECT DATE(al.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh') AS log_date, COUNT(*) AS cnt
                   FROM activity_logs al
                   JOIN job_posts jp ON al.target_entity = 'JOB_POST' AND al.target_id = CAST(jp.job_post_id AS VARCHAR)
                   WHERE jp.recruiter_id = %(recruiter_id)s
                     AND al.action_type IN ('VIEW_JOB', 'SAVE_JOB', 'APPLY_JOB')
                     AND al.created_at >= NOW() - INTERVAL '190 days'
                   GROUP BY log_date;"""
            ],
            [
                """WITH recruiter_jobs AS (
                       SELECT job_post_id::VARCHAR AS job_id_str
                       FROM job_posts WHERE recruiter_id = %(recruiter_id)s
                   )
                   SELECT DATE(al.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh') AS log_date, COUNT(*) AS cnt
                   FROM activity_logs al
                   JOIN recruiter_jobs rj ON al.target_id = rj.job_id_str
                   WHERE al.target_entity = 'JOB_POST'
                     AND al.action_type IN ('VIEW_JOB', 'SAVE_JOB', 'APPLY_JOB')
                     AND al.created_at >= NOW() - INTERVAL '190 days'
                   GROUP BY log_date;"""
            ],
        ),

        # ---------------- STATISTICS ADMIN OVERVIEW ----------------
        (
            "statistics_admin_overview",
            "2.12 Top 5 Skill Gaps (JSONB live vs Materialized View)",
            [
                """WITH mandatory_counts AS (
                       SELECT js.skill_id, s.skill_name, COUNT(DISTINCT js.job_post_id) AS mandatory_jobs_count
                       FROM job_skills js JOIN skills s ON s.skill_id = js.skill_id
                       WHERE js.requirement_type = 'MANDATORY'
                       GROUP BY js.skill_id, s.skill_name
                   ),
                   pair_stats AS (
                       SELECT js.skill_id, COUNT(*) AS required_pairs,
                              COUNT(*) FILTER (
                                  WHERE mr.missing_skills IS NOT NULL AND jsonb_typeof(mr.missing_skills) = 'array'
                                    AND EXISTS (
                                        SELECT 1 FROM jsonb_array_elements(mr.missing_skills) elem
                                        WHERE (jsonb_typeof(elem) = 'object' AND (elem->>'skill_id') ~ '^[0-9]+$' AND (elem->>'skill_id')::INT = js.skill_id)
                                           OR (jsonb_typeof(elem) = 'string' AND LOWER(TRIM(elem #>> '{}')) = LOWER(TRIM(s.skill_name)))
                                    )
                              ) AS missing_pairs
                       FROM matched_results mr
                       JOIN job_skills js ON js.job_post_id = mr.job_post_id
                       JOIN skills s ON s.skill_id = js.skill_id
                       WHERE mr.created_at BETWEEN %(start_dt)s AND %(end_dt)s
                         AND js.requirement_type = 'MANDATORY'
                       GROUP BY js.skill_id
                   )
                   SELECT mc.skill_id, mc.skill_name, mc.mandatory_jobs_count,
                          COALESCE(ROUND(ps.missing_pairs * 100.0 / NULLIF(ps.required_pairs, 0), 1), 0.0) AS missing_rate_pct
                   FROM mandatory_counts mc LEFT JOIN pair_stats ps ON ps.skill_id = mc.skill_id
                   ORDER BY mc.mandatory_jobs_count DESC LIMIT 5;"""
            ],
            [
                """SELECT skill_id, skill_name, SUM(required_pairs) AS required_pairs, SUM(missing_pairs) AS missing_pairs,
                          COALESCE(ROUND(SUM(missing_pairs) * 100.0 / NULLIF(SUM(required_pairs), 0), 1), 0.0) AS missing_rate_pct
                   FROM mv_daily_skill_gaps
                   WHERE stat_date BETWEEN (%(start_dt)s::TIMESTAMPTZ AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE
                                       AND (%(end_dt)s::TIMESTAMPTZ AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE
                     AND requirement_type = 'MANDATORY'
                   GROUP BY skill_id, skill_name
                   ORDER BY missing_pairs DESC LIMIT 5;"""
            ],
        ),
        (
            "statistics_admin_overview",
            "3.8 Sản lượng theo tuần (Correlated Subqueries vs CTE+JOIN)",
            [
                """WITH weeks AS (
                       SELECT generate_series(
                           DATE_TRUNC('week', %(start_dt)s::TIMESTAMPTZ AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE,
                           DATE_TRUNC('week', %(end_dt)s::TIMESTAMPTZ AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE,
                           INTERVAL '1 week'
                       )::DATE AS week_start
                   )
                   SELECT w.week_start, TO_CHAR(w.week_start, 'DD/MM') AS label,
                       (SELECT COUNT(DISTINCT a.account_id) FROM accounts a JOIN account_roles ar ON ar.account_id = a.account_id JOIN roles r ON r.role_id = ar.role_id
                        WHERE r.role_name = 'CANDIDATE' AND DATE_TRUNC('week', a.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE = w.week_start) AS new_candidates,
                       (SELECT COUNT(DISTINCT a.account_id) FROM accounts a JOIN account_roles ar ON ar.account_id = a.account_id JOIN roles r ON r.role_id = ar.role_id
                        WHERE r.role_name = 'RECRUITER' AND DATE_TRUNC('week', a.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE = w.week_start) AS new_recruiters,
                       (SELECT COUNT(*) FROM resumes res WHERE DATE_TRUNC('week', res.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE = w.week_start) AS resumes_uploaded,
                       (SELECT COUNT(*) FROM job_posts jp WHERE DATE_TRUNC('week', jp.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE = w.week_start) AS new_job_posts
                   FROM weeks w ORDER BY w.week_start ASC;"""
            ],
            [
                """WITH weeks AS (
                       SELECT generate_series(
                           DATE_TRUNC('week', %(start_dt)s::TIMESTAMPTZ AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE,
                           DATE_TRUNC('week', %(end_dt)s::TIMESTAMPTZ AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE,
                           INTERVAL '1 week'
                       )::DATE AS week_start
                   ),
                   acc_weekly AS (
                       SELECT DATE_TRUNC('week', a.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE AS week_start,
                              COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'CANDIDATE') AS new_candidates,
                              COUNT(DISTINCT a.account_id) FILTER (WHERE r.role_name = 'RECRUITER') AS new_recruiters
                       FROM accounts a JOIN account_roles ar ON ar.account_id = a.account_id JOIN roles r ON r.role_id = ar.role_id
                       WHERE a.created_at BETWEEN %(start_dt)s AND %(end_dt)s AND r.role_name IN ('CANDIDATE', 'RECRUITER')
                       GROUP BY 1
                   ),
                   res_weekly AS (
                       SELECT DATE_TRUNC('week', created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE AS week_start, COUNT(*) AS resumes_uploaded
                       FROM resumes WHERE created_at BETWEEN %(start_dt)s AND %(end_dt)s GROUP BY 1
                   ),
                   job_weekly AS (
                       SELECT DATE_TRUNC('week', created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE AS week_start, COUNT(*) AS new_job_posts
                       FROM job_posts WHERE created_at BETWEEN %(start_dt)s AND %(end_dt)s GROUP BY 1
                   )
                   SELECT w.week_start, TO_CHAR(w.week_start, 'DD/MM') AS label,
                          COALESCE(aw.new_candidates, 0) AS new_candidates,
                          COALESCE(aw.new_recruiters, 0) AS new_recruiters,
                          COALESCE(rw.resumes_uploaded, 0) AS resumes_uploaded,
                          COALESCE(jw.new_job_posts, 0) AS new_job_posts
                   FROM weeks w
                   LEFT JOIN acc_weekly aw ON aw.week_start = w.week_start
                   LEFT JOIN res_weekly rw ON rw.week_start = w.week_start
                   LEFT JOIN job_weekly jw ON jw.week_start = w.week_start
                   ORDER BY w.week_start ASC;"""
            ],
        ),

        # ---------------- STATISTICS ADMIN USERS ----------------
(
            "statistics_admin_users",
            "1.2-1.3 Danh sách ứng viên phân trang (Full CTE cũ vs Full CTE chuẩn)",
            [
                """WITH cv_stat AS (
                       SELECT r.candidate_id, COUNT(DISTINCT r.resume_id) AS resumes_count, COUNT(DISTINCT ca.analysis_id) AS analyzed_cv_count
                       FROM resumes r LEFT JOIN cv_analyses ca ON ca.resume_id = r.resume_id GROUP BY r.candidate_id
                   ),
                   saved_stat AS (SELECT candidate_id, COUNT(*) AS saved_jobs_count FROM saved_jobs GROUP BY candidate_id),
                   activity_stat AS (
                       SELECT s.account_id, MAX(al.created_at) AS last_activity_at
                       FROM sessions s JOIN activity_logs al ON al.sessions_id = s.session_id
                       WHERE s.account_id IS NOT NULL GROUP BY s.account_id
                   )
                   SELECT cp.candidate_id, a.account_id, a.username, cp.full_name, a.email, a.phone_number,
                          a.status AS raw_status, a.last_login_at, a.created_at AS joined_at,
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
                   ORDER BY a.created_at DESC
                   LIMIT %(limit)s OFFSET %(offset)s;"""
            ],
            [
                """SELECT COUNT(*) AS total_count
                   FROM candidate_profiles cp
                   JOIN accounts a ON a.account_id = cp.account_id;""",
                """WITH cv_stat AS (
                       SELECT r.candidate_id,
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
                   act_stat AS (
                       SELECT s.account_id, MAX(al.created_at) AS last_activity_at
                       FROM sessions s
                       JOIN activity_logs al ON al.sessions_id = s.session_id
                       GROUP BY s.account_id
                   )
                   SELECT cp.candidate_id, a.account_id, a.username, cp.full_name, a.email, a.phone_number,
                          a.status AS raw_status, a.last_login_at, a.created_at AS joined_at,
                          COALESCE(NULLIF(TRIM(cp.current_job_title), ''), 'Không xác định') AS target_position,
                          cp.years_of_experience, cp.education_level,
                          COALESCE(NULLIF(TRIM(addr.city), ''), 'Không xác định') AS city,
                          COALESCE(cv.resumes_count, 0) AS resumes_count,
                          COALESCE(cv.analyzed_cv_count, 0) AS analyzed_cv_count,
                          COALESCE(sv.saved_jobs_count, 0) AS saved_jobs_count,
                          COALESCE(act.last_activity_at, a.last_login_at, a.created_at) AS last_active_at
                   FROM candidate_profiles cp
                   JOIN accounts a ON a.account_id = cp.account_id
                   LEFT JOIN addresses addr ON addr.address_id = cp.address_id
                   LEFT JOIN cv_stat cv ON cv.candidate_id = cp.candidate_id
                   LEFT JOIN saved_stat sv ON sv.candidate_id = cp.candidate_id
                   LEFT JOIN act_stat act ON act.account_id = a.account_id
                   ORDER BY a.created_at DESC
                   LIMIT %(limit)s OFFSET %(offset)s;"""
            ],
        ),
    ]


def explain_queries(conn, sql_list, params):
    """Chạy EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) cho 1 danh sách câu SQL và ROLLBACK."""
    total_exec_ms = 0.0
    total_plan_ms = 0.0
    total_cost = 0.0
    total_shared_hit = 0
    total_shared_read = 0

    with conn.cursor() as cur:
        for sql in sql_list:
            cur.execute(f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {sql}", params)
            plan_json = cur.fetchone()[0][0]
            total_exec_ms += float(plan_json.get("Execution Time", 0.0))
            total_plan_ms += float(plan_json.get("Planning Time", 0.0))
            plan = plan_json.get("Plan", {})
            total_cost += float(plan.get("Total Cost", 0.0))
            total_shared_hit += int(plan.get("Shared Hit Blocks", 0))
            total_shared_read += int(plan.get("Shared Read Blocks", 0))
    conn.rollback()
    return {
        "exec_ms": total_exec_ms,
        "plan_ms": total_plan_ms,
        "total_ms": total_exec_ms + total_plan_ms,
        "cost": total_cost,
        "shared_hit": total_shared_hit,
        "shared_read": total_shared_read,
    }


def benchmark_group(conn, sql_list, params):
    for _ in range(WARMUP_RUNS):
        explain_queries(conn, sql_list, params)
    runs = [explain_queries(conn, sql_list, params) for _ in range(BENCHMARK_RUNS)]
    return {
        "round_trips": len(sql_list),
        "exec_ms_avg": round(statistics.mean(r["exec_ms"] for r in runs), 3),
        "plan_ms_avg": round(statistics.mean(r["plan_ms"] for r in runs), 3),
        "total_ms_avg": round(statistics.mean(r["total_ms"] for r in runs), 3),
        "cost": round(statistics.mean(r["cost"] for r in runs), 2),
        "shared_hit": int(statistics.mean(r["shared_hit"] for r in runs)),
        "shared_read": int(statistics.mean(r["shared_read"] for r in runs)),
    }


def main():
    print(f"Đang kết nối tới PostgreSQL: {DATABASE_URL}")
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = False

    params = fetch_sample_params(conn)
    cases = build_benchmark_cases()
    results = []

    for service, name, old_sqls, new_sqls in cases:
        print(f"-> Benchmark [{service}] {name}")
        row = {"service": service, "case_name": name, "status": "OK", "error": ""}
        try:
            old_m = benchmark_group(conn, old_sqls, params)
        except Exception as e:
            conn.rollback()
            old_m = None
            row["status"] = "OLD_ERR"
            row["error"] += f"OLD: {e} | "

        try:
            new_m = benchmark_group(conn, new_sqls, params)
        except Exception as e:
            conn.rollback()
            new_m = None
            row["status"] = "NEW_ERR" if row["status"] == "OK" else "BOTH_ERR"
            row["error"] += f"NEW: {e}"

        if old_m:
            row.update({f"old_{k}": v for k, v in old_m.items()})
        if new_m:
            row.update({f"new_{k}": v for k, v in new_m.items()})
        if old_m and new_m and new_m["exec_ms_avg"] > 0:
            row["speedup_x"] = round(old_m["exec_ms_avg"] / new_m["exec_ms_avg"], 2)
            row["diff_ms"] = round(old_m["exec_ms_avg"] - new_m["exec_ms_avg"], 3)
            row["pct_faster"] = round(
                (old_m["exec_ms_avg"] - new_m["exec_ms_avg"]) / old_m["exec_ms_avg"] * 100, 1
            ) if old_m["exec_ms_avg"] > 0 else 0.0
        results.append(row)

    conn.close()
    df = pd.DataFrame(results)
    df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")
    try:
        df.to_excel(OUTPUT_XLSX, index=False)
    except Exception as e:
        print(f"Không ghi được Excel ({e}), đã lưu CSV: {OUTPUT_CSV}")

    print("\n=== TÓM TẮT KẾT QUẢ ===")
    cols = [c for c in ["service", "case_name", "old_round_trips", "new_round_trips",
                        "old_exec_ms_avg", "new_exec_ms_avg", "speedup_x", "pct_faster", "status"] if c in df.columns]
    print(df[cols].to_string(index=False))
    print(f"\nĐã lưu kết quả vào: {OUTPUT_CSV} và {OUTPUT_XLSX}")


if __name__ == "__main__":
    main()
