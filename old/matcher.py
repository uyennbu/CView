import os
import re
import json
import time
from pathlib import Path
from collections import defaultdict
from typing import Union, List, Optional, Dict, Any, Set
import numpy as np
import pandas as pd
import pdfplumber
import networkx as nx
import joblib
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import CountVectorizer
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv, find_dotenv
from openai import OpenAI

# Tải biến môi trường (DEEPSEEK_API_KEY)
load_dotenv(find_dotenv(usecwd=True))

DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
llm_client = None
if DEEPSEEK_API_KEY:
    try:
        llm_client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url="https://api.deepseek.com")
    except Exception as e:
        print(f"Không thể khởi tạo DeepSeek client: {e}")

# Ánh xạ học vấn (Ordinal Degree Mapping: 0 -> 4 theo skill_graph.ipynb)
EDU_LABELS = {
    0: '0 - Không yêu cầu / Không rõ',
    1: '1 - Cao đẳng / Chứng chỉ (Associate/Diploma)',
    2: '2 - Đại học / Cử nhân / Kỹ sư (Bachelor)',
    3: '3 - Thạc sĩ / MBA (Master)',
    4: '4 - Tiến sĩ (PhD/Doctorate)'
}

# ==============================================================================
# BỘ TRÍCH XUẤT THỰC THỂ CV BẰNG BERT NER + REGEX (INFORMATION EXTRACTION)
# ==============================================================================
_cv_ner_pipeline = None

def get_cv_ner_pipeline():
    """Khởi tạo hoặc trả về bộ mô hình BERT NER (singleton) từ module ner_bert."""
    global _cv_ner_pipeline
    if _cv_ner_pipeline is None:
        try:
            from project.app.ner_bert.ner import parse_cv_text, extract_skills_text
            _cv_ner_pipeline = {
                "parse_cv_text": parse_cv_text,
                "extract_skills_text": extract_skills_text
            }
        except Exception as e:
            print(f"[CvNER] Cảnh báo: Không thể nạp mô hình BERT NER: {e}. Sẽ dùng fallback Regex thuần.")
            _cv_ner_pipeline = False
    return _cv_ner_pipeline if _cv_ner_pipeline else None


def _parse_edu_level_from_str(text: str) -> int:
    if not isinstance(text, str) or not text.strip():
        return 0
    t = text.lower()
    if re.search(r'\b(ph\.?d|doctorate|doctoral|tiến sĩ)\b', t):
        return 4
    if re.search(r'\b(master|m\.?tech|m\.?sc|m\.?s\b|mba|mca|post[- ]?graduate|thạc sĩ)\b', t):
        return 3
    if re.search(r'\b(bachelor|b\.?tech|b\.?sc|b\.?s\b|b\.?e\b|bca|bba|undergraduate|degree|đại học|cử nhân|kỹ sư)\b', t):
        return 2
    if re.search(r'\b(associate|diploma|high[- ]?school|secondary|certificate|cao đẳng|trung cấp|chứng chỉ)\b', t):
        return 1
    return 0


def parse_edu_level(text: str, bert_entities: dict = None) -> int:
    """
    Xác định bậc học vấn (0 -> 4) từ CV:
    1. Kiểm tra nhãn Degree do mô hình BERT NER nhận diện.
    2. Đối sánh Regex trên nội dung học vấn hoặc toàn bộ văn bản CV.
    """
    if bert_entities and bert_entities.get("Degree"):
        deg_str = " ".join(bert_entities["Degree"])
        lvl = _parse_edu_level_from_str(deg_str)
        if lvl > 0:
            return lvl
    return _parse_edu_level_from_str(text)


def _extract_years_from_explicit_str(s: str) -> float:
    m = re.findall(r'\b(\d{1,2}(?:\.\d+)?)\s*\+?\s*(?:-\s*\d+(?:\.\d+)?)?\s*(?:năm|years?|yrs?)\b', s.lower())
    valid = [float(x) for x in m if 0.0 < float(x) <= 45.0]
    return valid[0] if valid else 0.0


def _extract_years_from_cv_text(text: str) -> float:
    if not isinstance(text, str) or not text.strip():
        return 0.0
    t_low = text.lower()
    val = _extract_years_from_explicit_str(t_low)
    if val > 0:
        return val

    if re.search(r'\b(fresher|intern|thực tập sinh|mới tốt nghiệp)\b', t_low[:400]):
        return 0.0

    # Fallback: Tính từ khoảng năm làm việc trong mục Experience (VD: 2020 - 2023, 2021 - Present)
    m_exp = re.search(r'(?:work\s+experience|professional\s+experience|experience|kinh\s+nghiệm)(.*?)(?:education|học\s+vấn|skills|kỹ\s+năng|projects|certifications|$)', t_low, flags=re.S)
    exp_sec = m_exp.group(1) if m_exp else t_low
    ranges = re.findall(r'\b(20\d{2}|19\d{2})\s*(?:-\d{2})?\s*[-–—to]+\s*(20\d{2}|present|current|now|nay|hiện tại)\b', exp_sec)
    if ranges:
        starts = [int(r[0]) for r in ranges]
        ends = [2025 if not r[1].isdigit() else int(r[1]) for r in ranges]
        span = max(ends) - min(starts)
        if 0 < span <= 40:
            return float(span)
    return 0.0


def extract_years_experience(text: str, bert_entities: dict = None) -> float:
    """
    Trích xuất số năm kinh nghiệm làm việc:
    1. Kiểm tra nhãn Years of Experience do BERT NER nhận diện (VD: '16+ years', '8 years').
    2. Bắt cụm số năm tường minh qua Regex (VD: '5.8 years', '3 năm kinh nghiệm').
    3. Tính tổng số năm từ các mốc thời gian làm việc (VD: 2020 - 2023, 2021 - Present).
    """
    if bert_entities and bert_entities.get("Years of Experience"):
        yoe_str = " ".join(bert_entities["Years of Experience"])
        val = _extract_years_from_explicit_str(yoe_str)
        if val > 0:
            return val
    return _extract_years_from_cv_text(text)


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """
    Trích xuất toàn văn từ file PDF tải lên với cơ chế nhận diện bố cục đa cột thông minh
    (PyMuPDF sorting) kết hợp fallback pdfplumber.
    """
    try:
        import pymupdf
        doc = pymupdf.open(stream=file_bytes, filetype="pdf")
        pages_text = []
        for page in doc:
            blocks = [b for b in page.get_text("blocks") if b[6] == 0]
            if not blocks:
                continue
            # Nhận diện bố cục 2 cột (phân biệt cột trái/phải theo độ rộng trang)
            page_w = page.rect.width
            col_split = page_w * 0.45
            has_two_col = any(b[0] < col_split for b in blocks) and any(b[0] >= col_split for b in blocks)
            if has_two_col:
                blocks.sort(key=lambda b: (0 if b[0] < col_split else 1, round(b[1] / 6), b[0]))
            else:
                blocks.sort(key=lambda b: (round(b[1] / 8), b[0]))
            raw_lines = [b[4].strip() for b in blocks if b[4].strip()]
            pages_text.append("\n".join(raw_lines))
        return "\n\n".join(pages_text).strip()
    except Exception:
        import io
        text_parts = []
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            for page in pdf.pages:
                txt = page.extract_text()
                if txt:
                    text_parts.append(txt)
        return "\n".join(text_parts).strip()

# Từ điển chuẩn hóa cụm từ dài về kỹ năng chuẩn (Canonical Skill Mapping)
SKILL_SYNONYMS = {
    "coding experience in php": ["php"],
    "coding experience in java": ["java"],
    "coding experience in python": ["python"],
    "coding experience in ruby": ["ruby"],
    "coding experience in c#": ["c#"],
    "coding experience in golang": ["golang"],
    "lập trình python": ["python"],
    "lập trình javascript": ["javascript"],
    "lập trình c/c++": ["c/c++"],
    "js": ["javascript"],
    "node.js": ["nodejs"],
    "next.js": ["nextjs"],
    "flutter (dart)": ["flutter", "dart"],
    "android (kotlin/java)": ["android", "kotlin", "java"],
    "ios (swift)": ["ios", "swift"],
    "cloud services (aws/gcp)": ["aws", "gcp", "cloud"],
    "database (sql / nosql)": ["sql", "nosql"],
    "csdl": ["sql", "database"],
    "cơ sở dữ liệu": ["database", "sql"],
    "cơ sở dữ liệu quan hệ": ["sql", "database"],
    "truy vấn sql": ["sql"],
    "sử dụng sql": ["sql"],
    "kiểm thử api": ["api testing", "postman"],
    "test api": ["api testing"],
    "làm việc với api": ["restful api", "api"],
    "dữ liệu/api cơ bản": ["api"],
    "viết testcase": ["test case"],
    "thực hiện test case": ["test case"],
    "test case writing": ["test case"],
    "viết test plan": ["test plan"],
    "báo cáo lỗi (bug report)": ["bug tracking"],
    "báo cáo lỗi (bug reporting)": ["bug tracking"],
    "bug report": ["bug tracking"],
    "quản lý lỗi": ["bug tracking", "jira"],
    "kiểm thử phần mềm": ["software testing"],
    "kiểm tra chất lượng phần mềm": ["qa/qc", "software testing"],
    "quy trình kiểm thử phần mềm": ["software testing", "qa/qc"],
    "testing": ["software testing"],
    "uiux": ["ui/ux"],
    "ui/ux cho ứng dụng di động": ["ui/ux", "mobile ui"],
    "agile/scrum": ["agile", "scrum"],
    "jira/confluence": ["jira", "confluence"],
    "ai/ml/llm": ["ai", "machine learning", "llm"],
    "sử dụng công cụ ai/genai": ["genai", "llm"],
    "experience using generative ai tools": ["genai", "llm"],
    "development experience with ai coding agents": ["ai agent", "genai"],
    "ai coding tools": ["genai"],
    "xây dựng ai agent": ["ai agent", "llm"],
    "photoshop/ai": ["photoshop", "illustrator"],
    "adobe photoshop": ["photoshop"],
    "microsoft excel (cao cấp)": ["excel"]
}

GENERIC_NOISE_TOKENS = {
    "system", "software", "technology", "data", "process", "management",
    "development", "business", "support", "service", "services", "project",
    "application", "applications", "information", "industry", "company",
    "client", "clients", "team", "user", "users", "work", "experience",
    "knowledge", "skill", "skills", "ability", "solution", "solutions",
    "environment", "level", "quality", "standard", "standards", "program",
    "programs", "tool", "tools", "method", "methods", "practice", "practices",
    "activity", "activities", "issue", "issues", "need", "needs", "result",
    "results", "goal", "goals", "plan", "plans", "strategy", "strategies",
    "analysis", "design", "implementation", "testing", "maintenance",
    "operations", "operation", "production", "product", "products", "code",
    "coding", "web", "mobile", "network", "security", "database", "server",
    "cloud", "platform", "framework", "library", "interface", "module",
    "component", "feature", "function", "functionality", "performance",
    "document", "documentation", "report", "reporting", "file", "files",
    "record", "records", "form", "forms", "list", "table", "page", "site",
    "account", "accounts", "profile", "customer", "customers", "member",
    "partner", "vendor", "supplier", "department", "organization", "group",
    "office", "center", "unit", "role", "position", "job", "career", "field",
    "area", "domain", "sector", "market", "value", "cost", "price", "rate",
    "time", "schedule", "period", "date", "day", "week", "month", "year",
    "step", "stage", "phase", "part", "section", "item", "point", "case",
    "example", "type", "kind", "model", "version", "change", "update",
    "review", "check", "control", "test", "research", "study", "training",
    "learning", "education", "degree", "certificate", "certification",
    "language", "english", "vietnamese", "japanese", "chinese", "korean"
}

EXACT_KEEP_SKILLS = {
    'sales', 'business', 'process', 'access', 'express', 'cypress', 'css', 'sass', 'less',
    'kubernetes', 'pandas', 'redis', 'postgres', 'postgresql', 'nodejs', 'nextjs', 'reactjs',
    'vuejs', 'nuxtjs', 'angularjs', 'js', 'aws', 'jenkins', 'windows', 'linux', 'unix', 'macos',
    'ios', 'os', 'devops', 'mlops', 'sysops', 'secops', 'gitops', 'spark', 'hadoop', 'dns',
    'gis', 'sap', 'cms', 'vms', 'dms', 'rms', 'tms', 'pos', 'rtos', 'status', 'nexus', 'focus',
    'human resources', 'public relations', 'accounts payable', 'accounts receivable',
    'operations', 'telecommunications', 'communications', 'employee relations',
    'industrial relations', 'labor relations', 'best practices', 'financial services'
}

