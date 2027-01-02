import argparse
import csv
import json
import os
import re
import statistics
import time
from dataclasses import dataclass, field
from pathlib import Path
import psycopg2


@dataclass
class SqlStatement:
    file: str
    index: int
    section: str
    sql: str
    kind: str


def strip_comments_and_placeholders(sql_text: str) -> list[tuple[str, str]]:
    """Tách (section_comment, statement_sql) và bỏ các dòng chỉ là chú thích/giả mã."""
    lines = sql_text.splitlines()
    current_section = "default"
    chunks = []
    buf = []

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("-- HÀM ") or stripped.startswith("-- ["):
            current_section = stripped.lstrip("- ").strip()
        # Bỏ dòng comment thuần
        if not stripped or stripped.startswith("--"):
            continue
        buf.append(line)
        if ";" in line:
            stmt = "\n".join(buf).strip()
            buf = []
            # Bỏ các câu lệnh incomplete có dấu ...
            if "..." in stmt:
                continue
            for part in stmt.split(";"):
                p = part.strip()
                if p:
                    chunks.append((current_section, p))
    return chunks


def classify_sql(stmt: str) -> str:
    m = re.match(r"^\s*(WITH|SELECT|INSERT|UPDATE|DELETE|MERGE)\b", stmt, re.I)
    return m.group(1).upper() if m else "OTHER"


def static_score_statement(stmt: str) -> dict:
    u = stmt.upper()
    joins = len(re.findall(r"\bJOIN\b", u))
    distincts = len(re.findall(r"\bDISTINCT\b", u))
    ilikes = len(re.findall(r"\bILIKE\b", u))
    jsonb_ops = len(re.findall(r"\bJSONB_ARRAY_ELEMENTS\b|\bJSONB_TYPEOF\b", u))
    window_or_pct = len(re.findall(r"\bPERCENTILE_CONT\b|\bOVER\s*\(", u))
    gen_series = len(re.findall(r"\bGENERATE_SERIES\b", u))
    select_star = len(re.findall(r"\bSELECT\s+\*\b", u))
    # Đếm subquery có SELECT bên trong ngoặc
    subqueries = len(re.findall(r"\(\s*SELECT\b", u))

    weight = (
        joins * 2
        + distincts * 3
        + ilikes * 3
        + jsonb_ops * 8
        + window_or_pct * 6
        + gen_series * 5
        + subqueries * 5
        + select_star * 1
    )
    if classify_sql(stmt) in {"INSERT", "UPDATE", "DELETE"}:
        weight += 2

    return {
        "joins": joins,
        "distincts": distincts,
        "ilikes": ilikes,
        "jsonb_ops": jsonb_ops,
        "subqueries": subqueries,
        "weight": weight,
    }


def bind_params(stmt: str, params: dict) -> str:
    """Thay :param_name (SQLAlchemy style) bằng literal an toàn cho bước test/explain."""
    def repl(match):
        key = match.group(1)
        if key not in params:
            return match.group(0)
        val = params[key]
        if val is None:
            return "NULL"
        if isinstance(val, bool):
            return "TRUE" if val else "FALSE"
        if isinstance(val, (int, float)):
            return str(val)
        if isinstance(val, list):
            if not val:
                return "(NULL)"
            escaped = ", ".join(
                str(x) if isinstance(x, (int, float)) else "'" + str(x).replace("'", "''") + "'"
                for x in val
            )
            return f"({escaped})"
        return "'" + str(val).replace("'", "''") + "'"

    # Tránh khớp ::INT, ::TEXT, ::DATE
    return re.sub(r"(?<!:):([a-zA-Z_][a-zA-Z0-9_]*)", repl, stmt)


