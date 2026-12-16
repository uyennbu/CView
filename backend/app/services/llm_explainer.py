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
                fallback = _fallback_cv_evaluation(cv_summary)
                try:
                    score_val = float(data.get("overall_score", fallback["overall_score"]))
                except (TypeError, ValueError):
                    score_val = float(fallback["overall_score"])
                score_val = max(0.0, min(100.0, score_val))

                def _clean_str_list(key: str) -> list[str]:
                    raw_val = data.get(key)
                    if isinstance(raw_val, list):
                        cleaned = [str(item).strip() for item in raw_val if item is not None and str(item).strip()]
                        if cleaned:
                            return cleaned
                    return fallback[key]

                summary_val = str(data.get("ai_summary") or "").strip() or fallback["ai_summary"]
                return {
                    "overall_score": score_val,
                    "strengths": _clean_str_list("strengths"),
                    "weaknesses": _clean_str_list("weaknesses"),
                    "recommendations": _clean_str_list("recommendations"),
                    "ai_summary": summary_val,
                }
        except Exception:
            if attempt < 2:
                time.sleep(1.0 * (attempt + 1))

    return _fallback_cv_evaluation(cv_summary)


def _fallback_job_explanation(job_info: dict[str, Any], cv_summary: dict) -> str:
    matched = job_info.get("direct_matches", [])
    missing = job_info.get("missing_skills", [])
    score = job_info.get("overall_score", 0)
    skill_score = job_info.get("skill_score", 0)
    exp_score = job_info.get("experience_score", 0)
    edu_score = job_info.get("education_score", 0)

    score_reasoning = (
        f"Hồ sơ đạt {score}/100 điểm phù hợp với vị trí {job_info.get('job_title')} tại {job_info.get('company_name')}. "
        f"Mức độ đáp ứng kỹ năng đạt {skill_score}/100, kinh nghiệm đạt {exp_score}/100 và học vấn đạt {edu_score}/100."
    )
    strengths = (
        [f"CV đáp ứng các kỹ năng liên quan: {', '.join(matched[:6])}."]
        if matched
        else [f"Trình độ học vấn ({cv_summary.get('education_label', 'Chưa rõ')}) và nền tảng hồ sơ đáp ứng mức cơ bản."]
    )
    weaknesses = (
        [f"Còn thiếu một số kỹ năng yêu cầu: {', '.join(missing[:6])}."]
        if missing
        else ["Chưa ghi nhận khoảng trống kỹ năng lớn so với mô tả công việc."]
    )
    improvements = (
        [
            f"Bổ sung hoặc làm nổi bật kinh nghiệm thực tế liên quan tới {', '.join(missing[:4])} trong CV.",
            "Lượng hóa kết quả công việc bằng số liệu cụ thể để tăng sức thuyết phục khi ứng tuyển.",
        ]
        if missing
        else [
            "Nhấn mạnh các dự án và thành tích gắn với kỹ năng cốt lõi ở phần đầu CV trước khi ứng tuyển.",
        ]
    )
    return json.dumps(
        {
            "score_reasoning": score_reasoning,
            "strengths": strengths,
            "weaknesses": weaknesses,
            "improvements": improvements,
        },
        ensure_ascii=False,
    )


