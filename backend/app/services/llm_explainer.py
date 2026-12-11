"""DeepSeek LLM integration for CV overall evaluation and per-job explanation."""

import json
import re
import threading
import time
from typing import Any, Optional

from app.core.config import settings

_llm_client = None
_llm_initialized = False
_llm_lock = threading.Lock()


def get_llm_client():
    """Khởi tạo thread-safe singleton DeepSeek OpenAI client với Double-Checked Locking."""
    global _llm_client, _llm_initialized
    if _llm_initialized:
        return _llm_client
    with _llm_lock:
        if _llm_initialized:
            return _llm_client
        api_key = (settings.DEEPSEEK_API_KEY or "").strip()
        if not api_key:
            _llm_client = None
            _llm_initialized = True
            return None
        try:
            from openai import OpenAI

            _llm_client = OpenAI(api_key=api_key, base_url=settings.DEEPSEEK_BASE_URL)
        except Exception:
            _llm_client = None
        _llm_initialized = True
        return _llm_client


def _safe_parse_json(content: str) -> Optional[dict]:
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", content.strip(), flags=re.I)
    try:
        return json.loads(cleaned)
    except Exception:
        m = re.search(r"\{.*\}", cleaned, flags=re.S)
        if m:
            try:
                return json.loads(m.group(0))
            except Exception:
                return None
    return None


def _fallback_cv_evaluation(cv_summary: dict) -> dict:
    skills = cv_summary.get("skills", [])
    skills_preview = ", ".join(skills[:6]) if skills else "Đang cập nhật"
    return {
        "overall_score": float(cv_summary.get("overall_score", 70.0)),
        "strengths": [
            f"Nền tảng kỹ năng ghi nhận: {skills_preview}.",
            f"Trình độ học vấn: {cv_summary.get('education_label', 'Chưa rõ')}.",
            f"Kinh nghiệm làm việc ước tính: {cv_summary.get('years_experience', 0.0)} năm.",
        ],
        "weaknesses": [
            "Có thể bổ sung thêm số liệu định lượng (KPI, % cải thiện hiệu năng/doanh thu) trong phần kinh nghiệm.",
            "Làm nổi bật các kỹ năng trọng tâm theo mô tả công việc mục tiêu.",
        ],
        "recommendations": [
            "Chuẩn hóa bố cục CV theo chuẩn ATS và ưu tiên từ khóa kỹ năng ở phần đầu.",
            "Bổ sung liên kết GitHub/Portfolio hoặc chứng chỉ chuyên môn liên quan.",
        ],
        "ai_summary": "Hồ sơ có nền tảng phù hợp với các vị trí mục tiêu; hoàn thiện thêm kỹ năng còn thiếu sẽ tăng tỷ lệ trúng tuyển.",
    }


def generate_cv_evaluation_with_llm(
    cv_text: str,
    cv_summary: dict,
    top_jobs: list[dict],
) -> dict:
    """Gọi DeepSeek LLM để đánh giá tổng quan CV; tự fallback nếu chưa có API key."""
    client = get_llm_client()
    if not client:
        return _fallback_cv_evaluation(cv_summary)

    jobs_summary = "\n".join(
        f"{idx}. {j.get('job_title')} ({j.get('company_name')}) - Điểm fit: {j.get('overall_score')}/100"
        for idx, j in enumerate(top_jobs[:3], 1)
    )
    prompt = f"""Bạn là chuyên gia tư vấn tuyển dụng và đánh giá CV của nền tảng CView.
### THÔNG TIN CV ỨNG VIÊN
- Học vấn: {cv_summary.get('education_label')} (Ngành: {', '.join(cv_summary.get('education_majors', [])) or 'Chưa rõ'})
- Kinh nghiệm: {cv_summary.get('years_experience')} năm
- Kỹ năng nhận diện: {', '.join(cv_summary.get('skills', []))}
- Trích đoạn CV:
{cv_text[:2500]}

### KẾT QUẢ SO KHỚP TOP VIỆC LÀM
- Điểm fit trung bình: {cv_summary.get('overall_score')}/100
{jobs_summary}

Trả về DUY NHẤT JSON hợp lệ không bọc markdown:
{{
  "overall_score": {cv_summary.get('overall_score', 70.0)},
  "strengths": ["điểm mạnh 1", "điểm mạnh 2", "điểm mạnh 3"],
  "weaknesses": ["điểm yếu 1", "điểm yếu 2", "điểm yếu 3"],
  "recommendations": ["đề xuất 1", "đề xuất 2", "đề xuất 3"],
  "ai_summary": "Nhận xét tổng quan 2-3 câu ngắn gọn."
}}"""

    for attempt in range(3):
        try:
            resp = client.chat.completions.create(
                model=settings.DEEPSEEK_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                response_format={"type": "json_object"},
                timeout=20.0,
            )
            data = _safe_parse_json(resp.choices[0].message.content or "")
            if isinstance(data, dict) and "strengths" in data:
                return data
        except Exception:
            if attempt < 2:
                time.sleep(1.0 * (attempt + 1))

    return _fallback_cv_evaluation(cv_summary)


