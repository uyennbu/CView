import argparse
import json
import os
import re
import statistics
import time
from pathlib import Path
import psycopg2

# Định nghĩa các cặp SQL cùng chức năng giữa bản v2 và bản final
PAIRED_BENCHMARKS = [
    {
        "service": "auth_service",
        "case": "lookup_account_union_all",
        "v2_sql": """
            SELECT account_id, username, email, password_hash, phone_number, status, last_login_at
            FROM accounts
            WHERE username = :username
            UNION ALL
            SELECT account_id, username, email, password_hash, phone_number, status, last_login_at
            FROM accounts
            WHERE email = :email_lower
              AND username <> :username
            LIMIT 1
        """,
        "final_sql": """
            SELECT account_id, username, email, password_hash, phone_number, status, last_login_at
            FROM accounts
            WHERE username = :identifier
            UNION ALL
            SELECT account_id, username, email, password_hash, phone_number, status, last_login_at
            FROM accounts
            WHERE email = :identifier_lower
              AND username <> :identifier
            LIMIT 1
        """,
    },
    {
        "service": "auth_service",
        "case": "get_current_account_info_view",
        "v2_sql": """
            SELECT account_id, username, email, phone_number, status, roles,
                   candidate_id, candidate_full_name, recruiter_id, company_id, recruiter_full_name
            FROM v_account_auth_context
            WHERE account_id = :account_uuid
        """,
        "final_sql": """
            SELECT account_id, username, email, phone_number, status, roles,
                   candidate_id, candidate_full_name, recruiter_id, company_id, recruiter_full_name
            FROM v_account_auth_context
            WHERE account_id = :account_uuid
        """,
    },
    {
        "service": "candidate_service",
        "case": "get_candidate_profile",
        "v2_sql": """
            SELECT a.account_id, a.username, a.email, a.phone_number, a.status,
                   cp.candidate_id, cp.full_name, cp.current_job_title,
                   addr.city, addr.country
            FROM accounts a
            LEFT JOIN candidate_profiles cp ON cp.account_id = a.account_id
            LEFT JOIN addresses addr ON addr.address_id = cp.address_id
            WHERE a.account_id = :account_id
        """,
        "final_sql": """
            SELECT a.account_id, a.username, a.email, a.phone_number, a.status,
                   cp.candidate_id, cp.full_name, cp.date_of_birth, cp.gender,
                   cp.current_job_title, cp.years_of_experience, cp.education_level,
                   cp.address_id, addr.street_address, addr.ward, addr.city, addr.country
            FROM accounts a
            LEFT JOIN candidate_profiles cp ON cp.account_id = a.account_id
            LEFT JOIN addresses addr ON addr.address_id = cp.address_id
            WHERE a.account_id = :account_id
        """,
    },
    {
        "service": "candidate_service",
        "case": "get_candidate_saved_jobs",
        "v2_sql": """
            SELECT jp.job_post_id, jp.title, c.name AS company_name, a.city,
                   sj.created_at AS saved_at, COUNT(*) OVER() AS total_count
            FROM saved_jobs sj
            JOIN job_posts jp ON sj.job_post_id = jp.job_post_id
            JOIN companies c ON jp.company_id = c.company_id
            LEFT JOIN addresses a ON jp.address_id = a.address_id
            WHERE sj.candidate_id = :candidate_id
            ORDER BY sj.created_at DESC
            LIMIT :limit OFFSET :offset
        """,
        "final_sql": """
            SELECT jp.job_post_id, jp.title, jp.position, c.name AS company_name,
                   a.city, jp.job_type, jp.workplace_type, jp.salary_min,
                   jp.salary_max, jp.is_salary_negotiable, sj.created_at AS saved_at,
                   COUNT(*) OVER() AS total_count
            FROM saved_jobs sj
            JOIN job_posts jp ON sj.job_post_id = jp.job_post_id
            JOIN companies c ON jp.company_id = c.company_id
            LEFT JOIN addresses a ON jp.address_id = a.address_id
            WHERE sj.candidate_id = :candidate_id
            ORDER BY sj.created_at DESC
            LIMIT :limit OFFSET :offset
        """,
    },
    {
        "service": "job_service",
        "case": "search_jobs_default_list",
        "v2_sql": """
            SELECT jp.job_post_id, jp.title, jp.position, jp.job_type, jp.workplace_type,
                   jp.salary_min, jp.salary_max, jp.is_salary_negotiable, jp.deadline, jp.created_at,
                   c.name AS company_name, c.logo_url, a.city
            FROM job_posts jp
            JOIN companies c ON c.company_id = jp.company_id
            LEFT JOIN addresses a ON a.address_id = jp.address_id
            WHERE jp.approval_status = 'APPROVED'
              AND (jp.deadline IS NULL OR jp.deadline > NOW())
            ORDER BY jp.created_at DESC
            LIMIT :limit OFFSET :offset
        """,
        "final_sql": """
            SELECT jp.job_post_id, jp.title, jp.position, jp.job_type, jp.workplace_type,
                   jp.salary_min, jp.salary_max, jp.is_salary_negotiable, jp.deadline, jp.created_at,
                   c.name AS company_name, c.logo_url, a.city,
                   COUNT(*) OVER() AS total_count
            FROM job_posts jp
            JOIN companies c ON c.company_id = jp.company_id
            LEFT JOIN addresses a ON a.address_id = jp.address_id
            WHERE jp.approval_status = 'APPROVED'
              AND (jp.deadline IS NULL OR jp.deadline > NOW())
            ORDER BY jp.created_at DESC
            LIMIT :limit OFFSET :offset
        """,
    },
    {
        "service": "notification_service",
        "case": "get_unread_count",
        "v2_sql": """
            SELECT
                (SELECT COUNT(*) FROM other_notifications o
                 WHERE o.account_id = :account_id AND o.is_read IS FALSE)
              + (SELECT COUNT(*) FROM job_notifications j
                 JOIN candidate_profiles cp ON cp.candidate_id = j.candidate_id
                 WHERE cp.account_id = :account_id AND j.is_read IS FALSE) AS total_unread
        """,
        "final_sql": """
            SELECT
                (SELECT COUNT(*) FROM other_notifications o
                 WHERE o.account_id = :account_id AND o.is_read IS FALSE)
              + (SELECT COUNT(*) FROM job_notifications j
                 JOIN candidate_profiles cp ON cp.candidate_id = j.candidate_id
                 WHERE cp.account_id = :account_id AND j.is_read IS FALSE) AS total_unread
        """,
    },
    {
        "service": "recruiter_service",
        "case": "get_recruiter_profile",
        "v2_sql": """
            SELECT a.account_id, a.username, a.email, rp.recruiter_id, rp.full_name,
                   c.company_id, c.name AS company_name, addr.city
            FROM accounts a
            JOIN recruiter_profiles rp ON rp.account_id = a.account_id
            JOIN companies c ON c.company_id = rp.company_id
            LEFT JOIN addresses addr ON addr.address_id = c.address_id
            WHERE a.account_id = :account_id
        """,
        "final_sql": """
            SELECT a.account_id, a.username, a.email, a.phone_number AS account_phone, a.status,
                   rp.recruiter_id, rp.full_name, rp.job_title, rp.work_email, rp.phone_number AS recruiter_phone,
                   c.company_id, c.name AS company_name, c.tax_code, c.website, c.logo_url, c.industry,
                   c.verification_status, addr.address_id, addr.street_address, addr.ward, addr.city, addr.country
            FROM accounts a
            JOIN recruiter_profiles rp ON rp.account_id = a.account_id
            JOIN companies c ON c.company_id = rp.company_id
            LEFT JOIN addresses addr ON addr.address_id = c.address_id
            WHERE a.account_id = :account_id
        """,
    },
    {
        "service": "recruiter_service",
        "case": "get_recruiter_stats_mv_vs_cte",
        "v2_sql": """
            SELECT log_date, cnt
            FROM mv_daily_recruiter_activity
            WHERE recruiter_id = :recruiter_id
              AND log_date >= (NOW() AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE - INTERVAL '190 days'
            ORDER BY log_date ASC
        """,
        "final_sql": """
            WITH recruiter_jobs AS (
                SELECT job_post_id::VARCHAR AS job_id_str
                FROM job_posts
                WHERE recruiter_id = :recruiter_id
            )
            SELECT DATE(al.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh') AS log_date, COUNT(*) AS cnt
            FROM activity_logs al
            JOIN recruiter_jobs rj ON al.target_id = rj.job_id_str
            WHERE al.target_entity = 'JOB_POST'
              AND al.action_type IN ('VIEW_JOB', 'SAVE_JOB', 'APPLY_JOB')
              AND al.created_at >= NOW() - INTERVAL '190 days'
            GROUP BY log_date
        """,
    },
    {
        "service": "statistics_admin_overview_service",
        "case": "admin_skill_gaps_mv",
        "v2_sql": """
            SELECT skill_id, skill_name, SUM(required_pairs) AS required_pairs,
                   SUM(missing_pairs) AS missing_pairs,
                   COALESCE(ROUND(SUM(missing_pairs) * 100.0 / NULLIF(SUM(required_pairs), 0), 1), 0.0) AS missing_rate_pct
            FROM mv_daily_skill_gaps
            WHERE stat_date >= (NOW() - INTERVAL '30 days')::DATE
              AND requirement_type = 'MANDATORY'
            GROUP BY skill_id, skill_name
            ORDER BY missing_pairs DESC
            LIMIT 5
        """,
        "final_sql": """
            SELECT skill_id, skill_name, SUM(required_pairs) AS required_pairs,
                   SUM(missing_pairs) AS missing_pairs,
                   COALESCE(ROUND(SUM(missing_pairs) * 100.0 / NULLIF(SUM(required_pairs), 0), 1), 0.0) AS missing_rate_pct
            FROM mv_daily_skill_gaps
            WHERE stat_date BETWEEN (:start_dt AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE
                                AND (:end_dt AT TIME ZONE 'Asia/Ho_Chi_Minh')::DATE
              AND requirement_type = 'MANDATORY'
            GROUP BY skill_id, skill_name
            ORDER BY missing_pairs DESC
            LIMIT 5
        """,
    },
    {
        "service": "statistics_admin_users_service",
        "case": "admin_list_candidates",
        "v2_sql": """
            WITH page_candidates AS (
                SELECT cp.candidate_id, a.account_id, a.username, cp.full_name, a.email,
                       a.status AS raw_status, a.created_at AS joined_at, cp.address_id,
                       COUNT(*) OVER() AS total_count
                FROM candidate_profiles cp
                JOIN accounts a ON a.account_id = cp.account_id
                ORDER BY a.created_at DESC
                LIMIT :limit OFFSET :offset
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
            ORDER BY pc.joined_at DESC
        """,
        "final_sql": """
            WITH page_candidates AS (
                SELECT cp.candidate_id, a.account_id, a.username, cp.full_name, a.email,
                       a.phone_number, a.status AS raw_status, a.last_login_at,
                       a.created_at AS joined_at, cp.current_job_title,
                       cp.years_of_experience, cp.education_level, cp.address_id,
                       COUNT(*) OVER() AS total_count
                FROM candidate_profiles cp
                JOIN accounts a ON a.account_id = cp.account_id
                ORDER BY a.created_at DESC
                LIMIT :limit OFFSET :offset
            )
            SELECT pc.candidate_id, pc.account_id, pc.username, pc.full_name, pc.email,
                   pc.phone_number, pc.raw_status, pc.last_login_at, pc.joined_at,
                   COALESCE(NULLIF(TRIM(pc.current_job_title), ''), 'Không xác định') AS target_position,
                   pc.years_of_experience, pc.education_level,
                   COALESCE(NULLIF(TRIM(addr.city), ''), 'Không xác định') AS city,
                   COALESCE(cv.resumes_count, 0) AS resumes_count,
                   COALESCE(cv.analyzed_cv_count, 0) AS analyzed_cv_count,
                   COALESCE(sv.saved_jobs_count, 0) AS saved_jobs_count,
                   COALESCE(act.last_activity_at, pc.last_login_at, pc.joined_at) AS last_active_at,
                   pc.total_count
            FROM page_candidates pc
            LEFT JOIN addresses addr ON addr.address_id = pc.address_id
            LEFT JOIN LATERAL (
                SELECT COUNT(DISTINCT r.resume_id) AS resumes_count,
                       COUNT(DISTINCT ca.analysis_id) AS analyzed_cv_count
                FROM resumes r
                LEFT JOIN cv_analyses ca ON ca.resume_id = r.resume_id
                WHERE r.candidate_id = pc.candidate_id
            ) cv ON TRUE
            LEFT JOIN LATERAL (
                SELECT COUNT(*) AS saved_jobs_count
                FROM saved_jobs sj WHERE sj.candidate_id = pc.candidate_id
            ) sv ON TRUE
            LEFT JOIN LATERAL (
                SELECT MAX(al.created_at) AS last_activity_at
                FROM sessions s
                JOIN activity_logs al ON al.sessions_id = s.session_id
                WHERE s.account_id = pc.account_id
            ) act ON TRUE
            ORDER BY pc.joined_at DESC
        """,
    },
]


