"""Endpoints for CV upload, skill extraction, CV-Job matching analysis, and LLM explanations."""

from pathlib import Path
import unicodedata
from urllib.parse import quote
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.config import settings
from app.core.database import get_db
from app.core.dependencies import bearer_scheme, require_roles
from app.models.business import (
    CVAnalysis,
    CandidateProfile,
    JobPost,
    MatchedResult,
    Resume,
    ResumeSkill,
)
from app.schemas.resumes import (
    CVAnalysisCreateRequest,
    CVAnalysisListResponse,
    CVAnalysisResponse,
    CVEvaluationLLMResponse,
    JobExplanationResponse,
    MatchedJobResultResponse,
    ResumeListResponse,
    ResumeResponse,
    ResumeSkillResponse,
    ResumeUploadResponse,
)
from app.services.cv_extractor import extract_skills_from_text
from app.services.ml_utils import normalize_skill_tokens
from app.services.matching_engine import explain_matched_job, run_cv_analysis
from app.services.pdf_parser import (
    map_and_save_resume_skills,
    parse_resume_pdf,
    validate_pdf_upload,
)
from app.services.storage_service import (
    build_pdf_key,
    delete_pdf_from_minio,
    read_pdf_from_minio,
    upload_pdf_to_minio,
)

router = APIRouter(
    prefix="/resumes",
    tags=["CV Analysis (Tải CV PDF & Phân tích độ phù hợp)"],
)


def _get_candidate_profile(db: Session, token_payload: dict) -> CandidateProfile:
    account_id = uuid.UUID(str(token_payload.get("sub")))
    candidate = (
        db.query(CandidateProfile)
        .filter(CandidateProfile.account_id == account_id)
        .first()
    )
    if candidate is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy hồ sơ ứng viên tương ứng với tài khoản.",
        )
    return candidate


def _serialize_resume(resume: Resume) -> ResumeResponse:
    skills_out = [
        ResumeSkillResponse(
            skill_id=rs.skill_id,
            skill_name=rs.skill.skill_name,
            category=rs.skill.category,
            years_experience=float(rs.years_experience) if rs.years_experience is not None else None,
            proficiency_level=rs.proficiency_level,
            confidence_score=float(rs.confidence_score),
        )
        for rs in resume.skills
        if rs.skill is not None
    ]
    return ResumeResponse(
        resume_id=resume.resume_id,
        candidate_id=resume.candidate_id,
        title=resume.title,
        file_name=resume.file_name,
        file_url=resume.file_url,
        file_size_bytes=resume.file_size_bytes,
        created_at=resume.created_at,
        skills=skills_out,
    )


def _serialize_matched_result(mr: MatchedResult) -> MatchedJobResultResponse:
    jp = mr.job_post
    missing_skills = mr.missing_skills if isinstance(mr.missing_skills, list) else []
    missing_lower = {
        tok
        for s in missing_skills
        if s
        for tok in (normalize_skill_tokens(str(s)) or {str(s).strip().lower()})
    }
    job_skill_names = (
        [js.skill.skill_name for js in jp.skills if js.skill is not None and js.skill.skill_name]
        if jp and getattr(jp, "skills", None)
        else []
    )
    if not job_skill_names and jp is not None:
        job_skill_names = sorted(
            extract_skills_from_text(
                f"{jp.title or ''}\n{jp.position or ''}\n{jp.requirements or ''}\n{jp.job_description or ''}"
            )
        )
    matched_skills = [
        s
        for s in job_skill_names
        if s.strip().lower() not in missing_lower
        and not any(tok in missing_lower for tok in normalize_skill_tokens(s))
    ]

    return MatchedJobResultResponse(
        match_id=mr.match_id,
        job_post_id=mr.job_post_id,
        job_title=jp.title if jp else "",
        position=jp.position if jp else "",
        company_name=jp.company.name if (jp and jp.company) else "",
        city=jp.address.city if (jp and jp.address) else None,
        job_type=jp.job_type if jp else "FULL_TIME",
        workplace_type=jp.workplace_type if jp else "ON_SITE",
        salary_min=jp.salary_min if jp else None,
        salary_max=jp.salary_max if jp else None,
        is_salary_negotiable=jp.is_salary_negotiable if jp else False,
        experience_years_min=float(jp.experience_years_min) if (jp and jp.experience_years_min is not None) else None,
        required_education=jp.required_education if jp else None,
        overall_score=float(mr.overall_score),
        skill_score=float(mr.skill_score),
        experience_score=float(mr.experience_score),
        education_score=float(mr.education_score),
        matched_skills=matched_skills,
        missing_skills=missing_skills,
        ai_feedback=mr.ai_feedback,
        created_at=mr.created_at,
    )


