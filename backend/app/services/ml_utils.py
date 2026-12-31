"""BM25, Skill Graph evidence, domain/track helpers, and 19-feature vector utilities."""

from datetime import datetime, timedelta, timezone
import re
from typing import Any, Optional

import numpy as np
from sklearn.feature_extraction.text import CountVectorizer
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.business import CVAnalysis, JobDomain, JobPost, JobSkill
from app.services.cv_extractor import extract_skills_from_text
from app.services.cv_patterns import SKILL_SYNONYMS

EDU_REQ_MAP = {
    "NONE": 0,
    "HIGH_SCHOOL": 1,
    "ASSOCIATE": 1,
    "BACHELOR": 2,
    "MASTER": 3,
}

FEATURE_NAMES = [
    ("bm25_norm", "Độ khớp từ khóa BM25 (chuẩn hóa 0-1 theo CV)"),
    ("cos_norm", "Độ tương đồng ngữ nghĩa embedding toàn văn (chuẩn hóa 0-1 theo CV)"),
    ("rrf_bm25", "Reciprocal rank của BM25: 1/(60 + hạng)"),
    ("rrf_cos", "Reciprocal rank của cosine: 1/(60 + hạng)"),
    ("bm25_x_cos", "Tích BM25 x cosine (đồng thuận giữa từ khóa và ngữ nghĩa)"),
    ("bm25_cos_gap", "|BM25 - cosine| (độ lệch giữa 2 tín hiệu)"),
    ("kg_direct_jaccard", "Jaccard kỹ năng khớp trực tiếp"),
    ("kg_soft_coverage", "Độ bao phủ kỹ năng mềm qua Skill Graph 1-hop"),
    ("kg_missing_ratio", "Tỷ lệ kỹ năng job hoàn toàn không có/không liên quan trong CV"),
    ("kg_related_bonus", "Phần bao phủ tăng thêm nhờ kỹ năng liên đới"),
    ("edu_gap", "Chênh lệch cấp bậc học vấn CV - Job"),
    ("edu_meet", "Đạt cấp bậc học vấn tối thiểu (1 = đạt)"),
    ("edu_major_job_match", "Độ liên quan giữa ngành học CV và ngành Job yêu cầu"),
    ("edu_major_title_match", "Độ match giữa ngành học CV và vị trí tuyển dụng"),
    ("exp_project_match", "Độ match giữa dự án/kinh nghiệm CV và JD"),
    ("exp_title_match", "Độ match giữa vị trí từng làm và tiêu đề job"),
    ("exp_title_years_match", "Độ khớp kết hợp vị trí, số năm đã làm và số năm Job yêu cầu"),
    ("asym_exp", "Chênh lệch năm kinh nghiệm bất đối xứng"),
    ("exp_track_match", "Độ tương thích nhánh kinh nghiệm chuyên môn"),
]

MAJOR_GROUPS: dict[str, list[str]] = {
    "CS_IT": [
        "computer science", "information technology", "software engineering",
        "data science", "artificial intelligence", "khoa học máy tính",
        "công nghệ thông tin", "kỹ thuật phần mềm", "khoa học dữ liệu",
        "trí tuệ nhân tạo", "hệ thống thông tin", "an toàn thông tin",
    ],
    "FIN_ACC_ECON": [
        "finance", "accounting", "auditing", "banking", "economics",
        "tài chính", "kế toán", "kiểm toán", "ngân hàng", "kinh tế",
    ],
    "BUS_MGMT": [
        "business administration", "management", "international business",
        "quản trị kinh doanh", "kinh doanh quốc tế", "quản lý",
    ],
    "MKT_COMM": [
        "marketing", "digital marketing", "communications", "public relations",
        "quản trị marketing", "truyền thông", "thương mại điện tử",
    ],
    "HR_PSYCH_LAW": [
        "human resource", "psychology", "law", "quản trị nhân lực",
        "nhân sự", "tâm lý học", "luật",
    ],
    "DESIGN": [
        "graphic design", "ui/ux", "thiết kế đồ họa", "mỹ thuật công nghiệp",
    ],
}


