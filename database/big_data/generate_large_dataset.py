"""
generate_large_dataset.py
Script sinh bộ dữ liệu lớn (đánh giá hiệu năng) cho cơ sở dữ liệu PostgreSQL 17.x
khớp 100% với schema_5.sql (29 bảng, đầy đủ PRIMARY KEY, FOREIGN KEY, UNIQUE, CHECK).

Xuất ra file SQL sử dụng lệnh COPY ... FROM stdin (tối ưu tốc độ import gấp 10-50x so với INSERT).
Cách dùng:
    python generate_large_dataset.py
    python import_seed.py
"""

import json
import random
import uuid
from datetime import datetime, timedelta, timezone

# ==============================================================================
# CẤU HÌNH SỐ LƯỢNG BẢN GHI (Có thể tùy chỉnh trước khi chạy)
# ==============================================================================
NUM_ACCOUNTS = 15_000          # ≥ 10k
NUM_ADDRESSES = 15_000         # ≥ 10k
NUM_CANDIDATES = 10_000        # ≥ 10k (nằm trong 15k accounts)
NUM_RECRUITERS = 3_000         # thuộc phần còn lại của 15k accounts
NUM_ADMINS = 500               # thuộc phần còn lại của 15k accounts
NUM_COMPANIES = 2_000          # mỗi company có 1 address_id UNIQUE
NUM_RESUMES = 10_000           # ≥ 10k
NUM_RESUME_SKILLS = 40_000     # ≥ 40k (UNIQUE (resume_id, skill_id))
NUM_JOB_POSTS = 10_000         # ≥ 10k
NUM_JOB_SKILLS = 40_000        # ≥ 40k (UNIQUE (job_post_id, skill_id))
NUM_SEARCH_HISTORY = 30_000    # ≥ 30k
NUM_JOB_NOTIFICATIONS = 30_000 # ≥ 30k
NUM_JOB_APPLICATIONS = 15_000  # ≥ 15k (UNIQUE (job_post_id, candidate_id))
NUM_CV_ANALYSES = 10_000       # phục vụ cho matched_results
NUM_MATCHED_RESULTS = 200_000  # siêu lớn: 200.000 - 500.000 (UNIQUE (analysis_id, job_post_id))
NUM_SESSIONS = 15_000          # phục vụ cho activity_logs
NUM_ACTIVITY_LOGS = 100_000    # siêu lớn: ≥ 100.000

OUTPUT_FILE = "large_dataset.sql"
RANDOM_SEED = 42
random.seed(RANDOM_SEED)

# ==============================================================================
# DỮ LIỆU DANH MỤC MẪU
# ==============================================================================
NOW = datetime.now(timezone.utc)
LAST_NAMES = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Huỳnh", "Phan", "Vũ", "Võ", "Đặng", "Bùi", "Đỗ", "Hồ", "Ngô"]
MIDDLE_NAMES = ["Văn", "Thị", "Hữu", "Minh", "Quốc", "Gia", "Đức", "Thanh", "Ngọc", "Xuân", "Thu", "Hải"]
FIRST_NAMES = ["An", "Bình", "Châu", "Dũng", "Giang", "Hà", "Hải", "Hạnh", "Hiếu", "Hoa", "Hoàng", "Hùng", "Hương", "Khánh", "Khoa", "Lan", "Linh", "Long", "Mai", "Minh", "Nam", "Ngọc", "Nhung", "Phong", "Phúc", "Phương", "Quân", "Quỳnh", "Trang", "Tuấn"]
CITIES = ["Hà Nội", "TP. Hồ Chí Minh", "Đà Nẵng", "Hải Phòng", "Cần Thơ", "Bình Dương", "Đồng Nai", "Bắc Ninh", "Hà Tĩnh", "Nghệ An", "Thừa Thiên Huế"]
STREETS = ["Lê Lợi", "Nguyễn Huệ", "Trần Hưng Đạo", "Cầu Giấy", "Xuân Thủy", "Giải Phóng", "Nguyễn Trãi", "Hai Bà Trưng", "Võ Văn Kiệt", "Phạm Văn Đồng"]
WARDS = ["Phường Bến Nghé", "Phường Dịch Vọng", "Phường Bách Khoa", "Phường Thanh Xuân Bắc", "Phường Hải Châu 1", "Phường Ninh Kiều", "Phường Phú Mỹ", "Phường Tân Định"]

ROLES = [
    (1, "ADMIN", "Quản trị viên hệ thống"),
    (2, "RECRUITER", "Nhà tuyển dụng"),
    (3, "CANDIDATE", "Ứng viên"),
]