def generate_job_explanation_with_llm(
    cv_text: str,
    cv_summary: dict,
    job_info: dict[str, Any],
) -> str:
    """Giải thích chi tiết mức độ phù hợp giữa CV và 1 tin tuyển dụng theo chuẩn prompt của CView."""
    client = get_llm_client()
    if not client:
        return _fallback_job_explanation(job_info, cv_summary)

    direct = job_info.get("direct_matches", [])
    missing = job_info.get("missing_skills", [])
    majors = ", ".join(cv_summary.get("education_majors", [])) or "Chưa rõ"
    match_score = job_info.get("overall_score", 0)

    prompt = f"""Bạn là chuyên gia tư vấn tuyển dụng AI của hệ thống CView.
Người dùng đang xem đánh giá độ phù hợp cho vị trí "{job_info.get('job_title')}" tại "{job_info.get('company_name')}" (Điểm phù hợp: {match_score}/100).
Nhiệm vụ của bạn là giải thích lý do đạt mức điểm này và phân tích điểm mạnh, điểm yếu cùng lời khuyên cải thiện bằng ngôn từ tự nhiên, dễ hiểu, chuyên nghiệp.

### DỮ LIỆU ĐẦU VÀO:

1. HỒ SƠ ỨNG VIÊN (CV):
- Trình độ học vấn: {cv_summary.get('education_label', 'Chưa rõ')} (Chuyên ngành: {majors})
- Số năm kinh nghiệm: {cv_summary.get('years_experience', 0)} năm
- Kỹ năng nhận diện: {', '.join(cv_summary.get('skills', [])[:20]) or 'Chưa ghi nhận'}
- Trích đoạn nội dung CV:
{cv_text[:2000]}

2. MÔ TẢ CÔNG VIỆC (JD):
- Vị trí: {job_info.get('job_title')}
- Công ty: {job_info.get('company_name')}
- Yêu cầu kinh nghiệm: {job_info.get('years_required', 0)} năm
- Mô tả công việc: {str(job_info.get('job_description') or '')[:1000]}
- Yêu cầu ứng viên: {str(job_info.get('requirements') or '')[:1000]}

3. KẾT QUẢ ĐÁNH GIÁ TỪ HỆ THỐNG (Chỉ dùng để nắm bản chất, KHÔNG sao chép số liệu thô):
- Điểm phù hợp tổng thể: {match_score}/100
- Điểm thành phần tham khảo: Kỹ năng {job_info.get('skill_score', 0)}/100, Kinh nghiệm {job_info.get('experience_score', 0)}/100, Học vấn {job_info.get('education_score', 0)}/100
- Kỹ năng khớp trực tiếp: {', '.join(direct) if direct else 'Chưa có kỹ năng trùng khớp trực tiếp'}
- Kỹ năng còn thiếu: {', '.join(missing) if missing else 'Không đáng kể'}

### NGUYÊN TẮC DIỄN ĐẠT QUAN TRỌNG (BẮT BUỘC TUÂN THỦ):
1. ĐỐI TƯỢNG ĐỌC LÀ ỨNG VIÊN (NGƯỜI DÙNG CLIENT): Diễn đạt tự nhiên, mạch lạc, mang tính xây dựng cao.
2. TUYỆT ĐỐI KHÔNG TRÍCH DẪN TÊN BIẾN KỸ THUẬT (như exp_project_match, cos_norm, bm25_score, jaccard_skills, kg_soft_coverage, edu_gap, edu_meet...).
3. TUYỆT ĐỐI KHÔNG ĐƯA CHỈ SỐ THẬP PHÂN THÔ (như 0.437, 0.2385...). Hãy diễn giải thành ý nghĩa thực tế (ví dụ: kinh nghiệm dự án tương đồng còn hạn chế, từ khóa kỹ năng chưa bám sát yêu cầu cốt lõi, trình độ học vấn đáp ứng chuẩn...).
4. Điểm số duy nhất được xuất hiện là điểm tổng {match_score}/100 và số năm kinh nghiệm làm việc thực tế.

### ĐỊNH DẠNG ĐẦU RA:
Trả về DUY NHẤT một chuỗi JSON hợp lệ (không bọc markdown) theo mẫu:
{{
  "score_reasoning": "Giải thích rõ ràng trong 2-3 câu vì sao hồ sơ đạt mức điểm {match_score}/100, nêu bật sự phù hợp về kinh nghiệm, học vấn và kỹ năng một cách tự nhiên.",
  "strengths": ["Điểm mạnh cụ thể 1 của ứng viên với vị trí này", "Điểm mạnh 2", "Điểm mạnh 3"],
  "weaknesses": ["Điểm yếu hoặc kỹ năng còn thiếu 1 so với yêu cầu", "Điểm yếu 2"],
  "improvements": ["Hành động cụ thể 1 để tối ưu CV hoặc bổ sung kỹ năng cho vị trí này", "Đề xuất 2", "Đề xuất 3"]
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
            if isinstance(data, dict) and ("score_reasoning" in data or "score_reason" in data or "strengths" in data):
                return json.dumps(
                    {
                        "score_reasoning": str(data.get("score_reasoning") or data.get("score_reason") or ""),
                        "strengths": [str(x) for x in (data.get("strengths") or []) if x],
                        "weaknesses": [str(x) for x in (data.get("weaknesses") or []) if x],
                        "improvements": [str(x) for x in (data.get("improvements") or data.get("advice") or []) if x],
                    },
                    ensure_ascii=False,
                )
        except Exception:
            if attempt < 2:
                time.sleep(1.5 * (attempt + 1))

    return _fallback_job_explanation(job_info, cv_summary)
