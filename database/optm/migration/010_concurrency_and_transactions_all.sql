-- =============================================================================
-- File: 005_concurrency_and_transactions_all.sql
-- Mô tả: Xử lý đồng thời (Race Condition, Unique Constraints, Conditional Atomic
--        UPDATE, Row-level Locking & Batch Insert) cho TOÀN BỘ 7 file SQL:
--        1. auth_service_3.sql
--        2. candidate_service_2.sql
--        3. job_service_2.sql
--        4. notification_service_2.sql
--        5. recruiter_service_2.sql
--        6. statistics_admin_overview_service_2.sql
--        7. statistics_admin_users_service_2.sql
-- Hệ quản trị CSDL: PostgreSQL
-- Lưu ý: Chạy trực tiếp được trong pgAdmin 4 / DBeaver (F5) không bị lỗi 25001.
-- =============================================================================


-- =============================================================================
-- PHẦN 1: RÀNG BUỘC DUY NHẤT (UNIQUE INDEX) ĐỂ CHỐNG RACE CONDITION Ở TẦNG DB
-- Mục đích: Đảm bảo 2 request INSERT/UPDATE song song không thể tạo dữ liệu trùng.
--           Ở tầng FastAPI, bắt lỗi IntegrityError (UniqueViolation - SQLState 23505)
--           để trả về HTTP 409 Conflict.
-- =============================================================================

-- 1.1. [auth_service_3, candidate_service_2, recruiter_service_2]
CREATE UNIQUE INDEX IF NOT EXISTS uq_accounts_lower_email
ON accounts (LOWER(email));

CREATE UNIQUE INDEX IF NOT EXISTS uq_accounts_username
ON accounts (username);

CREATE UNIQUE INDEX IF NOT EXISTS uq_accounts_phone_not_null
ON accounts (phone_number)
WHERE phone_number IS NOT NULL;

CREATE UNIQUE INDEX IF NOT EXISTS uq_recruiter_profiles_lower_work_email
ON recruiter_profiles (LOWER(work_email));

CREATE UNIQUE INDEX IF NOT EXISTS uq_companies_lower_name
ON companies (LOWER(name));

CREATE UNIQUE INDEX IF NOT EXISTS uq_companies_tax_code_not_null
ON companies (tax_code)
WHERE tax_code IS NOT NULL;

-- 1.2. [candidate_service_2] Chống tạo 2 hồ sơ ứng viên mặc định khi gọi song song
CREATE UNIQUE INDEX IF NOT EXISTS uq_candidate_profiles_account_id
ON candidate_profiles (account_id);

-- 1.3. [recruiter_service_2] Đảm bảo 1 account chỉ gắn 1 recruiter_profile
CREATE UNIQUE INDEX IF NOT EXISTS uq_recruiter_profiles_account_id
ON recruiter_profiles (account_id);

-- 1.4. [notification_service_2] Chống gửi trùng thông báo việc làm cho 1 ứng viên
CREATE UNIQUE INDEX IF NOT EXISTS uq_job_notifications_cand_job
ON job_notifications (candidate_id, job_post_id);


-- =============================================================================
-- PHẦN 2: CẬP NHẬT THỐNG KÊ CHO POSTGRESQL QUERY PLANNER
-- =============================================================================

ANALYZE;


-- =============================================================================
-- PHẦN 3: MẪU TRUY VẤN AN TOÀN ĐỒNG THỜI & TRANSACTION CHO TỪNG SERVICE
-- (Lưu dạng comment để tránh lỗi tham số khi chạy migration trong pgAdmin)
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 3.1. [auth_service_3.sql]
-- -----------------------------------------------------------------------------
/*
-- (a) Chống race condition khi refresh_session_token (6.1 -> 6.6):
--     Dùng Conditional Atomic UPDATE — chỉ 1 request thắng nếu 2 request đến cùng lúc.
UPDATE sessions
SET refresh_token_hash = :new_hash,
    expires_at = :new_expires_at,
    ip_address = :ip_address,
    user_agent = :user_agent
WHERE refresh_token_hash = :old_token_hash
  AND is_revoked = FALSE
  AND expires_at > NOW()
RETURNING session_id, account_id;

-- (b) Gộp SELECT + UPDATE khi logout_session (7.1 -> 7.2):
UPDATE sessions
SET is_revoked = TRUE
WHERE refresh_token_hash = :token_hash
  AND is_revoked = FALSE
RETURNING session_id, account_id;

-- (c) Giao dịch đăng ký: Hash mật khẩu TRƯỚC khi mở transaction;
--     bắt UniqueViolation (23505) thay vì chỉ tin vào câu SELECT kiểm tra trước;
--     dùng RETURNING thay cho db.refresh(account).
*/