def bind_params(stmt: str, params: dict) -> str:
    def repl(match):
        k = match.group(1)
        if k not in params:
            return match.group(0)
        v = params[k]
        if v is None:
            return "NULL"
        if isinstance(v, bool):
            return "TRUE" if v else "FALSE"
        if isinstance(v, (int, float)):
            return str(v)
        return "'" + str(v).replace("'", "''") + "'"

    return re.sub(r"(?<!:):([a-zA-Z_][a-zA-Z0-9_]*)", repl, stmt)


def probe_params(cur) -> dict:
    params = {
        "username": "bench_user",
        "email_lower": "bench@example.com",
        "identifier": "bench_user",
        "identifier_lower": "bench@example.com",
        "start_dt": "2026-12-03 00:00:00+00",
        "end_dt": "2027-01-02 00:00:00+00",
        "limit": 20,
        "offset": 0,
    }
    probes = [
        ("account_id", "SELECT account_id FROM accounts LIMIT 1"),
        ("account_uuid", "SELECT account_id FROM accounts LIMIT 1"),
        ("candidate_id", "SELECT candidate_id FROM candidate_profiles LIMIT 1"),
        ("recruiter_id", "SELECT recruiter_id FROM recruiter_profiles LIMIT 1"),
    ]
    for key, q in probes:
        try:
            cur.execute("SAVEPOINT sp_p")
            cur.execute(q)
            row = cur.fetchone()
            cur.execute("RELEASE SAVEPOINT sp_p")
            if row and row[0] is not None:
                params[key] = str(row[0])
        except Exception:
            cur.execute("ROLLBACK TO SAVEPOINT sp_p")
    return params


