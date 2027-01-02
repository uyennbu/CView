-- =============================================================================
-- File: auth_service_v2.sql
-- Mô tả: Các câu truy vấn đã cập nhật/refactor từ auth_service.sql (khớp với test_all_services-v2.py)
-- Hệ quản trị CSDL: PostgreSQL
-- =============================================================================

-- [register_candidate_account] 3.1 / [authenticate_and_login] 5.1 (REFACTOR: UNION ALL)
SELECT account_id, username, email, password_hash, phone_number, status, last_login_at
FROM accounts
WHERE username = :username
UNION ALL
SELECT account_id, username, email, password_hash, phone_number, status, last_login_at
FROM accounts
WHERE email = :email_lower
  AND username <> :username
LIMIT 1;

-- [get_current_account_info] 8.x (REFACTOR: VIEW v_account_auth_context)
SELECT account_id, username, email, phone_number, status, roles,
       candidate_id, candidate_full_name, recruiter_id, company_id, recruiter_full_name
FROM v_account_auth_context
WHERE account_id = :account_uuid;