def singularize_word(w: str) -> str:
    """Chuyển đổi danh từ số nhiều tiếng Anh về số ít chuẩn, bảo vệ các thuật ngữ công nghệ."""
    if w in EXACT_KEEP_SKILLS:
        return w
    if w in ('apis', 'kpis'):
        return w[:-1]
    if w.endswith(('ss', 'us', 'is', 'as', 'os')):
        return w
    if w.endswith('ics'):
        return w
    if w.endswith('sses'):
        return w[:-2]
    if w.endswith('ies') and len(w) > 4:
        if w in ('series', 'species'):
            return w
        return w[:-3] + 'y'
    if re.search(r'(ch|sh|x|z)es$', w) and len(w) > 4:
        return w[:-2]
    if w.endswith('ves') and len(w) > 4:
        if w.endswith('shelves'): return w[:-3] + 'f'
        if w.endswith('leaves'): return w[:-3] + 'f'
        return w[:-1]
    if w.endswith('s') and len(w) > 2:
        return w[:-1]
    return w

def normalize_skill_name(skill: str) -> str:
    """Chuẩn hóa chuỗi kỹ năng: loại dấu, đồng nghĩa, số ít/số nhiều và từ nhiễu."""
    s = str(skill).strip().lower().strip('[]"\'')
    if not s or s in GENERIC_NOISE_TOKENS:
        return ''
    if s in SKILL_SYNONYMS:
        syn = SKILL_SYNONYMS[s]
        return syn[0] if isinstance(syn, list) else syn
    if s in EXACT_KEEP_SKILLS or s.endswith('ics'):
        return s
    parts = s.split()
    if not parts or len(parts) > 6:
        return ''
    parts[-1] = singularize_word(parts[-1])
    norm_s = ' '.join(parts)
    if norm_s in SKILL_SYNONYMS:
        syn = SKILL_SYNONYMS[norm_s]
        norm_s = syn[0] if isinstance(syn, list) else norm_s
    return norm_s

def normalize_skill_tokens(raw_skill: str) -> list:
    """Chuẩn hóa chuỗi kỹ năng thô về token kỹ năng chuẩn cho Đồ thị Tri thức Kỹ năng (kèm singularization)."""
    s = str(raw_skill).strip().lower().strip('[]"\'')
    if not s or len(s) <= 1 or s in GENERIC_NOISE_TOKENS:
        return []

    if s in SKILL_SYNONYMS:
        return SKILL_SYNONYMS[s]

    if len(s.split()) > 4:
        return []

    norm_s = normalize_skill_name(s)
    if not norm_s or norm_s in GENERIC_NOISE_TOKENS:
        return []

    if norm_s in SKILL_SYNONYMS:
        return SKILL_SYNONYMS[norm_s]

    return [norm_s]


def parse_clean_skills_cell(s) -> set:
    """Hàm parse_clean_skills nguyên bản từ Cell 2 của skill_graph.ipynb."""
    if not isinstance(s, str) or not s.strip():
        return set()
    try:
        arr = json.loads(s)
        return {str(x).strip().lower() for x in arr if str(x).strip()}
    except Exception:
        return {str(x).strip().lower().strip('[]"\\\'') for x in s.split(',') if str(x).strip()}


# ==============================================================================
# TAXONOMY CHUYÊN NGÀNH, VỊ TRÍ & 19 ĐẶC TRƯNG TỪ SKILL_GRAPH_V2.IPYNB
# ==============================================================================

MAJOR_GROUPS = {
    'CS_IT': [
        'computer science', 'information technology', 'software engineering', 'information systems',
        'computer engineering', 'computer applications', 'data science', 'artificial intelligence',
        'machine learning', 'cyber security', 'cybersecurity', 'network engineering', 'internetworking',
        'software development', 'informatics', 'computing', 'web development', 'khoa học máy tính',
        'công nghệ thông tin', 'kỹ thuật phần mềm', 'hệ thống thông tin'
    ],
    'ENG_TECH': [
        'electrical engineering', 'electronics', 'telecommunication', 'telecommunications',
        'mechanical engineering', 'civil engineering', 'industrial engineering', 'chemical engineering',
        'aerospace', 'aeronautics', 'mechatronics', 'automation', 'instrumentation', 'điện tử', 'viễn thông', 'cơ điện tử'
    ],
    'MATH_STAT': [
        'mathematics', 'applied mathematics', 'statistics', 'statistical', 'actuarial',
        'operations research', 'quantitative', 'physics', 'econometrics', 'toán tin', 'toán ứng dụng', 'thống kê'
    ],
    'FIN_ACC_ECON': [
        'finance', 'accounting', 'accountancy', 'economics', 'banking', 'taxation',
        'auditing', 'commerce', 'financial management', 'investment', 'cpa', 'cfa', 'acca', 'tài chính', 'kế toán', 'kinh tế'
    ],
    'BUS_MGMT': [
        'business administration', 'business management', 'management', 'international business',
        'entrepreneurship', 'project management', 'supply chain', 'logistics', 'operations management',
        'organizational leadership', 'strategic management', 'hospitality management', 'quản trị kinh doanh'
    ],
    'MKT_COMM': [
        'marketing', 'public relations', 'communications', 'organizational communication',
        'journalism', 'advertising', 'digital marketing', 'media', 'english', 'literature', 'truyền thông'
    ],
    'HR_PSYCH_LAW': [
        'human resource', 'human resources', 'hrm', 'psychology', 'sociology', 'public administration',
        'judicial administration', 'industrial relations', 'labor relations', 'law', 'legal studies',
        'political science', 'social work', 'quản trị nhân sự', 'luật'
    ]
}

ALL_MAJOR_KEYWORDS = [kw for kws in MAJOR_GROUPS.values() for kw in kws]

DEGREE_ABBR_TO_MAJOR = {
    r'\bmba\b': 'business administration management',
    r'\bbba\b': 'business administration management',
    r'\bmca\b': 'computer applications computer science',
    r'\bbca\b': 'computer applications computer science',
    r'\bb\.?com\b': 'commerce accounting finance',
    r'\bm\.?com\b': 'commerce accounting finance',
    r'\bcpa\b': 'accounting finance',
    r'\bcfa\b': 'finance investment',
}

IGNORE_MAJOR_PHRASES = {
    'n/a', 'none', 'null', 'general', 'high school', 'secondary', 'science', 'arts',
    'engineering', 'technology', 'business', 'any reputed university', 'a reputed university',
    'reputed university', 'any relevant discipline', 'relevant discipline', 'related field',
    'a related field', 'relevant field', 'any discipline', 'accredited college', 'university'
}

def extract_cv_major(text: str, bert_entities: dict = None) -> str:
    """Trích xuất chuyên ngành học tập của ứng viên từ nội dung học vấn hoặc BERT."""
    if not isinstance(text, str) or not text.strip():
        return ""
    found = []
    # 1. Trích từ Degree do BERT bóc tách nếu có (VD: "B.Tech. in Cybersecurity")
    if bert_entities and bert_entities.get("Degree"):
        for deg in bert_entities["Degree"]:
            for m in re.finditer(r'\b(?:in|of)\s+([A-Za-z][A-Za-z\s,&/-]{2,55}?)(?:\s+from\b|\s+at\b|[.;,\n]|$)', deg):
                cand = m.group(1).strip()
                if cand.lower() not in IGNORE_MAJOR_PHRASES:
                    found.append(cand)

    # 2. Quét mẫu ngữ pháp và từ khóa chuyên ngành trong CV
    t_clean = re.sub(r'\[.*?\]', ' ', text)
    for m in re.finditer(r'\b(?:major|degree|bachelor|master|cử\s+nhân|kỹ\s+sư|thạc\s+sĩ)\s+(?:in|of|ngành|chuyên\s+ngành)\s+([A-Za-z\u00C0-\u024F\u1E00-\u1EFF\s,&/-]{2,55}?)(?:\s+from\b|\s+at\b|[.;,\n]|$)', t_clean, flags=re.I):
        cand = m.group(1).strip()
        if cand.lower() not in IGNORE_MAJOR_PHRASES:
            found.append(cand)

    t_low = t_clean.lower()
    for kw in ALL_MAJOR_KEYWORDS:
        if re.search(r'\b' + re.escape(kw) + r'\b', t_low):
            found.append(kw)
    for abbr_pat, mapped_major in DEGREE_ABBR_TO_MAJOR.items():
        if re.search(abbr_pat, t_low):
            found.append(mapped_major)

    unique_majors, seen = [], set()
    for item in found:
        norm = item.strip().lower()
        if norm and len(norm) > 2 and norm not in IGNORE_MAJOR_PHRASES and norm not in seen:
            seen.add(norm)
            unique_majors.append(item.strip())
    return ", ".join(unique_majors[:4])


def extract_job_major(text: str) -> str:
    """Trích xuất ngành học yêu cầu từ mô tả công việc (JD) theo Cell 3 skill_graph_v2.ipynb."""
    if not isinstance(text, str) or not text.strip():
        return ""
    t_low = text.lower()
    edu_sentences = [
        sent for sent in re.split(r'[.\n•●;]', t_low)
        if re.search(r'\b(degree|bachelor|master|ph\.?d|diploma|education|major|b\.?tech|b\.?sc|mba|bba|đại\s+học|cao\s+đẳng|tốt\s+nghiệp)\b', sent)
    ]
    if not edu_sentences:
        return ""
    edu_context = " . ".join(edu_sentences)
    found = [kw for kw in ALL_MAJOR_KEYWORDS if re.search(r'\b' + re.escape(kw) + r'\b', edu_context)]
    for abbr_pat, mapped_major in DEGREE_ABBR_TO_MAJOR.items():
        if re.search(abbr_pat, edu_context):
            found.append(mapped_major)
    for m in re.finditer(r"\b(?:degree|bachelor(?:'s|s)?|master(?:'s|s)?|major|graduate)\s+(?:of\s+\w+\s+)?in\s+([a-z][a-z\s,&/]{2,60}?)(?:\s+or\s+related|\s+from\b|\s+is\b|\s+preferred|\s+required|[,.;\n]|$)", edu_context):
        phrase = m.group(1).strip()
        if phrase and phrase not in IGNORE_MAJOR_PHRASES:
            found.append(phrase)
    seen, unique_majors = set(), []
    for item in found:
        norm = item.strip().lower()
        if norm and len(norm) > 2 and norm not in IGNORE_MAJOR_PHRASES and norm not in seen:
            seen.add(norm)
            unique_majors.append(norm)
    return ", ".join(unique_majors[:6])


def detect_major_groups(s: str) -> set:
    """Xác định nhóm ngành học hoặc nhóm chuyên môn nghề nghiệp (Cell 3 skill_graph_v2.ipynb)."""
    if not isinstance(s, str) or not s.strip():
        return set()
    s = s.lower()
    groups = {grp for grp, kws in MAJOR_GROUPS.items() if any(kw in s for kw in kws)}
    if any(w in s for w in ['developer', 'software', 'engineer', 'programmer', 'devops', 'data', 'it ', 'system', 'network', 'cyber', 'cloud', 'qa', 'test', 'dba', 'frontend', 'backend', 'lập trình']):
        groups.add('CS_IT')
    if any(w in s for w in ['accountant', 'finance', 'financial', 'audit', 'tax', 'treasury', 'controller', 'payroll', 'kế toán', 'tài chính']):
        groups.add('FIN_ACC_ECON')
    if any(w in s for w in ['business development', 'project manager', 'operations', 'director', 'consultant', 'coordinator', 'manager', 'business analyst', 'quản lý']):
        groups.add('BUS_MGMT')
    if any(w in s for w in ['sales', 'marketing', 'account executive', 'brand', 'advertising', 'communications', 'bán hàng']):
        groups.add('MKT_COMM')
    if any(w in s for w in ['hr', 'human resource', 'recruiter', 'recruiting', 'talent', 'benefits', 'training', 'nhân sự']):
        groups.add('HR_PSYCH_LAW')
    return groups


def extract_cv_past_roles(cv_text: str, bert_entities: dict = None) -> str:
    """Trích xuất danh sách các vị trí/chức danh ứng viên đã từng đảm nhiệm trong quá khứ."""
    roles = []
    if bert_entities and bert_entities.get("Designation"):
        roles.extend(bert_entities["Designation"])
    m_exp = re.search(r'(?:work\s+experience|professional\s+experience|experience|kinh\s+nghiệm)(.*?)(?:education|học\s+vấn|skills|kỹ\s+năng|projects|$)', cv_text, flags=re.I | re.S)
    if m_exp:
        exp_lines = [l.strip() for l in m_exp.group(1).splitlines() if l.strip()]
        for line in exp_lines[:15]:
            if re.search(r'\b(engineer|developer|architect|specialist|manager|analyst|tester|lead|consultant)\b', line, re.I) and len(line) < 70:
                roles.append(re.split(r'[-–—|@,]', line)[0].strip())
    seen, uniq = set(), []
    for r in roles:
        rl = r.lower()
        if rl and rl not in seen and len(rl) >= 3 and not re.search(r'\b(?:email|phone|university)\b', rl):
            seen.add(rl)
            uniq.append(r)
    return ", ".join(uniq[:6])


def extract_cv_experience_text(cv_text: str) -> str:
    """Trích xuất khối văn bản mô tả dự án và kinh nghiệm làm việc trong CV."""
    m_exp = re.search(
        r'(?:work\s+experience|professional\s+experience|experience|kinh\s+nghiệm\s+làm\s+việc|kinh\s+nghiệm|dự\s+án)(.*?)(?:education|học\s+vấn|skills|kỹ\s+năng|certifications|chứng\s+chỉ|$)',
        cv_text,
        flags=re.I | re.S
    )
    if m_exp and len(m_exp.group(1).strip()) >= 30:
        return m_exp.group(1).strip()
    return cv_text[:3000]


