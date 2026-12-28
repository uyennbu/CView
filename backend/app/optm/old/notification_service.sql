-- =============================================================================
-- File: notification_service.sql
-- Mô tả: Tổng hợp toàn bộ các câu truy vấn SQL tương đương từ SQLAlchemy ORM trong notification_service.py
-- Hệ quản trị CSDL: PostgreSQL
-- =============================================================================


-- =============================================================================
-- HÀM 1: create_other_notification(db, account_id, notification_type, title, message)
-- Mô tả: Tạo bản ghi thông báo mới vào bảng other_notifications
-- =============================================================================

-- [create_other_notification] 1.1: Thêm thông báo mới vào bảng other_notifications
INSERT INTO other_notifications (account_id, notification_type, title, message, is_read)
VALUES (:account_id, :notification_type, :title, :message, FALSE)
RETURNING notification_id;


-- =============================================================================
-- HÀM 2: create_job_notification(db, candidate_id, job_post_id, title, content)
-- Mô tả: Tạo bản ghi thông báo việc làm mới vào bảng job_notifications
-- =============================================================================

-- [create_job_notification] 2.1: Thêm thông báo việc làm mới vào bảng job_notifications
INSERT INTO job_notifications (candidate_id, job_post_id, title, content, is_read)
VALUES (:candidate_id, :job_post_id, :title, :content, FALSE)
RETURNING notification_id;


-- =============================================================================
-- HÀM 3: get_account_notifications(db, account_id, unread_only=False, limit=50)
-- Mô tả: Lấy danh sách thông báo hệ thống của một tài khoản
-- =============================================================================

-- [get_account_notifications] 3.1: Lấy danh sách thông báo từ other_notifications
-- (Biến động: nếu unread_only = True thì thêm AND is_read IS FALSE)
SELECT *
FROM other_notifications
WHERE account_id = :account_id
  -- AND is_read IS FALSE
ORDER BY created_at DESC
LIMIT :limit;


-- =============================================================================
-- HÀM 4: get_candidate_job_notifications(db, candidate_id, unread_only=False, limit=50)
-- Mô tả: Lấy danh sách thông báo việc làm phù hợp của một ứng viên
-- =============================================================================

-- [get_candidate_job_notifications] 4.1: Lấy danh sách thông báo từ job_notifications
-- (Biến động: nếu unread_only = True thì thêm AND is_read IS FALSE)
SELECT *
FROM job_notifications
WHERE candidate_id = :candidate_id
  -- AND is_read IS FALSE
ORDER BY created_at DESC
LIMIT :limit;


-- =============================================================================
-- HÀM 5: get_notifications_for_account(db, account_id, page=1, limit=20, is_read=None, notification_type=None, unread_only=False)
-- Mô tả: Lấy danh sách thông báo hệ thống và gợi ý việc làm kèm phân trang và bộ lọc trạng thái/loại
-- =============================================================================

-- [get_notifications_for_account] 5.1: Lấy candidate_id theo account_id
SELECT *
FROM candidate_profiles
WHERE account_id = :account_id
LIMIT 1;

-- [get_notifications_for_account] 5.2: Đếm tổng số job_notifications thỏa điều kiện (nếu allow_job = True)
-- (Biến động: nếu effective_is_read IS NOT NULL thì thêm AND is_read IS :effective_is_read)
SELECT COUNT(*)
FROM (
    SELECT *
    FROM job_notifications
    WHERE candidate_id = :candidate_id
      -- AND is_read IS :effective_is_read
) AS anon_1;

-- [get_notifications_for_account] 5.3: Đếm tổng số other_notifications thỏa điều kiện (nếu allow_other = True)
-- (Biến động: lọc theo effective_is_read và notification_type nếu type_clean không thuộc ['ALL', 'SYSTEM', 'OTHER'])
SELECT COUNT(*)
FROM (
    SELECT *
    FROM other_notifications
    WHERE account_id = :account_id
      -- AND is_read IS :effective_is_read
      -- AND notification_type = :type_clean
) AS anon_2;

