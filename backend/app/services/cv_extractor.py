"""ATS-compliant CV section segmentation and bilingual (EN/VI) entity extraction."""

import re
from typing import Optional

from app.services.cv_detail_extractor import (
    DATE_RANGE_RE,
    extract_certificates_with_scores,
    extract_education_details,
    extract_experience_details,
    parse_date_token,
)
from app.services.cv_patterns import (
    ATS_SECTION_PATTERNS,
    EDU_LABELS,
    GENERIC_NOISE_TOKENS,
    SKILL_SYNONYMS,
)


def split_ats_sections(cv_text: str) -> dict[str, str]:
    """
    Tách CV chuẩn ATS thành các phân vùng chuẩn hóa (tiếng Anh & tiếng Việt)
    dựa trên tiêu đề mục đứng đầu dòng.
    """
    sections: dict[str, list[str]] = {"header": []}
    current_section = "header"

    for raw_line in cv_text.splitlines():
        clean_line = re.sub(r"^[•\-\*▪●►\s]+", "", raw_line).strip()
        clean_header = re.sub(r"[\s_\-=]+$", "", clean_line).strip()

        matched_section: Optional[str] = None
        if clean_header and len(clean_header) <= 60:
            for sec_name, pattern in ATS_SECTION_PATTERNS:
                if pattern.match(clean_header):
                    matched_section = sec_name
                    break

        if matched_section:
            current_section = matched_section
            sections.setdefault(current_section, [])
        else:
            sections.setdefault(current_section, []).append(raw_line)

    return {k: "\n".join(v).strip() for k, v in sections.items() if "\n".join(v).strip()}


def _parse_edu_level_from_str(text: str) -> int:
    if not isinstance(text, str) or not text.strip():
        return 0
    t = text.lower()
    if re.search(r"(?<!\w)(?:ph\.?d|doctorate|doctoral|tiến\s+sĩ|ts\.)(?!\w)", t):
        return 4
    if re.search(
        r"(?<!\w)(?:master|m\.?tech|m\.?sc|msc|m\.?s\.?|mba|mca|post[- ]?graduate|thạc\s+sĩ|ths\.)(?!\w)",
        t,
    ):
        return 3
    if re.search(
        r"(?<!\w)(?:bachelor|b\.?tech|b\.?sc|bsc|b\.?eng|b\.?s\.?|b\.?e\.?|b\.?a\.?|bca|bba|"
        r"undergraduate|university|đại\s+học|cử\s+nhân|kỹ\s+sư)(?!\w)",
        t,
    ):
        return 2
    if re.search(
        r"(?<!\w)(?:associate|diploma|college|high[- ]?school|secondary|"
        r"cao\s+đẳng|trung\s+cấp|trung\s+học\s+phổ\s+thông)(?!\w)",
        t,
    ):
        return 1
    return 0


def parse_edu_level(text: str, sections: Optional[dict[str, str]] = None) -> int:
    """Xác định bậc học vấn (0 -> 4) từ CV chuẩn ATS, ưu tiên mục Education/Học vấn."""
    secs = sections if sections is not None else split_ats_sections(text)
    if secs.get("education"):
        lvl = _parse_edu_level_from_str(secs["education"])
        if lvl > 0:
            return lvl
    return _parse_edu_level_from_str(text)


def _extract_years_from_explicit_str(s: str) -> float:
    m = re.findall(
        r"(?<!\w)(\d{1,2}(?:[.,]\d+)?)\s*\+?\s*(?:[-–]\s*\d+(?:[.,]\d+)?)?\s*"
        r"(?:năm(?:\s+kinh\s+nghiệm)?|years?(?:\s+of\s+experience)?|yrs?)(?!\w)",
        s.lower(),
    )
    valid = [
        float(x.replace(",", "."))
        for x in m
        if 0.0 < float(x.replace(",", ".")) <= 45.0
    ]
    return max(valid) if valid else 0.0