PERMISSIONS = [
    (1, "MANAGE_USERS", "Quản lý tài khoản người dùng"),
    (2, "MANAGE_ROLES", "Quản lý phân quyền hệ thống"),
    (3, "APPROVE_JOB_POST", "Duyệt tin tuyển dụng"),
    (4, "CREATE_JOB_POST", "Đăng tin tuyển dụng"),
    (5, "VIEW_APPLICATIONS", "Xem danh sách hồ sơ ứng tuyển"),
    (6, "UPLOAD_RESUME", "Tải lên hồ sơ CV"),
    (7, "ANALYZE_CV", "Phân tích và so khớp CV"),
    (8, "APPLY_JOB", "Nộp đơn ứng tuyển"),
]

ROLE_PERMISSIONS = [
    (1, 1), (1, 2), (1, 3), (1, 5),
    (2, 4), (2, 5),
    (3, 6), (3, 7), (3, 8),
]

DOMAINS = [
    (1, "Công nghệ thông tin", "Phần mềm, dữ liệu, AI, an toàn thông tin"),
    (2, "Tài chính - Ngân hàng", "Ngân hàng, chứng khoán, bảo hiểm, fintech"),
    (3, "Marketing & Truyền thông", "Digital marketing, PR, branding, content"),
    (4, "Kinh doanh & Bán hàng", "B2B, B2C, phát triển thị trường"),
    (5, "Nhân sự", "Tuyển dụng, C&B, đào tạo"),
    (6, "Sản xuất & Kỹ thuật", "Cơ khí, điện tử, tự động hóa"),
    (7, "Logistics & Chuỗi cung ứng", "Xuất nhập khẩu, kho vận, điều phối"),
    (8, "Thiết kế & Sáng tạo", "UI/UX, đồ họa, multimedia"),
    (9, "Giáo dục & Đào tạo", "Giảng dạy, edtech, nghiên cứu"),
    (10, "Y tế & Dược phẩm", "Bệnh viện, phòng khám, dược"),
]

SKILLS_DATA = [
    ("Python", "HARD_SKILL"), ("Java", "HARD_SKILL"), ("JavaScript", "HARD_SKILL"), ("TypeScript", "HARD_SKILL"),
    ("SQL", "HARD_SKILL"), ("PostgreSQL", "HARD_SKILL"), ("MongoDB", "HARD_SKILL"), ("Docker", "HARD_SKILL"),
    ("Kubernetes", "HARD_SKILL"), ("AWS", "HARD_SKILL"), ("Azure", "HARD_SKILL"), ("Git", "HARD_SKILL"),
    ("React", "HARD_SKILL"), ("Node.js", "HARD_SKILL"), ("FastAPI", "HARD_SKILL"), ("Django", "HARD_SKILL"),
    ("PyTorch", "HARD_SKILL"), ("TensorFlow", "HARD_SKILL"), ("scikit-learn", "HARD_SKILL"), ("Pandas", "HARD_SKILL"),
    ("NLP", "HARD_SKILL"), ("Computer Vision", "HARD_SKILL"), ("Power BI", "HARD_SKILL"), ("Tableau", "HARD_SKILL"),
    ("Excel", "HARD_SKILL"), ("C++", "HARD_SKILL"), ("Go", "HARD_SKILL"), ("Redis", "HARD_SKILL"),
    ("Linux", "HARD_SKILL"), ("CI/CD", "HARD_SKILL"),
    ("Giao tiếp", "SOFT_SKILL"), ("Làm việc nhóm", "SOFT_SKILL"), ("Giải quyết vấn đề", "SOFT_SKILL"),
    ("Tư duy phản biện", "SOFT_SKILL"), ("Quản lý thời gian", "SOFT_SKILL"), ("Thuyết trình", "SOFT_SKILL"),
    ("Đàm phán", "SOFT_SKILL"), ("Thích nghi nhanh", "SOFT_SKILL"), ("Chú ý chi tiết", "SOFT_SKILL"),
    ("Quản lý dự án", "MANAGEMENT_LEADERSHIP"), ("Lãnh đạo đội nhóm", "MANAGEMENT_LEADERSHIP"),
    ("Agile/Scrum", "MANAGEMENT_LEADERSHIP"), ("Hoạch định chiến lược", "MANAGEMENT_LEADERSHIP"),
    ("Quản trị rủi ro", "MANAGEMENT_LEADERSHIP"),
    ("Tiếng Anh", "LANGUAGE"), ("Tiếng Nhật", "LANGUAGE"), ("Tiếng Hàn", "LANGUAGE"), ("Tiếng Trung", "LANGUAGE"),
    ("Tiếng Pháp", "LANGUAGE"), ("Tiếng Đức", "LANGUAGE"),
]