-- [get_notifications_for_account] 5.4: Lấy danh sách job_notifications phân trang / cửa sổ gộp
-- (Trường hợp gộp 2 bảng: LIMIT (:offset + :limit); Trường hợp chỉ 1 bảng: OFFSET :offset LIMIT :limit)
SELECT *
FROM job_notifications
WHERE candidate_id = :candidate_id
  -- AND is_read IS :effective_is_read
ORDER BY created_at DESC
LIMIT :window_or_limit OFFSET :offset;

-- [get_notifications_for_account] 5.5: Lấy danh sách other_notifications phân trang / cửa sổ gộp
-- (Trường hợp gộp 2 bảng: LIMIT (:offset + :limit); Trường hợp chỉ 1 bảng: OFFSET :offset LIMIT :limit)
SELECT *
FROM other_notifications
WHERE account_id = :account_id
  -- AND is_read IS :effective_is_read
  -- AND notification_type = :type_clean
ORDER BY created_at DESC
LIMIT :window_or_limit OFFSET :offset;

-- [get_notifications_for_account] 5.6: Đếm tổng số thông báo chưa đọc (gọi hàm get_unread_count)
-- (Xem các câu truy vấn 6.1, 6.2 và 6.3 bên dưới)


-- =============================================================================
-- HÀM 6: get_unread_count(db, account_id)
-- Mô tả: Lấy số lượng thông báo chưa đọc của tài khoản (other_notifications + job_notifications)
-- =============================================================================

-- [get_unread_count] 6.1: Đếm số thông báo chưa đọc trong other_notifications
SELECT COUNT(notification_id)
FROM other_notifications
WHERE account_id = :account_id
  AND is_read IS FALSE;

-- [get_unread_count] 6.2: Lấy candidate_id theo account_id
SELECT *
FROM candidate_profiles
WHERE account_id = :account_id
LIMIT 1;

-- [get_unread_count] 6.3: Đếm số thông báo việc làm chưa đọc trong job_notifications (nếu có candidate)
SELECT COUNT(notification_id)
FROM job_notifications
WHERE candidate_id = :candidate_id
  AND is_read IS FALSE;


-- =============================================================================
-- HÀM 7: mark_notification_as_read(db, notification_id, account_id, notification_type=None)
-- Mô tả: Đánh dấu một thông báo là đã đọc (hỗ trợ cả OtherNotification và JobNotification)
-- =============================================================================

-- [mark_notification_as_read] 7.1: Kiểm tra thông báo trong other_notifications (db.get)
SELECT *
FROM other_notifications
WHERE notification_id = :notification_id;

-- [mark_notification_as_read] 7.2: Cập nhật đã đọc trên other_notifications (nếu chưa đọc và thuộc account_id)
UPDATE other_notifications
SET is_read = TRUE,
    read_at = :now_utc
WHERE notification_id = :notification_id;

-- [mark_notification_as_read] 7.3: Làm mới other_notifications sau khi commit (db.refresh)
SELECT *
FROM other_notifications
WHERE notification_id = :notification_id;

-- [mark_notification_as_read] 7.4: Lấy candidate_id theo account_id (nếu kiểm tra job_notifications)
SELECT *
FROM candidate_profiles
WHERE account_id = :account_id
LIMIT 1;

-- [mark_notification_as_read] 7.5: Kiểm tra thông báo trong job_notifications (db.get)
SELECT *
FROM job_notifications
WHERE notification_id = :notification_id;

-- [mark_notification_as_read] 7.6: Cập nhật đã đọc trên job_notifications (nếu chưa đọc và thuộc candidate_id)
UPDATE job_notifications
SET is_read = TRUE,
    read_at = :now_utc
WHERE notification_id = :notification_id;

-- [mark_notification_as_read] 7.7: Làm mới job_notifications sau khi commit (db.refresh)
SELECT *
FROM job_notifications
WHERE notification_id = :notification_id;


-- =============================================================================
-- HÀM 8: mark_all_notifications_as_read(db, account_id)
-- Mô tả: Đánh dấu tất cả thông báo chưa đọc của tài khoản là đã đọc
-- =============================================================================