def extract_years_experience(
    text: str,
    sections: Optional[dict[str, str]] = None,
) -> float:
    """Trích xuất số năm kinh nghiệm làm việc từ CV chuẩn ATS (gộp khoảng trùng)."""
    if not isinstance(text, str) or not text.strip():
        return 0.0

    secs = sections if sections is not None else split_ats_sections(text)

    summary_exp = "\n".join(
        part for part in (secs.get("summary", ""), secs.get("experience", "")) if part
    )
    if summary_exp:
        val = _extract_years_from_explicit_str(summary_exp)
        if val > 0:
            return val

    exp_sec = secs.get("experience", "")
    if not exp_sec:
        t_low = text.lower()
        if re.search(r"\b(fresher|intern|thực\s+tập\s+sinh|mới\s+tốt\s+nghiệp)\b", t_low[:600]):
            return 0.0
        return _extract_years_from_explicit_str(t_low)

    intervals: list[tuple[int, int]] = []
    for start_raw, end_raw in DATE_RANGE_RE.findall(exp_sec):
        s_m = parse_date_token(start_raw, is_end=False)
        e_m = parse_date_token(end_raw, is_end=True)
        if s_m is not None and e_m is not None and 0 < (e_m - s_m + 1) <= 480:
            intervals.append((s_m, e_m))

    if intervals:
        intervals.sort()
        merged: list[list[int]] = [[intervals[0][0], intervals[0][1]]]
        for s_m, e_m in intervals[1:]:
            if s_m <= merged[-1][1] + 1:
                merged[-1][1] = max(merged[-1][1], e_m)
            else:
                merged.append([s_m, e_m])
        total_months = sum(e - s + 1 for s, e in merged)
        years = round(total_months / 12.0, 1)
        if 0.0 < years <= 45.0:
            return years

    t_low = text.lower()
    if re.search(r"\b(fresher|intern|thực\s+tập\s+sinh|mới\s+tốt\s+nghiệp)\b", t_low[:500]):
        return 0.0
    return _extract_years_from_explicit_str(t_low)


def _add_normalized_skill(
    token: str,
    target: set[str],
    all_skills: Optional[set[str]],
) -> None:
    if token in SKILL_SYNONYMS:
        for syn in SKILL_SYNONYMS[token]:
            if all_skills is None or syn in all_skills:
                target.add(syn)
    elif (all_skills is None or token in all_skills) and token not in GENERIC_NOISE_TOKENS:
        target.add(token)