class FastBM25:
    """BM25 vector hóa bằng scipy/sklearn trên tập job_posts."""

    def __init__(self, k1: float = 1.5, b: float = 0.75, min_df: int = 1):
        self.k1 = k1
        self.b = b
        self.min_df = min_df
        self.vectorizer = None
        self.tf_matrix = None
        self.idf = None
        self.doc_len = None
        self.avgdl = 1.0

    def fit(self, corpus_list: list[str]) -> "FastBM25":
        if not corpus_list:
            return self
        effective_min_df = self.min_df if len(corpus_list) >= 3 else 1
        self.vectorizer = CountVectorizer(
            min_df=effective_min_df,
            token_pattern=r"(?u)\b\w+\b",
            lowercase=True,
        )
        X = self.vectorizer.fit_transform(corpus_list).astype(np.float32)
        N = X.shape[0]
        self.doc_len = np.asarray(X.sum(axis=1)).ravel()
        self.avgdl = float(self.doc_len.mean()) if N > 0 and self.doc_len.mean() > 0 else 1.0
        df = np.asarray((X > 0).sum(axis=0)).ravel()
        self.idf = np.log((N - df + 0.5) / (df + 0.5) + 1.0).astype(np.float32)
        self.tf_matrix = X
        return self

    def batch_query(self, query_list: list[str]) -> np.ndarray:
        if self.tf_matrix is None or self.vectorizer is None or not query_list:
            return np.zeros((len(query_list), 0), dtype=np.float32)
        Q = self.vectorizer.transform(query_list)
        Q_bin = (Q > 0).astype(np.float32)
        tf = self.tf_matrix
        dl_norm = (1.0 - self.b + self.b * (self.doc_len / self.avgdl))[:, None]
        denom = tf.multiply(1.0)
        # Tính điểm BM25 cho từng query
        scores_out = np.zeros((len(query_list), tf.shape[0]), dtype=np.float32)
        for q_idx in range(Q_bin.shape[0]):
            cols = Q_bin[q_idx].indices
            if len(cols) == 0:
                continue
            sub_tf = tf[:, cols].toarray()
            num = sub_tf * (self.k1 + 1.0)
            den = sub_tf + self.k1 * dl_norm
            idf_sub = self.idf[cols]
            scores_out[q_idx] = ((num / (den + 1e-8)) * idf_sub).sum(axis=1)
        return scores_out


def normalize_skill_tokens(raw_skill: str) -> list[str]:
    if not raw_skill or not isinstance(raw_skill, str):
        return []
    t = raw_skill.strip().lower()
    if t in SKILL_SYNONYMS:
        return list(SKILL_SYNONYMS[t])
    return [t] if len(t) >= 1 else []


def detect_major_groups(text: str) -> set[str]:
    if not text or not isinstance(text, str):
        return set()
    low = text.lower()
    return {
        grp
        for grp, kws in MAJOR_GROUPS.items()
        if any(kw in low for kw in kws)
    }


def get_job_track(title: str) -> str:
    t = (title or "").lower()
    if any(k in t for k in ["data", "ai", "ml", "machine learning", "scientist"]):
        return "DATA_AI"
    if any(k in t for k in ["sysadmin", "network", "system", "helpdesk", "it support"]):
        return "SYSADMIN_SUPPORT"
    if any(k in t for k in ["manager", "lead", "director", "head", "trưởng"]):
        return "MGMT"
    if any(k in t for k in ["developer", "engineer", "lập trình", "backend", "frontend", "fullstack", "qa", "tester"]):
        return "DEV"
    return "GENERAL"


def get_cv_track(title: str) -> str:
    return get_job_track(title)


def compute_skill_evidence(
    cv_skills: set[str],
    job_skills: set[str],
    skill_adj: dict[str, dict[str, float]],
    cv_edu_lv: int,
    job_edu_lv: int,
) -> dict[str, Any]:
    """Tính bằng chứng khớp kỹ năng trực tiếp, 1-hop Skill Graph và học vấn."""
    direct_matches = sorted(cv_skills & job_skills)
    missing_raw = sorted(job_skills - cv_skills)

    related_matches: list[dict[str, Any]] = []
    missing_skills: list[str] = []
    soft_hits = float(len(direct_matches))

    for js in missing_raw:
        neighbors = skill_adj.get(js, {})
        best_sim = 0.0
        best_cv_skill = None
        for cs in cv_skills:
            w = float(neighbors.get(cs, 0.0))
            if w > best_sim:
                best_sim = w
                best_cv_skill = cs
        if best_sim >= 0.15 and best_cv_skill is not None:
            soft_hits += min(best_sim, 0.85)
            related_matches.append(
                {"job_skill": js, "cv_skill": best_cv_skill, "weight": round(best_sim, 3)}
            )
        else:
            missing_skills.append(js)

    union_len = len(cv_skills | job_skills)
    job_len = len(job_skills)

    direct_jaccard = len(direct_matches) / union_len if union_len > 0 else 0.0
    direct_coverage = len(direct_matches) / job_len if job_len > 0 else 1.0
    soft_coverage = min(1.0, soft_hits / job_len) if job_len > 0 else 1.0
    missing_ratio = len(missing_skills) / job_len if job_len > 0 else 0.0

    edu_gap = float(cv_edu_lv - job_edu_lv)
    edu_meet = 1.0 if (cv_edu_lv >= job_edu_lv or job_edu_lv == 0) else 0.0

    return {
        "direct_matches": direct_matches,
        "related_matches": related_matches,
        "missing_skills": missing_skills,
        "direct_jaccard": direct_jaccard,
        "direct_coverage": direct_coverage,
        "soft_coverage": soft_coverage,
        "missing_ratio": missing_ratio,
        "edu_gap": edu_gap,
        "edu_meet": edu_meet,
    }