-- [mark_all_notifications_as_read] 8.1: Cập nhật tất cả thông báo chưa đọc trong other_notifications
UPDATE other_notifications
SET is_read = TRUE,
    read_at = :now_utc
WHERE account_id = :account_id
  AND is_read IS FALSE;

-- [mark_all_notifications_as_read] 8.2: Lấy candidate_id theo account_id
SELECT *
FROM candidate_profiles
WHERE account_id = :account_id
LIMIT 1;

-- [mark_all_notifications_as_read] 8.3: Cập nhật tất cả thông báo chưa đọc trong job_notifications (nếu có candidate)
UPDATE job_notifications
SET is_read = TRUE,
    read_at = :now_utc
WHERE candidate_id = :candidate_id
  AND is_read IS FALSE;


-- =============================================================================
-- HÀM 9: delete_notification(db, notification_id, account_id, notification_type=None)
-- Mô tả: Xóa một thông báo nếu thuộc quyền sở hữu của tài khoản
-- =============================================================================

-- [delete_notification] 9.1: Lấy candidate_id theo account_id (khi kiểm tra job_notifications)
SELECT *
FROM candidate_profiles
WHERE account_id = :account_id
LIMIT 1;

-- [delete_notification] 9.2: Kiểm tra job_notifications trước khi xóa (db.get)
SELECT *
FROM job_notifications
WHERE notification_id = :notification_id;

-- [delete_notification] 9.3: Xóa bản ghi trong job_notifications
DELETE FROM job_notifications
WHERE notification_id = :notification_id;

-- [delete_notification] 9.4: Kiểm tra other_notifications trước khi xóa (db.get)
SELECT *
FROM other_notifications
WHERE notification_id = :notification_id;

-- [delete_notification] 9.5: Xóa bản ghi trong other_notifications
DELETE FROM other_notifications
WHERE notification_id = :notification_id;


-- =============================================================================
-- HÀM 10: auto_generate_job_notifications_for_post(db, job_post_id)
-- Mô tả: Tự động quét lịch sử tìm kiếm và gửi job_notifications cho các ứng viên phù hợp khi tin được duyệt
-- =============================================================================

-- [auto_generate_job_notifications_for_post] 10.1: Lấy thông tin bài đăng tuyển dụng (db.get(JobPost, job_post_id))
SELECT *
FROM job_posts
WHERE job_post_id = :job_post_id;

-- [auto_generate_job_notifications_for_post] 10.2: Truy cập thông tin công ty (lazy-load nếu chưa eager-load)
SELECT *
FROM companies
WHERE company_id = :company_id;

-- [auto_generate_job_notifications_for_post] 10.3: Lấy thông tin địa chỉ của bài đăng (nếu job.address_id IS NOT NULL)
SELECT *
FROM addresses
WHERE address_id = :address_id;

-- [auto_generate_job_notifications_for_post] 10.4: Lấy danh sách domain_id gắn với job (lazy-load nếu chưa eager-load)
SELECT *
FROM job_domains
WHERE job_post_id = :job_post_id;

-- [auto_generate_job_notifications_for_post] 10.5: Quét lịch sử tìm kiếm để tìm tối đa 100 candidate_id phù hợp
-- (Biến động theo các điều kiện trong search_conditions: domain_id, city, các từ khóa trong title và position)
SELECT DISTINCT candidate_id
FROM search_history
WHERE (
    domain_id IN (:job_domain_ids)
    OR city ILIKE :city_pattern
    OR keyword ILIKE :kw_pattern
)
LIMIT 100;

-- [auto_generate_job_notifications_for_post] 10.6: Kiểm tra tránh gửi lặp thông báo (chạy trong vòng lặp theo từng cand_id)
SELECT *
FROM job_notifications
WHERE candidate_id = :cand_id
  AND job_post_id = :job_post_id
LIMIT 1;

-- [auto_generate_job_notifications_for_post] 10.7: Tạo thông báo việc làm mới trong job_notifications (chạy trong vòng lặp)
INSERT INTO job_notifications (candidate_id, job_post_id, title, content, is_read)
VALUES (:cand_id, :job_post_id, :title, :content, FALSE);