def _serialize_analysis(
    analysis: CVAnalysis,
    results: list[MatchedResult],
    evaluation: dict | None = None,
) -> CVAnalysisResponse:
    sorted_results = sorted(results, key=lambda r: float(r.overall_score), reverse=True)
    eval_data = evaluation if evaluation is not None else analysis.evaluation
    return CVAnalysisResponse(
        analysis_id=analysis.analysis_id,
        resume_id=analysis.resume_id,
        target_position_title=analysis.target_position_title,
        target_city=analysis.target_city,
        target_domain_id=analysis.target_domain_id,
        target_job_type=analysis.target_job_type,
        target_workplace_type=analysis.target_workplace_type,
        target_min_salary=analysis.target_min_salary,
        target_experience_years=(
            float(analysis.target_experience_years)
            if analysis.target_experience_years is not None
            else None
        ),
        target_job_level=analysis.target_job_level,
        status=analysis.status,
        total_jobs_scanned=analysis.total_jobs_scanned,
        matched_jobs_count=analysis.matched_jobs_count,
        execution_time_ms=analysis.execution_time_ms,
        created_at=analysis.created_at,
        evaluation=CVEvaluationLLMResponse(**eval_data) if eval_data else None,
        matched_results=[_serialize_matched_result(mr) for mr in sorted_results],
    )


@router.post(
    "/upload",
    response_model=ResumeUploadResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(bearer_scheme)],
)
async def upload_cv(
    file: UploadFile = File(...),
    title: str | None = Form(None, max_length=150),
    token_payload: dict = Depends(require_roles("CANDIDATE", "ADMIN")),
    db: Session = Depends(get_db),
):
    """Tải lên CV PDF, validate OWASP, lưu file UUID và trích xuất kỹ năng."""
    candidate = _get_candidate_profile(db, token_payload)
    file_bytes = await file.read(settings.MAX_UPLOAD_SIZE_BYTES + 1)
    if len(file_bytes) > settings.MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Kích thước tệp PDF vượt quá giới hạn tối đa 10MB.",
        )
    safe_name = validate_pdf_upload(file.filename, file_bytes)

    parsed = await run_in_threadpool(parse_resume_pdf, file_bytes)
    resume_id = uuid.uuid4()
    object_key = build_pdf_key(resume_id)
    await run_in_threadpool(upload_pdf_to_minio, object_key, file_bytes, safe_name)
    resume_title = (title.strip() if title and title.strip() else Path(safe_name).stem)[:150]

    resume = Resume(
        resume_id=resume_id,
        candidate_id=candidate.candidate_id,
        title=resume_title,
        file_name=safe_name,
        file_url=object_key,
        file_size_bytes=len(file_bytes),
    )
    try:
        db.add(resume)
        db.flush()

        map_and_save_resume_skills(
            db=db,
            resume_id=resume.resume_id,
            cv_text=parsed["text"],
            extracted_skills=parsed["skills_raw"],
            years_experience=parsed["years_experience"],
        )
        db.commit()
        db.refresh(resume)
    except Exception:
        db.rollback()
        try:
            await run_in_threadpool(delete_pdf_from_minio, object_key)
        except Exception:
            pass
        raise

    return ResumeUploadResponse(
        resume=_serialize_resume(resume),
        extracted_skills_raw=parsed["skills_raw"],
        detected_education=parsed["education_label"],
        detected_years_experience=parsed["years_experience"],
    )