# 19 đặc trưng chuẩn mực của mô hình HGBR v2 (đúng thứ tự cột X_hgbr trong skill_graph_v2.ipynb)
FEATURE_NAMES = [
    ('bm25_norm', 'Độ khớp từ khóa BM25 (chuẩn hóa 0-1 theo CV)'),
    ('cos_norm', 'Độ tương đồng ngữ nghĩa embedding toàn văn (chuẩn hóa 0-1 theo CV)'),
    ('rrf_bm25', 'Reciprocal rank của BM25: 1/(60 + hạng)'),
    ('rrf_cos', 'Reciprocal rank của cosine: 1/(60 + hạng)'),
    ('bm25_x_cos', 'Tích BM25 x cosine (đồng thuận giữa từ khóa và ngữ nghĩa)'),
    ('bm25_cos_gap', '|BM25 - cosine| (độ lệch giữa 2 tín hiệu)'),
    ('kg_direct_jaccard', 'Jaccard kỹ năng khớp trực tiếp'),
    ('kg_soft_coverage', 'Độ bao phủ kỹ năng mềm qua Skill Graph 1-hop'),
    ('kg_missing_ratio', 'Tỷ lệ kỹ năng job hoàn toàn không có/không liên quan trong CV'),
    ('kg_related_bonus', 'Phần bao phủ tăng thêm nhờ kỹ năng liên đới (soft_coverage - jaccard)'),
    ('edu_gap', 'Chênh lệch cấp bậc học vấn CV - Job'),
    ('edu_meet', 'Đạt cấp bậc học vấn tối thiểu (1 = đạt)'),
    ('edu_major_job_match', 'Độ liên quan giữa ngành học của CV và ngành học Job yêu cầu (0-1; không yêu cầu ngành = 1.0, thiếu TT = 0.5)'),
    ('edu_major_title_match', 'Độ match giữa ngành học của CV và vị trí ứng tuyển job_title (0-1; thiếu TT = 0.5)'),
    ('exp_project_match', 'Độ match giữa dự án/kinh nghiệm đã làm trong CV và yêu cầu kinh nghiệm/dự án trong JD (0-1)'),
    ('exp_title_match', 'Độ match giữa các vị trí ứng viên đã từng làm và job_title (0-1)'),
    ('exp_title_years_match', 'Độ khớp kết hợp vị trí từng làm, số năm đã làm và số năm kinh nghiệm Job yêu cầu (0-1)'),
    ('asym_exp', 'Chênh lệch năm kinh nghiệm bất đối xứng (thiếu bị phạt x1.5, dư tối đa +2)'),
    ('exp_track_match', 'Độ tương thích nhánh kinh nghiệm chuyên môn (Role Track Alignment)')
]


# ==============================================================================
# CÁC HÀM & LỚP TỪ PIPELINE SKILL_GRAPH_V2.IPYNB (FastBM25, Sub-track)
# ==============================================================================

class FastBM25:
    """Bộ truy hồi từ vựng BM25 vector hóa trên ma trận thưa (Cell 9 skill_graph_v2.ipynb)."""
    def __init__(self, k1=1.5, b=0.75, min_df=2, stop_words='english'):
        self.k1 = k1
        self.b = b
        self.vectorizer = CountVectorizer(stop_words=stop_words, min_df=min_df)

    def fit(self, corpus_list, job_ids):
        self.job_ids = list(job_ids)
        try:
            X = self.vectorizer.fit_transform(corpus_list)
        except ValueError:
            self.vectorizer = CountVectorizer(stop_words=None, min_df=1)
            X = self.vectorizer.fit_transform(corpus_list)
        N, V = X.shape
        doc_len = np.array(X.sum(axis=1)).flatten()
        avgdl = doc_len.mean() if len(doc_len) > 0 else 1.0
        df_w = np.bincount(X.indices, minlength=V)
        idf = np.maximum(np.log((N - df_w + 0.5) / (df_w + 0.5) + 1.0), 0.0)
        rows, cols = X.nonzero()
        tf = X.data
        len_norm = 1.0 - self.b + self.b * (doc_len[rows] / (avgdl + 1e-8))
        bm25_weights = (tf * (self.k1 + 1.0)) / (tf + self.k1 * len_norm) * idf[cols]
        self.bm25_matrix = csr_matrix((bm25_weights, (rows, cols)), shape=(N, V), dtype=np.float32)
        return self

    def batch_query(self, query_list):
        X_q = self.vectorizer.transform(query_list)
        X_q.data = np.ones_like(X_q.data, dtype=np.float32)
        return X_q.dot(self.bm25_matrix.T).toarray()


def get_job_track(t: str) -> str:
    """Phân nhánh công việc IT theo taxonomy trong Cell 11 skill_graph_v2.ipynb."""
    t = str(t).lower()
    if any(k in t for k in ['manager', 'director', 'coordinator', 'program manager', 'project manager', 'operations manager', 'sourcing', 'trưởng nhóm', 'leader', 'quản lý']):
        return 'MGMT'
    if any(k in t for k in ['auditor', 'compliance', 'security', 'analyst', 'consultant', 'phân tích', 'ba ', 'business analyst']):
        return 'GOV'
    if any(k in t for k in ['support', 'help desk', 'helpdesk', 'technician', 'desktop', 'service', 'hardware', 'field', 'hỗ trợ']):
        return 'SUPPORT'
    if any(k in t for k in ['system administrator', 'administrator', 'network', 'system', 'hạ tầng', 'mạng']):
        return 'SYSADMIN'
    return 'GENERAL'


def get_cv_track(t: str) -> str:
    """Phân nhánh mục tiêu nghề nghiệp của CV theo taxonomy trong Cell 11 skill_graph_v2.ipynb."""
    t = str(t).lower()
    if any(k in t for k in ['civil', 'mechanical', 'trade marketing', 'administrative', 'manger (administrative)', 'hành chính']):
        return 'NON_IT'
    if any(k in t for k in ['network', 'system administrator', 'service desk', 'desktop', 'helpdesk', 'it support', 'hạ tầng']):
        return 'SYSADMIN_SUPPORT'
    if any(k in t for k in ['data engineer', 'data science', 'machine learning', 'ai engineer', 'generative ai', 'dba', 'database', 'ai ', 'data']):
        return 'DATA_AI'
    if any(k in t for k in ['ios', 'software engineer', 'developer', 'frontend', 'backend', 'fullstack', 'full-stack', 'lập trình']):
        return 'DEV'
    if any(k in t for k in ['internal control', 'audit', 'compliance', 'security', 'ba ', 'business analyst']):
        return 'GOV'
    return 'OTHER'


def extract_target_position(cv_text: str, bert_entities: dict = None) -> str:
    """
    Trích xuất chức danh / vị trí ứng tuyển mong muốn:
    1. Ưu tiên nhãn trực tiếp (Target position:, Vị trí ứng tuyển:, Role:...)
    2. Sử dụng nhãn Designation do mô hình BERT Token Classification nhận diện
    3. Quét các dòng đầu của CV đối sánh với taxonomy vị trí nghề nghiệp
    """
    if not isinstance(cv_text, str) or not cv_text.strip():
        return "Software Engineer"

    # 1. Nếu có nhãn khai báo trực tiếp (Target position:, Vị trí ứng tuyển:, Role:...)
    m_inline = re.search(
        r'(?:^|\n)\s*(?:target\s+position|position|vị\s+trí\s+ứng\s+tuyển|vị\s+trí|chức\s+danh|role)\s*[:\-]\s*([^\n]+)',
        cv_text[:600],
        flags=re.I
    )
    if m_inline:
        cand = m_inline.group(1).strip()
        cand = re.split(r'\b(?:objective|summary|profile|skills|education|experience)\s*:', cand, flags=re.I)[0].strip()
        if cand:
            return cand

    # 2. Sử dụng nhãn Designation do BERT Token Classification nhận diện
    if bert_entities and bert_entities.get("Designation"):
        desigs = bert_entities["Designation"]
        valid_desigs = [
            d.strip() for d in desigs
            if len(d.strip()) >= 3 and len(d.split()) <= 6 and not re.search(r'\b(?:email|phone|university|college|gpa)\b', d.lower())
        ]
        if valid_desigs:
            return valid_desigs[0]

    lines = [line.strip() for line in cv_text.splitlines() if line.strip()]
    role_kws = [
        'developer', 'engineer', 'tester', 'qa', 'testing', 'analyst', 'designer', 'manager',
        'architect', 'scientist', 'data science', 'cybersecurity', 'security', 'devops', 'sre',
        'mlops', 'product management', 'marketing', 'sales', 'accountant', 'finance', 'auditor',
        'hr', 'human resource', 'recruiter', 'consultant', 'director', 'coordinator', 'specialist',
        'administrator', 'software professional', 'cybersecurity professional', 'it professional',
        'intern', 'fresher', 'lập trình', 'chuyên viên', 'nhân viên', 'kỹ sư', 'quản lý'
    ]
    role_pattern = re.compile(
        r'\b(?:' + '|'.join(re.escape(k) for k in role_kws) + r')\b',
        flags=re.I
    )
    degree_pattern = re.compile(
        r'\b(?:b\.?tech|m\.?tech|b\.?sc|m\.?sc|b\.?a\.?|m\.?b\.?a|ph\.?d|bachelor|master|university|college|institute|đại\s+học|cao\s+đẳng|cử\s+nhân|thạc\s+sĩ|tiến\s+sĩ)\b',
        flags=re.I
    )

    def clean_role_line(s: str) -> str:
        parts = [p.strip() for p in re.split(r'\s*[·|—–]\s*', s) if p.strip()]
        for p in parts:
            if role_pattern.search(p):
                s = p
                break
        else:
            s = parts[0] if parts else s
        s = re.split(r'\s+\b(?:with|having|experienced\s+in|specializing\s+in)\b\s+', s, maxsplit=1, flags=re.I)[0]
        s = re.sub(r'\s+\b(?:19|20)\d{2}(?:-\d{2})?\b.*$', '', s).strip(' ,.-|·')
        return s

    for line in lines[:12]:
        l_low = line.lower()
        if '@' in l_low or 'http://' in l_low or 'https://' in l_low:
            continue
        if degree_pattern.search(l_low):
            continue
        if role_pattern.search(l_low) and len(line) < 160:
            cleaned = clean_role_line(line)
            if len(cleaned) >= 2:
                return cleaned

    return lines[1] if len(lines) > 1 else (lines[0] if lines else "Software Engineer")


def extract_skills_from_text_and_ner(cv_text: str, bert_entities: dict = None, all_skills: set = None) -> set:
    """
    Trích xuất kỹ năng ứng viên bằng sự kết hợp khoa học giữa:
    1. Mô hình Deep Learning BERT Token Classification (nhãn B-Skills, I-Skills).
    2. Bộ phân tích cú pháp phân vùng mục Skills/Technical Skills bằng Regex.
    3. Bộ bóc tách cụm công nghệ theo cấu trúc ngữ pháp hành động ('using X', 'expert in X').
    4. Ánh xạ từ đồng nghĩa & đối chiếu với tập đỉnh tri thức kỹ năng (all_skills).
    Loại bỏ hoàn toàn cửa sổ trượt N-gram mò mẫm trên toàn bộ văn bản.
    """
    candidates = []

    # 1. Kỹ năng được BERT nhận diện trong ngữ cảnh
    if bert_entities and "Skills" in bert_entities:
        candidates.extend(bert_entities["Skills"])

    # 2. Kỹ năng được khai báo trong phân vùng Skills / Technologies bằng Regex
    ner_pipe = get_cv_ner_pipeline()
    if ner_pipe and "extract_skills_text" in ner_pipe:
        sec_skills = ner_pipe["extract_skills_text"](cv_text)
        if sec_skills:
            candidates.extend(sec_skills)
    else:
        m_sk = re.search(
            r'\b(?:technical\s+skills|key\s+skills|core\s+competencies|skills|kỹ\s+năng)\s*[:\n](.*?)(?:\b(?:education|experience|work\s+experience|professional\s+experience|projects|certifications|học\s+vấn|kinh\s+nghiệm)\b|$)',
            cv_text,
            flags=re.I | re.S
        )
        if m_sk:
            candidates.extend(re.split(r'[,;•|/\n]+', m_sk.group(1)))

    # 3. Kỹ năng công nghệ xuất hiện theo cấu trúc ngữ pháp hành động ('using X', 'built with X', 'expert in X')
    action_matches = re.findall(
        r'\b(?:using|with|expert\s+in|expertise\s+in|proficient\s+in|specializing\s+in|trained\s+in|built\s+with)\s+([A-Za-z0-9+#./_]+(?:\s*,\s*[A-Za-z0-9+#./_]+)*)',
        cv_text,
        flags=re.I
    )
    for am in action_matches:
        # Tách bỏ các mệnh đề phân từ sau dấu phẩy (VD: ', improving...', ', ensuring...')
        am_clean = re.split(r'\s*,\s*(?:reducing|improving|ensuring|increasing|achieving|managing|identifying|delivering)\b', am, flags=re.I)[0]
        candidates.extend(am_clean.split(','))

    # 4. Làm sạch & Chuẩn hóa thực thể (Entity Normalization & Graph Linking)
    clean_skills = set()
    for raw in candidates:
        if not raw or not isinstance(raw, str):
            continue
        # Bỏ tiền tố phân loại như "Programming Languages:", "Frameworks & Backend:"
        s = re.sub(
            r'^(?:programming\s+languages?|languages?|frameworks?|databases?|tools?|devops(?:\s+&\s+tools)?|backend|frontend|technologies|libraries|skills)\s*:\s*',
            '',
            raw.strip(),
            flags=re.I
        )
        items = re.split(r'[,;•|/\n]+|\s+and\s+|\s+và\s+', s)
        for item in items:
            token = item.strip().lower()
            if not token or len(token) <= 1 or token in GENERIC_NOISE_TOKENS:
                continue

            # Ánh xạ từ đồng nghĩa
            if token in SKILL_SYNONYMS:
                for syn in SKILL_SYNONYMS[token]:
                    if all_skills is None or syn in all_skills:
                        clean_skills.add(syn)
                continue

            # Đối chiếu trực tiếp với từ điển Graph
            if all_skills is None or token in all_skills:
                clean_skills.add(token)
                continue

            # Xử lý trường hợp chuỗi dính nhiều từ đơn (VD: 'Go Python SQL R')
            sub_words = [w.strip() for w in token.split() if len(w.strip()) >= 2]
            for w in sub_words:
                if w in SKILL_SYNONYMS:
                    for syn in SKILL_SYNONYMS[w]:
                        if all_skills is None or syn in all_skills:
                            clean_skills.add(syn)
                elif all_skills is None or w in all_skills:
                    if w not in GENERIC_NOISE_TOKENS:
                        clean_skills.add(w)

    return clean_skills


