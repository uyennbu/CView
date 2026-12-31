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


def _fallback_cv_evaluation(cv_summary: dict, top_jobs: list[dict] | None = None) -> dict:
    skills = cv_summary.get("skills", [])
    skills_preview = ", ".join(skills[:6]) if skills else "Đang cập nhật"
    applied_filters = cv_summary.get("applied_filters") or {}
    jobs_scanned = int(cv_summary.get("total_jobs_scanned") or 0)
    filter_desc = ", ".join(f"{k}: {v}" for k, v in applied_filters.items())

    top_domains: list[str] = []
    if top_jobs:
        for d in top_jobs[0].get("domains") or []:
            if d not in top_domains:
                top_domains.append(d)

    if jobs_scanned == 0:
        ai_summary = (
            f"Hiện chưa có tin tuyển dụng nào khớp với bộ lọc đã chọn ({filter_desc}) để đối chiếu điểm số; "
            "dưới đây là đánh giá tổng quan về nội dung, kỹ năng và đề xuất hoàn thiện CV theo hướng mục tiêu của bạn."
            if applied_filters
            else "Hiện chưa có tin tuyển dụng nào phù hợp để đối chiếu điểm số; dưới đây là đánh giá tổng quan về nội dung và kỹ năng trên CV của bạn."
        )
    elif applied_filters:
        ai_summary = (
            f"CV đã được đối chiếu với {jobs_scanned} việc làm theo bộ lọc ({filter_desc}). "
            "Hãy xem chi tiết điểm mạnh, điểm yếu và các kỹ năng cần bổ sung bên dưới để tăng mức độ phù hợp với tiêu chí đã chọn."
        )
    else:
        domain_note = (
            f" Nhóm ngành có mức độ phù hợp cao nhất là {', '.join(top_domains)} (điểm fit cao nhất: {top_jobs[0].get('overall_score')}/100)."
            if top_jobs and top_domains
            else ""
        )
        ai_summary = (
            f"Hồ sơ có nền tảng phù hợp với các vị trí mục tiêu.{domain_note} "
            "Hoàn thiện thêm kỹ năng còn thiếu sẽ tăng tỷ lệ trúng tuyển."
        )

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
        "ai_summary": ai_summary,
    }


def generate_cv_evaluation_with_llm(
    cv_text: str,
    cv_summary: dict,
    top_jobs: list[dict],
) -> dict:
    """Gọi DeepSeek LLM để đánh giá tổng quan CV; tự fallback nếu chưa có API key."""
    applied_filters = cv_summary.get("applied_filters") or {}
    has_filters = bool(applied_filters)
    jobs_scanned = int(cv_summary.get("total_jobs_scanned") or len(top_jobs) or 0)
    client = get_llm_client()
    if not client:
        return _fallback_cv_evaluation(cv_summary, top_jobs)

    filter_lines = (
        "\n".join(f"- {k}: {v}" for k, v in applied_filters.items())
        if has_filters
        else "- Không áp dụng bộ lọc (đối chiếu với toàn bộ việc làm đang mở trên hệ thống)."
    )

    if jobs_scanned == 0 or not top_jobs:
        matching_section = (
            "### KẾT QUẢ ĐỐI CHIẾU VIỆC LÀM\n"
            "- Số lượng việc làm được phân tích theo bộ lọc: 0 việc làm (danh sách rỗng).\n"
            "- LƯU Ý: KHÔNG nhận xét về điểm số phù hợp hay điểm fit với việc làm."
        )
    else:
        jobs_summary = "\n".join(
            f"{idx}. {j.get('job_title')} ({j.get('company_name')}) — Nhóm ngành: {', '.join(j.get('domains') or ['Chưa phân loại'])} — Điểm fit: {j.get('overall_score')}/100"
            for idx, j in enumerate(top_jobs[:3], 1)
        )
        matching_section = (
            "### KẾT QUẢ SO KHỚP TOP VIỆC LÀM\n"
            f"- Số lượng việc làm đã phân tích theo bộ lọc: {jobs_scanned} việc làm\n"
            f"- Điểm fit trung bình: {cv_summary.get('overall_score')}/100\n"
            f"{jobs_summary}"
        )

    if not has_filters:
        instruction_section = (
            "### YÊU CẦU PHÂN TÍCH (KHÔNG ÁP DỤNG BỘ LỌC)\n"
            "- Nhận xét tổng quan chung về thế mạnh, kinh nghiệm, học vấn và bố cục CV.\n"
            "- Gợi ý các nhóm ngành nghề phù hợp với nội dung CV hiện tại.\n"
            "- Nêu rõ nhóm ngành của các công việc có điểm fit cao nhất trong kết quả so khớp kèm mức điểm của chúng."
        )
    else:
        instruction_section = (
            "### YÊU CẦU PHÂN TÍCH (CÓ ÁP DỤNG BỘ LỌC)\n"
            "- Đánh giá trực tiếp mức độ phù hợp của CV với bộ lọc/nhóm ngành mà ứng viên đã chọn.\n"
            "- Nếu CV hiện tại mạnh về một lĩnh vực khác với lĩnh vực đã chọn trong bộ lọc (ví dụ CV thiên về Marketing nhưng chọn lọc CNTT/AI), "
            "phải chỉ rõ trong `ai_summary` rằng CV mạnh về lĩnh vực gốc nào và chưa phù hợp với lĩnh vực đã chọn ra sao.\n"
            "- Mục `strengths` và `weaknesses` phải gắn chặt với yêu cầu thực tế của nhóm ngành/tiêu chí trong bộ lọc đã chọn.\n"
            "- Mục `recommendations` cần kết hợp cả 2 hướng: (1) gợi ý phát huy theo lĩnh vực thế mạnh sẵn có trên CV nếu phù hợp, và (2) chỉ rõ ứng viên cần học/bổ sung thêm những kỹ năng, kiến thức, dự án nào nếu muốn theo đuổi nhóm ngành đã chọn trong bộ lọc."
        )

    prompt = f"""Bạn là chuyên gia tư vấn tuyển dụng và đánh giá CV của nền tảng CView.
### THÔNG TIN CV ỨNG VIÊN
- Học vấn: {cv_summary.get('education_label')} (Ngành: {', '.join(cv_summary.get('education_majors', [])) or 'Chưa rõ'})
- Kinh nghiệm: {cv_summary.get('years_experience')} năm
- Kỹ năng nhận diện: {', '.join(cv_summary.get('skills', []))}
- Trích đoạn CV:
{cv_text[:2500]}

### BỘ LỌC ỨNG VIÊN ĐÃ ÁP DỤNG
{filter_lines}

{matching_section}

{instruction_section}

Trả về DUY NHẤT JSON hợp lệ không bọc markdown:
{{
  "overall_score": {0.0 if jobs_scanned == 0 else cv_summary.get('overall_score', 70.0)},
  "strengths": ["điểm mạnh 1", "điểm mạnh 2", "điểm mạnh 3"],
  "weaknesses": ["điểm yếu 1", "điểm yếu 2", "điểm yếu 3"],
  "recommendations": ["đề xuất 1", "đề xuất 2", "đề xuất 3"],
  "ai_summary": "Nhận xét tổng quan 2-4 câu ngắn gọn, đúng trọng tâm."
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
                fallback = _fallback_cv_evaluation(cv_summary, top_jobs)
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