def compute_sub_scores(
    ev: dict[str, Any],
    cv_years_exp: float,
    job_years_req: float,
    exp_title_match: float,
    edu_major_match: float,
) -> tuple[float, float, float]:
    """Quy đổi thành 3 điểm thành phần (0.00 - 100.00) để lưu vào matched_results."""
    skill_score = round(
        min(100.0, max(0.0, (0.70 * ev["soft_coverage"] + 0.30 * ev["direct_coverage"]) * 100.0)),
        2,
    )

    if job_years_req <= 0:
        years_ratio = 1.0
    else:
        years_ratio = min(1.0, cv_years_exp / max(job_years_req, 1.0))
    experience_score = round(
        min(100.0, max(0.0, (0.65 * years_ratio + 0.35 * exp_title_match) * 100.0)),
        2,
    )

    if ev["edu_meet"] >= 1.0:
        edu_base = 0.70 + 0.30 * edu_major_match
    else:
        edu_base = max(0.20, 0.50 + 0.20 * ev["edu_gap"])
    education_score = round(min(100.0, max(0.0, edu_base * 100.0)), 2)

    return skill_score, experience_score, education_score


_TIME_RANGE_DAYS = {
    "WITHIN_3_MONTHS": 90,
    "WITHIN_6_MONTHS": 180,
    "WITHIN_1_YEAR": 365,
}


def fetch_approved_jobs(
    db: Session,
    analysis: CVAnalysis,
    time_range: str = "ACTIVE",
) -> list[dict[str, Any]]:
    """Truy vấn các job_posts đã APPROVED từ PostgreSQL, lọc theo time_range và target_*."""
    query = (
        db.query(JobPost)
        .options(
            joinedload(JobPost.company),
            joinedload(JobPost.address),
            selectinload(JobPost.skills).joinedload(JobSkill.skill),
            selectinload(JobPost.domains).joinedload(JobDomain.domain),
        )
        .filter(JobPost.approval_status == "APPROVED")
    )
    days_back = _TIME_RANGE_DAYS.get(time_range)
    if days_back is not None:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days_back)
        query = query.filter(JobPost.deadline >= cutoff)
    else:
        query = query.filter(JobPost.deadline > func.now())
    if analysis.target_job_type:
        query = query.filter(JobPost.job_type == analysis.target_job_type)
    if analysis.target_workplace_type:
        query = query.filter(JobPost.workplace_type == analysis.target_workplace_type)
    if analysis.target_min_salary is not None:
        query = query.filter(
            (JobPost.salary_max >= analysis.target_min_salary) | (JobPost.is_salary_negotiable.is_(True))
        )

    posts = query.all()
    target_city = (analysis.target_city or "").strip().lower()
    for prefix in ("tp. ", "tp.", "thành phố "):
        if target_city.startswith(prefix):
            target_city = target_city[len(prefix):].strip()
            break
    target_pos = (analysis.target_position_title or "").strip().lower()

    jobs: list[dict[str, Any]] = []
    for jp in posts:
        city = jp.address.city if jp.address else None
        if target_city and (not city or target_city not in city.lower()):
            continue
        if analysis.target_domain_id is not None:
            if not any(jd.domain_id == analysis.target_domain_id for jd in jp.domains):
                continue

        skill_set = {
            tok
            for js in jp.skills
            if js.skill
            for tok in normalize_skill_tokens(js.skill.skill_name)
        }
        if not skill_set:
            extracted_job_skills = extract_skills_from_text(
                f"{jp.title or ''}\n{jp.position or ''}\n{jp.requirements or ''}\n{jp.job_description or ''}"
            )
            skill_set = {
                tok
                for raw in extracted_job_skills
                for tok in normalize_skill_tokens(raw)
            }
        if target_pos:
            haystack = f"{jp.title} {jp.position}".lower()
            if target_pos not in haystack and not any(target_pos in s for s in skill_set):
                continue
        if analysis.target_experience_years is not None and jp.experience_years_min is not None:
            if float(jp.experience_years_min) > float(analysis.target_experience_years) + 1.0:
                continue

        jobs.append({
            "job_post_id": jp.job_post_id,
            "job_title": jp.title,
            "position": jp.position,
            "company_name": jp.company.name if jp.company else "",
            "domains": [jd.domain.domain_name for jd in jp.domains if jd.domain],
            "city": city,
            "job_type": jp.job_type,
            "workplace_type": jp.workplace_type,
            "salary_min": jp.salary_min,
            "salary_max": jp.salary_max,
            "is_salary_negotiable": jp.is_salary_negotiable,
            "description": jp.job_description,
            "requirements": jp.requirements,
            "years_required": float(jp.experience_years_min or 0.0),
            "edu_level": EDU_REQ_MAP.get(jp.required_education, 0),
            "domain_names": ", ".join(jd.domain.domain_name for jd in jp.domains if jd.domain),
            "skill_set": skill_set,
        })
    return jobs