def extract_cv_entities(cv_text: str, all_skills: set = None) -> dict:
    """
    Hàm bóc tách thực thể trung tâm (Master Information Extraction Function)
    kết hợp BERT Token Classification + Regex chuyên sâu:
    - Bóc tách: Target Position, Skills, Education Level, Years of Experience, Name, Email, Phone.
    """
    ner_pipe = get_cv_ner_pipeline()
    bert_entities = {}
    if ner_pipe and "parse_cv_text" in ner_pipe:
        try:
            bert_entities = ner_pipe["parse_cv_text"](cv_text)
        except Exception as e:
            print(f"[CvNER] Lỗi khi chạy suy luận BERT NER: {e}")
            bert_entities = {}

    target_pos = extract_target_position(cv_text, bert_entities=bert_entities)
    edu_level = parse_edu_level(cv_text, bert_entities=bert_entities)
    years_exp = extract_years_experience(cv_text, bert_entities=bert_entities)
    skills = extract_skills_from_text_and_ner(cv_text, bert_entities=bert_entities, all_skills=all_skills)
    cv_major = extract_cv_major(cv_text, bert_entities=bert_entities)
    cv_major_groups = detect_major_groups(cv_major)
    cv_past_roles = extract_cv_past_roles(cv_text, bert_entities=bert_entities)
    cv_exp_text = extract_cv_experience_text(cv_text)

    return {
        "target_position": target_pos,
        "edu_level": edu_level,
        "edu_label": EDU_LABELS.get(edu_level, "Chưa rõ"),
        "years_experience": years_exp,
        "skills": skills,
        "cv_major": cv_major,
        "cv_major_groups": cv_major_groups,
        "cv_past_roles": cv_past_roles,
        "cv_exp_text": cv_exp_text,
        "name": bert_entities.get("Name", [""])[0] if bert_entities.get("Name") else "",
        "email": bert_entities.get("Email Address", []),
        "phone": bert_entities.get("Phone", []),
        "bert_entities": bert_entities
    }


