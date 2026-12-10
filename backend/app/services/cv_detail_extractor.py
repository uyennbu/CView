"""Detailed ATS extractor for work experience entries, education majors/GPA, and certificates."""

from datetime import datetime
import re
from typing import Optional

from app.services.cv_patterns import MONTH_MAP

_DATE_TOKEN = (
    r"(?:(?:tháng\s*|t)?\d{1,2}\s*[/\-.]\s*(?:19|20)\d{2}"
    r"|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\s+(?:19|20)\d{2}"
    r"|(?:19|20)\d{2})"
)
_END_TOKEN = (
    r"(?:" + _DATE_TOKEN + r"|present|current|now|today|nay|hiện\s+tại|hiện\s+nay)"
)
DATE_RANGE_RE = re.compile(
    rf"({_DATE_TOKEN})\s*(?:[-‐–—−~]|\bto\b|\bđến\b|\btới\b)\s*({_END_TOKEN})",
    flags=re.IGNORECASE,
)

_PAGE_FOOTER_RE = re.compile(
    r"^(?:page\s+\d+\s+of\s+\d+|.*\s+[–—\-]\s+.*(?:cv|hồ\s+sơ(?:\s+ứng\s+tuyển)?)(?:\s+.*)?)$",
    flags=re.IGNORECASE,
)


def parse_date_token(token: str, is_end: bool = False) -> Optional[int]:
    """Chuyển mốc thời gian (MM/YYYY, Month YYYY, YYYY, Present/Hiện tại) về tổng số tháng."""
    t = token.strip().lower()
    now = datetime.now()
    if t in {"present", "current", "now", "today", "nay", "hiện tại", "hiện nay"}:
        return now.year * 12 + now.month

    m_num = re.match(r"^(?:tháng\s*|t)?(\d{1,2})\s*[/\-.]\s*((?:19|20)\d{2})$", t)
    if m_num:
        month, year = int(m_num.group(1)), int(m_num.group(2))
        if 1 <= month <= 12:
            return year * 12 + month

    m_txt = re.match(r"^([a-z]+)\s+((?:19|20)\d{2})$", t)
    if m_txt and m_txt.group(1) in MONTH_MAP:
        return int(m_txt.group(2)) * 12 + MONTH_MAP[m_txt.group(1)]

    m_yr = re.match(r"^((?:19|20)\d{2})$", t)
    if m_yr:
        year = int(m_yr.group(1))
        return year * 12 + (12 if is_end else 1)

    return None


def extract_experience_details(
    cv_text: str,
    sections: Optional[dict[str, str]] = None,
) -> list[dict]:
    """
    Trích xuất chi tiết từng vị trí trong mục Kinh nghiệm làm việc:
    - position: Tên vị trí (và công ty nếu cùng dòng tiêu đề)
    - period: Chuỗi thời gian gốc
    - duration_years: Số năm làm việc tại vị trí đó
    - description: Mô tả công việc
    """
    exp_sec = (sections or {}).get("experience", "")
    if not exp_sec:
        return []

    raw_lines = [
        line.strip()
        for line in exp_sec.splitlines()
        if line.strip() and not _PAGE_FOOTER_RE.match(line.strip())
    ]
    if not raw_lines:
        return []

    # Xác định các dòng mốc thời gian bắt đầu mỗi vị trí
    entries_idx: list[tuple[int, int, str, float]] = []
    for idx, line in enumerate(raw_lines):
        m = DATE_RANGE_RE.search(line)
        if not m:
            continue
        s_m = parse_date_token(m.group(1), is_end=False)
        e_m = parse_date_token(m.group(2), is_end=True)
        if s_m is None or e_m is None or not (0 < (e_m - s_m + 1) <= 480):
            continue
        duration = round((e_m - s_m + 1) / 12.0, 1)
        period_str = m.group(0).strip()

        # Nếu mốc thời gian đứng riêng 1 dòng (hoặc gần như toàn dòng), dòng ngay trước đó là tiêu đề vị trí
        line_wo_date = DATE_RANGE_RE.sub("", line).strip(" |·-–—()")
        if len(line_wo_date) >= 4:
            title_idx = idx
        else:
            title_idx = idx - 1 if idx > 0 else idx
        entries_idx.append((title_idx, idx, period_str, duration))

    results: list[dict] = []
    for i, (title_idx, date_idx, period_str, duration) in enumerate(entries_idx):
        next_title_idx = (
            entries_idx[i + 1][0] if i + 1 < len(entries_idx) else len(raw_lines)
        )
        if title_idx == date_idx:
            position = DATE_RANGE_RE.sub("", raw_lines[title_idx]).strip(" |·-–—()")
        else:
            position = raw_lines[title_idx]

        desc_lines = raw_lines[date_idx + 1 : next_title_idx]
        # Bỏ dòng địa điểm ngắn ngay sau dòng ngày (VD: "Hà Nội, Việt Nam")
        if desc_lines and len(desc_lines[0]) <= 40 and "," in desc_lines[0]:
            if re.search(r"(?:việt\s+nam|hà\s+nội|hồ\s+chí\s+minh|tp\.|đà\s+nẵng|remote|hybrid)", desc_lines[0], re.I):
                desc_lines = desc_lines[1:]

        results.append(
            {
                "position": position,
                "period": period_str,
                "duration_years": duration,
                "description": "\n".join(desc_lines).strip(),
            }
        )

    return results