def extract_skills_from_text(
    cv_text: str,
    all_skills: Optional[set[str]] = None,
    sections: Optional[dict[str, str]] = None,
) -> set[str]:
    """Trích xuất và chuẩn hóa kỹ năng từ CV chuẩn ATS (Anh & Việt)."""
    secs = sections if sections is not None else split_ats_sections(cv_text)
    candidates: list[str] = []

    if secs.get("skills"):
        skill_text = re.sub(r"\n(?![^\n:]{2,55}:)", " ", secs["skills"])
        # Tách thêm các nhãn dạng "Label:" bị dính trên cùng 1 đoạn văn bản PDF
        skill_text = re.sub(
            r"(?<=\S)[ \t]+([A-ZÀ-Ỹ][A-Za-zÀ-ỹ0-9 \t&/,+-]{2,40}:[ \t]+)",
            r"\n\1",
            skill_text,
        )
        for line in skill_text.splitlines():
            line_s = line.strip()
            if not line_s or re.match(
                r"^(?:ngoại\s+ngữ(?:\s*&\s*giao\s+tiếp)?|languages?(?:\s*&\s*communication)?|"
                r"chứng\s+chỉ|certifications?|dự\s+án|projects?|thành\s+tích|achievements?|awards?)\s*:",
                line_s,
                re.I,
            ):
                continue
            line_clean = re.sub(r"^[^:\n]{2,55}:\s*", "", line_s)
            paren_notes = re.findall(r"\(([^)]+)\)", line_clean)
            line_no_parens = re.sub(r"\([^)]*\)", "", line_clean)
            candidates.extend(re.split(r"[,;•|▪●►\n]+", line_no_parens))
            for note in paren_notes:
                if len(note) <= 35:
                    candidates.extend(re.split(r"[,;]+", note))
    else:
        m_sk = re.search(
            r"\b(?:technical\s+skills|key\s+skills|core\s+competencies|skills|kỹ\s+năng(?:\s+chuyên\s+môn)?)\s*[:\n](.*?)(?:\b(?:education|experience|work\s+experience|professional\s+experience|projects|certifications|học\s+vấn|kinh\s+nghiệm)\b|$)",
            cv_text,
            flags=re.I | re.S,
        )
        if m_sk:
            candidates.extend(re.split(r"[,;•|▪●►\n]+", m_sk.group(1)))

    context_text = "\n".join(
        secs[k] for k in ("summary", "experience", "projects") if secs.get(k)
    ) or cv_text

    action_matches = re.findall(
        r"(?:using|with|expert\s+in|expertise\s+in|proficient\s+in|specializing\s+in|experienced\s+in|familiar\s+with|built\s+with|developed\s+with|"
        r"tech\s*stack|technologies|công\s+nghệ(?:\s+sử\s+dụng)?|sử\s+dụng|thành\s+thạo|kinh\s+nghiệm\s+với|làm\s+việc\s+với|xây\s+dựng\s+bằng)\s*:?\s*"
        r"([A-Za-z0-9+#./_-]+(?:\s*,\s*[A-Za-z0-9+#./_-]+)*)",
        context_text,
        flags=re.I,
    )
    for am in action_matches:
        am_clean = re.split(
            r"\s*,\s*(?:reducing|improving|ensuring|increasing|achieving|managing|identifying|delivering|giúp|nhằm|để)\b",
            am,
            flags=re.I,
        )[0]
        candidates.extend(am_clean.split(","))

    prefix_re = re.compile(
        r"^(?:programming\s+languages?|languages?|frameworks?(?:\s*&\s*libraries)?|"
        r"databases?(?:\s*&\s*tools)?|tools?(?:\s*&\s*(?:devops|technologies))?|devops(?:\s*&\s*tools)?|"
        r"backend|frontend|cloud|technologies|libraries|skills|other|"
        r"ngôn\s+ngữ(?:\s+lập\s+trình)?|kỹ\s+năng(?:\s+chuyên\s+môn|\s+mềm)?|cơ\s+sở\s+dữ\s+liệu|"
        r"công\s+nghệ(?:\s+sử\s+dụng)?|công\s+cụ|khác)\s*:\s*",
        flags=re.I,
    )
    keep_slash_tokens = {"ci/cd", "ui/ux", "qa/qc", "c/c++", "html/css", "tcp/ip", "ai/ml", "a/b testing"}

    clean_skills: set[str] = set()
    for raw in candidates:
        if not raw or not isinstance(raw, str):
            continue
        s = prefix_re.sub("", raw.strip())
        for item in re.split(r"[,;•|▪●►\n]+|\s+/\s+|\s+and\s+|\s+và\s+", s, flags=re.I):
            token = item.strip(" .-–—()[]{}").lower()
            if (
                not token
                or (len(token) <= 1 and token not in {"c", "r"})
                or token in GENERIC_NOISE_TOKENS
                or re.fullmatch(r"[\d.+]+", token)
            ):
                continue
            if token in SKILL_SYNONYMS:
                _add_normalized_skill(token, clean_skills, all_skills)
                continue

            sub_items = (
                [token]
                if ("/" not in token or token in keep_slash_tokens)
                else [p.strip() for p in token.split("/") if p.strip()]
            )
            for sub in sub_items:
                if not sub or re.fullmatch(r"[\d.+]+", sub):
                    continue
                if sub in SKILL_SYNONYMS or all_skills is None or sub in all_skills:
                    _add_normalized_skill(sub, clean_skills, all_skills)
                else:
                    for w in (w.strip() for w in sub.split() if len(w.strip()) >= 2):
                        if not re.fullmatch(r"[\d.+]+", w):
                            _add_normalized_skill(w, clean_skills, all_skills)

    return clean_skills


def extract_cv_profile(cv_text: str) -> dict:
    """Phân tích text CV thành profile chuẩn ATS (sections, education, yoe, experience, certs, skills)."""
    sections = split_ats_sections(cv_text)
    edu_level = parse_edu_level(cv_text, sections=sections)
    edu_details = extract_education_details(cv_text, sections=sections)
    years_exp = extract_years_experience(cv_text, sections=sections)
    experiences = extract_experience_details(cv_text, sections=sections)
    certificates = extract_certificates_with_scores(cv_text, sections=sections)
    skills_raw = sorted(extract_skills_from_text(cv_text, sections=sections))

    return {
        "text": cv_text,
        "sections": sections,
        "education_level": edu_level,
        "education_label": EDU_LABELS.get(edu_level, EDU_LABELS[0]),
        "education_majors": edu_details["majors"],
        "gpa": edu_details["gpa"],
        "years_experience": years_exp,
        "experiences": experiences,
        "certificates": certificates,
        "skills_raw": skills_raw,
    }