def run_explain(cur, sql_text: str, runs: int, warmups: int) -> dict:
    target = f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {sql_text.strip()}"

    def once():
        t0 = time.perf_counter()
        try:
            cur.execute("SAVEPOINT sp_q")
            cur.execute(target)
            rows = cur.fetchall()
            cur.execute("RELEASE SAVEPOINT sp_q")
            wall_ms = (time.perf_counter() - t0) * 1000.0
            top = rows[0][0][0]
            plan = top.get("Plan", {})
            return {
                "ok": True,
                "pg_ms": float(top.get("Execution Time") or 0.0),
                "wall_ms": wall_ms,
                "hit_blk": int(plan.get("Shared Hit Blocks") or 0),
                "read_blk": int(plan.get("Shared Read Blocks") or 0),
                "err": None,
            }
        except Exception as e:
            cur.execute("ROLLBACK TO SAVEPOINT sp_q")
            return {"ok": False, "pg_ms": None, "wall_ms": None, "hit_blk": 0, "read_blk": 0, "err": str(e)}

    for _ in range(warmups):
        res = once()
        if not res["ok"]:
            return res

    samples = [once() for _ in range(runs)]
    if any(not s["ok"] for s in samples):
        bad = next(s for s in samples if not s["ok"])
        return bad

    return {
        "ok": True,
        "pg_ms": round(statistics.mean(s["pg_ms"] for s in samples), 3),
        "wall_ms": round(statistics.mean(s["wall_ms"] for s in samples), 3),
        "hit_blk": samples[-1]["hit_blk"],
        "read_blk": samples[-1]["read_blk"],
        "err": None,
    }