def extract_education_details(
    cv_text: str,
    sections: Optional[dict[str, str]] = None,
) -> dict:
    """Trích xuất ngành học (majors) và điểm GPA (nếu có) từ mục Học vấn."""
    secs = sections or {}
    edu_raw = secs.get("education", "") or cv_text
    # Gộp dòng bị ngắt giữa chừng trong mục Học vấn (nhưng giữ ngắt dòng trước nhãn/bằng cấp/mốc năm)
    edu_text = re.sub(
        r"\n(?!(?:xếp\s+loại|gpa|cpa|chuyên\s+ngành|ngành|trường|đại\s+học|học\s+viện|"
        r"cử\s+nhân|kỹ\s+sư|thạc\s+sĩ|tiến\s+sĩ|bachelor|master|ph\.?d|\d{2}/\d{4}|(?:19|20)\d{2})\b)",
        " ",
        edu_raw,
        flags=re.IGNORECASE,
    )

    # Cắt khi gặp dấu phân cách trường/GPA (| , ; () hoặc " — Trường/Đại học...")
    major_stop = r"(?=\s*(?:\||,|;|\(|\n|\s+[-‐–—−]\s+(?:trường|đại\s+học|học\s+viện|khoa|viện|cơ\s+sở|hanoi|vnu|university|institute|college)|$))"
    major_patterns = [
        re.compile(
            rf"(?<!chứng chỉ )(?:chuyên\s+ngành|ngành\s+học|ngành|major)[ \t]*:?[ \t]+([^\n,;()|]{{2,80}}?){major_stop}",
            re.IGNORECASE,
        ),
        re.compile(
            rf"(?:cử\s+nhân|kỹ\s+sư|thạc\s+sĩ|tiến\s+sĩ)[ \t]+(?:ngành[ \t]+)?([^\n,;()|]{{2,80}}?){major_stop}",
            re.IGNORECASE,
        ),
        re.compile(
            rf"(?:bachelor|master|b\.?sc|m\.?sc|b\.?eng)(?:'s)?[ \t]+(?:of[ \t]+[a-z]+[ \t]+)?in[ \t]+([^\n,;()|]{{2,80}}?){major_stop}",
            re.IGNORECASE,
        ),
    ]

    majors: list[str] = []
    seen_low: set[str] = set()
    for pat in major_patterns:
        for match in pat.findall(edu_text):
            cleaned = re.sub(r"\s+", " ", match).strip(" .-–—:")
            low = cleaned.lower()
            if (
                cleaned
                and len(cleaned) >= 2
                and low not in seen_low
                and not re.search(r"\b(?:chứng\s+chỉ|certification|certificate)\b", low)
            ):
                seen_low.add(low)
                majors.append(cleaned)

    gpa: Optional[str] = None
    m_gpa = re.search(
        r"(?:gpa|điểm\s+trung\s+bình(?:\s*\(gpa\))?|cpa)(?:\s+hiện\s+tại|\s+tích\s+lũy)?\s*:?\s*(\d+(?:[.,]\d+)?(?:\s*/\s*\d+(?:[.,]\d+)?)?)",
        edu_text,
        flags=re.IGNORECASE,
    )
    if m_gpa:
        gpa = m_gpa.group(1).replace(" ", "")

    return {"majors": majors, "gpa": gpa}


