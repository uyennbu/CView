"""Email delivery service for candidate job alert notifications."""

from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr
import html
import logging
import smtplib

from app.core.config import settings

logger = logging.getLogger(__name__)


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
    if not settings.SMTP_HOST or not settings.SMTP_FROM_EMAIL:
        logger.info(
            "Bỏ qua gửi email tới %s vì chưa cấu hình SMTP_HOST.",
            to_email,
        )
        return False

    safe_name = html.escape(candidate_name or "Bạn")
    safe_title = html.escape(job_title)
    safe_company = html.escape(company_name or "Nhà tuyển dụng")
    safe_city = html.escape(city or "Toàn quốc")
    safe_salary = html.escape(salary_text or "Thỏa thuận")
    safe_reasons = html.escape(match_reasons or "Phù hợp với hồ sơ và lịch sử quan tâm của bạn.")
    safe_job_url = html.escape(job_url, quote=True)
    safe_settings_url = html.escape(settings_url, quote=True)

    subject = f"[CView] Việc làm mới phù hợp: {job_title} - {company_name}"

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

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = formataddr((settings.SMTP_FROM_NAME, settings.SMTP_FROM_EMAIL))
    msg["To"] = to_email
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
        logger.warning("Không thể gửi email thông báo tới %s: %s", to_email, exc)
        return False
