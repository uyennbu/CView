"""Email delivery service for candidate job alerts and password recovery."""

from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr, formatdate, make_msgid
import html
import logging
import smtplib

from app.core.config import settings

logger = logging.getLogger(__name__)


def _send_smtp_email(*, to_email: str, subject: str, text_body: str, html_body: str) -> bool:
    """Gửi email qua SMTP cấu hình trong settings; bỏ qua an toàn nếu chưa cấu hình SMTP_HOST."""
    if not settings.SMTP_HOST or not settings.SMTP_FROM_EMAIL:
        logger.info("Bỏ qua gửi email tới %s vì chưa cấu hình SMTP_HOST.", to_email)
        return False

    from_domain = settings.SMTP_FROM_EMAIL.split("@")[-1] if "@" in settings.SMTP_FROM_EMAIL else "cview.vn"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = formataddr((settings.SMTP_FROM_NAME, settings.SMTP_FROM_EMAIL))
    msg["To"] = to_email
    msg["Reply-To"] = settings.SMTP_FROM_EMAIL
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain=from_domain)
    msg.attach(MIMEText(text_body, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
            if settings.SMTP_USE_TLS:
                server.starttls()
            if settings.SMTP_USER and settings.SMTP_PASSWORD:
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.sendmail(settings.SMTP_FROM_EMAIL, [to_email], msg.as_string())
        return True
    except Exception as exc:
        logger.warning("Không thể gửi email tới %s: %s", to_email, exc)
        return False


def send_job_recommendation_email(
    *,
    to_email: str,
    candidate_name: str,
    job_title: str,
    company_name: str,
    city: str | None,
    salary_text: str,
    match_reasons: str,
    job_url: str,
    settings_url: str,
) -> bool:
    """Gửi email thông báo việc làm mới phù hợp cho ứng viên qua SMTP."""
    safe_name = html.escape(candidate_name or "Bạn")
    safe_title = html.escape(job_title)
    safe_company = html.escape(company_name or "Nhà tuyển dụng")
    safe_city = html.escape(city or "Toàn quốc")
    safe_salary = html.escape(salary_text or "Thỏa thuận")
    safe_reasons = html.escape(match_reasons or "Phù hợp với hồ sơ và lịch sử quan tâm của bạn.")
    safe_job_url = html.escape(job_url, quote=True)
    safe_settings_url = html.escape(settings_url, quote=True)

    subject = f"CView: Việc làm mới phù hợp - {job_title} ({company_name})"

    text_body = (
        f"Xin chào {candidate_name or 'bạn'},\n\n"
        f"Hệ thống CView vừa tìm thấy một cơ hội việc làm mới phù hợp với bạn:\n"
        f"- Vị trí: {job_title}\n"
        f"- Công ty: {company_name}\n"
        f"- Địa điểm: {city or 'Toàn quốc'}\n"
        f"- Mức lương: {salary_text}\n"
        f"- Lý do gợi ý: {match_reasons}\n\n"
        f"Xem chi tiết và ứng tuyển tại: {job_url}\n\n"
        f"Nếu bạn muốn tắt email thông báo việc làm, hãy cập nhật tại: {settings_url}\n"
    )

    html_body = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; color: #1A241E; line-height: 1.6;">
      <div style="background-color: #1C4D2D; color: #ffffff; padding: 20px 24px; border-radius: 12px 12px 0 0;">
        <h2 style="margin: 0; font-size: 18px;">CView · Gợi ý việc làm mới phù hợp</h2>
      </div>
      <div style="border: 1px solid #E5E7EB; border-top: none; padding: 24px; border-radius: 0 0 12px 12px; background-color: #ffffff;">
        <p style="margin-top: 0;">Xin chào <strong>{safe_name}</strong>,</p>
        <p>Hệ thống vừa duyệt một tin tuyển dụng mới phù hợp với hồ sơ và lịch sử quan tâm của bạn:</p>
        <div style="background-color: #F4FAF6; border: 1px solid #D1E7D8; border-radius: 10px; padding: 16px; margin: 16px 0;">
          <div style="font-size: 16px; font-weight: bold; color: #1C4D2D;">{safe_title}</div>
          <div style="font-size: 14px; font-weight: 600; margin-top: 4px;">{safe_company}</div>
          <div style="font-size: 13px; color: #4B5563; margin-top: 8px;">
            Địa điểm: <strong>{safe_city}</strong> &nbsp;|&nbsp; Mức lương: <strong>{safe_salary}</strong>
          </div>
          <div style="font-size: 13px; color: #1C4D2D; margin-top: 8px;">
            <strong>Lý do phù hợp:</strong> {safe_reasons}
          </div>
        </div>
        <p style="text-align: center; margin: 24px 0;">
          <a href="{safe_job_url}" style="display: inline-block; background-color: #1C4D2D; color: #ffffff; text-decoration: none; padding: 12px 24px; border-radius: 999px; font-weight: bold; font-size: 14px;">
            Xem chi tiết công việc
          </a>
        </p>
        <hr style="border: none; border-top: 1px solid #E5E7EB; margin: 20px 0;" />
        <p style="font-size: 12px; color: #6B7280; margin-bottom: 0;">
          Bạn nhận được email này vì đã bật thông báo việc làm phù hợp trên CView.
          Bạn có thể bật/tắt tính năng này bất kỳ lúc nào trong phần
          <a href="{safe_settings_url}" style="color: #1C4D2D;">Cài đặt tài khoản</a>.
        </p>
      </div>
    </div>
    """

    return _send_smtp_email(
        to_email=to_email,
        subject=subject,
        text_body=text_body,
        html_body=html_body,
    )


def send_email_verification_code(
    *,
    to_email: str,
    code: str,
) -> bool:
    """Gửi email chứa mã OTP 6 chữ số xác thực đăng ký tài khoản (hiệu lực 10 phút)."""
    safe_code = html.escape(code)
    subject = "CView: Mã xác thực email đăng ký tài khoản"

    text_body = (
        "Xin chào,\n\n"
        f"Mã xác thực email đăng ký tài khoản CView của bạn là: {code}\n"
        "Mã có hiệu lực trong vòng 10 phút.\n\n"
        "Nếu bạn không thực hiện đăng ký tài khoản trên CView, vui lòng bỏ qua email này.\n"
    )

    html_body = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; color: #1A241E; line-height: 1.6;">
      <div style="background-color: #1C4D2D; color: #ffffff; padding: 20px 24px; border-radius: 12px 12px 0 0;">
        <h2 style="margin: 0; font-size: 18px;">CView · Xác thực email đăng ký</h2>
      </div>
      <div style="border: 1px solid #E5E7EB; border-top: none; padding: 24px; border-radius: 0 0 12px 12px; background-color: #ffffff;">
        <p style="margin-top: 0;">Xin chào,</p>
        <p>Sử dụng mã xác thực dưới đây để hoàn tất đăng ký tài khoản CView (hiệu lực <strong>10 phút</strong>):</p>
        <div style="text-align: center; margin: 24px 0;">
          <span style="display: inline-block; background-color: #F3F8F4; border: 1px solid #1C4D2D; color: #1C4D2D; font-size: 28px; font-weight: bold; letter-spacing: 6px; padding: 12px 24px; border-radius: 12px;">
            {safe_code}
          </span>
        </div>
        <p style="font-size: 12px; color: #6B7280;">
          Không chia sẻ mã này cho bất kỳ ai. Nếu bạn không yêu cầu đăng ký, hãy bỏ qua email này.
        </p>
      </div>
    </div>
    """

    return _send_smtp_email(
        to_email=to_email,
        subject=subject,
        text_body=text_body,
        html_body=html_body,
    )


def send_password_reset_email(
    *,
    to_email: str,
    username: str,
    reset_url: str,
) -> bool:
    """Gửi email chứa liên kết đặt lại mật khẩu (hiệu lực 15 phút)."""
    safe_user = html.escape(username or "bạn")
    safe_reset_url = html.escape(reset_url, quote=True)
    subject = "CView: Yêu cầu đặt lại mật khẩu tài khoản"

    text_body = (
        f"Xin chào {username or 'bạn'},\n\n"
        f"Chúng tôi nhận được yêu cầu đặt lại mật khẩu cho tài khoản CView của bạn.\n"
        f"Vui lòng truy cập liên kết dưới đây trong vòng 15 phút để tạo mật khẩu mới:\n"
        f"{reset_url}\n\n"
        f"Nếu bạn không yêu cầu khôi phục mật khẩu, vui lòng bỏ qua email này.\n"
    )

    html_body = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; color: #1A241E; line-height: 1.6;">
      <div style="background-color: #1C4D2D; color: #ffffff; padding: 20px 24px; border-radius: 12px 12px 0 0;">
        <h2 style="margin: 0; font-size: 18px;">CView · Khôi phục mật khẩu</h2>
      </div>
      <div style="border: 1px solid #E5E7EB; border-top: none; padding: 24px; border-radius: 0 0 12px 12px; background-color: #ffffff;">
        <p style="margin-top: 0;">Xin chào <strong>{safe_user}</strong>,</p>
        <p>Chúng tôi nhận được yêu cầu đặt lại mật khẩu cho tài khoản CView của bạn.</p>
        <p>Nhấn vào nút bên dưới để đặt mật khẩu mới (liên kết có hiệu lực trong <strong>15 phút</strong>):</p>
        <p style="text-align: center; margin: 24px 0;">
          <a href="{safe_reset_url}" style="display: inline-block; background-color: #1C4D2D; color: #ffffff; text-decoration: none; padding: 12px 24px; border-radius: 999px; font-weight: bold; font-size: 14px;">
            Đặt lại mật khẩu
          </a>
        </p>
        <p style="font-size: 12px; color: #6B7280;">
          Nếu bạn không thực hiện yêu cầu này, hãy bỏ qua email — mật khẩu hiện tại của bạn vẫn an toàn.
        </p>
      </div>
    </div>
    """

    return _send_smtp_email(
        to_email=to_email,
        subject=subject,
        text_body=text_body,
        html_body=html_body,
    )


def send_email_verification_code(
    *,
    to_email: str,
    code: str,
) -> bool:
    """Gửi email chứa mã OTP 6 chữ số xác thực đăng ký tài khoản (hiệu lực 10 phút)."""
    safe_code = html.escape(code)
    subject = "CView: Mã xác thực email đăng ký tài khoản"

    text_body = (
        "Xin chào,\n\n"
        f"Mã xác thực email đăng ký tài khoản CView của bạn là: {code}\n"
        "Mã có hiệu lực trong vòng 10 phút.\n\n"
        "Nếu bạn không thực hiện đăng ký tài khoản trên CView, vui lòng bỏ qua email này.\n"
    )

    html_body = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; color: #1A241E; line-height: 1.6;">
      <div style="background-color: #1C4D2D; color: #ffffff; padding: 20px 24px; border-radius: 12px 12px 0 0;">
        <h2 style="margin: 0; font-size: 18px;">CView · Xác thực email đăng ký</h2>
      </div>
      <div style="border: 1px solid #E5E7EB; border-top: none; padding: 24px; border-radius: 0 0 12px 12px; background-color: #ffffff;">
        <p style="margin-top: 0;">Xin chào,</p>
        <p>Sử dụng mã xác thực dưới đây để hoàn tất đăng ký tài khoản CView (hiệu lực <strong>10 phút</strong>):</p>
        <div style="text-align: center; margin: 24px 0;">
          <span style="display: inline-block; background-color: #F3F8F4; border: 1px solid #1C4D2D; color: #1C4D2D; font-size: 28px; font-weight: bold; letter-spacing: 6px; padding: 12px 24px; border-radius: 12px;">
            {safe_code}
          </span>
        </div>
        <p style="font-size: 12px; color: #6B7280;">
          Không chia sẻ mã này cho bất kỳ ai. Nếu bạn không yêu cầu đăng ký, hãy bỏ qua email này.
        </p>
      </div>
    </div>
    """

    return _send_smtp_email(
        to_email=to_email,
        subject=subject,
        text_body=text_body,
        html_body=html_body,
    )