def _fallback_job_explanation(job_info: dict[str, Any], cv_summary: dict) -> str:
    matched = job_info.get("direct_matches", [])
    missing = job_info.get("missing_skills", [])
    parts = [
        f"Độ phù hợp tổng thể đạt {job_info.get('overall_score', 0)}/100 "
        f"(Kỹ năng: {job_info.get('skill_score', 0)}/100, "
        f"Kinh nghiệm: {job_info.get('experience_score', 0)}/100, "
        f"Học vấn: {job_info.get('education_score', 0)}/100)."
    ]
    if matched:
        parts.append(f"Điểm mạnh: CV đã đáp ứng các kỹ năng {', '.join(matched[:6])}.")
    if missing:
        parts.append(
            f"Cần bổ sung thêm: {', '.join(missing[:6])} để tăng khả năng cạnh tranh cho vị trí {job_info.get('job_title')}."
        )
    else:
        parts.append("Kỹ năng hiện tại đã bao phủ tốt các yêu cầu cốt lõi của vị trí này.")
    return " ".join(parts)


def generate_job_explanation_with_llm(
    cv_text: str,
    cv_summary: dict,
    job_info: dict[str, Any],
) -> str:
    """Giải thích chi tiết mức độ phù hợp giữa CV và 1 tin tuyển dụng cụ thể."""
    client = get_llm_client()
    if not client:
        return _fallback_job_explanation(job_info, cv_summary)

    prompt = f"""Bạn là chuyên gia tư vấn tuyển dụng của CView. Hãy giải thích ngắn gọn (3-5 câu tiếng Việt) vì sao ứng viên đạt mức độ phù hợp {job_info.get('overall_score')}/100 với vị trí "{job_info.get('job_title')}" tại "{job_info.get('company_name')}".
- Kỹ năng CV: {', '.join(cv_summary.get('skills', [])[:15])}
- Kỹ năng khớp: {', '.join(job_info.get('direct_matches', []))}
- Kỹ năng còn thiếu: {', '.join(job_info.get('missing_skills', []))}
- Kinh nghiệm CV: {cv_summary.get('years_experience')} năm | Yêu cầu Job: {job_info.get('years_required', 0)} năm
- Điểm thành phần: Kỹ năng {job_info.get('skill_score')}/100, Kinh nghiệm {job_info.get('experience_score')}/100, Học vấn {job_info.get('education_score')}/100.
Đưa ra nhận xét khách quan và 1-2 gợi ý cải thiện cụ thể."""

    for attempt in range(2):
        try:
            resp = client.chat.completions.create(
                model=settings.DEEPSEEK_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                timeout=20.0,
            )
            content = (resp.choices[0].message.content or "").strip()
            if content:
                return content
        except Exception:
            if attempt == 0:
                time.sleep(1.0)

    return _fallback_job_explanation(job_info, cv_summary)