@router.get(
    "",
    response_model=ResumeListResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme)],
)
def list_my_resumes(
    page: int = Query(1, ge=1, description="Số trang hiện tại"),
    limit: int = Query(10, ge=1, le=100, description="Số bản ghi mỗi trang"),
    token_payload: dict = Depends(require_roles("CANDIDATE", "ADMIN")),
    db: Session = Depends(get_db),
):
    """Lấy danh sách CV đã tải lên của ứng viên hiện tại (có phân trang)."""
    candidate = _get_candidate_profile(db, token_payload)
    base_query = db.query(Resume).filter(Resume.candidate_id == candidate.candidate_id)
    total = base_query.count()
    resumes = (
        base_query.options(selectinload(Resume.skills).joinedload(ResumeSkill.skill))
        .order_by(Resume.created_at.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    total_pages = (total + limit - 1) // limit if total > 0 else 0
    return ResumeListResponse(
        items=[_serialize_resume(r) for r in resumes],
        total=total,
        page=page,
        limit=limit,
        total_pages=total_pages,
    )


@router.get(
    "/{resume_id}/file",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme)],
)
def get_my_resume_file(
    resume_id: uuid.UUID,
    token_payload: dict = Depends(require_roles("CANDIDATE", "ADMIN")),
    db: Session = Depends(get_db),
):
    """Mở/tải file PDF CV thuộc sở hữu của ứng viên hiện tại."""
    candidate = _get_candidate_profile(db, token_payload)
    resume = (
        db.query(Resume)
        .filter(
            Resume.resume_id == resume_id,
            Resume.candidate_id == candidate.candidate_id,
        )
        .first()
    )
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy CV hoặc bạn không có quyền truy cập.",
        )
    file_bytes = read_pdf_from_minio(resume.file_url)
    raw_name = (resume.file_name or "cv.pdf").replace('"', "").replace("\n", "").replace("\r", "").strip() or "cv.pdf"
    ascii_name = unicodedata.normalize("NFKD", raw_name).encode("ascii", "ignore").decode("ascii").strip() or "cv.pdf"
    utf8_name = quote(raw_name)
    return Response(
        content=file_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"inline; filename=\"{ascii_name}\"; filename*=UTF-8''{utf8_name}"
        },
    )


@router.delete(
    "/{resume_id}",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme)],
)
def delete_my_resume(
    resume_id: uuid.UUID,
    token_payload: dict = Depends(require_roles("CANDIDATE", "ADMIN")),
    db: Session = Depends(get_db),
):
    """Xóa CV của ứng viên hiện tại khỏi cơ sở dữ liệu và MinIO."""
    candidate = _get_candidate_profile(db, token_payload)
    resume = (
        db.query(Resume)
        .filter(
            Resume.resume_id == resume_id,
            Resume.candidate_id == candidate.candidate_id,
        )
        .first()
    )
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy CV hoặc bạn không có quyền xóa.",
        )

    object_key = resume.file_url
    try:
        db.delete(resume)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Không thể xóa CV đang được sử dụng trong đơn ứng tuyển hoặc dữ liệu liên quan.",
        ) from exc

    delete_pdf_from_minio(object_key)
    return {"message": "Đã xóa CV thành công.", "resume_id": str(resume_id)}


@router.post(
    "/analyze",
    response_model=CVAnalysisResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme)],
)
def analyze_cv(
    payload: CVAnalysisCreateRequest,
    token_payload: dict = Depends(require_roles("CANDIDATE", "ADMIN")),
    db: Session = Depends(get_db),
):
    """Chạy phân tích CV bằng ML Engine + LLM và lưu kết quả vào PostgreSQL."""
    candidate = _get_candidate_profile(db, token_payload)
    resume = (
        db.query(Resume)
        .filter(
            Resume.resume_id == payload.resume_id,
            Resume.candidate_id == candidate.candidate_id,
        )
        .first()
    )
    if resume is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy CV hoặc bạn không có quyền phân tích CV này.",
        )

    file_bytes = read_pdf_from_minio(resume.file_url)
    cv_profile = parse_resume_pdf(file_bytes)

    analysis = CVAnalysis(
        resume_id=resume.resume_id,
        target_position_title=payload.target_position_title,
        target_city=payload.target_city,
        target_domain_id=payload.target_domain_id,
        target_job_type=payload.target_job_type,
        target_workplace_type=payload.target_workplace_type,
        target_min_salary=payload.target_min_salary,
        target_experience_years=payload.target_experience_years,
        target_job_level=payload.target_job_level,
        status="PENDING",
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    outcome = run_cv_analysis(
        db=db,
        analysis=analysis,
        cv_text=cv_profile["text"],
        cv_profile=cv_profile,
        top_k=payload.top_k,
        include_job_explanations=False,
        time_range=payload.time_range,
    )
    return _serialize_analysis(
        outcome["analysis"], outcome["results"], outcome["evaluation"]
    )


@router.get(
    "/analyses",
    response_model=CVAnalysisListResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme)],
)
def list_my_analyses(
    page: int = Query(1, ge=1, description="Số trang hiện tại"),
    limit: int = Query(10, ge=1, le=100, description="Số bản ghi mỗi trang"),
    token_payload: dict = Depends(require_roles("CANDIDATE", "ADMIN")),
    db: Session = Depends(get_db),
):
    """Lấy danh sách lịch sử các phiên phân tích CV của ứng viên hiện tại (có phân trang)."""
    candidate = _get_candidate_profile(db, token_payload)
    base_query = (
        db.query(CVAnalysis)
        .join(Resume, CVAnalysis.resume_id == Resume.resume_id)
        .filter(Resume.candidate_id == candidate.candidate_id)
    )
    total = base_query.count()
    analyses = (
        base_query.options(
            selectinload(CVAnalysis.matched_results)
            .joinedload(MatchedResult.job_post)
            .joinedload(JobPost.company),
            selectinload(CVAnalysis.matched_results)
            .joinedload(MatchedResult.job_post)
            .joinedload(JobPost.address),
        )
        .order_by(CVAnalysis.created_at.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    total_pages = (total + limit - 1) // limit if total > 0 else 0
    return CVAnalysisListResponse(
        items=[_serialize_analysis(a, a.matched_results) for a in analyses],
        total=total,
        page=page,
        limit=limit,
        total_pages=total_pages,
    )


@router.get(
    "/analyses/{analysis_id}",
    response_model=CVAnalysisResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme)],
)
def get_analysis_detail(
    analysis_id: uuid.UUID,
    token_payload: dict = Depends(require_roles("CANDIDATE", "ADMIN")),
    db: Session = Depends(get_db),
):
    """Xem lại kết quả một phiên phân tích CV đã lưu (kiểm tra quyền sở hữu)."""
    candidate = _get_candidate_profile(db, token_payload)
    analysis = (
        db.query(CVAnalysis)
        .join(Resume, CVAnalysis.resume_id == Resume.resume_id)
        .options(
            selectinload(CVAnalysis.matched_results)
            .joinedload(MatchedResult.job_post)
            .joinedload(JobPost.company),
            selectinload(CVAnalysis.matched_results)
            .joinedload(MatchedResult.job_post)
            .joinedload(JobPost.address),
        )
        .filter(
            CVAnalysis.analysis_id == analysis_id,
            Resume.candidate_id == candidate.candidate_id,
        )
        .first()
    )
    if analysis is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy phiên phân tích CV hoặc bạn không có quyền xem.",
        )
    return _serialize_analysis(analysis, analysis.matched_results)


