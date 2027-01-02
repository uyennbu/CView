-- Rollback 011: Xóa bảng lưu mã OTP xác thực email đăng ký
DROP TABLE IF EXISTS public.email_verification_codes;
