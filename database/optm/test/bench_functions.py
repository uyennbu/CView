import argparse
import json
import os
import re
import statistics
import time
from pathlib import Path
import psycopg2

FUNC_HEADER_RE = re.compile(r"^--\s*HÀM\s+\d+:\s*([a-zA-Z0-9_]+)", re.I)


def parse_functions(sql_path: Path) -> dict[str, list[str]]:
    funcs: dict[str, list[str]] = {}
    current_func = "default"
    buf: list[str] = []

    for line in sql_path.read_text(encoding="utf-8").splitlines():
        m = FUNC_HEADER_RE.match(line.strip())
        if m:
            current_func = m.group(1)
            continue
        s = line.strip()
        if not s or s.startswith("--") or "..." in s:
            continue
        buf.append(line)
        if ";" in line:
            block = "\n".join(buf)
            buf = []
            for stmt in block.split(";"):
                q = stmt.strip()
                if q:
                    funcs.setdefault(current_func, []).append(q)
    return funcs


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
        if isinstance(v, list):
            if not v:
                return "(NULL)"
            items = [
                str(x) if isinstance(x, (int, float)) else "'" + str(x).replace("'", "''") + "'"
                for x in v
            ]
            return f"({', '.join(items)})"
        return "'" + str(v).replace("'", "''") + "'"

    return re.sub(r"(?<!:):([a-zA-Z_][a-zA-Z0-9_]*)", repl, stmt)