def auto_seed_params(cur) -> dict:
    """Lấy vài ID/giá trị có thật từ DB để giảm lỗi NULL/UUID khi chạy EXPLAIN."""
    now_iso = "2027-01-02 00:00:00+00"
    past_iso = "2026-01-01 00:00:00+00"
    params = {
        "role_name": "CANDIDATE",
        "description": "benchmark",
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
        "user_agent": "benchmark",
        "failure_reason": "INVALID_CREDENTIALS",
        "now_utc": now_iso,
        "refresh_hash": "hash_old",
        "new_hash": "hash_new",
        "token_hash": "hash_tok",
        "expires_at": "2027-02-01 00:00:00+00",
        "new_expires_at": "2027-02-01 00:00:00+00",
        "window_start": past_iso,
        "start_dt": past_iso,
        "end_dt": now_iso,
        "search_start_dt": past_iso,
        "sla_hours": 24,
        "days": 30,
        "limit": 20,
        "offset": 0,
        "queue_limit": 20,
        "window_or_limit": 20,
        "req_type": "MANDATORY",
        "status_upper": "APPROVED",
        "rejection_reason": "N/A",
        "rejection_reason_clean": None,
        "verification_status": "PENDING",
        "logo_url": None,
        "title": "Bench Title",
        "message": "Bench Message",
        "content": "Bench Content",
        "notification_type": "SYSTEM_ANNOUNCEMENT",
        "keyword": "python",
        "kw_pattern": "%python%",
        "city_pattern": "%Ha Noi%",
        "job_domain_ids": [1],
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
        "requirement_type": "MANDATORY",
        "min_years_experience": 1,
        "is_mandatory": True,
        "cname": "Bench Corp",
        "tcode": "0100000000",
    }

    probes = [
        ("account_id", "SELECT account_id FROM accounts LIMIT 1"),
        ("account_uuid", "SELECT account_id FROM accounts LIMIT 1"),
        ("current_account_id", "SELECT account_id FROM accounts LIMIT 1"),
        ("admin_account_id", "SELECT account_id FROM accounts LIMIT 1"),
        ("candidate_id", "SELECT candidate_id FROM candidate_profiles LIMIT 1"),
        ("cand_id", "SELECT candidate_id FROM candidate_profiles LIMIT 1"),
        ("recruiter_id", "SELECT recruiter_id FROM recruiter_profiles LIMIT 1"),
        ("company_id", "SELECT company_id FROM companies LIMIT 1"),
        ("address_id", "SELECT address_id FROM addresses LIMIT 1"),
        ("job_post_id", "SELECT job_post_id FROM job_posts LIMIT 1"),
        ("job_id", "SELECT job_post_id FROM job_posts LIMIT 1"),
        ("resume_id", "SELECT resume_id FROM resumes LIMIT 1"),
        ("session_id", "SELECT session_id FROM sessions LIMIT 1"),
        ("role_id", "SELECT role_id FROM roles LIMIT 1"),
        ("skill_id", "SELECT skill_id FROM skills LIMIT 1"),
        ("certificate_id", "SELECT certificate_id FROM certificates LIMIT 1"),
        ("domain_id", "SELECT domain_id FROM domains LIMIT 1"),
        ("valid_domain_id", "SELECT domain_id FROM domains LIMIT 1"),
        ("notification_id", "SELECT notification_id FROM other_notifications LIMIT 1"),
        ("error_id", "SELECT error_id FROM system_error_logs LIMIT 1"),
    ]
    for key, q in probes:
        try:
            cur.execute("SAVEPOINT sp_probe")
            cur.execute(q)
            row = cur.fetchone()
            cur.execute("RELEASE SAVEPOINT sp_probe")
            if row and row[0] is not None:
                params[key] = str(row[0])
        except Exception:
            cur.execute("ROLLBACK TO SAVEPOINT sp_probe")
    return params


def run_static_analysis(files: list[Path]) -> list[dict]:
    summaries = []
    for path in files:
        chunks = strip_comments_and_placeholders(path.read_text(encoding="utf-8"))
        counts = {"SELECT": 0, "INSERT": 0, "UPDATE": 0, "DELETE": 0, "OTHER": 0}
        totals = {"joins": 0, "distincts": 0, "ilikes": 0, "jsonb_ops": 0, "subqueries": 0, "weight": 0}
        heavy_queries = []

        for idx, (sec, sql) in enumerate(chunks, 1):
            kind = classify_sql(sql)
            k = kind if kind in counts else "OTHER"
            counts[k] += 1
            st = static_score_statement(sql)
            for key in totals:
                totals[key] += st[key]
            heavy_queries.append((st["weight"], idx, sec, kind))

        heavy_queries.sort(reverse=True)
        summaries.append({
            "file": path.name,
            "total_stmts": len(chunks),
            **counts,
            **totals,
            "top_heavy_stmt": f"#{heavy_queries[0][1]} ({heavy_queries[0][3]}, w={heavy_queries[0][0]})" if heavy_queries else "-",
        })
    summaries.sort(key=lambda x: x["weight"], reverse=True)
    return summaries


