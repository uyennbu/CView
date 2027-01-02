-- =============================================================================
-- File: notification_service_final.sql
-- Mô tả: Phiên bản chuẩn nhất (tối ưu gộp query + bỏ vòng lặp + giữ đầy đủ CRUD)
--        Kết hợp từ notification_service.sql và notification_service_2_opt.sql
-- Hệ quản trị CSDL: PostgreSQL
-- Lưu ý schema: Cần Unique Index/Constraint trên job_notifications(candidate_id, job_post_id)
-- =============================================================================


-- =============================================================================
-- HÀM 1: create_other_notification(db, account_id, notification_type, title, message)
-- =============================================================================
INSERT INTO other_notifications (account_id, notification_type, title, message, is_read)
VALUES (:account_id, :notification_type, :title, :message, FALSE)
RETURNING notification_id;


-- =============================================================================
-- HÀM 2: create_job_notification(db, candidate_id, job_post_id, title, content)
-- =============================================================================
INSERT INTO job_notifications (candidate_id, job_post_id, title, content, is_read)
VALUES (:candidate_id, :job_post_id, :title, :content, FALSE)
ON CONFLICT (candidate_id, job_post_id) DO NOTHING
RETURNING notification_id;


-- =============================================================================
-- HÀM 3: get_notifications_for_account(db, account_id, page=1, limit=20, is_read=None, notification_type=None)
-- =============================================================================
SELECT notification_id, title, content, is_read, read_at, created_at, job_post_id,
       COUNT(*) OVER() AS total_count
FROM job_notifications jn
JOIN candidate_profiles cp ON cp.candidate_id = jn.candidate_id
WHERE cp.account_id = :account_id
  -- AND jn.is_read IS :effective_is_read
ORDER BY jn.created_at DESC
LIMIT :window_or_limit OFFSET :offset;

SELECT notification_id, notification_type, title, message, is_read, read_at, created_at,
       COUNT(*) OVER() AS total_count
FROM other_notifications
WHERE account_id = :account_id
  -- AND is_read IS :effective_is_read
  -- AND notification_type = :type_clean
ORDER BY created_at DESC
LIMIT :window_or_limit OFFSET :offset;


-- =============================================================================
-- HÀM 4: get_unread_count(db, account_id)
-- Mô tả: Gộp 3 câu SELECT thành 1 câu lệnh duy nhất
-- =============================================================================
SELECT
    (
        SELECT COUNT(*)
        FROM other_notifications o
        WHERE o.account_id = :account_id
          AND o.is_read IS FALSE
    ) + (
        SELECT COUNT(*)
        FROM job_notifications j
        JOIN candidate_profiles cp ON cp.candidate_id = j.candidate_id
        WHERE cp.account_id = :account_id
          AND j.is_read IS FALSE
    ) AS total_unread;


-- =============================================================================
-- HÀM 5: mark_notification_as_read(db, notification_id, account_id, notification_type)
-- Mô tả: Cập nhật đã đọc 1 bước (bỏ SELECT trước & db.refresh sau)
-- =============================================================================
UPDATE other_notifications
SET is_read = TRUE, read_at = NOW()
WHERE notification_id = :notification_id
  AND account_id = :account_id
  AND is_read = FALSE
RETURNING notification_id, is_read, read_at;

UPDATE job_notifications jn
SET is_read = TRUE, read_at = NOW()
FROM candidate_profiles cp
WHERE jn.notification_id = :notification_id
  AND jn.candidate_id = cp.candidate_id
  AND cp.account_id = :account_id
  AND jn.is_read = FALSE
RETURNING jn.notification_id, jn.is_read, jn.read_at;


-- =============================================================================
-- HÀM 6: mark_all_notifications_as_read(db, account_id)
-- =============================================================================
UPDATE other_notifications
SET is_read = TRUE, read_at = NOW()
WHERE account_id = :account_id
  AND is_read IS FALSE;

UPDATE job_notifications jn
SET is_read = TRUE, read_at = NOW()
FROM candidate_profiles cp
WHERE jn.candidate_id = cp.candidate_id
  AND cp.account_id = :account_id
  AND jn.is_read IS FALSE;


-- =============================================================================
-- HÀM 7: delete_notification(db, notification_id, account_id, notification_type)
-- =============================================================================
DELETE FROM job_notifications jn
USING candidate_profiles cp
WHERE jn.notification_id = :notification_id
  AND jn.candidate_id = cp.candidate_id
  AND cp.account_id = :account_id
RETURNING jn.notification_id;

DELETE FROM other_notifications
WHERE notification_id = :notification_id
  AND account_id = :account_id
RETURNING notification_id;


-- =============================================================================
-- HÀM 8: auto_generate_job_notifications_for_post(db, job_post_id)
-- Mô tả: Gộp vòng lặp kiểm tra trùng + INSERT thành 1 câu lệnh duy nhất
-- =============================================================================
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
