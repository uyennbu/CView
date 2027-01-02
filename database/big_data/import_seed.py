import io
import psycopg2

# Sửa lại thông tin kết nối cho đúng với DB của bạn
conn = psycopg2.connect(
    host="localhost",
    port=5432,
    dbname="CView",
    user="postgres",
    password="T1234567890a@"
)
conn.autocommit = False

try:
    with conn.cursor() as cur:
        # 1. Xóa sạch dữ liệu cũ và reset các cột ID tự tăng
        cur.execute("""
            TRUNCATE TABLE
                chatbot_messages, chatbot_conversations,
                system_error_logs, activity_logs, auth_logs, sessions,
                other_notifications, job_notifications, search_history,
                job_applications, saved_jobs, matched_results, cv_analyses,
                job_domains, job_certificates, job_skills, job_posts,
                resume_skills, resumes, certificates, skills, domains,
                candidate_profiles, recruiter_profiles, companies, addresses,
                role_permissions, account_roles, permissions, roles, accounts
            RESTART IDENTITY CASCADE;
        """)

        # 2. Đọc và nạp file large_dataset.sql
        with open("large_dataset.sql", "r", encoding="utf-8") as f:
            lines = f.readlines()

        i = 0
        while i < len(lines):
            line = lines[i].strip()
            if not line or line.startswith("--"):
                i += 1
                continue

            # Bỏ qua BEGIN / COMMIT trong file vì Python đang tự quản lý transaction
            if line.upper() in ("BEGIN;", "COMMIT;"):
                i += 1
                continue

            if line.upper().startswith("COPY ") and "FROM STDIN;" in line.upper():
                copy_sql = lines[i]
                i += 1
                buf = io.StringIO()
                while i < len(lines) and lines[i].strip() != r"\.":
                    buf.write(lines[i])
                    i += 1
                buf.seek(0)
                cur.copy_expert(copy_sql, buf)
                i += 1  # bỏ qua dòng \.
            else:
                cur.execute(lines[i])
                i += 1

    conn.commit()
    print("Xong!")
except Exception as e:
    conn.rollback()
    print(f"Lỗi: {e}")
    raise
finally:
    conn.close()