CERTIFICATES_DATA = [
    ("AWS Certified Solutions Architect", "Amazon Web Services", 850.0, "TECH_DATA"),
    ("Google Data Analytics Professional", "Google", None, "TECH_DATA"),
    ("Microsoft Azure Fundamentals AZ-900", "Microsoft", 820.0, "TECH_DATA"),
    ("TensorFlow Developer Certificate", "Google", None, "TECH_DATA"),
    ("PMP (Project Management Professional)", "PMI", None, "MANAGEMENT_AGILE"),
    ("Certified ScrumMaster (CSM)", "Scrum Alliance", None, "MANAGEMENT_AGILE"),
    ("CFA Level 1", "CFA Institute", None, "FINANCE_ACCOUNTING"),
    ("ACCA Fundamentals", "ACCA", None, "FINANCE_ACCOUNTING"),
    ("Google Digital Garage", "Google", None, "BUSINESS_MARKETING"),
    ("IELTS Academic 7.5", "IDP / British Council", 7.5, "LANGUAGE"),
    ("TOEIC 850", "ETS", 850.0, "LANGUAGE"),
    ("JLPT N2", "JEES", 140.0, "LANGUAGE"),
    ("TOPIK II Level 5", "NIIED", 200.0, "LANGUAGE"),
    ("ISO 9001 Lead Auditor", "IRCA", None, "QUALITY_SAFETY"),
    ("Adobe Certified Professional", "Adobe", None, "DESIGN_CREATIVE"),
]

JOB_TITLES = [
    "Data Scientist", "Data Engineer", "Backend Developer", "Frontend Developer", "Fullstack Developer",
    "AI/ML Engineer", "DevOps Engineer", "QA/QC Engineer", "Business Analyst", "Product Manager",
    "UI/UX Designer", "Digital Marketing Specialist", "HR Recruiter", "Account Executive", "Financial Analyst",
]
PHONE_PREFIXES = ["032", "033", "034", "035", "036", "037", "038", "039", "056", "058", "070", "076", "077", "078", "079", "081", "082", "083", "084", "085", "090", "091", "092", "093", "094", "096", "097", "098", "099"]
GENDERS = ["MALE", "FEMALE", "OTHER"]
EDU_LEVELS = ["HIGH_SCHOOL", "ASSOCIATE", "BACHELOR", "MASTER", "DOCTORATE", "OTHER"]
REQ_EDU_LEVELS = ["NONE", "HIGH_SCHOOL", "ASSOCIATE", "BACHELOR", "MASTER"]
JOB_TYPES = ["FULL_TIME", "PART_TIME", "INTERNSHIP", "CONTRACT", "FREELANCE"]
WORKPLACE_TYPES = ["ON_SITE", "HYBRID", "REMOTE"]
JOB_LEVELS = ["INTERN", "FRESHER", "JUNIOR", "MIDDLE", "SENIOR", "LEAD"]
APPROVAL_STATUSES = ["PENDING", "APPROVED", "REJECTED", "EXPIRED", "CLOSED"]
APP_STATUSES = ["SUBMITTED", "VIEWED", "SHORTLISTED", "INTERVIEWING", "OFFERED", "REJECTED", "WITHDRAWN"]
PROFICIENCIES = ["BEGINNER", "MEDIUM", "ADVANCED", "EXPERT"]
REQ_TYPES = ["MANDATORY", "PREFERRED"]
ACTIONS = [
    "UPLOAD_RESUME", "ANALYZE_CV", "VIEW_JOB", "SEARCH_JOB", "SAVE_JOB",
    "APPLY_JOB", "CREATE_JOB_POST", "APPROVE_JOB_POST", "REJECT_JOB_POST",
]
TARGET_ENTITIES = ["RESUME", "JOB_POST", "CV_ANALYSIS", "ACCOUNT", "APPLICATION"]
AUTH_EVENTS = ["LOGIN_SUCCESS", "LOGIN_FAILED", "LOGOUT", "PASSWORD_CHANGE", "PASSWORD_RESET_REQUEST", "TOKEN_REFRESH"]
NOTIF_TYPES = ["JOB_APPROVAL_STATUS", "APPLICATION_UPDATE", "CV_PARSE_COMPLETED", "ACCOUNT_SECURITY", "SYSTEM_ANNOUNCEMENT"]
SEVERITIES = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]