def pct_diff(v2_ms: float | None, final_ms: float | None) -> str:
    if v2_ms is None or final_ms is None or v2_ms <= 0:
        return "-"
    pct = (v2_ms - final_ms) / v2_ms * 100.0
    return f"{pct:+.1f}%"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dsn", default=os.getenv("DATABASE_URL", ""))
    ap.add_argument("--runs", type=int, default=7)
    ap.add_argument("--warmups", type=int, default=2)
    ap.add_argument("--out-json", type=Path, default=Path("v2_vs_final.json"))
    ap.add_argument("--out-md", type=Path, default=Path("v2_vs_final_report.md"))
    args = ap.parse_args()
    if not args.dsn:
        raise SystemExit("Thiếu --dsn hoặc DATABASE_URL")

    results = []
    md_lines = [
        "# So sánh tốc độ thực thi: V2 vs Final (cùng chức năng)",
        "",
        "| Service | Case | V2 PG (ms) | Final PG (ms) | Final vs V2 | V2 Blk (H/R) | Final Blk (H/R) | Ghi chú |",
        "|---|---|---:|---:|---:|---|---|---|",
    ]

    with psycopg2.connect(args.dsn) as conn:
        conn.autocommit = False
        with conn.cursor() as cur:
            params = probe_params(cur)
            conn.rollback()

            print(f"{'Service':<34} {'Case':<28} {'V2(ms)':>8} {'Final(ms)':>10} {'Diff':>8} {'Status'}")
            print("-" * 104)

            for item in PAIRED_BENCHMARKS:
                v2_q = bind_params(item["v2_sql"], params)
                fin_q = bind_params(item["final_sql"], params)

                v2_res = run_explain(cur, v2_q, args.runs, args.warmups)
                fin_res = run_explain(cur, fin_q, args.runs, args.warmups)
                conn.rollback()

                v2_ms_str = f"{v2_res['pg_ms']:.3f}" if v2_res["ok"] else "ERR"
                fin_ms_str = f"{fin_res['pg_ms']:.3f}" if fin_res["ok"] else "ERR"
                diff_str = pct_diff(v2_res["pg_ms"], fin_res["pg_ms"]) if (v2_res["ok"] and fin_res["ok"]) else "-"
                status = "OK" if (v2_res["ok"] and fin_res["ok"]) else "ERR"
                note = ""
                if not v2_res["ok"]:
                    note += f"V2: {v2_res['err'].splitlines()[0]} "
                if not fin_res["ok"]:
                    note += f"Final: {fin_res['err'].splitlines()[0]}"

                v2_blk = f"{v2_res['hit_blk']}/{v2_res['read_blk']}" if v2_res["ok"] else "-"
                fin_blk = f"{fin_res['hit_blk']}/{fin_res['read_blk']}" if fin_res["ok"] else "-"

                print(f"{item['service']:<34} {item['case']:<28} {v2_ms_str:>8} {fin_ms_str:>10} {diff_str:>8} {status}")
                md_lines.append(
                    f"| `{item['service']}` | `{item['case']}` | {v2_ms_str} | {fin_ms_str} | {diff_str} | {v2_blk} | {fin_blk} | {note.strip()} |"
                )

                results.append({
                    "service": item["service"],
                    "case": item["case"],
                    "v2": v2_res,
                    "final": fin_res,
                    "final_vs_v2_pct": diff_str,
                })

    args.out_json.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    args.out_md.write_text("\n".join(md_lines), encoding="utf-8")
    print(f"\nĐã lưu: {args.out_json} và {args.out_md}")


if __name__ == "__main__":
    main()
