"""CV-Job matching engine service (singleton SkillKnowledgeGraphEngine + PostgreSQL)."""

from collections import defaultdict
from decimal import Decimal
import logging
from pathlib import Path
import sys
import threading
import time
import types
from typing import Any, Optional
import uuid

import joblib
import numpy as np
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.business import CVAnalysis, Domain, MatchedResult
from app.services.llm_explainer import (
    generate_cv_evaluation_with_llm,
    generate_job_explanation_with_llm,
)
from app.services.ml_utils import (
    FastBM25,
    compute_skill_evidence,
    compute_sub_scores,
    detect_major_groups,
    fetch_approved_jobs,
    get_cv_track,
    get_job_track,
    normalize_skill_tokens,
)

logger = logging.getLogger(__name__)


class SkillKnowledgeGraphEngine:
    """Singleton ML Engine: nạp .joblib + SentenceTransformer 1 lần khi app start."""

    def __init__(self, models_dir: Optional[Path] = None):
        self.models_dir = (models_dir or Path(settings.ML_MODELS_DIR)).resolve()
        self.skill_adj: dict[str, dict[str, float]] = defaultdict(dict)
        self.gbdt_model = None
        self.embed_model = None
        self._emb_cache_lock = threading.Lock()
        self._job_emb_cache: dict[tuple[str, int], tuple[np.ndarray, np.ndarray]] = {}
        self._load_artifacts()

    def _register_legacy_pickle_aliases(self) -> None:
        """Ánh xạ module cũ `project.app.matcher` để nạp được skill_graph_cache.joblib."""
        if "project.app.matcher" in sys.modules:
            return
        proj_mod = sys.modules.setdefault("project", types.ModuleType("project"))
        app_mod = sys.modules.setdefault("project.app", types.ModuleType("project.app"))
        matcher_mod = types.ModuleType("project.app.matcher")
        matcher_mod.FastBM25 = FastBM25
        proj_mod.app = app_mod
        app_mod.matcher = matcher_mod
        sys.modules["project.app.matcher"] = matcher_mod

    def _load_artifacts(self) -> None:
        t0 = time.time()
        cache_path = self.models_dir / "skill_graph_cache.joblib"
        if cache_path.exists():
            try:
                self._register_legacy_pickle_aliases()
                cached = joblib.load(cache_path)
                if isinstance(cached, dict) and cached.get("skill_adj"):
                    self.skill_adj = defaultdict(dict, cached["skill_adj"])
            except Exception as exc:
                logger.warning("Không thể nạp skill_graph_cache.joblib: %s", exc)

        for fname in (
            "gbdt_skill_graph_v5_sw_boot.joblib",
            "gbdt_skill_graph_v3.joblib",
            "gbdt_skill_graph_v2.joblib",
            "gbdt_skill_graph_edu.joblib",
        ):
            gbdt_path = self.models_dir / fname
            if gbdt_path.exists():
                try:
                    self.gbdt_model = joblib.load(gbdt_path)
                    break
                except Exception as exc:
                    logger.warning("Không thể nạp %s: %s", fname, exc)

        try:
            from sentence_transformers import SentenceTransformer

            self.embed_model = SentenceTransformer("all-MiniLM-L6-v2")
        except Exception as exc:
            logger.warning("SentenceTransformer chưa khả dụng, dùng BM25 fallback: %s", exc)
            self.embed_model = None

        logger.info(
            "SkillKnowledgeGraphEngine sẵn sàng trong %.2fs (GBDT=%s, Embedder=%s, GraphNodes=%d)",
            time.time() - t0,
            self.gbdt_model is not None,
            self.embed_model is not None,
            len(self.skill_adj),
        )

    def _encode_texts(self, texts: list[str]) -> Optional[np.ndarray]:
        if self.embed_model is None or not texts:
            return None
        return self.embed_model.encode(
            texts, show_progress_bar=False, normalize_embeddings=True
        )

    def _encode_jobs_cached(
        self,
        jobs: list[dict[str, Any]],
        job_texts: list[str],
        job_titles: list[str],
    ) -> tuple[Optional[np.ndarray], Optional[np.ndarray]]:
        """Cache embedding của job theo (job_post_id, hash) để tránh encode lại khi nhiều user cùng gọi."""
        if self.embed_model is None or not jobs:
            return None, None

        keys = [(str(j["job_post_id"]), hash(txt)) for j, txt in zip(jobs, job_texts)]
        missing_indices: list[int] = []
        cached_pairs: list[Optional[tuple[np.ndarray, np.ndarray]]] = [None] * len(jobs)

        with self._emb_cache_lock:
            for idx, key in enumerate(keys):
                hit = self._job_emb_cache.get(key)
                if hit is not None:
                    cached_pairs[idx] = hit
                else:
                    missing_indices.append(idx)

        if missing_indices:
            miss_texts = [job_texts[i] for i in missing_indices]
            miss_titles = [job_titles[i] for i in missing_indices]
            new_embs = self._encode_texts(miss_texts)
            new_title_embs = self._encode_texts(miss_titles)
            if new_embs is not None and new_title_embs is not None:
                with self._emb_cache_lock:
                    if len(self._job_emb_cache) > 5000:
                        self._job_emb_cache.clear()
                    for pos, orig_idx in enumerate(missing_indices):
                        pair = (new_embs[pos], new_title_embs[pos])
                        self._job_emb_cache[keys[orig_idx]] = pair
                        cached_pairs[orig_idx] = pair

        if any(p is None for p in cached_pairs):
            return self._encode_texts(job_texts), self._encode_texts(job_titles)

        job_embs = np.vstack([p[0] for p in cached_pairs])  # type: ignore[index]
        title_embs = np.vstack([p[1] for p in cached_pairs])  # type: ignore[index]
        return job_embs, title_embs

    def rank_jobs(
        self,
        cv_text: str,
        cv_profile: dict[str, Any],
        jobs: list[dict[str, Any]],
        top_k: int = 20,
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        """Tính 19 đặc trưng, chấm điểm GBDT (hoặc fallback) và trả về top_k job."""
        cv_skills = {
            tok for raw in cv_profile.get("skills_raw", []) for tok in normalize_skill_tokens(raw)
        }
        cv_edu_lv = int(cv_profile.get("education_level", 0))
        cv_years_exp = float(cv_profile.get("years_experience", 0.0))
        cv_majors = cv_profile.get("education_majors", [])
        cv_major_str = ", ".join(cv_majors)
        cv_major_groups = detect_major_groups(cv_major_str)
        experiences = cv_profile.get("experiences", [])
        cv_past_roles = ", ".join(e.get("position", "") for e in experiences[:4] if e.get("position"))
        target_pos = cv_profile.get("target_position") or (
            experiences[0]["position"] if experiences else ""
        )
        if not jobs:
            cv_summary = {
                **cv_profile,
                "skills": sorted(cv_skills),
                "overall_score": 0.0,
                "total_jobs_scanned": 0,
            }
            return cv_summary, []

        cv_track = get_cv_track(target_pos or cv_text[:300])

        M_job = len(jobs)
        if M_job == 0:
            return {"overall_score": 0.0, "skills": sorted(cv_skills), **cv_profile}, []

        job_texts = [f"{j['job_title']} {j['description']} {j['requirements']}" for j in jobs]
        job_titles = [j["job_title"] for j in jobs]

        bm25 = FastBM25(min_df=1).fit(job_texts)
        bm25_scores = bm25.batch_query([cv_text])[0]
        bm25_order = np.argsort(-bm25_scores)
        bm25_ranks = np.empty_like(bm25_order, dtype=np.float32)
        bm25_ranks[bm25_order] = np.arange(1, M_job + 1)
        bm25_norm = (bm25_scores - bm25_scores.min()) / (bm25_scores.max() - bm25_scores.min() + 1e-8)

        job_embs, job_title_embs = self._encode_jobs_cached(jobs, job_texts, job_titles)
        cv_emb = self._encode_texts([cv_text])

        if job_embs is not None and cv_emb is not None:
            cosine_scores = np.dot(job_embs, cv_emb[0])
        else:
            cosine_scores = bm25_norm.copy()

        cos_order = np.argsort(-cosine_scores)
        cos_ranks = np.empty_like(cos_order, dtype=np.float32)
        cos_ranks[cos_order] = np.arange(1, M_job + 1)
        cos_norm = (cosine_scores - cosine_scores.min()) / (cosine_scores.max() - cosine_scores.min() + 1e-8)

        rrf_bm25 = 1.0 / (60.0 + bm25_ranks)
        rrf_cos = 1.0 / (60.0 + cos_ranks)
        bm25_x_cos = bm25_norm * cos_norm
        bm25_cos_gap = np.abs(bm25_norm - cos_norm)

        cv_maj_emb = self._encode_texts([cv_major_str])[0] if (cv_major_str and self.embed_model) else None
        target_emb = self._encode_texts([target_pos])[0] if (target_pos and self.embed_model) else None
        past_emb = self._encode_texts([cv_past_roles])[0] if (cv_past_roles and self.embed_model) else None

        X_rows: list[list[float]] = []
        evidences: list[dict[str, Any]] = []
        exp_titles: list[float] = []
        edu_major_matches: list[float] = []

        for j_idx, job in enumerate(jobs):
            ev = compute_skill_evidence(
                cv_skills, job["skill_set"], self.skill_adj, cv_edu_lv, job["edu_level"]
            )
            evidences.append(ev)

            kg_direct_jaccard = float(ev["direct_jaccard"])
            kg_soft_coverage = float(ev["soft_coverage"])
            kg_missing_ratio = float(ev["missing_ratio"])
            kg_related_bonus = float(kg_soft_coverage - kg_direct_jaccard)

            job_t_grps = detect_major_groups(f"{job['job_title']} {job['domain_names']}")
            if not cv_major_str:
                edu_major_job = 0.5
                edu_major_title = 0.5
            elif cv_major_groups and job_t_grps and (cv_major_groups & job_t_grps):
                edu_major_job = 0.90
                edu_major_title = 0.90
            elif cv_maj_emb is not None and job_title_embs is not None:
                sim_mt = float(np.clip(np.dot(job_title_embs[j_idx], cv_maj_emb), 0.0, 1.0))
                edu_major_job = sim_mt
                edu_major_title = sim_mt
            else:
                edu_major_job = 0.5
                edu_major_title = 0.5
            edu_major_matches.append(edu_major_title)

            if target_emb is not None and job_title_embs is not None:
                sim_main = float(np.clip(np.dot(job_title_embs[j_idx], target_emb), 0.0, 1.0))
                sim_past = (
                    float(np.clip(np.dot(job_title_embs[j_idx], past_emb), 0.0, 1.0))
                    if past_emb is not None
                    else 0.0
                )
                exp_title = 0.8 * sim_main + 0.2 * sim_past if sim_past > 0 else sim_main
            else:
                exp_title = 0.5 * bm25_norm[j_idx] + 0.5 * kg_soft_coverage
            exp_titles.append(exp_title)

            exp_proj = 0.5 * float(bm25_norm[j_idx]) + 0.5 * kg_soft_coverage
            job_exp = float(job["years_required"])
            delta_exp = cv_years_exp - job_exp
            asym_exp = delta_exp * 1.5 if delta_exp < 0 else min(delta_exp, 2.0)
            years_meet = 1.0 if (cv_years_exp >= job_exp or job_exp <= 0) else min(cv_years_exp / max(job_exp, 1.0), 1.0)
            exp_title_years = round((0.5 * exp_title + 0.5 * years_meet) * 4.0) / 4.0

            j_track = get_job_track(job["job_title"])
            exp_track = 0.5 if (cv_track in ("DATA_AI", "DEV") and j_track in ("GENERAL", "MGMT")) else 0.0

            X_rows.append([
                float(bm25_norm[j_idx]), float(cos_norm[j_idx]),
                float(rrf_bm25[j_idx]), float(rrf_cos[j_idx]),
                float(bm25_x_cos[j_idx]), float(bm25_cos_gap[j_idx]),
                kg_direct_jaccard, kg_soft_coverage, kg_missing_ratio, kg_related_bonus,
                float(ev["edu_gap"]), float(ev["edu_meet"]),
                edu_major_job, edu_major_title,
                exp_proj, exp_title, exp_title_years, asym_exp, exp_track,
            ])

        X_matrix = np.array(X_rows, dtype=np.float32)
        if self.gbdt_model is not None and getattr(self.gbdt_model, "n_features_in_", 0) == 19:
            fit_scores = np.clip(self.gbdt_model.predict(X_matrix), 0.0, 1.0) * 100.0
        else:
            fit_scores = (
                0.30 * X_matrix[:, 7]
                + 0.20 * X_matrix[:, 1]
                + 0.15 * X_matrix[:, 12]
                + 0.15 * X_matrix[:, 14]
                + 0.10 * X_matrix[:, 16]
                + 0.10 * X_matrix[:, 11]
            ) * 100.0

        ranked: list[dict[str, Any]] = []
        for j_idx, job in enumerate(jobs):
            ev = evidences[j_idx]
            job_exp = float(job["years_required"])
            excess_ratio = max(0.0, (cv_years_exp / max(job_exp, 1.0)) - 2.0)
            p_overqual = max(0.60, 1.0 - 0.06 * excess_ratio)
            c_core = min(1.0, 0.60 + ev["direct_coverage"]) if len(job["skill_set"]) >= 3 else 1.0
            overall = round(min(100.0, max(0.0, float(fit_scores[j_idx]) * p_overqual * c_core)), 2)

            skill_s, exp_s, edu_s = compute_sub_scores(
                ev, cv_years_exp, job_exp, exp_titles[j_idx], edu_major_matches[j_idx]
            )
            ranked.append({
                **job,
                "overall_score": overall,
                "skill_score": skill_s,
                "experience_score": exp_s,
                "education_score": edu_s,
                "missing_skills": ev["missing_skills"],
                "direct_matches": ev["direct_matches"],
            })

        ranked.sort(key=lambda x: x["overall_score"], reverse=True)
        top_ranked = ranked[:top_k]
        avg_score = round(float(np.mean([j["overall_score"] for j in top_ranked[:10]])), 2) if top_ranked else 0.0
        cv_summary = {
            **cv_profile,
            "skills": sorted(cv_skills),
            "overall_score": avg_score,
            "total_jobs_scanned": len(jobs),
        }
        return cv_summary, top_ranked


_engine_instance: Optional[SkillKnowledgeGraphEngine] = None
_engine_lock = threading.Lock()


def get_matching_engine() -> SkillKnowledgeGraphEngine:
    """Trả về thread-safe singleton SkillKnowledgeGraphEngine (Double-Checked Locking)."""
    global _engine_instance
    if _engine_instance is None:
        with _engine_lock:
            if _engine_instance is None:
                _engine_instance = SkillKnowledgeGraphEngine()
    return _engine_instance


_TIME_RANGE_LABELS = {
    "ACTIVE": "Còn hạn",
    "WITHIN_3_MONTHS": "Trong vòng 3 tháng",
    "WITHIN_6_MONTHS": "Trong vòng 6 tháng",
    "WITHIN_1_YEAR": "Trong vòng 1 năm",
}


def _build_applied_filters_context(
    db: Session,
    analysis: CVAnalysis,
    time_range: str = "ACTIVE",
) -> dict[str, str]:
    """Chuyển các tiêu chí bộ lọc trên CVAnalysis thành nhãn tiếng Việt cho LLM."""
    job_type_labels = {
        "FULL_TIME": "Toàn thời gian",
        "PART_TIME": "Bán thời gian",
        "INTERNSHIP": "Thực tập",
        "CONTRACT": "Hợp đồng",
        "FREELANCE": "Tự do",
    }
    workplace_labels = {
        "ON_SITE": "Tại văn phòng",
        "REMOTE": "Từ xa",
        "HYBRID": "Linh hoạt",
    }
    applied: dict[str, str] = {}
    if analysis.target_domain_id is not None:
        domain = db.get(Domain, analysis.target_domain_id)
        applied["Lĩnh vực"] = domain.domain_name if domain else f"Mã {analysis.target_domain_id}"
    if analysis.target_city:
        applied["Địa điểm"] = analysis.target_city
    if analysis.target_job_type:
        applied["Loại hình công việc"] = job_type_labels.get(
            analysis.target_job_type, analysis.target_job_type
        )
    if analysis.target_workplace_type:
        applied["Hình thức làm việc"] = workplace_labels.get(
            analysis.target_workplace_type, analysis.target_workplace_type
        )
    if analysis.target_experience_years is not None:
        applied["Kinh nghiệm mục tiêu"] = f"{analysis.target_experience_years} năm"
    if analysis.target_position_title:
        applied["Vị trí mục tiêu"] = analysis.target_position_title
    if analysis.target_min_salary is not None:
        applied["Mức lương tối thiểu"] = f"{analysis.target_min_salary:,} VNĐ"
    if time_range != "ACTIVE" and time_range in _TIME_RANGE_LABELS:
        applied["Thời gian việc làm"] = _TIME_RANGE_LABELS[time_range]
    return applied


def run_cv_analysis(
    db: Session,
    analysis: CVAnalysis,
    cv_text: str,
    cv_profile: dict[str, Any],
    top_k: int = 20,
    include_job_explanations: bool = False,
    time_range: str = "ACTIVE",
) -> dict[str, Any]:
    """Chạy toàn bộ pipeline phân tích CV và lưu kết quả vào DB trong 1 transaction."""
    t0 = time.perf_counter()
    analysis.status = "PROCESSING"
    db.flush()

    try:
        applied_filters = _build_applied_filters_context(db, analysis, time_range=time_range)
        jobs = fetch_approved_jobs(db, analysis, time_range=time_range)
        if not jobs:
            cv_skills = {
                tok
                for raw in cv_profile.get("skills_raw", [])
                for tok in normalize_skill_tokens(raw)
            }
            cv_summary = {
                **cv_profile,
                "skills": sorted(cv_skills),
                "overall_score": 0.0,
                "total_jobs_scanned": 0,
                "applied_filters": applied_filters,
            }
            top_jobs: list[dict[str, Any]] = []
        else:
            engine = get_matching_engine()
            cv_profile_for_rank = dict(cv_profile)
            if analysis.target_position_title and not cv_profile_for_rank.get("target_position"):
                cv_profile_for_rank["target_position"] = analysis.target_position_title
            if analysis.target_experience_years is not None and float(cv_profile_for_rank.get("years_experience") or 0) == 0:
                cv_profile_for_rank["years_experience"] = float(analysis.target_experience_years)
            cv_summary, top_jobs = engine.rank_jobs(cv_text, cv_profile_for_rank, jobs, top_k=top_k)
            cv_summary["applied_filters"] = applied_filters

        evaluation = generate_cv_evaluation_with_llm(cv_text, cv_summary, top_jobs)

        saved_results: list[MatchedResult] = []
        for job in top_jobs:
            feedback = (
                generate_job_explanation_with_llm(cv_text, cv_summary, job)
                if include_job_explanations
                else None
            )
            mr = MatchedResult(
                analysis_id=analysis.analysis_id,
                job_post_id=job["job_post_id"],
                overall_score=Decimal(f"{job['overall_score']:.2f}"),
                skill_score=Decimal(f"{job['skill_score']:.2f}"),
                experience_score=Decimal(f"{job['experience_score']:.2f}"),
                education_score=Decimal(f"{job['education_score']:.2f}"),
                missing_skills=job["missing_skills"],
                ai_feedback=feedback,
            )
            db.add(mr)
            saved_results.append(mr)

        analysis.status = "COMPLETED"
        analysis.total_jobs_scanned = len(jobs)
        analysis.matched_jobs_count = len(saved_results)
        analysis.execution_time_ms = int((time.perf_counter() - t0) * 1000)
        analysis.evaluation = evaluation
        db.commit()
        db.refresh(analysis)
        return {"analysis": analysis, "evaluation": evaluation, "results": saved_results}
    except Exception:
        db.rollback()
        analysis.status = "FAILED"
        db.commit()
        raise


def explain_matched_job(
    db: Session,
    matched: MatchedResult,
    cv_text: str,
    cv_profile: dict[str, Any],
) -> tuple[str, bool]:
    """Giải thích chi tiết cho 1 job (lazy): trả về cache trong DB nếu đã có."""
    if matched.ai_feedback:
        return matched.ai_feedback, True

    jp = matched.job_post
    cv_skills = {
        tok for raw in cv_profile.get("skills_raw", []) for tok in normalize_skill_tokens(raw)
    }
    job_skills = {
        tok for js in jp.skills if js.skill for tok in normalize_skill_tokens(js.skill.skill_name)
    }
    job_info = {
        "job_title": jp.title,
        "company_name": jp.company.name if jp.company else "",
        "job_description": jp.job_description or "",
        "requirements": jp.requirements or "",
        "overall_score": float(matched.overall_score),
        "skill_score": float(matched.skill_score),
        "experience_score": float(matched.experience_score),
        "education_score": float(matched.education_score),
        "years_required": float(jp.experience_years_min or 0.0),
        "direct_matches": sorted(cv_skills & job_skills),
        "missing_skills": matched.missing_skills or [],
    }
    feedback = generate_job_explanation_with_llm(
        cv_text, {**cv_profile, "skills": sorted(cv_skills)}, job_info
    )
    matched.ai_feedback = feedback
    db.commit()
    return feedback, False