def probe_params(cur) -> dict:
    params = {
        "role_name": "CANDIDATE",
        "description": "bench",
        "username": "bench_user",
        "email_lower": "bench@example.com",
        "password_hash": "hash",
        "phone_number": "0900000000",
        "phone_clean": "0900000000",
        "full_name": "Bench User",
        "street_address": "334 Nguyen Trai",
        "ward": "Thanh Xuan",
        "city": "Ha Noi",
        "country": "Vietnam",
        "company_name": "Bench Corp",
        "tax_code": "0100000000",
        "website": "https://example.com",
        "industry": "IT",
        "job_title": "Engineer",
        "work_email_lower": "hr@example.com",
        "work_email_clean": "hr@example.com",
        "work_email": "hr@example.com",
        "identifier": "bench_user",
        "identifier_lower": "bench@example.com",
        "ip_address": "127.0.0.1",
        "user_agent": "bench",
        "failure_reason": "INVALID_CREDENTIALS",
        "now_utc": "2027-01-02 00:00:00+00",
        "window_start": "2026-12-01 00:00:00+00",
        "start_dt": "2026-01-01 00:00:00+00",
        "end_dt": "2027-01-02 00:00:00+00",
        "search_start_dt": "2026-01-01 00:00:00+00",
        "sla_hours": 24,
        "days": 30,
        "limit": 20,
        "offset": 0,
        "queue_limit": 20,
        "window_or_limit": 20,
        "req_type": "MANDATORY",
        "status_upper": "APPROVED",
        "new_status": "APPROVED",
        "rejection_reason": "N/A",
        "rejection_reason_clean": None,
        "verification_status": "PENDING",
        "logo_url": None,
        "title": "Bench",
        "message": "Bench",
        "content": "Bench",
        "notification_type": "SYSTEM_ANNOUNCEMENT",
        "keyword": "python",
        "kw_pattern": "%python%",
        "city_pattern": "%Ha Noi%",
        "job_domain_ids": [1],
        "skill_ids": [1],
        "requirement_types": ["MANDATORY"],
        "min_years": [1],
        "certificate_ids": [1],
        "is_mandatory_flags": [True],
        "domain_ids": [1],
        "date_of_birth": "2000-01-01",
        "gender": "OTHER",
        "current_job_title": "Dev",
        "years_of_experience": 2.0,
        "education_level": "BACHELOR",
        "job_description": "desc",
        "requirements": "req",
        "benefits": "ben",
        "job_type": "FULL_TIME",
        "workplace_type": "HYBRID",
        "salary_min": 10000000,
        "salary_max": 20000000,
        "is_salary_negotiable": False,
        "experience_years_min": 1,
        "required_education": "BACHELOR",
        "deadline_dt": "2027-06-01 00:00:00+00",
        "cname": "Bench Corp",
        "tcode": "0100000000",
        "refresh_hash": "h1",
        "new_hash": "h2",
        "old_token_hash": "h1",
        "token_hash": "h1",
        "expires_at": "2027-02-01 00:00:00+00",
        "new_expires_at": "2027-02-01 00:00:00+00",
        "total_count": 0,
        "valid_domain_id": 1,
    }
    probes = [
        ("account_id", "SELECT account_id FROM accounts LIMIT 1"),
        ("account_uuid", "SELECT account_id FROM accounts LIMIT 1"),
        ("admin_account_id", "SELECT account_id FROM accounts LIMIT 1"),
        ("candidate_id", "SELECT candidate_id FROM candidate_profiles LIMIT 1"),
        ("recruiter_id", "SELECT recruiter_id FROM recruiter_profiles LIMIT 1"),
        ("company_id", "SELECT company_id FROM companies LIMIT 1"),
        ("address_id", "SELECT address_id FROM addresses LIMIT 1"),
        ("job_post_id", "SELECT job_post_id FROM job_posts LIMIT 1"),
        ("job_id", "SELECT job_post_id FROM job_posts LIMIT 1"),
        ("resume_id", "SELECT resume_id FROM resumes LIMIT 1"),
        ("session_id", "SELECT session_id FROM sessions LIMIT 1"),
        ("role_id", "SELECT role_id FROM roles LIMIT 1"),
        ("notification_id", "SELECT notification_id FROM other_notifications LIMIT 1"),
        ("error_id", "SELECT error_id FROM system_error_logs LIMIT 1"),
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


def calc_improvement(base_ms: float | None, target_ms: float | None) -> float | None:
    if base_ms is None or target_ms is None or base_ms <= 0:
        return None
    return round((base_ms - target_ms) / base_ms * 100.0, 2)


def fmt_ms(d: dict | None) -> str:
    return f"{d['pg_exec_ms']:.3f}" if d else "-"


def bench_file(cur, sql_path: Path, params: dict, runs: int, warmups: int) -> dict[str, dict]:
    funcs = parse_functions(sql_path)
    out = {}

    for fname, stmts in funcs.items():
        bound_stmts = [bind_params(s, params) for s in stmts]

        def run_once():
            ok = 0
            err = 0
            pg_exec_ms = 0.0
            hit = 0
            read = 0
            t0 = time.perf_counter()

            for q in bound_stmts:
                head = q.lstrip().split(maxsplit=1)[0].upper()
                is_explainable = head in {"SELECT", "WITH", "INSERT", "UPDATE", "DELETE"}
                target = f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {q}" if is_explainable else q
                try:
                    cur.execute("SAVEPOINT sp_q")
                    cur.execute(target)
                    rows = cur.fetchall()
                    cur.execute("RELEASE SAVEPOINT sp_q")
                    ok += 1
                    if is_explainable and rows and isinstance(rows[0][0], list):
                        top = rows[0][0][0]
                        pg_exec_ms += float(top.get("Execution Time") or 0.0)
                        plan = top.get("Plan", {})
                        hit += int(plan.get("Shared Hit Blocks") or 0)
                        read += int(plan.get("Shared Read Blocks") or 0)
                except Exception:
                    cur.execute("ROLLBACK TO SAVEPOINT sp_q")
                    err += 1

            wall_ms = (time.perf_counter() - t0) * 1000.0
            return ok, err, (pg_exec_ms if ok > 0 else 0.0), wall_ms, hit, read

        for _ in range(warmups):
            run_once()

        pg_times, wall_times = [], []
        last_ok = last_err = last_hit = last_read = 0
        for _ in range(runs):
            ok, err, pg_ms, wall_ms, hit, read = run_once()
            pg_times.append(pg_ms)
            wall_times.append(wall_ms)
            last_ok, last_err, last_hit, last_read = ok, err, hit, read

        out[fname] = {
            "pg_exec_ms": round(statistics.mean(pg_times), 3),
            "wall_ms": round(statistics.mean(wall_times), 3),
            "ok": last_ok,
            "err": last_err,
            "hit_blk": last_hit,
            "read_blk": last_read,
        }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dsn", default=os.getenv("DATABASE_URL", ""))
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--warmups", type=int, default=1)
    ap.add_argument("--out", type=Path, default=Path("func_bench.json"))
    ap.add_argument("--out-md", type=Path, default=Path("func_bench_report.md"))
    args = ap.parse_args()
    if not args.dsn:
        raise SystemExit("Thiếu --dsn hoặc DATABASE_URL")

    services = [
        "auth_service",
        "candidate_service",
        "job_service",
        "notification_service",
        "recruiter_service",
        "statistics_admin_overview_service",
        "statistics_admin_users_service",
    ]

    report = {}
    md_lines = ["# Báo cáo benchmark từng hàm trên PostgreSQL", ""]

    with psycopg2.connect(args.dsn) as conn:
        conn.autocommit = False
        with conn.cursor() as cur:
            params = probe_params(cur)
            conn.rollback()

            for svc in services:
                svc_res = {}
                for suffix, tag in [(".sql", "base"), ("_v2.sql", "v2"), ("_final.sql", "final")]:
                    p = Path(f"{svc}{suffix}")
                    if p.exists():
                        svc_res[tag] = bench_file(cur, p, params, args.runs, args.warmups)
                        conn.rollback()

                all_funcs = sorted({f for v in svc_res.values() for f in v})
                cmp_rows = {}

                print(f"\n=== {svc} ===")
                print(
                    f"{'Function':<32} {'Base(ms)':>9} {'V2(ms)':>9} {'%V2':>8} "
                    f"{'Final(ms)':>10} {'%Final':>8} {'WallF':>8} {'Err':>7}"
                )
                print("-" * 102)

                md_lines.append(f"## {svc}")
                md_lines.append("")
                md_lines.append(
                    "| Function | Base PG (ms) | V2 PG (ms) | % Cải thiện V2 "
                    "| Final PG (ms) | % Cải thiện Final | Final Wall (ms) | Err (B/V/F) |"
                )
                md_lines.append("|---|---:|---:|---:|---:|---:|---:|---|")

                for f in all_funcs:
                    b = svc_res.get("base", {}).get(f)
                    v = svc_res.get("v2", {}).get(f)
                    n = svc_res.get("final", {}).get(f)

                    b_ms = b["pg_exec_ms"] if b and b["err"] == 0 else None
                    v_ms = v["pg_exec_ms"] if v and v["err"] == 0 else None
                    n_ms = n["pg_exec_ms"] if n and n["err"] == 0 else None

                    v_pct = calc_improvement(b_ms, v_ms)
                    n_pct = calc_improvement(b_ms, n_ms)

                    v_pct_str = f"{v_pct:+.1f}%" if v_pct is not None else "-"
                    n_pct_str = f"{n_pct:+.1f}%" if n_pct is not None else "-"
                    errs = f"{b['err'] if b else '-'}/{v['err'] if v else '-'}/{n['err'] if n else '-'}"
                    wall_f = f"{n['wall_ms']:.3f}" if n else "-"

                    b_str = fmt_ms(b)
                    v_str = fmt_ms(v)
                    n_str = fmt_ms(n)

                    print(
                        f"{f:<32} "
                        f"{b_str:>9} "
                        f"{v_str:>9} "
                        f"{v_pct_str:>8} "
                        f"{n_str:>10} "
                        f"{n_pct_str:>8} "
                        f"{wall_f:>8} "
                        f"{errs:>7}"
                    )

                    md_lines.append(
                        f"| `{f}` | {b_str} | "
                        f"{v_str} | {v_pct_str} | "
                        f"{n_str} | {n_pct_str} | "
                        f"{wall_f} | {errs} |"
                    )

                    cmp_rows[f] = {
                        "base_pg_ms": b["pg_exec_ms"] if b else None,
                        "base_wall_ms": b["wall_ms"] if b else None,
                        "v2_pg_ms": v["pg_exec_ms"] if v else None,
                        "v2_wall_ms": v["wall_ms"] if v else None,
                        "v2_improvement_pct": v_pct,
                        "final_pg_ms": n["pg_exec_ms"] if n else None,
                        "final_wall_ms": n["wall_ms"] if n else None,
                        "final_improvement_pct": n_pct,
                        "err_b_v_f": errs,
                    }

                svc_res["comparison"] = cmp_rows
                report[svc] = svc_res
                md_lines.append("")

    args.out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    args.out_md.write_text("\n".join(md_lines), encoding="utf-8")
    print(f"\nĐã lưu: {args.out} và {args.out_md}")


if __name__ == "__main__":
    main()