def fmt_ts(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d %H:%M:%S+00")


def rand_dt(days_back_min: int, days_back_max: int) -> datetime:
    d = random.randint(days_back_min, days_back_max)
    s = random.randint(0, 86399)
    return NOW - timedelta(days=d, seconds=s)


def copy_escape(val) -> str:
    if val is None:
        return r"\N"
    return str(val).replace("\\", "\\\\").replace("\t", " ").replace("\n", " ").replace("\r", " ")


def write_copy_header(f, table_name: str, columns: list[str]):
    cols = ", ".join(columns)
    f.write(f"COPY public.{table_name} ({cols}) FROM stdin;\n")


def write_copy_footer(f):
    f.write("\\.\n\n")


def write_row(f, values: list):
    f.write("\t".join(copy_escape(v) for v in values) + "\n")


def main():
    print(f"Đang sinh bộ dữ liệu lớn vào {OUTPUT_FILE} ...")
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write("-- Bộ dữ liệu Lớn (Đánh giá hiệu năng) cho schema_5.sql (PostgreSQL 17.x)\n")
        f.write("-- Dùng lệnh COPY để nạp dữ liệu siêu nhanh.\n")
        f.write("SET client_encoding = 'UTF8';\n")
        f.write("SET standard_conforming_strings = on;\n")
        f.write("BEGIN;\n\n")

        # 1. roles
        write_copy_header(f, "roles", ["role_id", "role_name", "description", "created_at"])
        ts_init = fmt_ts(NOW - timedelta(days=365))
        for r_id, r_name, desc in ROLES:
            write_row(f, [r_id, r_name, desc, ts_init])
        write_copy_footer(f)

        # 2. permissions
        write_copy_header(f, "permissions", ["permission_id", "permission_name", "description", "created_at"])
        for p_id, p_name, desc in PERMISSIONS:
            write_row(f, [p_id, p_name, desc, ts_init])
        write_copy_footer(f)

        # 3. role_permissions
        write_copy_header(f, "role_permissions", ["role_id", "permission_id", "created_at"])
        for r_id, p_id in ROLE_PERMISSIONS:
            write_row(f, [r_id, p_id, ts_init])
        write_copy_footer(f)

        # 4. domains
        write_copy_header(f, "domains", ["domain_id", "domain_name", "description", "created_at"])
        for d_id, d_name, desc in DOMAINS:
            write_row(f, [d_id, d_name, desc, ts_init])
        write_copy_footer(f)

        # 5. skills
        skill_ids = list(range(1, len(SKILLS_DATA) + 1))
        write_copy_header(f, "skills", ["skill_id", "skill_name", "category", "description", "created_at"])
        for idx, (s_name, cat) in enumerate(SKILLS_DATA, start=1):
            write_row(f, [idx, s_name, cat, f"Kỹ năng {s_name}", ts_init])
        write_copy_footer(f)

        # 6. certificates
        cert_ids = list(range(1, len(CERTIFICATES_DATA) + 1))
        write_copy_header(f, "certificates", ["certificate_id", "certificate_name", "issuer", "score", "category", "created_at"])
        for idx, (c_name, issuer, score, cat) in enumerate(CERTIFICATES_DATA, start=1):
            write_row(f, [idx, c_name, issuer, score, cat, ts_init])
        write_copy_footer(f)

        # 7. addresses (15,000)
        address_ids = [str(uuid.uuid4()) for _ in range(NUM_ADDRESSES)]
        write_copy_header(f, "addresses", ["address_id", "street_address", "ward", "city", "country", "created_at"])
        for aid in address_ids:
            street = f"{random.randint(1, 500)} {random.choice(STREETS)}"
            ward = random.choice(WARDS)
            city = random.choice(CITIES)
            write_row(f, [aid, street, ward, city, "Việt Nam", fmt_ts(rand_dt(180, 365))])
        write_copy_footer(f)

        # 8. accounts (15,000)
        account_ids = [str(uuid.uuid4()) for _ in range(NUM_ACCOUNTS)]
        pw_hash = "$2b$12$eImiTXuWVxfM37uY4JANjQ==placeholderhash000000000000000000000"
        write_copy_header(f, "accounts", ["account_id", "username", "email", "password_hash", "phone_number", "status", "last_login_at", "created_at"])
        for i, acc_id in enumerate(account_ids):
            username = f"user_{i+1:06d}"
            email = f"user{i+1}@cview-demo.vn"
            phone = f"{random.choice(PHONE_PREFIXES)}{i+1:07d}"
            status = "ACTIVE" if i < 14200 else ("SUSPENDED" if i < 14700 else "DELETED")
            created_dt = rand_dt(90, 360)
            last_login = fmt_ts(rand_dt(0, 89)) if status == "ACTIVE" else None
            write_row(f, [acc_id, username, email, pw_hash, phone, status, last_login, fmt_ts(created_dt)])
        write_copy_footer(f)

        # 9. account_roles
        admin_acc_ids = account_ids[:NUM_ADMINS]
        recruiter_acc_ids = account_ids[NUM_ADMINS:NUM_ADMINS + NUM_RECRUITERS]
        candidate_acc_ids = account_ids[NUM_ADMINS + NUM_RECRUITERS:NUM_ADMINS + NUM_RECRUITERS + NUM_CANDIDATES]
        write_copy_header(f, "account_roles", ["account_id", "role_id", "created_at"])
        for aid in admin_acc_ids:
            write_row(f, [aid, 1, ts_init])
        for aid in recruiter_acc_ids:
            write_row(f, [aid, 2, ts_init])
        for aid in candidate_acc_ids:
            write_row(f, [aid, 3, ts_init])
        for aid in account_ids[NUM_ADMINS + NUM_RECRUITERS + NUM_CANDIDATES:]:
            write_row(f, [aid, 3, ts_init])
        write_copy_footer(f)

        # 10. companies (2,000 - address_id UNIQUE)
        company_ids = [str(uuid.uuid4()) for _ in range(NUM_COMPANIES)]
        write_copy_header(f, "companies", ["company_id", "name", "address_id", "tax_code", "website", "logo_url", "industry", "verification_status", "created_at"])
        for i, cid in enumerate(company_ids):
            name = f"Công ty TNHH Giải pháp Công nghệ {i+1:04d}"
            tax_code = f"01{i+1:08d}"
            website = f"https://company{i+1}.example.vn"
            logo_url = f"https://cdn.example.vn/logos/{i+1}.png"
            industry = random.choice(DOMAINS)[1]
            v_status = random.choices(["VERIFIED", "PENDING", "UNVERIFIED", "REJECTED"], weights=[70, 15, 10, 5])[0]
            write_row(f, [cid, name, address_ids[i], tax_code, website, logo_url, industry, v_status, fmt_ts(rand_dt(120, 360))])
        write_copy_footer(f)

        # 11. candidate_profiles (10,000)
        candidate_ids = [str(uuid.uuid4()) for _ in range(NUM_CANDIDATES)]
        write_copy_header(f, "candidate_profiles", [
            "candidate_id", "account_id", "full_name", "date_of_birth", "gender", "address_id",
            "current_job_title", "years_of_experience", "education_level", "created_at",
            "education_major", "education_school", "skills", "social_links"
        ])
        for i, cand_id in enumerate(candidate_ids):
            acc_id = candidate_acc_ids[i]
            full_name = f"{random.choice(LAST_NAMES)} {random.choice(MIDDLE_NAMES)} {random.choice(FIRST_NAMES)}"
            dob = (datetime(1978, 1, 1) + timedelta(days=random.randint(0, 9500))).strftime("%Y-%m-%d")
            gender = random.choice(GENDERS)
            addr_id = address_ids[NUM_COMPANIES + (i % (NUM_ADDRESSES - NUM_COMPANIES))]
            title = random.choice(JOB_TITLES)
            yoe = f"{random.randint(0, 15)}.{random.choice([0, 5])}"
            edu = random.choice(EDU_LEVELS)
            skills_json = json.dumps(random.sample([s[0] for s in SKILLS_DATA], k=3), ensure_ascii=False)
            social_json = json.dumps({"linkedin": f"https://linkedin.com/in/cand-{i+1}"}, ensure_ascii=False)
            write_row(f, [cand_id, acc_id, full_name, dob, gender, addr_id, title, yoe, edu, fmt_ts(rand_dt(60, 300)), "Khoa học dữ liệu", "ĐHKHTN - ĐHQGHN", skills_json, social_json])
        write_copy_footer(f)

        # 12. recruiter_profiles (3,000)
        recruiter_ids = [str(uuid.uuid4()) for _ in range(NUM_RECRUITERS)]
        write_copy_header(f, "recruiter_profiles", ["recruiter_id", "account_id", "company_id", "full_name", "job_title", "work_email", "phone_number", "created_at"])
        for i, rec_id in enumerate(recruiter_ids):
            acc_id = recruiter_acc_ids[i]
            comp_id = company_ids[i % NUM_COMPANIES]
            full_name = f"{random.choice(LAST_NAMES)} {random.choice(MIDDLE_NAMES)} {random.choice(FIRST_NAMES)}"
            work_email = f"hr_{i+1}@cview-demo.vn"
            phone = f"090{i+1:07d}"
            write_row(f, [rec_id, acc_id, comp_id, full_name, "Talent Acquisition Specialist", work_email, phone, fmt_ts(rand_dt(90, 320))])
        write_copy_footer(f)

        # 13. resumes (10,000)
        resume_ids = [str(uuid.uuid4()) for _ in range(NUM_RESUMES)]
        write_copy_header(f, "resumes", ["resume_id", "candidate_id", "title", "file_name", "file_url", "file_size_bytes", "created_at"])
        for i, res_id in enumerate(resume_ids):
            cand_id = candidate_ids[i]
            write_row(f, [res_id, cand_id, f"CV {random.choice(JOB_TITLES)}", f"cv_{i+1}.pdf", f"https://storage.example.vn/cv/cv_{i+1}.pdf", random.randint(100_000, 5_000_000), fmt_ts(rand_dt(30, 180))])
        write_copy_footer(f)

        # 14. resume_skills (40,000 - mỗi resume 4 kỹ năng khác nhau => UNIQUE (resume_id, skill_id))
        write_copy_header(f, "resume_skills", ["resume_id", "skill_id", "years_experience", "proficiency_level", "confidence_score", "created_at"])
        skills_per_resume = NUM_RESUME_SKILLS // NUM_RESUMES
        for res_id in resume_ids:
            chosen_skills = random.sample(skill_ids, k=skills_per_resume)
            for s_id in chosen_skills:
                yoe = f"{random.randint(0, 10)}.{random.choice([0, 5])}"
                prof = random.choice(PROFICIENCIES)
                conf = f"{random.uniform(0.65, 1.0):.3f}"
                write_row(f, [res_id, s_id, yoe, prof, conf, fmt_ts(rand_dt(10, 120))])
        write_copy_footer(f)

        # 15. job_posts (10,000)
        job_post_ids = [str(uuid.uuid4()) for _ in range(NUM_JOB_POSTS)]
        write_copy_header(f, "job_posts", [
            "job_post_id", "recruiter_id", "company_id", '"position"', "title", "job_description", "requirements",
            "benefits", "job_type", "workplace_type", "address_id", "salary_min", "salary_max",
            "is_salary_negotiable", "experience_years_min", "required_education", "approval_status",
            "rejection_reason", "approved_by", "approved_at", "deadline", "created_at", "search_appearances_count"
        ])
        for i, jp_id in enumerate(job_post_ids):
            rec_id = recruiter_ids[i % NUM_RECRUITERS]
            comp_id = company_ids[i % NUM_COMPANIES]
            pos = random.choice(JOB_TITLES)
            title = f"Tuyển dụng {pos} ({random.choice(JOB_LEVELS)}) #{i+1}"
            s_min = random.randint(8, 40) * 1_000_000
            s_max = s_min + random.randint(5, 25) * 1_000_000
            created_dt = rand_dt(10, 120)
            deadline_dt = created_dt + timedelta(days=random.randint(15, 90))
            status = random.choices(APPROVAL_STATUSES, weights=[10, 70, 5, 10, 5])[0]
            approved_by = random.choice(admin_acc_ids) if status == "APPROVED" else None
            approved_at = fmt_ts(created_dt + timedelta(hours=12)) if status == "APPROVED" else None
            rej_reason = "Thiếu mô tả quyền lợi" if status == "REJECTED" else None
            write_row(f, [
                jp_id, rec_id, comp_id, pos, title,
                f"Mô tả công việc cho vị trí {pos}.",
                f"Yêu cầu kinh nghiệm phù hợp với vị trí {pos}.",
                "Thưởng tháng 13, bảo hiểm đầy đủ.",
                random.choice(JOB_TYPES), random.choice(WORKPLACE_TYPES),
                address_ids[i % NUM_ADDRESSES], s_min, s_max, "f",
                f"{random.randint(0, 5)}.0", random.choice(REQ_EDU_LEVELS),
                status, rej_reason, approved_by, approved_at,
                fmt_ts(deadline_dt), fmt_ts(created_dt), random.randint(0, 5000)
            ])
        write_copy_footer(f)

        # 16. job_skills (40,000 - mỗi job 4 kỹ năng khác nhau => UNIQUE (job_post_id, skill_id))
        write_copy_header(f, "job_skills", ["job_post_id", "skill_id", "requirement_type", "min_years_experience", "created_at"])
        skills_per_job = NUM_JOB_SKILLS // NUM_JOB_POSTS
        for jp_id in job_post_ids:
            chosen_skills = random.sample(skill_ids, k=skills_per_job)
            for s_id in chosen_skills:
                write_row(f, [jp_id, s_id, random.choice(REQ_TYPES), f"{random.randint(0, 4)}.0", ts_init])
        write_copy_footer(f)

        # 17. job_domains (10,000)
        write_copy_header(f, "job_domains", ["job_post_id", "domain_id", "created_at"])
        for jp_id in job_post_ids:
            write_row(f, [jp_id, random.randint(1, len(DOMAINS)), ts_init])
        write_copy_footer(f)

        # 18. job_certificates (3,000)
        write_copy_header(f, "job_certificates", ["job_post_id", "certificate_id", "is_mandatory", "created_at"])
        for jp_id in job_post_ids[:3000]:
            write_row(f, [jp_id, random.choice(cert_ids), random.choice(["t", "f"]), ts_init])
        write_copy_footer(f)

        # 19. cv_analyses (10,000)
        analysis_ids = [str(uuid.uuid4()) for _ in range(NUM_CV_ANALYSES)]
        write_copy_header(f, "cv_analyses", [
            "analysis_id", "resume_id", "target_position_title", "target_city", "target_domain_id",
            "target_job_type", "target_workplace_type", "target_min_salary", "target_experience_years",
            "target_job_level", "status", "total_jobs_scanned", "matched_jobs_count",
            "execution_time_ms", "created_at", "evaluation"
        ])
        matches_per_analysis = NUM_MATCHED_RESULTS // NUM_CV_ANALYSES
        for i, an_id in enumerate(analysis_ids):
            write_row(f, [
                an_id, resume_ids[i], random.choice(JOB_TITLES), random.choice(CITIES),
                random.randint(1, len(DOMAINS)), random.choice(JOB_TYPES), random.choice(WORKPLACE_TYPES),
                random.randint(10, 35) * 1_000_000, f"{random.randint(0, 8)}.0",
                random.choice(JOB_LEVELS), "COMPLETED", 1000, matches_per_analysis,
                random.randint(150, 2500), fmt_ts(rand_dt(1, 60)), json.dumps({"summary": "OK"})
            ])
        write_copy_footer(f)

        # 20. matched_results (SIÊU LỚN: 200,000 bản ghi - mỗi analysis khớp 20 job_post khác nhau => UNIQUE)
        write_copy_header(f, "matched_results", [
            "match_id", "analysis_id", "job_post_id", "overall_score", "skill_score",
            "experience_score", "education_score", "missing_skills", "ai_feedback", "created_at"
        ])
        match_id = 1
        ts_match = fmt_ts(NOW - timedelta(days=15))
        for an_id in analysis_ids:
            start_idx = random.randint(0, NUM_JOB_POSTS - matches_per_analysis)
            for j in range(matches_per_analysis):
                jp_id = job_post_ids[start_idx + j]
                ov = f"{random.uniform(40.0, 99.0):.2f}"
                sk = f"{random.uniform(35.0, 100.0):.2f}"
                ex = f"{random.uniform(40.0, 100.0):.2f}"
                ed = f"{random.uniform(50.0, 100.0):.2f}"
                write_row(f, [match_id, an_id, jp_id, ov, sk, ex, ed, '["Docker"]', "Phù hợp tốt", ts_match])
                match_id += 1
        write_copy_footer(f)

        # 21. job_applications (15,000 - đảm bảo UNIQUE (job_post_id, candidate_id))
        write_copy_header(f, "job_applications", ["application_id", "job_post_id", "candidate_id", "resume_id", "status", "recruiter_notes", "applied_at"])
        for i in range(NUM_JOB_APPLICATIONS):
            cand_idx = i % NUM_CANDIDATES
            jp_idx = (i * 7 + (i // NUM_CANDIDATES)) % NUM_JOB_POSTS
            write_row(f, [
                str(uuid.uuid4()), job_post_ids[jp_idx], candidate_ids[cand_idx], resume_ids[cand_idx],
                random.choice(APP_STATUSES), None, fmt_ts(rand_dt(0, 60))
            ])
        write_copy_footer(f)

        # 22. saved_jobs (5,000)
        write_copy_header(f, "saved_jobs", ["candidate_id", "job_post_id", "notes", "created_at"])
        for i in range(5_000):
            cand_idx = i % NUM_CANDIDATES
            jp_idx = (i * 13) % NUM_JOB_POSTS
            write_row(f, [candidate_ids[cand_idx], job_post_ids[jp_idx], "Lưu tham khảo", fmt_ts(rand_dt(0, 45))])
        write_copy_footer(f)

        # 23. search_history (30,000)
        write_copy_header(f, "search_history", ["search_id", "candidate_id", "keyword", "domain_id", "city", "min_salary", "results_count", "created_at"])
        for i in range(1, NUM_SEARCH_HISTORY + 1):
            write_row(f, [
                i, candidate_ids[i % NUM_CANDIDATES], random.choice(JOB_TITLES),
                random.randint(1, len(DOMAINS)), random.choice(CITIES),
                random.randint(8, 30) * 1_000_000, random.randint(0, 500), fmt_ts(rand_dt(0, 90))
            ])
        write_copy_footer(f)

        # 24. job_notifications (30,000)
        write_copy_header(f, "job_notifications", ["notification_id", "candidate_id", "job_post_id", "title", "content", "is_read", "read_at", "created_at"])
        for i in range(1, NUM_JOB_NOTIFICATIONS + 1):
            is_read = random.choice(["t", "f"])
            created_dt = rand_dt(1, 60)
            read_at = fmt_ts(created_dt + timedelta(hours=2)) if is_read == "t" else None
            write_row(f, [
                i, candidate_ids[i % NUM_CANDIDATES], job_post_ids[i % NUM_JOB_POSTS],
                "Gợi ý việc làm mới phù hợp", "Hệ thống tìm thấy vị trí phù hợp với hồ sơ của bạn.",
                is_read, read_at, fmt_ts(created_dt)
            ])
        write_copy_footer(f)

        # 25. other_notifications (2,000)
        write_copy_header(f, "other_notifications", ["notification_id", "account_id", "notification_type", "title", "message", "is_read", "read_at", "created_at"])
        for i in range(1, 2_001):
            write_row(f, [i, account_ids[i % NUM_ACCOUNTS], random.choice(NOTIF_TYPES), "Thông báo hệ thống", "Cập nhật trạng thái tài khoản.", "f", None, fmt_ts(rand_dt(0, 30))])
        write_copy_footer(f)

        # 26. sessions (15,000)
        session_ids = [str(uuid.uuid4()) for _ in range(NUM_SESSIONS)]
        write_copy_header(f, "sessions", ["session_id", "account_id", "refresh_token_hash", "ip_address", "user_agent", "is_revoked", "expires_at", "created_at"])
        for i, s_id in enumerate(session_ids):
            created_dt = rand_dt(1, 30)
            expires_dt = created_dt + timedelta(days=30)
            write_row(f, [s_id, account_ids[i], f"rt_hash_{i+1:08d}", f"10.0.{i//250 % 255}.{i % 250 + 1}", "Mozilla/5.0", "f", fmt_ts(expires_dt), fmt_ts(created_dt)])
        write_copy_footer(f)

        # 27. activity_logs (SIÊU LỚN: 100,000 bản ghi)
        write_copy_header(f, "activity_logs", ["activity_id", "sessions_id", "action_type", "target_entity", "target_id", "details", "created_at"])
        for i in range(1, NUM_ACTIVITY_LOGS + 1):
            write_row(f, [
                i, session_ids[i % NUM_SESSIONS], random.choice(ACTIONS),
                random.choice(TARGET_ENTITIES), str(i),
                '{"src":"web"}', fmt_ts(rand_dt(0, 60))
            ])
        write_copy_footer(f)

        # 28. auth_logs (5,000)
        write_copy_header(f, "auth_logs", ["log_id", "account_id", "event_type", "ip_address", "user_agent", "failure_reason", "created_at"])
        for i in range(1, 5_001):
            ev = random.choice(AUTH_EVENTS)
            reason = "Sai mật khẩu" if ev == "LOGIN_FAILED" else None
            write_row(f, [i, account_ids[i % NUM_ACCOUNTS], ev, f"192.168.{i//250 % 255}.{i % 250 + 1}", "Mozilla/5.0", reason, fmt_ts(rand_dt(0, 60))])
        write_copy_footer(f)

        # 29. chatbot_conversations (1,000) & chatbot_messages (4,000)
        conv_ids = [str(uuid.uuid4()) for _ in range(1_000)]
        write_copy_header(f, "chatbot_conversations", ["conversation_id", "account_id", "title", "created_at", "updated_at"])
        for i, cid in enumerate(conv_ids):
            c_dt = rand_dt(1, 30)
            write_row(f, [cid, account_ids[i % NUM_ACCOUNTS], f"Tư vấn nghề nghiệp #{i+1}", fmt_ts(c_dt), fmt_ts(c_dt + timedelta(minutes=15))])
        write_copy_footer(f)

        write_copy_header(f, "chatbot_messages", ["message_id", "conversation_id", "sender", "content", "intent", "suggested_actions", "suggested_jobs", "created_at"])
        msg_id = 1
        for cid in conv_ids:
            for k in range(4):
                sender = "USER" if k % 2 == 0 else "ASSISTANT"
                write_row(f, [msg_id, cid, sender, "Nội dung tin nhắn tư vấn tuyển dụng.", "JOB_SUGGESTION", None, None, ts_match])
                msg_id += 1
        write_copy_footer(f)

        # 30. system_error_logs (500)
        write_copy_header(f, "system_error_logs", ["error_id", "service_name", "severity", "error_code", "message", "stack_trace", "created_at"])
        for i in range(1, 501):
            write_row(f, [i, "cv-parser-service", random.choice(SEVERITIES), "ERR_TIMEOUT", "Quá thời gian xử lý CV", None, fmt_ts(rand_dt(0, 30))])
        write_copy_footer(f)

        # Cập nhật lại các sequence để khi INSERT mới sau này không bị trùng ID
        f.write("-- Cập nhật sequence sau khi nạp COPY\n")
        seq_updates = [
            ("activity_logs", "activity_id"),
            ("auth_logs", "log_id"),
            ("certificates", "certificate_id"),
            ("chatbot_messages", "message_id"),
            ("domains", "domain_id"),
            ("job_notifications", "notification_id"),
            ("matched_results", "match_id"),
            ("other_notifications", "notification_id"),
            ("permissions", "permission_id"),
            ("roles", "role_id"),
            ("search_history", "search_id"),
            ("skills", "skill_id"),
            ("system_error_logs", "error_id"),
        ]
        for tbl, col in seq_updates:
            f.write(f"SELECT setval(pg_get_serial_sequence('public.{tbl}', '{col}'), COALESCE((SELECT MAX({col}) FROM public.{tbl}), 1), true);\n")

        f.write("\nCOMMIT;\n")

    print(f"Hoàn tất! Đã tạo file {OUTPUT_FILE}.")


if __name__ == "__main__":
    main()