class SkillKnowledgeGraphEngine:
    def __init__(self, data_path: Union[Path, str, List] = None, data_paths: List[Union[Path, str]] = None):
        if data_paths is not None:
            self.data_paths = [Path(p) for p in data_paths]
        elif data_path is not None:
            if isinstance(data_path, (list, tuple)):
                self.data_paths = [Path(p) for p in data_path]
            else:
                self.data_paths = [Path(data_path)]
        else:
            self.data_paths = []
        self.data_path = self.data_paths[0] if self.data_paths else Path()
        self.jobs = []
        self.all_skills = set()
        self.topcv_skills = set()
        self.skill_adj = defaultdict(dict)
        self.graph = nx.Graph()
        self._viz_cache = {}
        self._load_and_build()

    def _get_data_signature(self, cv_csv: Path, job_csv: Path) -> tuple:
        def fstat(p: Path):
            if p.exists():
                return (p.stat().st_size,)
            return (0,)
        data_stats = tuple(fstat(p) for p in self.data_paths)
        return ("v4_multi_domain_unified_skill_graph_npmi_0.15_norm", data_stats, fstat(cv_csv), fstat(job_csv))

    def _prepare_v2_job_features(self):
        """Khởi tạo và chuẩn bị các trường đặc trưng nâng cao v2 (Major, Title groups, Experience BM25 & Major Embs)."""
        job_exp_texts = []
        job_majors = []
        for j in self.jobs:
            if 'job_major' not in j:
                edu_full = (str(j.get('education', '')) + " " + str(j.get('requirements', '')) + " " + str(j.get('description', '')))
                j['job_major'] = extract_job_major(edu_full)
                j['job_major_groups'] = detect_major_groups(j['job_major'])
                j['job_title_groups'] = detect_major_groups(j.get('job_title', ''))
                j['job_exp_text'] = f"Requirements: {j.get('requirements', '')} Experience: {j.get('experience', '')}"
            job_exp_texts.append(j.get('job_exp_text', ''))
            job_majors.append(j.get('job_major', ''))

        job_ids = [j['job_id'] for j in self.jobs]
        if not hasattr(self, 'bm25_exp') or self.bm25_exp is None:
            self.bm25_exp = FastBM25(k1=1.5, b=0.75, min_df=1, stop_words='english').fit(job_exp_texts, job_ids)

        if not hasattr(self, 'job_major_embs') or self.job_major_embs is None:
            self.job_major_embs = self.embed_model.encode(job_majors, batch_size=64, show_progress_bar=False, normalize_embeddings=True)

    def _load_and_build(self):
        t0 = time.time()
        app_dir = Path(__file__).resolve().parent
        cache_path = app_dir / "skill_graph_cache.joblib"
        gbdt_v5_path = app_dir / "gbdt_skill_graph_v5_sw_boot.joblib"
        gbdt_v3_path = app_dir / "gbdt_skill_graph_v3.joblib"
        gbdt_v2_path = app_dir / "gbdt_skill_graph_v2.joblib"
        gbdt_v1_path = app_dir / "gbdt_skill_graph_edu.joblib"
        gbdt_path = (
            gbdt_v5_path if gbdt_v5_path.exists()
            else (gbdt_v3_path if gbdt_v3_path.exists() else (gbdt_v2_path if gbdt_v2_path.exists() else gbdt_v1_path))
        )

        nonamee_dir = app_dir.parent / "data" / "nonamee"
        cv_csv = nonamee_dir / "cv.csv"
        job_csv = nonamee_dir / "job.csv"
        current_sig = self._get_data_signature(cv_csv, job_csv)

        # Thử nạp nhanh từ file cache đã lưu sẵn (skill_graph_cache.joblib)
        if cache_path.exists():
            try:
                cached = joblib.load(cache_path)
                if isinstance(cached, dict):
                    cache_graph = cached.get("graph")
                    is_rich_graph = hasattr(cache_graph, "number_of_edges") and cache_graph.number_of_edges() > 10000
                    sig_match = (cached.get("signature") == current_sig)
                    
                    # Nạp ngay nếu chữ ký khớp hoặc nếu máy thiếu dữ liệu nonamee thô (cv.csv) nhưng có sẵn file cache đồ thị đầy đủ
                    if sig_match or (not cv_csv.exists() and is_rich_graph) or is_rich_graph:
                        self.jobs = cached["jobs"]
                        self.all_skills = cached["all_skills"]
                        self.topcv_skills = cached["topcv_skills"]
                        self.skill_adj = defaultdict(dict, cached["skill_adj"])
                        self.graph = cache_graph
                        self.bm25 = cached["bm25"]
                        self.job_embs = cached["job_embs"]
                        self.job_title_embs = cached["job_title_embs"]
                        self.embed_model = SentenceTransformer('all-MiniLM-L6-v2')
                        self.gbdt_model = joblib.load(gbdt_path) if gbdt_path.exists() else None
                        self._prepare_v2_job_features()
                        reason = "chữ ký khớp" if sig_match else "pre-computed rich graph (>10k edges)"
                        print(
                            f"[SkillGraph] Nạp nhanh từ cache ({cache_path.name}) [{reason}] trong {time.time() - t0:.2f}s: "
                            f"{len(self.jobs)} jobs | {self.graph.number_of_nodes()} nút, {self.graph.number_of_edges()} cạnh. "
                            f"(GBDT v2: {self.gbdt_model is not None})"
                        )
                        return
            except Exception as e:
                print(f"[SkillGraph] Không thể đọc cache, tiến hành tính toán lại: {e}")

        # 1. Đọc dữ liệu từ tất cả các file JSON (IT, Marketing, Finance, ...)
        raw_jobs = []
        seen_job_ids = set()
        for p in self.data_paths:
            if p.exists():
                try:
                    with open(p, 'r', encoding='utf-8') as f:
                        file_jobs = json.load(f)
                        for j in file_jobs:
                            jid = j.get('job_id')
                            if jid:
                                if jid in seen_job_ids:
                                    continue
                                seen_job_ids.add(jid)
                            raw_jobs.append(j)
                except Exception as e:
                    print(f"[SkillGraph] Không thể đọc file dữ liệu {p}: {e}")

        def detect_domain_from_job(j):
            d = j.get("domain", "")
            t = str(j.get("job_title", "")).lower()
            d_str = (" ".join(d) if isinstance(d, list) else str(d)).lower()
            if any(k in d_str or k in t for k in ["marketing", "quảng cáo", "seo", "content", "media", "ads", "kol", "copywriter"]):
                return "Marketing"
            if any(k in d_str or k in t for k in ["tài chính", "ngân hàng", "kế toán", "kiểm toán", "tín dụng", "chứng khoán", "bảo hiểm", "thuế", "nợ", "finance", "bank"]):
                return "Finance"
            if any(k in d_str or k in t for k in ["nhân sự", "hr", "recruitment", "tuyển dụng"]):
                return "HR"
            if any(k in d_str or k in t for k in ["sales", "bán hàng", "kinh doanh", "telesales"]):
                return "Sales"
            return "IT"

        DATASET_CATEGORY_MAP = {
            "INFORMATION-TECHNOLOGY": "IT",
            "IT": "IT",
            "SALES": "Sales",
            "FINANCE": "Finance",
            "HR": "HR",
            "BUSINESS-DEVELOPMENT": "Business Development",
            "BUSINESS DEVELOPMENT": "Business Development",
            "MARKETING": "Marketing",
            "DIGITAL MARKETING": "Marketing",
        }

        cooccur = defaultdict(lambda: defaultdict(int))
        cv_dom_docs = defaultdict(int)
        job_dom_docs = defaultdict(int)
        cv_skill_dom = defaultdict(lambda: defaultdict(int))
        job_skill_dom = defaultdict(lambda: defaultdict(int))
        skill_domain_counts = defaultdict(lambda: defaultdict(int))
        skill_doc_freq = defaultdict(int)
        total_docs_count = 0
        topcv_skills = set()

        for j in raw_jobs:
            raw_list = j.get('skills_required', []) + j.get('skills_recommended', [])
            clean_j_skills = set()
            for rs in raw_list:
                for token in normalize_skill_tokens(rs):
                    clean_j_skills.add(token)

            # Bổ sung trích xuất từ description / requirements nếu danh sách kỹ năng trống
            if not clean_j_skills:
                content = (j.get('description', '') + ' ' + j.get('requirements', '')).lower()
                common_tech = ['python', 'java', 'sql', 'javascript', 'react', 'nodejs', 'docker', 'api', 
                               'aws', 'linux', 'git', 'software testing', 'test case', 'figma', 'html', 'css', 'c#', 'c/c++', 'php']
                for kw in common_tech:
                    if kw in content:
                        clean_j_skills.add(kw)

            # Chuẩn hóa location và salary
            loc_list = j.get('location', [])
            cities = []
            for loc in loc_list:
                city = loc.split(':')[0].strip()
                if city and city not in cities:
                    cities.append(city)

            job_dom = detect_domain_from_job(j)
            job_entry = {
                'job_id': j.get('job_id', ''),
                'job_title': j.get('job_title', 'Vị trí tuyển dụng'),
                'domain': job_dom,
                'raw_domain': j.get('domain', ''),
                'company_name': j.get('company_name', 'Doanh nghiệp ẩn danh'),
                'company_link': j.get('company_link', '#'),
                'salary': j.get('salary', 'Thoả thuận'),
                'location': loc_list,
                'cities': cities,
                'experience': j.get('experience', 'Không yêu cầu'),
                'years_required': extract_years_experience(j.get('experience', '')),
                'working_type': j.get('working_type', 'Toàn thời gian'),
                'application_link': j.get('application_link', '#'),
                'description': j.get('description', ''),
                'requirements': j.get('requirements', ''),
                'education': j.get('education', 'Không yêu cầu'),
                'edu_level': parse_edu_level(j.get('education', '') or j.get('requirements', '') or j.get('description', '')),
                'skill_set': clean_j_skills
            }
            self.jobs.append(job_entry)
            topcv_skills.update(clean_j_skills)
            self.all_skills.update(clean_j_skills)

            if clean_j_skills:
                total_docs_count += 1
                job_dom_docs[job_dom] += 1
                for s in clean_j_skills:
                    skill_doc_freq[s] += 1
                    job_skill_dom[s][job_dom] += 1
                    skill_domain_counts[s][job_dom] += 1

                # Đếm đồng xuất hiện trên dữ liệu TopCV (cửa sổ trượt 20)
                s_list = sorted(list(clean_j_skills))
                for i in range(len(s_list)):
                    for k in range(i + 1, min(len(s_list), i + 20)):
                        s1, s2 = s_list[i], s_list[k]
                        cooccur[s1][s2] += 1
                        cooccur[s2][s1] += 1

        # 2. Học tự động ma trận đồng xuất hiện & phân bố 5 lĩnh vực (IT, Sales, Finance, HR, Business Development) từ cv.csv & job.csv
        corpus_records = []
        if cv_csv.exists():
            try:
                df_cv_skills = pd.read_csv(cv_csv, usecols=['inferred_category', 'clean_skills'])
                for cat_raw, raw_cell in zip(df_cv_skills['inferred_category'], df_cv_skills['clean_skills']):
                    corpus_records.append(("cv", cat_raw, raw_cell))
            except Exception as e:
                print(f"[SkillGraph] Không thể đọc cv.csv: {e}")
        if job_csv.exists():
            try:
                df_job_skills = pd.read_csv(job_csv, usecols=['category', 'clean_skills'])
                for cat_raw, raw_cell in zip(df_job_skills['category'], df_job_skills['clean_skills']):
                    corpus_records.append(("job", cat_raw, raw_cell))
            except Exception as e:
                print(f"[SkillGraph] Không thể đọc job.csv: {e}")

        for src_type, cat_raw, raw_cell in corpus_records:
            if not isinstance(raw_cell, str) or not raw_cell.strip():
                continue
            parsed_tokens = parse_clean_skills_cell(raw_cell)
            if not parsed_tokens:
                continue

            dom = DATASET_CATEGORY_MAP.get(str(cat_raw).strip().upper(), "IT")

            # Làm sạch token kỹ năng
            doc_skills = set()
            for tok in parsed_tokens:
                for norm_tok in normalize_skill_tokens(tok):
                    doc_skills.add(norm_tok)

            if doc_skills:
                total_docs_count += 1
                self.all_skills.update(doc_skills)
                if src_type == "job":
                    job_dom_docs[dom] += 1
                    for s in doc_skills:
                        skill_doc_freq[s] += 1
                        job_skill_dom[s][dom] += 1
                        skill_domain_counts[s][dom] += 1
                else:
                    cv_dom_docs[dom] += 1
                    for s in doc_skills:
                        skill_doc_freq[s] += 1
                        cv_skill_dom[s][dom] += 1
                        skill_domain_counts[s][dom] += 1

                s_list = sorted(list(doc_skills))
                for i in range(len(s_list)):
                    for k in range(i + 1, min(len(s_list), i + 20)):
                        s1, s2 = s_list[i], s_list[k]
                        cooccur[s1][s2] += 1
                        cooccur[s2][s1] += 1

        # 3. Xây dựng Skill Knowledge Graph với NPMI (Normalized Pointwise Mutual Information - Bouma 2009)
        # Ngưỡng chọn lọc quan hệ ngữ nghĩa: NPMI >= 0.15
        NPMI_THRESHOLD = 0.15
        N_docs = max(1, total_docs_count)

        self.topcv_skills = set(topcv_skills)
        all_domains = ["IT", "Sales", "Finance", "HR", "Business Development", "Marketing"]

        for s in self.all_skills:
            d_counts = skill_domain_counts.get(s, {})
            tot_cv = sum(cv_skill_dom[s].values())
            it_cv = cv_skill_dom[s].get("IT", 0)
            if (tot_cv >= 10 and (it_cv / tot_cv) >= 0.78) or (s in topcv_skills and it_cv >= 20):
                primary_dom = "IT"
            elif d_counts:
                scores = {}
                for d in all_domains:
                    j_tf = job_skill_dom[s].get(d, 0) / max(1, job_dom_docs[d])
                    c_tf = cv_skill_dom[s].get(d, 0) / (max(1, cv_dom_docs[d]) ** 0.75)
                    scores[d] = j_tf * 3.0 + c_tf
                primary_dom = max(all_domains, key=lambda d: (scores[d], d_counts.get(d, 0)))
            else:
                primary_dom = "IT"

            self.graph.add_node(
                s,
                cluster=primary_dom,
                domains=sorted(list(d_counts.keys())) if d_counts else ["IT"],
                domain_counts=dict(d_counts)
            )

        for s1 in list(self.all_skills):
            f1 = skill_doc_freq[s1]
            if f1 == 0:
                continue
            p1 = f1 / N_docs
            for s2, cnt in cooccur[s1].items():
                f2 = skill_doc_freq[s2]
                if f2 == 0 or cnt < 1:
                    continue
                p2 = f2 / N_docs
                p12 = cnt / N_docs

                # Công thức NPMI (Bouma 2009)
                pmi = np.log2(p12 / (p1 * p2))
                denom = -np.log2(p12)
                npmi = pmi / denom if denom > 0 else 0.0

                if npmi >= NPMI_THRESHOLD:
                    w = round(float(np.clip(npmi, 0.0, 1.0)), 4)
                    self.skill_adj[s1][s2] = max(self.skill_adj[s1].get(s2, 0.0), w)
                    self.skill_adj[s2][s1] = max(self.skill_adj[s2].get(s1, 0.0), w)
                    if s1 < s2:
                        self.graph.add_edge(s1, s2, weight=w, npmi=w, count=cnt)

        print(f"[SkillGraph] Xây dựng đồ thị NPMI (threshold={NPMI_THRESHOLD}) hoàn tất trong {time.time() - t0:.2f}s: {len(self.jobs)} jobs | Skill Knowledge Graph: {self.graph.number_of_nodes()} nút, {self.graph.number_of_edges()} cạnh.")

        # 4. Khởi tạo Pipeline ML từ skill_graph.ipynb: FastBM25 + SentenceTransformer + GBDT Ranker
        for j in self.jobs:
            j['job_text'] = f"Job title: {j['job_title']} Skills: {', '.join(sorted(j['skill_set']))} Description: {j['description']} Requirements: {j['requirements']}"

        job_texts = [j['job_text'] for j in self.jobs]
        job_titles = [j['job_title'] for j in self.jobs]
        job_ids = [j['job_id'] for j in self.jobs]

        self.bm25 = FastBM25(k1=1.5, b=0.75, min_df=2, stop_words='english').fit(job_texts, job_ids)

        print("[SkillGraph] Đang nạp mô hình SentenceTransformer ('all-MiniLM-L6-v2') & GBDT Ranker...")
        self.embed_model = SentenceTransformer('all-MiniLM-L6-v2')
        self.job_embs = self.embed_model.encode(job_texts, batch_size=64, show_progress_bar=False, normalize_embeddings=True)
        self.job_title_embs = self.embed_model.encode(job_titles, batch_size=64, show_progress_bar=False, normalize_embeddings=True)

        self.gbdt_model = joblib.load(gbdt_path) if gbdt_path.exists() else None
        self._prepare_v2_job_features()

        # 5. Lưu cache đồ thị + trọng số + chỉ mục xuống đĩa để các lần chạy sau nạp tức thì
        should_save = True
        if cache_path.exists():
            try:
                old_cache = joblib.load(cache_path)
                if isinstance(old_cache, dict):
                    old_g = old_cache.get("graph")
                    old_edges = old_g.number_of_edges() if (old_g is not None and hasattr(old_g, "number_of_edges")) else 0
                    if old_edges > 10000 and self.graph.number_of_edges() < 10000:
                        should_save = False
                        print(f"[SkillGraph] Giữ nguyên cache hiện có ({old_edges} cạnh), không ghi đè đồ thị mới ít cạnh ({self.graph.number_of_edges()} cạnh) do thiếu dữ liệu raw.")
            except Exception:
                pass

        if should_save:
            try:
                joblib.dump({
                    "signature": current_sig,
                    "jobs": self.jobs,
                    "all_skills": self.all_skills,
                    "topcv_skills": self.topcv_skills,
                    "skill_adj": dict(self.skill_adj),
                    "graph": self.graph,
                    "bm25": self.bm25,
                    "job_embs": self.job_embs,
                    "job_title_embs": self.job_title_embs,
                }, cache_path, compress=3)
                print(f"[SkillGraph] Đã lưu sẵn trọng số đồ thị & chỉ mục vào {cache_path.name}!")
            except Exception as e:
                print(f"[SkillGraph] Không thể lưu cache đồ thị: {e}")

        print(f"[SkillGraph] Pipeline ML sẵn sàng! (GBDT loaded: {self.gbdt_model is not None})")


    def get_graph_visualization_data(
        self,
        min_weight: float = 0.5,
        search_skill: str = "",
        max_nodes: int = 80,
        top_k_edges: int = 4,
        domain: str = "all"
    ) -> dict:
        """Trích xuất dữ liệu nút và cạnh của Đồ thị Tri thức Kỹ năng (Skill Knowledge Graph)."""
        search_skill = search_skill.strip().lower()
        domain_filter = domain.strip() if domain else "all"
        if domain_filter.lower() in ("", "all", "tất cả"):
            domain_filter = "all"

        cache_key = (round(float(min_weight), 3), search_skill, int(max_nodes), int(top_k_edges), domain_filter)
        if cache_key in self._viz_cache:
            return self._viz_cache[cache_key]

        active_graph = self.graph
        active_skills = self.all_skills
        active_adj = self.skill_adj

        # Thống kê tổng số nút của từng lĩnh vực trong toàn bộ đồ thị
        domain_totals = defaultdict(int)
        for n in active_graph.nodes:
            c = active_graph.nodes[n].get("cluster", "IT")
            domain_totals[c] += 1

        if domain_filter != "all":
            candidate_skills = {
                n for n in active_skills
                if n in active_graph.nodes and active_graph.nodes[n].get("cluster") == domain_filter
            }
        else:
            candidate_skills = set(active_skills)

        def edge_sort_key(node_a, item):
            nb, w = item
            cnt = active_graph[node_a][nb].get("count", 1) if active_graph.has_edge(node_a, nb) else 1
            return (w, cnt)

        k_limit = top_k_edges if top_k_edges and top_k_edges > 0 else 999999
        degrees_dict = dict(active_graph.degree())

        # Nếu người dùng tìm kiếm 1 kỹ năng cụ thể: lấy ego-network (1-hop) quanh kỹ năng đó
        if search_skill:
            matched_roots = [s for s in candidate_skills if search_skill in s]
            selected_nodes = set(matched_roots)
            for r in matched_roots:
                neighs = [
                    (nb, w) for nb, w in active_adj.get(r, {}).items()
                    if (domain_filter == "all" or nb in candidate_skills)
                ]
                neighs_sorted = sorted(neighs, key=lambda x: edge_sort_key(r, x), reverse=True)[:k_limit]
                for nb_node, w in neighs_sorted:
                    if w >= min_weight:
                        selected_nodes.add(nb_node)
        else:
            if domain_filter != "all":
                def domain_node_rank(n):
                    in_dom_deg = sum(1 for nb, w in active_adj.get(n, {}).items() if nb in candidate_skills and w >= min_weight)
                    dom_cnt = active_graph.nodes[n].get("domain_counts", {}).get(domain_filter, 0)
                    return (in_dom_deg, dom_cnt, degrees_dict.get(n, 0))

                ranked_dom_nodes = sorted(candidate_skills, key=domain_node_rank, reverse=True)
                selected_nodes = set(ranked_dom_nodes[:max_nodes])
            else:
                by_domain = defaultdict(list)
                for n, deg in sorted(active_graph.degree(), key=lambda x: x[1], reverse=True):
                    if deg > 0:
                        c = active_graph.nodes[n].get("cluster", "IT")
                        by_domain[c].append(n)

                selected_nodes = set()
                num_domains = max(1, len(by_domain))
                quota_per_domain = max(4, max_nodes // (num_domains + 2))
                for c, n_list in by_domain.items():
                    for n in n_list[:quota_per_domain]:
                        if len(selected_nodes) < max_nodes:
                            selected_nodes.add(n)

                if len(selected_nodes) < max_nodes:
                    for n, deg in sorted(active_graph.degree(), key=lambda x: x[1], reverse=True):
                        if deg > 0 and n not in selected_nodes:
                            selected_nodes.add(n)
                            if len(selected_nodes) >= max_nodes:
                                break

        nodes_data = []
        for n in selected_nodes:
            deg = degrees_dict.get(n, 1)
            is_highlight = bool(search_skill and search_skill in n)
            cluster_name = active_graph.nodes[n].get("cluster", "IT") if n in active_graph.nodes else "IT"
            dom_cnt = active_graph.nodes[n].get("domain_counts", {}).get(cluster_name, 0) if n in active_graph.nodes else 0
            nodes_data.append({
                "id": n,
                "label": n,
                "degree": deg,
                "cluster": cluster_name,
                "domain_count": dom_cnt,
                "highlight": is_highlight,
                "neighbors": [
                    {"skill": nb, "weight": round(w, 2)}
                    for nb, w in sorted(active_adj.get(n, {}).items(), key=lambda x: edge_sort_key(n, x), reverse=True)[:max(10, min(k_limit, 30))]
                ]
            })

        allowed_pairs = set()
        for n in selected_nodes:
            in_sub_neighs = [
                (nb, w) for nb, w in active_adj.get(n, {}).items()
                if nb in selected_nodes and w >= min_weight
            ]
            top_neighs = sorted(in_sub_neighs, key=lambda x: edge_sort_key(n, x), reverse=True)[:k_limit]
            for nb, _w in top_neighs:
                pair = (n, nb) if n < nb else (nb, n)
                allowed_pairs.add(pair)

        edges_data = []
        for u, v in sorted(allowed_pairs):
            if active_graph.has_edge(u, v):
                d = active_graph[u][v]
                w = round(float(d.get("weight", 0.5)), 2)
                edges_data.append({
                    "from": u,
                    "to": v,
                    "weight": w,
                    "count": int(d.get("count", 1))
                })

        result = {
            "selected_domain": domain_filter,
            "domain_totals": dict(domain_totals),
            "total_graph_nodes": active_graph.number_of_nodes(),
            "total_graph_edges": active_graph.number_of_edges(),
            "displayed_nodes": len(nodes_data),
            "displayed_edges": len(edges_data),
            "nodes": nodes_data,
            "edges": edges_data
        }
        self._viz_cache[cache_key] = result
        return result


    def extract_cv_skills(self, cv_text: str, bert_entities: dict = None) -> set:
        """
        Trích xuất kỹ năng từ CV bằng sự kết hợp khoa học giữa:
        - Mô hình Deep Learning BERT Token Classification (nhãn B-Skills, I-Skills).
        - Bộ phân tích cú pháp phân vùng mục Skills/Technical Skills bằng Regex.
        - Bộ bóc tách cụm công nghệ theo cấu trúc ngữ pháp hành động ('using X', 'expert in X').
        - Chuẩn hóa từ đồng nghĩa và liên kết trực tiếp vào Đồ thị Tri thức Kỹ năng (self.all_skills).
        Hoàn toàn không dùng cơ chế sliding window N-gram cơ học.
        """
        return extract_skills_from_text_and_ner(cv_text, bert_entities=bert_entities, all_skills=self.all_skills)

    def compute_match_evidence(
        self,
        cv_skills: set,
        job_skills: set,
        cv_edu_lv: int,
        job_edu_lv: int,
        cv_major: str = "",
        job_major: str = ""
    ) -> dict:
        """Tính toán bằng chứng và các đặc trưng Graph & Học vấn (Cell 7 skill_graph_v2.ipynb)."""
        direct_matches = list(cv_skills & job_skills)
        related_matches = []
        missing_skills = []

        sat_sum = 0.0
        for sj in job_skills:
            if sj in cv_skills:
                sat_sum += 1.0
            else:
                neighs = self.skill_adj.get(sj, {})
                connected = [sc for sc in cv_skills if sc in neighs]
                if connected:
                    best_match = max(connected, key=lambda sc: neighs[sc])
                    raw_w = neighs[best_match]
                    related_matches.append((best_match, sj, round(raw_w, 2)))
                    sat_sum += raw_w
                else:
                    missing_skills.append(sj)

        total_j = len(job_skills)
        if total_j > 0:
            soft_coverage = sat_sum / total_j
            missing_ratio = len(missing_skills) / total_j
            direct_coverage = len(direct_matches) / total_j
            direct_jaccard = len(direct_matches) / len(cv_skills | job_skills) if (cv_skills | job_skills) else 0.0
        else:
            soft_coverage = 0.0
            missing_ratio = 0.0
            direct_coverage = 0.0
            direct_jaccard = 0.0

        edu_gap = cv_edu_lv - job_edu_lv
        edu_meet = 1.0 if (cv_edu_lv >= job_edu_lv or job_edu_lv == 0) else 0.0

        return {
            'direct_matches': direct_matches,
            'related_matches': related_matches,
            'missing_skills': missing_skills,
            'soft_coverage': soft_coverage,
            'missing_ratio': missing_ratio,
            'direct_coverage': direct_coverage,
            'direct_jaccard': direct_jaccard,
            'edu_gap': edu_gap,
            'edu_meet': edu_meet,
            'education_status': 'Đạt chuẩn' if edu_meet == 1.0 else 'Thiếu bằng cấp yêu cầu',
            'cv_major': cv_major or 'Không rõ',
            'job_major': job_major or 'Không yêu cầu ngành cụ thể (Đạt tối đa 1.0)'
        }

    def match_and_rank(self, cv_text: str, keyword: str = "", location: str = "", salary_min: float = 0.0) -> dict:
        """
        Thực thi chính xác Pipeline của skill_graph_v3.ipynb với 19 đặc trưng chuyên sâu và Skill Knowledge Graph NPMI >= 0.15:
        1. Từ khóa BM25 + Embedding ngữ nghĩa (bm25_norm, cos_norm, rrf_bm25, rrf_cos, bm25_x_cos, bm25_cos_gap)
        2. Kỹ năng & Đồ thị Tri thức Kỹ năng chuẩn hóa NPMI (kg_direct_jaccard, kg_soft_coverage, kg_missing_ratio, kg_related_bonus)
        3. Giáo dục: Cấp bậc & Chuyên ngành (edu_gap, edu_meet, edu_major_job_match, edu_major_title_match)
        4. Kinh nghiệm: Dự án/Công việc & Vị trí/Số năm (exp_project_match, exp_title_match, exp_title_years_match, asym_exp, exp_track_match)
        5. Dự đoán bằng HistGradientBoostingRegressor (X_hgbr - 19 features)
        """
        # Trích xuất toàn bộ thực thể bằng mô hình BERT NER + Regex
        entities = extract_cv_entities(cv_text, all_skills=self.all_skills)
        cv_skills = entities['skills']
        cv_edu_lv = entities['edu_level']
        cv_years_exp = entities['years_experience']
        target_pos = entities['target_position']
        cv_major = entities.get('cv_major', '')
        cv_major_groups = entities.get('cv_major_groups', set())
        cv_past_roles = entities.get('cv_past_roles', '')
        cv_exp_text = entities.get('cv_exp_text', '')
        cv_track = get_cv_track(target_pos)

        M_job = len(self.jobs)
        if M_job == 0:
            return {'cv_summary': {}, 'jobs': []}

        # 1. BM25 & Dense Cosine toàn văn
        bm25_scores = self.bm25.batch_query([cv_text])[0]  # shape: (M_job,)
        cv_emb = self.embed_model.encode([cv_text], show_progress_bar=False, normalize_embeddings=True)[0]
        cosine_scores = np.dot(self.job_embs, cv_emb)  # shape: (M_job,)

        bm25_order = np.argsort(-bm25_scores)
        bm25_ranks = np.empty_like(bm25_order, dtype=np.float32)
        bm25_ranks[bm25_order] = np.arange(1, M_job + 1)

        cos_order = np.argsort(-cosine_scores)
        cos_ranks = np.empty_like(cos_order, dtype=np.float32)
        cos_ranks[cos_order] = np.arange(1, M_job + 1)

        bm25_norm = (bm25_scores - bm25_scores.min()) / (bm25_scores.max() - bm25_scores.min() + 1e-8)
        cos_norm = (cosine_scores - cosine_scores.min()) / (cosine_scores.max() - cosine_scores.min() + 1e-8)

        rrf_bm25 = 1.0 / (60.0 + bm25_ranks)
        rrf_cos = 1.0 / (60.0 + cos_ranks)
        bm25_x_cos = bm25_norm * cos_norm
        bm25_cos_gap = np.abs(bm25_norm - cos_norm)

        # 2. Vector và truy vấn Nhóm 3 (Chuyên ngành học vấn)
        has_cm = bool(cv_major.strip())
        cv_maj_emb = self.embed_model.encode([cv_major], show_progress_bar=False, normalize_embeddings=True)[0] if has_cm else np.zeros(384, dtype=np.float32)
        raw_maj_job_sims = np.clip(np.dot(self.job_major_embs, cv_maj_emb), 0.0, 1.0) if has_cm else np.zeros(M_job, dtype=np.float32)
        raw_maj_title_sims = np.clip(np.dot(self.job_title_embs, cv_maj_emb), 0.0, 1.0) if has_cm else np.zeros(M_job, dtype=np.float32)

        # 3. Vector và truy vấn Nhóm 4 (Dự án & Vị trí từng làm)
        has_cv_exp_txt = bool(cv_exp_text.strip())
        exp_bm25_raw = self.bm25_exp.batch_query([cv_exp_text])[0] if self.bm25_exp else np.zeros(M_job, dtype=np.float32)
        exp_bm25_norm = (exp_bm25_raw - exp_bm25_raw.min()) / (exp_bm25_raw.max() - exp_bm25_raw.min() + 1e-8)

        c_main_role_emb = self.embed_model.encode([target_pos], show_progress_bar=False, normalize_embeddings=True)[0] if target_pos else np.zeros(384, dtype=np.float32)
        c_past_role_emb = self.embed_model.encode([cv_past_roles], show_progress_bar=False, normalize_embeddings=True)[0] if cv_past_roles else np.zeros(384, dtype=np.float32)

        sim_main_roles = np.dot(self.job_title_embs, c_main_role_emb)
        sim_past_roles = np.dot(self.job_title_embs, c_past_role_emb) if cv_past_roles else np.zeros(M_job, dtype=np.float32)
        exp_title_matches = np.clip(np.where(sim_past_roles > 0, 0.8 * sim_main_roles + 0.2 * sim_past_roles, sim_main_roles), 0.0, 1.0)

        # 4. Tính toán toàn bộ 19 đặc trưng cho từng công việc
        X_rows = []
        evidences = []

        for j_idx, job in enumerate(self.jobs):
            ev = self.compute_match_evidence(
                cv_skills, job['skill_set'], cv_edu_lv, job['edu_level'],
                cv_major=cv_major, job_major=job.get('job_major', '')
            )
            evidences.append(ev)

            # Nhóm 2: Kỹ năng & Đồ thị tri thức (Cell 7 & 11)
            kg_direct_jaccard = float(ev['direct_jaccard'])
            kg_soft_coverage = float(ev['soft_coverage'])
            kg_missing_ratio = float(ev['missing_ratio'])
            kg_related_bonus = float(kg_soft_coverage - kg_direct_jaccard)

            # Nhóm 3: Cấp bậc & Chuyên ngành học vấn (Cell 11)
            edu_gap = float(ev['edu_gap'])
            edu_meet = float(ev['edu_meet'])

            has_jm = bool(str(job.get('job_major', '')).strip())
            job_m_grps = job.get('job_major_groups', set())
            job_t_grps = job.get('job_title_groups', set())
            raw_mj = float(raw_maj_job_sims[j_idx])
            raw_mt = float(raw_maj_title_sims[j_idx])

            if not has_jm:
                edu_major_job_match = 1.0
            elif not has_cm:
                edu_major_job_match = 0.5
            elif cv_major_groups and job_m_grps and (cv_major_groups & job_m_grps):
                edu_major_job_match = 1.0 if raw_mj >= 0.6 else 0.85
            else:
                edu_major_job_match = float(np.round(raw_mj * 4.0) / 4.0)

            if not has_cm or not str(job.get('job_title', '')).strip():
                edu_major_title_match = 0.5
            elif cv_major_groups and job_t_grps and (cv_major_groups & job_t_grps):
                edu_major_title_match = 1.0 if raw_mt >= 0.5 else 0.85
            else:
                edu_major_title_match = float(np.round(raw_mt * 4.0) / 4.0)

            # Nhóm 4: Dự án / Công việc & Vị trí từng làm / Số năm kinh nghiệm (Cell 11)
            exp_proj = float(0.5 if not has_cv_exp_txt else (0.5 * exp_bm25_norm[j_idx] + 0.5 * kg_soft_coverage))
            exp_title = float(exp_title_matches[j_idx])

            job_exp = float(job.get('years_required', 0))
            cv_exp = float(cv_years_exp)
            delta_exp = cv_exp - job_exp
            asym_exp = float(delta_exp * 1.5 if delta_exp < 0 else min(delta_exp, 2.0))

            years_meet = 1.0 if (cv_exp >= job_exp or job_exp <= 0) else min(cv_exp / max(job_exp, 1.0), 1.0)
            exp_title_years_match = float(np.round((0.5 * exp_title + 0.5 * years_meet) * 4.0) / 4.0)

            # Nhánh chuyên môn (Sub-track alignment - đồng bộ 100% với pipeline huấn luyện Mô hình 5)
            j_track = get_job_track(job['job_title'])
            if job.get('domain') in ['Marketing', 'Finance', 'Sales', 'HR', 'Business Development']:
                exp_track_match = 0.0
            elif cv_track == 'NON_IT':
                exp_track_match = -1.0
            elif (cv_track == 'SYSADMIN_SUPPORT' and j_track in ['SUPPORT', 'SYSADMIN']) or (cv_track == 'GOV' and j_track == 'GOV'):
                exp_track_match = 1.0
            elif cv_track in ['DATA_AI', 'DEV'] and j_track in ['GENERAL', 'MGMT']:
                exp_track_match = 0.5
            else:
                exp_track_match = 0.0

            # 19 đặc trưng chuẩn hóa đưa vào mô hình HGBR v2 (đúng thứ tự 100% trong FEATURE_NAMES)
            feat_vec = [
                float(bm25_norm[j_idx]),
                float(cos_norm[j_idx]),
                float(rrf_bm25[j_idx]),
                float(rrf_cos[j_idx]),
                float(bm25_x_cos[j_idx]),
                float(bm25_cos_gap[j_idx]),
                float(kg_direct_jaccard),
                float(kg_soft_coverage),
                float(kg_missing_ratio),
                float(kg_related_bonus),
                float(edu_gap),
                float(edu_meet),
                float(edu_major_job_match),
                float(edu_major_title_match),
                float(exp_proj),
                float(exp_title),
                float(exp_title_years_match),
                float(asym_exp),
                float(exp_track_match)
            ]
            X_rows.append(feat_vec)

        X_matrix = np.array(X_rows, dtype=np.float32)

        # 5. Dự đoán điểm số phù hợp (Fit Score 0-100) bằng mô hình HGBR v2
        if self.gbdt_model is not None and getattr(self.gbdt_model, "n_features_in_", 0) == 19:
            raw_preds = self.gbdt_model.predict(X_matrix)
            fit_scores = np.clip(raw_preds, 0.0, 1.0) * 100.0
        elif self.gbdt_model is not None and getattr(self.gbdt_model, "n_features_in_", 0) == 15:
            # Tương thích ngược với model v1 nếu chưa nạp được v2
            raw_preds = self.gbdt_model.predict(X_matrix[:, :15])
            fit_scores = np.clip(raw_preds, 0.0, 1.0) * 100.0
        else:
            fit_scores = (
                0.25 * X_matrix[:, 7] +
                0.20 * X_matrix[:, 1] +
                0.15 * X_matrix[:, 12] +
                0.15 * X_matrix[:, 14] +
                0.15 * X_matrix[:, 16] +
                0.10 * X_matrix[:, 11]
            ) * 100.0

        # 6. Áp dụng bộ lọc người dùng (địa điểm, mức lương, từ khóa) và ngưỡng điểm >= 60
        ranked_jobs = []
        feature_keys_19 = [f[0] for f in FEATURE_NAMES]

        for j_idx, job in enumerate(self.jobs):
            # Lọc địa điểm
            if location and location != "Tất cả":
                if not any(location.lower() in c.lower() for c in job['cities']):
                    continue

            # Lọc mức lương tối thiểu (triệu VNĐ; quy đổi nếu ghi USD)
            if salary_min > 0:
                sal_txt = job['salary']
                if sal_txt != 'Thoả thuận':
                    nums = [float(n.replace(',', '')) for n in re.findall(r'(\d+(?:[.,]\d+)?)', sal_txt)]
                    max_sal = max(nums) if nums else 0.0
                    if 'usd' in sal_txt.lower():
                        max_sal = max_sal * 0.025  # Quy đổi USD -> triệu VNĐ (1000 USD ~ 25 triệu)
                    if max_sal < salary_min:
                        continue

            # Lọc từ khóa
            if keyword.strip():
                kw = keyword.strip().lower()
                in_title = kw in job['job_title'].lower()
                in_desc = kw in job['description'].lower()
                in_skills = any(kw in s for s in job['skill_set'])
                if not (in_title or in_desc or in_skills):
                    continue

            # Áp dụng cơ chế điều phối Verse 4: Overqualified Penalty & Core Skills Cap
            raw_score = float(fit_scores[j_idx])
            ev = evidences[j_idx]

            # 1. Phạt lệch cấp bậc & thừa kinh nghiệm (Overqualified Penalty)
            cv_exp = float(cv_years_exp)
            job_exp = float(job.get('years_required', 0))
            exp_target = max(job_exp, 1.0)
            exp_ratio = cv_exp / exp_target
            excess_ratio = max(0.0, exp_ratio - 2.0)
            p_overqual = max(0.60, 1.0 - 0.06 * excess_ratio)

            # 2. Khống chế trần kỹ năng cốt lõi (Core Skills Cap)
            direct_cov = float(ev.get('direct_coverage', 0.0))
            num_job_skills = len(job.get('skill_set', set()))
            if num_job_skills >= 3:
                c_core = min(1.0, 0.60 + direct_cov)
            else:
                c_core = 1.0

            # 3. Điểm số kết hợp Verse 4
            final_score = raw_score * p_overqual * c_core
            score_val = round(float(final_score), 1)

            if score_val < 50.0:
                continue

            ev['raw_score'] = round(raw_score, 1)
            ev['p_overqual'] = round(float(p_overqual), 3)
            ev['c_core'] = round(float(c_core), 3)
            ev['direct_coverage'] = round(float(direct_cov), 3)
            ev['features_19'] = {k: round(float(v), 4) for k, v in zip(feature_keys_19, X_matrix[j_idx])}
            ev['features_15'] = ev['features_19']  # Tương thích ngược

            job_copy = dict(job)
            job_copy.pop('skill_set', None)
            job_copy.pop('job_text', None)
            job_copy.pop('job_exp_text', None)
            job_copy['job_major_groups'] = sorted(list(job.get('job_major_groups', [])))
            job_copy['job_title_groups'] = sorted(list(job.get('job_title_groups', [])))
            job_copy['match_score'] = score_val
            job_copy['evidence'] = ev
            ranked_jobs.append(job_copy)

        ranked_jobs.sort(key=lambda x: x['match_score'], reverse=True)

        top_scores = [j['match_score'] for j in ranked_jobs[:10]]
        overall_score = round(float(np.mean(top_scores)), 1) if top_scores else round(float(np.mean(fit_scores)), 1)

        return {
            'cv_summary': {
                'name': entities.get('name', ''),
                'target_position': target_pos,
                'cv_major': cv_major,
                'cv_major_groups': sorted(list(cv_major_groups)),
                'cv_past_roles': cv_past_roles,
                'skills': sorted(list(cv_skills)),
                'cv_past_roles': cv_past_roles,
                'skills': sorted(list(cv_skills)),
                'edu_level': cv_edu_lv,
                'edu_label': EDU_LABELS.get(cv_edu_lv, 'Chưa rõ'),
                'years_experience': cv_years_exp,
                'overall_score': overall_score,
                'total_matched_jobs': len(ranked_jobs),
                'email': entities.get('email', []),
                'phone': entities.get('phone', [])
            },
            'jobs': ranked_jobs
        }

def generate_cv_evaluation_with_llm(cv_text: str, cv_summary: dict, top_jobs: list) -> dict:
    """Gọi DeepSeek LLM để đánh giá tổng thể CV (tổng điểm, điểm mạnh, điểm yếu, hướng cải thiện)."""
    if not llm_client:
        # Fallback offline nếu chưa cấu hình DEEPSEEK_API_KEY
        return {
            "overall_score": cv_summary.get('overall_score', 75.0),
            "strengths": [
                f"Kỹ năng kỹ thuật phong phú: {', '.join(cv_summary.get('skills', [])[:6])}",
                f"Trình độ học vấn tốt: {cv_summary.get('edu_label', 'Đại học')}",
                f"Kinh nghiệm làm việc thực tế ước tính: {cv_summary.get('years_experience', 0)} năm"
            ],
            "weaknesses": [
                "Cần bổ sung thêm các số liệu định lượng (KPI, % tăng trưởng dự án) trong các đầu việc.",
                "Một số kỹ năng nâng cao (DevOps, Cloud, System Architecture) có thể làm nổi bật hơn."
            ],
            "recommendations": [
                "Chuẩn hóa format CV theo chuẩn ATS để tăng khả năng quét từ khóa tự động.",
                "Bổ sung liên kết GitHub / Portfolio hoặc chứng chỉ chuyên môn liên quan."
            ],
            "ai_summary": "Hồ sơ của bạn có nền tảng tốt, đáp ứng từ khá đến tốt các yêu cầu tuyển dụng trong danh sách gợi ý."
        }

    # Xây dựng prompt chuẩn theo phong cách skill_graph.ipynb
    jobs_summary_text = ""
    for idx, j in enumerate(top_jobs[:3], 1):
        jobs_summary_text += f"{idx}. {j['job_title']} ({j['company_name']}) - Điểm fit: {j['match_score']}/100\n"

    prompt = f"""Bạn là chuyên gia tư vấn tuyển dụng và đánh giá CV của nền tảng CView.
Dưới đây là thông tin trích xuất từ CV của ứng viên và kết quả so khớp với các công việc tuyển dụng thực tế:

### THÔNG TIN CV ỨNG VIÊN
- Học vấn: {cv_summary.get('edu_label')} (Chuyên ngành: {cv_summary.get('cv_major', 'Chưa rõ')})
- Kinh nghiệm: {cv_summary.get('years_experience')} năm
- Vị trí từng đảm nhiệm: {cv_summary.get('cv_past_roles', 'Chưa rõ')}
- Kỹ năng nhận diện: {', '.join(cv_summary.get('skills', []))}
- Trích đoạn nội dung CV:
{cv_text[:2500]}

### KẾT QUẢ SO KHỚP VỚI CÔNG VIỆC
- Điểm fit trung bình trên các vị trí tuyển dụng: {cv_summary.get('overall_score')}/100
- Các vị trí phù hợp hàng đầu:
{jobs_summary_text}

### YÊU CẦU
Hãy đánh giá khách quan về CV của ứng viên, nêu bật điểm mạnh, điểm yếu và đưa ra lời khuyên cải thiện cụ thể.
Trả về DUY NHẤT một chuỗi JSON hợp lệ không bọc markdown theo cấu trúc:
{{
  "overall_score": {cv_summary.get('overall_score')},
  "strengths": ["điểm mạnh 1", "điểm mạnh 2", "điểm mạnh 3"],
  "weaknesses": ["điểm yếu 1", "điểm yếu 2", "điểm yếu 3"],
  "recommendations": ["đề xuất 1", "đề xuất 2", "đề xuất 3"],
  "ai_summary": "Đoạn nhận xét tổng quan 2-3 câu ngắn gọn truyền cảm hứng."
}}
"""
    if not llm_client:
        return {
            "overall_score": cv_summary.get('overall_score', 75.0),
            "strengths": ["Nền tảng kỹ thuật và kỹ năng chuyên môn tốt", "Học vấn và bằng cấp đáp ứng chuẩn vị trí"],
            "weaknesses": ["Cần bổ sung chứng chỉ hoặc dự án chuyên sâu sát thực tế"],
            "recommendations": ["Cập nhật thêm các kết quả đo lường được vào các dự án trong CV", "Bổ sung các từ khóa công nghệ trọng tâm theo JD"],
            "ai_summary": "Hồ sơ của bạn có nền tảng vững chắc, sẵn sàng ứng tuyển các vị trí phù hợp với độ phủ kỹ năng hiện tại."
        }

    max_retries = 3
    for attempt in range(max_retries):
        try:
            resp = llm_client.chat.completions.create(
                model="deepseek-chat",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                response_format={"type": "json_object"}
            )
            content = resp.choices[0].message.content.strip()
            data = _safe_parse_json(content)
            if isinstance(data, dict) and "strengths" in data:
                return data
        except Exception as e:
            print(f"Lỗi khi gọi DeepSeek API đánh giá CV (lần {attempt + 1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                time.sleep(1.5 * (attempt + 1))

    return {
        "overall_score": cv_summary.get('overall_score', 75.0),
        "strengths": ["Nền tảng kỹ thuật và kỹ năng chuyên môn tốt", "Trình độ học vấn và kinh nghiệm tương thích với các vị trí gợi ý"],
        "weaknesses": ["Cần tăng cường các dự án thực tế với công nghệ cập nhật"],
        "recommendations": ["Tối ưu các gạch đầu dòng dự án theo mô hình STAR", "Bổ sung từ khóa kỹ năng còn thiếu vào phần kinh nghiệm"],
        "ai_summary": "Hồ sơ có tiềm năng cao và đáp ứng tốt phần lớn yêu cầu công việc mục tiêu."
    }


def _safe_parse_json(content: str) -> dict:
    """Bóc tách và parse an toàn chuỗi JSON từ LLM kể cả khi bọc trong markdown code fence."""
    content = content.strip()
    if content.startswith("```"):
        content = re.sub(r"^```(?:json)?\s*", "", content, flags=re.IGNORECASE)
        content = re.sub(r"\s*```$", "", content)
    start = content.find("{")
    end = content.rfind("}")
    if start != -1 and end != -1 and end > start:
        content = content[start:end+1]
    return json.loads(content)


def _generate_fallback_job_explanation(job: dict, cv_summary: dict, ev: dict) -> dict:
    """Tạo lời giải thích chi tiết, chuyên nghiệp từ đặc trưng đánh giá khi LLM không phản hồi."""
    direct = ev.get('direct_matches', [])
    related_list = ev.get('related_matches', [])
    related = [f"{r[0]} (liên quan đến {r[1]})" for r in related_list]
    missing = ev.get('missing_skills', [])
    soft_cov = round(ev.get('soft_coverage', 0) * 100, 1)
    direct_cov = round(ev.get('direct_coverage', 0) * 100, 1)
    score = job.get('match_score', 70)
    edu_status = ev.get('education_status', 'Đạt chuẩn')
    years_exp = cv_summary.get('years_experience', 0)
    p_overqual = ev.get('p_overqual', 1.0)
    c_core = ev.get('c_core', 1.0)

    reasoning = (
        f"Hồ sơ đạt mức độ phù hợp {score}/100 điểm nhờ độ bao phủ kỹ năng đạt {soft_cov}% "
        f"(trong đó kỹ năng khớp trực tiếp đạt {direct_cov}%), kết hợp với trình độ học vấn ({edu_status}) "
        f"và {years_exp} năm kinh nghiệm làm việc."
    )

    strengths = []
    if direct:
        strengths.append(f"Khớp trực tiếp các kỹ năng chuyên môn cốt lõi: {', '.join(direct[:6])}")
    if related:
        strengths.append(f"Nắm vững các kỹ năng nền tảng có tính chuyển đổi cao: {', '.join(related[:4])}")
    strengths.append(f"Trình độ học vấn ({cv_summary.get('edu_label', 'Đại học')}) và số năm kinh nghiệm ({years_exp} năm) đáp ứng tốt tiêu chuẩn vị trí tuyển dụng.")

    weaknesses = []
    if missing:
        weaknesses.append(f"Hồ sơ còn thiếu một số kỹ năng yêu cầu cụ thể: {', '.join(missing[:5])}")
    edu_gap = ev.get('edu_gap', 0)
    if edu_gap < 0:
        weaknesses.append(f"Bằng cấp hiện tại thấp hơn yêu cầu tuyển dụng {abs(edu_gap)} bậc.")
    if p_overqual < 0.95:
        weaknesses.append(f"Số năm kinh nghiệm ({years_exp} năm) vượt trội so với yêu cầu của vị trí ({job.get('experience', '')}), có nguy cơ lệch phân khúc cấp bậc tuyển dụng.")
    if c_core < 0.95:
        weaknesses.append(f"Tỷ lệ khớp trực tiếp các kỹ năng chính của JD còn khiêm tốn ({direct_cov}%), phần lớn dựa vào kỹ năng liên đới qua đồ thị.")
    if not weaknesses:
        weaknesses.append("Khoảng cách kỹ năng không đáng kể; cần bổ sung thêm các dự án thực tế sát với nghiệp vụ công ty.")

    improvements = []
    if missing:
        improvements.append(f"Bổ sung kiến thức và các dự án thực hành liên quan đến: {', '.join(missing[:3])}.")
    if p_overqual < 0.95:
        improvements.append("Cân nhắc tìm kiếm các vị trí cấp cao hơn (Senior/Lead) hoặc thỏa thuận vai trò mở rộng để phát huy tối đa kinh nghiệm.")
    improvements.append("Cập nhật lại phần kinh nghiệm làm việc để làm nổi bật kết quả và tác động định lượng của từng dự án.")
    job_title = job.get('job_title', 'vị trí ứng tuyển')
    improvements.append(f"Đồng bộ hóa từ khóa và thuật ngữ chuyên môn trong CV với mô tả công việc của vị trí {job_title}.")

    return {
        "score_reasoning": reasoning,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "improvements": improvements
    }


def generate_job_explanation_with_llm(cv_text: str, cv_summary: dict, job: dict) -> dict:
    """Gọi DeepSeek LLM để giải thích chi tiết điểm số và độ phù hợp của CV với 1 công việc cụ thể theo chuẩn 19 đặc trưng v2 kết hợp Verse 4."""
    ev = job.get('evidence', {})
    direct = ev.get('direct_matches', [])
    related = [f"{r[0]} (có liên kết mật thiết với kỹ năng yêu cầu: {r[1]})" for r in ev.get('related_matches', [])]
    missing = ev.get('missing_skills', [])

    features_block = ""
    f19 = ev.get('features_19', ev.get('features_15', {}))
    for fname, fdesc in FEATURE_NAMES:
        val = f19.get(fname, 0.0)
        val_str = f"{val:.2f}" if isinstance(val, float) else str(val)
        features_block += f"  - {fdesc}: {val_str}\n"

    p_overqual = ev.get('p_overqual', 1.0)
    c_core = ev.get('c_core', 1.0)
    direct_cov_pct = round(ev.get('direct_coverage', 0.0) * 100, 1)

    adjust_notes = ""
    if p_overqual < 0.95:
        adjust_notes += f"\n- Lưu ý về cấp bậc: Ứng viên có {cv_summary.get('years_experience')} năm kinh nghiệm, vượt xa so với yêu cầu của vị trí ({job.get('experience')}), dẫn đến nguy cơ lệch phân khúc cấp bậc (overqualified). Hệ thống đã áp dụng hệ số điều chỉnh cấp bậc. Hãy giải thích khéo léo điểm này cho ứng viên."
    if c_core < 0.95:
        adjust_notes += f"\n- Lưu ý về kỹ năng cốt lõi: Độ phủ kỹ năng trực tiếp chỉ đạt {direct_cov_pct}% (phần lớn dựa vào kỹ năng liên đới qua đồ thị). Hãy giải thích rằng điểm số bị hạn chế vì thiếu các kỹ năng thực chiến cốt lõi của công việc."

    if not llm_client:
        return _generate_fallback_job_explanation(job, cv_summary, ev)

    prompt = f"""Bạn là chuyên gia tư vấn tuyển dụng AI của hệ thống CView.
Người dùng đang xem đánh giá độ phù hợp cho vị trí "{job.get('job_title')}" tại "{job.get('company_name')}" (Điểm phù hợp: {job.get('match_score')}/100).
Nhiệm vụ của bạn là giải thích lý do đạt mức điểm này và phân tích điểm mạnh, điểm yếu cùng lời khuyên cải thiện bằng ngôn từ tự nhiên, dễ hiểu, chuyên nghiệp.

### DỮ LIỆU ĐẦU VÀO:

1. HỒ SƠ ỨNG VIÊN (CV):
- Vị trí mong muốn: {cv_summary.get('target_position', 'Chưa rõ')}
- Các vai trò đã đảm nhiệm: {cv_summary.get('cv_past_roles', 'Chưa rõ')}
- Trình độ học vấn: {cv_summary.get('edu_label')} (Chuyên ngành: {cv_summary.get('cv_major', 'Chưa rõ')})
- Số năm kinh nghiệm: {cv_summary.get('years_experience')} năm
- Kỹ năng nhận diện: {', '.join(cv_summary.get('skills', []))}
- Trích đoạn nội dung CV:
{cv_text[:2000]}

2. MÔ TẢ CÔNG VIỆC (JD):
- Vị trí: {job.get('job_title')}
- Công ty: {job.get('company_name')}
- Yêu cầu kinh nghiệm: {job.get('experience')} | Yêu cầu học vấn: {job.get('education')}
- Ngành học yêu cầu: {job.get('job_major', ev.get('job_major', 'Không yêu cầu cụ thể'))}
- Mô tả công việc: {job.get('description', '')[:1200]}
- Yêu cầu ứng viên: {job.get('requirements', '')[:1200]}

3. KẾT QUẢ ĐÁNH GIÁ TỪ HỆ THỐNG (Chỉ dùng để bạn nắm bản chất, KHÔNG sao chép số liệu thô):
- Điểm phù hợp tổng thể (đã điều phối Verse 4): {job.get('match_score')}/100
- Mức độ đáp ứng các tiêu chí:
{features_block}
- Phân tích kỹ năng:
  + Kỹ năng khớp trực tiếp: {', '.join(direct) if direct else 'Chưa có kỹ năng trùng khớp trực tiếp'}
  + Kỹ năng liên quan có thể bổ trợ: {', '.join(related) if related else 'Không có'}
  + Kỹ năng còn thiếu: {', '.join(missing) if missing else 'Không đáng kể'}
  + Học vấn: {ev.get('education_status', 'Đạt chuẩn')} (Bằng cấp: {cv_summary.get('edu_label', 'Chưa rõ')} so với yêu cầu {job.get('education', 'Không yêu cầu')}){adjust_notes}

### NGUYÊN TẮC DIỄN ĐẠT QUAN TRỌNG (BẮT BUỘC TUÂN THỦ):
1. ĐỐI TƯỢNG ĐỌC LÀ ỨNG VIÊN (NGƯỜI DÙNG CLIENT): Phải diễn đạt tự nhiên, mạch lạc, dễ hiểu, mang tính xây dựng cao.
2. TUYỆT ĐỐI KHÔNG TRÍCH DẪN TÊN BIẾN KỸ THUẬT:
   - CẤM viết các từ như: exp_project_match, exp_title_match, exp_track_match, cos_norm, bm25_score, jaccard_skills, kg_soft_coverage, kg_related_bonus, kg_missing_ratio, edu_gap, edu_meet, v.v.
3. TUYỆT ĐỐI KHÔNG ĐƯA CHỈ SỐ THẬP PHÂN THÔ (như 0.437, 0.2385, 0.6774,...):
   - Thay vào đó, HÃY DIỄN GIẢI THÀNH Ý NGHĨA THỰC TẾ:
     * Thay vì "exp_project_match thấp (0.437)" -> Diễn giải: "kinh nghiệm thực tế qua các dự án tương đồng với mô tả công việc còn hạn chế / chưa thể hiện nhiều".
     * Thay vì "exp_title_match chỉ 0.2385" -> Diễn giải: "chức danh và vị trí bạn từng đảm nhiệm trước đây chưa thực sự sát với vị trí ứng tuyển".
     * Thay vì "kg_soft_coverage đạt 0.6288" -> Diễn giải: "nền tảng kỹ năng liên quan khá tốt, có khả năng học hỏi và thích nghi nhanh với công nghệ mới".
     * Thay vì "bm25 chỉ 0.4028, jaccard thấp" -> Diễn giải: "từ khóa kỹ năng trong CV chưa bám sát các yêu cầu cốt lõi trong bản mô tả công việc".
     * Thay vì "edu_meet=1, edu_gap=0" -> Diễn giải: "trình độ học vấn hoàn toàn đáp ứng đúng tiêu chuẩn của vị trí".
4. Điểm số duy nhất được xuất hiện là điểm tổng {job.get('match_score')}/100 và số năm kinh nghiệm làm việc thực tế.

### ĐỊNH DẠNG ĐẦU RA:
Trả về DUY NHẤT một chuỗi JSON hợp lệ (không bọc markdown) theo mẫu:
{{
  "score_reasoning": "Giải thích rõ ràng trong 2-3 câu vì sao hồ sơ đạt mức điểm {job.get('match_score')}/100, nêu bật sự phù hợp về kinh nghiệm, học vấn và kỹ năng một cách tự nhiên, không dùng thuật ngữ kỹ thuật.",
  "strengths": ["Điểm mạnh cụ thể 1 của ứng viên với vị trí này", "Điểm mạnh 2", "Điểm mạnh 3"],
  "weaknesses": ["Điểm yếu hoặc kỹ năng còn thiếu 1 so với yêu cầu", "Điểm yếu 2"],
  "improvements": ["Hành động cụ thể 1 để tối ưu CV hoặc bổ sung kỹ năng cho vị trí này", "Đề xuất 2", "Đề xuất 3"]
}}
"""
    max_retries = 3
    for attempt in range(max_retries):
        try:
            resp = llm_client.chat.completions.create(
                model="deepseek-chat",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                response_format={"type": "json_object"}
            )
            content = resp.choices[0].message.content.strip()
            data = _safe_parse_json(content)
            if isinstance(data, dict) and "score_reasoning" in data:
                return data
        except Exception as e:
            print(f"Lỗi gọi DeepSeek giải thích job (lần {attempt + 1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                time.sleep(1.5 * (attempt + 1))

    # Nếu tất cả các lần gọi API đều lỗi, trả về fallback động chi tiết dựa trên 19 đặc trưng
    return _generate_fallback_job_explanation(job, cv_summary, ev)