def run_db_benchmark(files: list[Path], dsn: str, runs: int, warmups: int, params_override: dict) -> list[dict]:
    db_results = []
    with psycopg2.connect(dsn) as conn:
        conn.autocommit = False
        with conn.cursor() as cur:
            params = auto_seed_params(cur)
            params.update(params_override)
            conn.rollback()

            for path in files:
                chunks = strip_comments_and_placeholders(path.read_text(encoding="utf-8"))
                stmt_times = []
                total_shared_hit = 0
                total_shared_read = 0
                errors = 0

                for idx, (sec, sql) in enumerate(chunks, 1):
                    bound = bind_params(sql, params)
                    kind = classify_sql(bound)
                    explain_sql = (
                        f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {bound}"
                        if kind in {"SELECT", "INSERT", "UPDATE", "DELETE"}
                        else bound
                    )

                    # Warm-up
                    for _ in range(warmups):
                        try:
                            cur.execute("SAVEPOINT sp_w")
                            cur.execute(explain_sql)
                            cur.fetchall()
                            cur.execute("ROLLBACK TO SAVEPOINT sp_w")
                        except Exception:
                            cur.execute("ROLLBACK TO SAVEPOINT sp_w")

                    times_ms = []
                    for _ in range(runs):
                        t0 = time.perf_counter()
                        try:
                            cur.execute("SAVEPOINT sp_r")
                            cur.execute(explain_sql)
                            rows = cur.fetchall()
                            cur.execute("ROLLBACK TO SAVEPOINT sp_r")
                            dt = (time.perf_counter() - t0) * 1000.0
                            times_ms.append(dt)
                            if rows and isinstance(rows[0][0], list):
                                plan = rows[0][0][0]
                                total_shared_hit += plan.get("Plan", {}).get("Shared Hit Blocks", 0) or 0
                                total_shared_read += plan.get("Plan", {}).get("Shared Read Blocks", 0) or 0
                        except Exception:
                            cur.execute("ROLLBACK TO SAVEPOINT sp_r")
                            errors += 1

                    if times_ms:
                        avg_ms = statistics.mean(times_ms)
                        stmt_times.append((avg_ms, idx, sec, kind))

                stmt_times.sort(reverse=True)
                file_total_ms = sum(x[0] for x in stmt_times)
                db_results.append({
                    "file": path.name,
                    "measured_stmts": len(stmt_times),
                    "errors_or_unbound": errors,
                    "sum_avg_ms": round(file_total_ms, 3),
                    "shared_hit_blocks": total_shared_hit,
                    "shared_read_blocks": total_shared_read,
                    "slowest_stmt": f"#{stmt_times[0][1]} ({stmt_times[0][0]:.2f}ms)" if stmt_times else "-",
                })

    db_results.sort(key=lambda x: x["sum_avg_ms"], reverse=True)
    return db_results


def main():
    parser = argparse.ArgumentParser(description="So sánh hiệu năng tĩnh & thực tế (PostgreSQL) các file SQL")
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--dsn", default=os.getenv("DATABASE_URL", ""))
    parser.add_argument("--params-json", type=Path, default=None)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--warmups", type=int, default=1)
    parser.add_argument("--out-json", type=Path, default=Path("sql_comparison.json"))
    parser.add_argument("--out-csv", type=Path, default=Path("sql_comparison_static.csv"))
    args = parser.parse_args()

    static_rows = run_static_analysis(args.files)

    print("=== PHÂN TÍCH TĨNH (xếp từ nặng -> nhẹ) ===")
    print(f"{'File':<36} {'Stmts':>5} {'JOIN':>5} {'JSONB':>5} {'SubQ':>5} {'Weight':>7} {'Top Heavy'}")
    print("-" * 96)
    for r in static_rows:
        print(
            f"{r['file']:<36} {r['total_stmts']:>5} {r['joins']:>5} {r['jsonb_ops']:>5} "
            f"{r['subqueries']:>5} {r['weight']:>7} {r['top_heavy_stmt']}"
        )

    with args.out_csv.open("w", newline="", encoding="utf-8") as fp:
        writer = csv.DictWriter(fp, fieldnames=list(static_rows[0].keys()))
        writer.writeheader()
        writer.writerows(static_rows)

    db_rows = []
    if args.dsn:
        params_override = json.loads(args.params_json.read_text(encoding="utf-8")) if args.params_json else {}
        db_rows = run_db_benchmark(args.files, args.dsn, args.runs, args.warmups, params_override)
        print("\n=== BENCHMARK POSTGRESQL (EXPLAIN ANALYZE + ROLLBACK) ===")
        print(f"{'File':<36} {'OK':>4} {'Err':>4} {'SumAvg(ms)':>11} {'HitBlk':>8} {'ReadBlk':>8} {'Slowest'}")
        print("-" * 104)
        for r in db_rows:
            print(
                f"{r['file']:<36} {r['measured_stmts']:>4} {r['errors_or_unbound']:>4} "
                f"{r['sum_avg_ms']:>11.3f} {r['shared_hit_blocks']:>8} {r['shared_read_blocks']:>8} {r['slowest_stmt']}"
            )

    args.out_json.write_text(json.dumps({"static": static_rows, "postgres": db_rows}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nĐã xuất: {args.out_csv} và {args.out_json}")


if __name__ == "__main__":
    main()