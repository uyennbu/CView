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
    """
    return {
        # --- 1. auth_service_2.sql ---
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
        "job_3.3_recruiter_jobs_list": (
            """
            SELECT * FROM job_posts
            WHERE recruiter_id = %(recruiter_id)s
            ORDER BY created_at DESC
            LIMIT 20 OFFSET 0;
            """,
            p,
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
        "notif_6.1_other_unread_cnt": (
            """
            SELECT COUNT(notification_id)
            FROM other_notifications
            WHERE account_id = %(account_id)s AND is_read IS FALSE;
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
        "ov_10.1_sessions_active_cnt": (
            "SELECT COUNT(*) FROM sessions WHERE is_revoked = FALSE AND expires_at > NOW();",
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
        # --- 7. statistics_admin_users_service.sql ---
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
        print("Cách dùng: python test_all_services.py [before | after | compare]")