def extract_certificates_with_scores(
    cv_text: str,
    sections: Optional[dict[str, str]] = None,
) -> list[dict]:
    """Trích xuất danh sách chứng chỉ và điểm số/cấp độ kèm theo (nếu có)."""
    secs = sections or {}
    sources: list[str] = []
    for key in ("certifications", "languages", "education"):
        if secs.get(key):
            sources.append(secs[key])
    if secs.get("skills"):
        clean_skill_lines = "\n".join(
            ln for ln in secs["skills"].splitlines() if ln.strip() and not _PAGE_FOOTER_RE.match(ln.strip())
        )
        skill_text = re.sub(r"\n(?![^\n:]{2,55}:)", " ", clean_skill_lines)
        for line in skill_text.splitlines():
            if re.match(
                r"^(?:ngoại\s+ngữ(?:\s*&\s*giao\s+tiếp)?|languages?(?:\s*&\s*communication)?|chứng\s+chỉ)\s*:",
                line.strip(),
                re.I,
            ):
                sources.append(line.strip())

    # Lọc footer phân trang trước khi gộp các dòng bị ngắt giữa câu
    cleaned_sources = [
        "\n".join(
            ln for ln in s.splitlines() if ln.strip() and not _PAGE_FOOTER_RE.match(ln.strip())
        )
        for s in sources
    ]
    joined_sources = [re.sub(r"\n(?![^\n:]{2,55}:|[•\-*▪●►])", " ", s) for s in cleaned_sources]
    search_text = "\n".join(joined_sources) if joined_sources else cv_text
    certs: list[dict] = []
    seen_names: set[str] = set()

    # 1. Các chứng chỉ chuẩn hóa có điểm / cấp độ rõ ràng
    scored_patterns: list[tuple[str, re.Pattern[str]]] = [
        ("IELTS", re.compile(r"\bIELTS(?:\s+(?:Academic|General))?\s*:?\s*(\d+(?:\.\d+)?(?:\s*/\s*9(?:\.0)?)?)", re.I)),
        ("TOEIC", re.compile(r"\bTOEIC\s*:?\s*(\d{3,4}(?:\s*/\s*990)?)", re.I)),
        ("TOEFL", re.compile(r"\bTOEFL(?:\s+(?:iBT|ITP))?\s*:?\s*(\d{2,3}(?:\s*/\s*120)?)", re.I)),
        ("JLPT", re.compile(r"\bJLPT\s*:?\s*(N[1-5])\b", re.I)),
        ("HSK", re.compile(r"\bHSK\s*:?\s*(\d)\b", re.I)),
        ("TOPIK", re.compile(r"\bTOPIK\s*(?:Level\s*|Cấp\s*)?(\d)\b", re.I)),
    ]
    for name, pat in scored_patterns:
        m = pat.search(search_text)
        if m:
            seen_names.add(name.lower())
            certs.append({"name": name, "score": m.group(1).replace(" ", "")})

    # 2. Các dòng chứng chỉ chuyên môn trong mục Certifications hoặc dòng "Chứng chỉ:"
    cert_lines: list[str] = []
    if secs.get("certifications"):
        cert_lines.extend(secs["certifications"].splitlines())
    for line in search_text.splitlines():
        m_line = re.match(r"^(?:chứng\s+chỉ(?:\s+chuyên\s+môn)?|certifications?)\s*:\s*(.+)$", line.strip(), re.I)
        if m_line:
            cert_lines.extend(re.split(r"[,;•]+", m_line.group(1)))

    for raw in cert_lines:
        clean = raw.strip(" •-*▪●►\t")
        if not clean or len(clean) < 3 or _PAGE_FOOTER_RE.match(clean):
            continue
        # Bỏ qua nếu đã bắt ở nhóm ngoại ngữ phía trên
        if any(k in clean.lower() for k in seen_names):
            continue
        m_score = re.search(
            r"(?:điểm|score|grade)?\s*:?\s*\(?(\d+(?:\.\d+)?\s*/\s*\d+(?:\.\d+)?|\d+(?:\.\d+)?%)\)?",
            clean,
            flags=re.I,
        )
        score = m_score.group(1).replace(" ", "") if m_score else None
        name_clean = re.sub(r"\(\s*(?:19|20)\d{2}\s*\)", "", clean)
        name_clean = re.sub(r"\([^)]*(?:mã\s+chứng\s+chỉ|google\s+skillshop)[^)]*\)", "", name_clean, flags=re.I)
        name_clean = re.sub(r"\s*[–—\-]\s*(?:19|20)\d{2}\s*$", "", name_clean).strip(" .-–—:")
        if name_clean and name_clean.lower() not in seen_names:
            seen_names.add(name_clean.lower())
            certs.append({"name": name_clean, "score": score})

    return certs