@router.delete(
    "/analyses/{analysis_id}",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme)],
)
def delete_my_analysis(
    analysis_id: uuid.UUID,
    token_payload: dict = Depends(require_roles("CANDIDATE", "ADMIN")),
    db: Session = Depends(get_db),
):
    """Xóa một phiên lịch sử phân tích CV của ứng viên hiện tại."""
    candidate = _get_candidate_profile(db, token_payload)
    analysis = (
        db.query(CVAnalysis)
        .join(Resume, CVAnalysis.resume_id == Resume.resume_id)
        .filter(
            CVAnalysis.analysis_id == analysis_id,
            Resume.candidate_id == candidate.candidate_id,
        )
        .first()
    )
    if analysis is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy phiên phân tích CV hoặc bạn không có quyền xóa.",
        )

    db.delete(analysis)
    db.commit()
    return {"message": "Đã xóa lịch sử phân tích CV thành công.", "analysis_id": str(analysis_id)}


@router.post(
    "/analyses/{analysis_id}/jobs/{job_post_id}/explain",
    response_model=JobExplanationResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme)],
)
def explain_analysis_job(
    analysis_id: uuid.UUID,
    job_post_id: uuid.UUID,
    token_payload: dict = Depends(require_roles("CANDIDATE", "ADMIN")),
    db: Session = Depends(get_db),
):
    """Sinh hoặc lấy giải thích chi tiết từ LLM cho 1 job trong kết quả phân tích."""
    candidate = _get_candidate_profile(db, token_payload)
    matched = (
        db.query(MatchedResult)
        .join(CVAnalysis, MatchedResult.analysis_id == CVAnalysis.analysis_id)
        .join(Resume, CVAnalysis.resume_id == Resume.resume_id)
        .options(
            joinedload(MatchedResult.analysis).joinedload(CVAnalysis.resume),
            joinedload(MatchedResult.job_post).joinedload(JobPost.company),
        )
        .filter(
            MatchedResult.analysis_id == analysis_id,
            MatchedResult.job_post_id == job_post_id,
            Resume.candidate_id == candidate.candidate_id,
        )
        .first()
    )
    if matched is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy kết quả so khớp cho cặp CV và tin tuyển dụng này.",
        )

    file_bytes = read_pdf_from_minio(matched.analysis.resume.file_url)
    cv_profile = parse_resume_pdf(file_bytes)
    feedback, cached = explain_matched_job(
        db=db, matched=matched, cv_text=cv_profile["text"], cv_profile=cv_profile
    )
    return JobExplanationResponse(
        analysis_id=analysis_id,
        job_post_id=job_post_id,
        ai_feedback=feedback,
        cached=cached,
    )