-- -----------------------------------------------------------------------------
-- 3.2. [candidate_service_2.sql]
-- -----------------------------------------------------------------------------
/*
-- (a) Khởi tạo hồ sơ ứng viên mặc định an toàn đồng thời (1.3, 2.3):
INSERT INTO candidate_profiles (account_id, full_name, years_of_experience, education_level)
VALUES (:account_id, :username, 0.0, 'BACHELOR')
ON CONFLICT (account_id) DO NOTHING
RETURNING candidate_id, created_at;

-- (b) Khóa dòng candidate_profiles trước khi tạo/sửa addresses (2.2 -> 2.9)
--     để tránh 2 request cập nhật song song tạo ra 2 bản ghi address mồ côi:
SELECT *
FROM candidate_profiles
WHERE account_id = :account_id
FOR UPDATE;
*/

-- -----------------------------------------------------------------------------
-- 3.3. [job_service_2.sql] & [statistics_admin_overview_service_2.sql]
-- -----------------------------------------------------------------------------
/*
-- (a) Duyệt / Từ chối tin tuyển dụng (job_service 10.2 & overview 8.1, 9.1):
--     Chỉ cập nhật nếu trạng thái hiện tại đang là PENDING.
--     Chỉ gửi thông báo khi câu lệnh trả về 1 dòng (ROW_COUNT = 1).
UPDATE job_posts jp
SET approval_status = :new_status,   -- 'APPROVED' hoặc 'REJECTED'
    approved_by = :admin_account_id,
    approved_at = NOW(),
    rejection_reason = :rejection_reason_clean
FROM recruiter_profiles rp
WHERE jp.job_post_id = :job_post_id
  AND jp.recruiter_id = rp.recruiter_id
  AND jp.approval_status = 'PENDING'
RETURNING jp.job_post_id, jp.title, rp.account_id AS recruiter_account_id;
*/

-- -----------------------------------------------------------------------------
-- 3.4. [notification_service_2.sql]
-- -----------------------------------------------------------------------------
/*
-- (a) Chống gửi lặp thông báo việc làm khi auto_generate chạy song song (10.6 -> 10.7):
INSERT INTO job_notifications (candidate_id, job_post_id, title, content, is_read)
SELECT DISTINCT sh.candidate_id, :job_post_id, :title, :content, FALSE
FROM search_history sh
WHERE (
    sh.domain_id IN (:job_domain_ids)
    OR sh.city ILIKE :city_pattern
    OR sh.keyword ILIKE :kw_pattern
)
LIMIT 100
ON CONFLICT (candidate_id, job_post_id) DO NOTHING;

-- (b) Đánh dấu đã đọc an toàn đồng thời (7.2, 7.6):
--     Chỉ cập nhật nếu đang ở trạng thái is_read = FALSE để tránh ghi đè read_at.
UPDATE other_notifications
SET is_read = TRUE, read_at = NOW()
WHERE notification_id = :notification_id
  AND account_id = :account_id
  AND is_read = FALSE
RETURNING *;

UPDATE job_notifications
SET is_read = TRUE, read_at = NOW()
WHERE notification_id = :notification_id
  AND candidate_id = :candidate_id
  AND is_read = FALSE
RETURNING *;
*/

-- -----------------------------------------------------------------------------
-- 3.5. [recruiter_service_2.sql]
-- -----------------------------------------------------------------------------
/*
-- (a) Khóa dòng companies trước khi tạo/sửa addresses (2.3 -> 2.13):
SELECT *
FROM companies
WHERE company_id = :company_id
FOR UPDATE;
-- (Nếu vi phạm uq_companies_lower_name / uq_companies_tax_code_not_null /
--  uq_recruiter_profiles_lower_work_email, bắt lỗi 23505 và rollback)
*/

-- -----------------------------------------------------------------------------
-- 3.6. [statistics_admin_users_service_2.sql]
-- -----------------------------------------------------------------------------
/*
-- (a) Khóa / Mở khóa tài khoản an toàn đồng thời (3.1, 4.1, 9.1, 10.1):
--     Chỉ cập nhật & gửi thông báo nếu trạng thái thực sự thay đổi.
UPDATE accounts a
SET status = 'SUSPENDED'   -- hoặc 'ACTIVE' khi mở khóa
FROM candidate_profiles cp -- hoặc recruiter_profiles rp
WHERE cp.candidate_id = :candidate_id
  AND cp.account_id = a.account_id
  AND a.status <> 'SUSPENDED'
RETURNING a.account_id, cp.full_name;

-- (b) Duyệt / Từ chối MST doanh nghiệp + Batch Insert thông báo (7.1->7.3, 8.1->8.3):
WITH updated_company AS (
    UPDATE companies
    SET verification_status = :new_status   -- 'VERIFIED' hoặc 'REJECTED'
    WHERE company_id = :company_id
      AND verification_status <> :new_status
    RETURNING company_id, name, tax_code
)
INSERT INTO other_notifications (account_id, notification_type, title, message)
SELECT rp.account_id, 'SYSTEM_ANNOUNCEMENT', :title, :message
FROM recruiter_profiles rp
JOIN updated_company uc ON uc.company_id = rp.company_id;
*/
