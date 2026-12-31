"""Service layer for CView AI Chatbot (anonymous & personalized authenticated Q&A)."""

from datetime import datetime, timezone
import logging
import re
from typing import Any, Optional
import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.models.business import (
    Address,
    CVAnalysis,
    CandidateProfile,
    Company,
    JobPost,
    MatchedResult,
    RecruiterProfile,
    Resume,
    ResumeSkill,
    Skill,
)
from app.models.system import Account, AccountRole, ChatbotConversation, ChatbotMessage, Role
from app.schemas.chatbot import (
    ChatbotAskRequest,
    ChatbotAskResponse,
    ChatbotConversationDetailResponse,
    ChatbotConversationListResponse,
    ChatbotConversationSummary,
    ChatbotMessageResponse,
    ChatbotSuggestedAction,
    ChatbotSuggestedJob,
)
from app.services.llm_explainer import get_llm_client

logger = logging.getLogger(__name__)

_CVIEW_GUIDE_ROUTES = [
    {"keywords": ["phân tích cv", "phan tich cv", "upload cv", "tải cv", "tai cv", "chấm điểm cv", "cham diem cv", "cv-analysis"], "label": "Đi tới Phân tích CV", "path": "/cv-analysis"},
    {"keywords": ["tìm việc", "tim viec", "việc làm", "viec lam", "ứng tuyển", "ung tuyen", "jobs"], "label": "Tìm việc làm", "path": "/jobs"},
    {"keywords": ["hồ sơ", "ho so", "tài khoản", "tai khoan", "việc đã lưu", "lịch sử phân tích", "cá nhân"], "label": "Trang cá nhân Ứng viên", "path": "/candidate/account"},
    {"keywords": ["đăng nhập", "dang nhap", "login"], "label": "Đăng nhập Ứng viên", "path": "/login"},
    {"keywords": ["đăng ký", "dang ky", "register", "tạo tài khoản"], "label": "Đăng ký Ứng viên", "path": "/register"},
    {"keywords": ["nhà tuyển dụng", "nha tuyen dung", "đăng tin", "dang tin", "recruiter", "tuyển dụng"], "label": "Cổng Nhà tuyển dụng", "path": "/recruiter/login"},
]

_STOPWORDS_VI = {
    "tôi", "mình", "bạn", "của", "và", "là", "có", "cho", "về", "với", "như", "thế",
    "nào", "ở", "đâu", "được", "không", "cần", "muốn", "tìm", "việc", "làm", "công",
    "hãy", "giúp", "hỏi", "cv", "cview", "trang", "web", "này", "làm", "sao", "để",
    "hướng", "dẫn", "truy", "cập", "mục", "các", "những", "gì", "phù", "hợp",
}


def _format_salary_text(jp: JobPost) -> str:
    if jp.is_salary_negotiable:
        return "Thỏa thuận"
    if jp.salary_min and jp.salary_max:
        return f"{jp.salary_min // 1_000_000}-{jp.salary_max // 1_000_000} triệu"
    if jp.salary_min:
        return f"Từ {jp.salary_min // 1_000_000} triệu"
    if jp.salary_max:
        return f"Đến {jp.salary_max // 1_000_000} triệu"
    return "Thỏa thuận"


def _detect_intent(message: str) -> str:
    q = message.lower()
    if any(k in q for k in ("hướng dẫn", "cách vào", "truy cập", "ở đâu", "vào mục", "bước", "làm sao để", "đăng ký", "đăng nhập")):
        return "NAVIGATION"
    if any(k in q for k in ("giới thiệu", "cview là gì", "trang web này", "hệ thống gì", "tính năng gì", "hoạt động như thế nào")):
        return "ABOUT"
    if any(k in q for k in ("tìm việc", "việc làm", "job", "tuyển dụng", "lương", "vị trí", "gợi ý việc", "python", "react", "java", "backend", "frontend", "data", "marketing")):
        return "JOB_SEARCH"
    if any(k in q for k in ("cv", "hồ sơ", "kỹ năng", "kinh nghiệm", "cải thiện", "phân tích")):
        return "CV_ADVICE"
    return "GENERAL"


def _collect_suggested_actions(message: str, intent: str) -> list[ChatbotSuggestedAction]:
    q = message.lower()
    actions: list[ChatbotSuggestedAction] = []
    seen_paths: set[str] = set()
    for route in _CVIEW_GUIDE_ROUTES:
        if any(kw in q for kw in route["keywords"]):
            actions.append(ChatbotSuggestedAction(label=route["label"], path=route["path"]))
            seen_paths.add(route["path"])

    if not actions:
        if intent == "JOB_SEARCH":
            actions.append(ChatbotSuggestedAction(label="Tìm kiếm việc làm", path="/jobs"))
        elif intent in ("CV_ADVICE", "NAVIGATION"):
            actions.append(ChatbotSuggestedAction(label="Phân tích CV bằng AI", path="/cv-analysis"))
            actions.append(ChatbotSuggestedAction(label="Tìm kiếm việc làm", path="/jobs"))
        elif intent == "ABOUT":
            actions.append(ChatbotSuggestedAction(label="Thử phân tích CV ngay", path="/cv-analysis"))
            actions.append(ChatbotSuggestedAction(label="Khám phá việc làm", path="/jobs"))
    return actions[:3]


def _extract_search_tokens(message: str) -> list[str]:
    tokens = re.findall(r"[a-zA-Z0-9À-ỹ+#.]{2,}", message.lower())
    return [t for t in tokens if t not in _STOPWORDS_VI][:6]


def _search_relevant_jobs(
    db: Session,
    message: str,
    user_context: dict[str, Any],
    limit: int = 4,
) -> list[ChatbotSuggestedJob]:
    """Truy vấn các tin tuyển dụng APPROVED còn hạn phù hợp với câu hỏi và hồ sơ cá nhân."""
    now_utc = datetime.now(timezone.utc)
    base_query = (
        select(JobPost)
        .options(joinedload(JobPost.company), joinedload(JobPost.address))
        .where(
            JobPost.approval_status == "APPROVED",
            or_(JobPost.deadline.is_(None), JobPost.deadline > now_utc),
        )
    )

    tokens = _extract_search_tokens(message)
    candidate_skills: list[str] = user_context.get("skills", [])
    search_terms = tokens or [s.lower() for s in candidate_skills[:3]]

    posts: list[JobPost] = []
    if search_terms:
        conds = []
        for term in search_terms[:4]:
            like_val = f"%{term}%"
            conds.append(JobPost.title.ilike(like_val))
            conds.append(JobPost.position.ilike(like_val))
            conds.append(JobPost.requirements.ilike(like_val))
        posts = list(
            db.scalars(
                base_query.where(or_(*conds))
                .order_by(JobPost.created_at.desc())
                .limit(limit)
            )
            .unique()
            .all()
        )

    if not posts:
        posts = list(
            db.scalars(base_query.order_by(JobPost.created_at.desc()).limit(limit))
            .unique()
            .all()
        )

    return [
        ChatbotSuggestedJob(
            job_post_id=jp.job_post_id,
            title=jp.title,
            company_name=jp.company.name if jp.company else "Doanh nghiệp CView",
            city=jp.address.city if jp.address else None,
            workplace_type=jp.workplace_type,
            salary_text=_format_salary_text(jp),
        )
        for jp in posts
    ]


def _load_user_context(db: Session, account_id: Optional[uuid.UUID]) -> dict[str, Any]:
    """Nạp ngữ cảnh cá nhân hóa từ DB nếu người dùng đã đăng nhập."""
    if not account_id:
        return {"is_authenticated": False, "personalized": False}

    account = db.get(Account, account_id)
    if not account or account.status != "ACTIVE":
        return {"is_authenticated": False, "personalized": False}

    roles = list(
        db.scalars(
            select(Role.role_name)
            .join(AccountRole, AccountRole.role_id == Role.role_id)
            .where(AccountRole.account_id == account_id)
        ).all()
    )
    ctx: dict[str, Any] = {
        "is_authenticated": True,
        "personalized": False,
        "username": account.username,
        "roles": roles,
        "skills": [],
    }

    candidate = db.scalar(
        select(CandidateProfile).where(CandidateProfile.account_id == account_id)
    )
    if candidate:
        ctx["full_name"] = candidate.full_name
        ctx["current_job_title"] = candidate.current_job_title
        ctx["years_of_experience"] = float(candidate.years_of_experience or 0)
        ctx["education_level"] = candidate.education_level

        latest_resume = db.scalar(
            select(Resume)
            .where(Resume.candidate_id == candidate.candidate_id)
            .order_by(Resume.created_at.desc())
        )
        if latest_resume:
            ctx["latest_resume_title"] = latest_resume.title
            skill_rows = list(
                db.scalars(
                    select(Skill.skill_name)
                    .join(ResumeSkill, ResumeSkill.skill_id == Skill.skill_id)
                    .where(ResumeSkill.resume_id == latest_resume.resume_id)
                ).all()
            )
            ctx["skills"] = skill_rows
            ctx["personalized"] = True

            latest_analysis = db.scalar(
                select(CVAnalysis)
                .where(
                    CVAnalysis.resume_id == latest_resume.resume_id,
                    CVAnalysis.status == "COMPLETED",
                )
                .order_by(CVAnalysis.created_at.desc())
            )
            if latest_analysis:
                ctx["latest_analysis_summary"] = latest_analysis.ai_summary
                top_matches = list(
                    db.scalars(
                        select(MatchedResult)
                        .options(joinedload(MatchedResult.job_post))
                        .where(MatchedResult.analysis_id == latest_analysis.analysis_id)
                        .order_by(MatchedResult.overall_score.desc())
                        .limit(3)
                    ).all()
                )
                ctx["top_matches"] = [
                    {
                        "title": m.job_post.title if m.job_post else "",
                        "score": float(m.overall_score),
                        "missing_skills": m.missing_skills or [],
                    }
                    for m in top_matches
                ]

    recruiter = db.scalar(
        select(RecruiterProfile).where(RecruiterProfile.account_id == account_id)
    )
    if recruiter:
        ctx["full_name"] = ctx.get("full_name") or recruiter.full_name
        ctx["recruiter_job_title"] = recruiter.job_title

    return ctx


def _clean_plain_text(text: str) -> str:
    """Loại bỏ ký tự Markdown (#, **, *, `) để hiển thị văn bản thuần gọn đẹp."""
    cleaned = re.sub(r"^\s*#{1,6}\s+", "", text, flags=re.MULTILINE)
    cleaned = re.sub(r"^\s*[-*]\s+", "• ", cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r"\*\*(.+?)\*\*", r"\1", cleaned)
    cleaned = re.sub(r"__(.+?)__", r"\1", cleaned)
    cleaned = re.sub(r"(?<!\w)\*([^*\n]+)\*(?!\w)", r"\1", cleaned)
    cleaned = cleaned.replace("`", "")
    return cleaned.strip()


def _build_fallback_reply(
    message: str,
    intent: str,
    user_context: dict[str, Any],
    suggested_jobs: list[ChatbotSuggestedJob],
) -> str:
    name = user_context.get("full_name") or user_context.get("username")
    greeting = f"Chào {name}! " if name else "Xin chào! "

    if intent == "ABOUT":
        return (
            f"{greeting}CView là nền tảng AI hỗ trợ phân tích CV và kết nối việc làm thông minh:\n"
            "• Phân tích CV PDF bằng công nghệ Skill Knowledge Graph kết hợp mô hình GBDT và giải thích chi tiết bằng AI.\n"
            "• Đối sánh trực tiếp kỹ năng có sẵn và kỹ năng còn thiếu với từng tin tuyển dụng đã được kiểm duyệt.\n"
            "• Hỗ trợ ứng viên tìm việc theo vị trí, địa điểm, lĩnh vực, mức lương và hỗ trợ nhà tuyển dụng đăng tin."
        )

    if intent == "NAVIGATION":
        return (
            f"{greeting}Bạn có thể truy cập nhanh các mục chính trên CView như sau:\n"
            "• Phân tích CV: Vào mục Phân tích CV trên thanh điều hướng (/cv-analysis), tải lên file .pdf (tối đa 10MB) và bấm phân tích.\n"
            "• Tìm việc làm: Vào mục Việc làm (/jobs) để lọc theo từ khóa, địa điểm, lĩnh vực, hình thức và mức lương.\n"
            "• Hồ sơ & Lịch sử: Đăng nhập và bấm vào biểu tượng tài khoản để xem lịch sử phân tích CV hoặc việc làm đã lưu (/candidate/account).\n"
            "• Nhà tuyển dụng: Truy cập cổng Tuyển dụng (/recruiter/login) để đăng bài và theo dõi lượt tiếp cận."
        )

    if intent == "CV_ADVICE":
        if user_context.get("personalized") and user_context.get("skills"):
            skills_str = ", ".join(user_context["skills"][:8])
            top_matches = user_context.get("top_matches") or []
            missing_preview = []
            for m in top_matches:
                for sk in m.get("missing_skills", []):
                    if sk not in missing_preview:
                        missing_preview.append(sk)
            missing_text = (
                f" Các kỹ năng bạn nên cân nhắc bổ sung theo kết quả đối chiếu gần nhất: {', '.join(missing_preview[:5])}."
                if missing_preview
                else ""
            )
            return (
                f"{greeting}Dựa trên CV gần nhất của bạn ({user_context.get('latest_resume_title', 'CV đã tải lên')}), "
                f"hệ thống ghi nhận các kỹ năng: {skills_str}.{missing_text} "
                "Bạn nên bổ sung số liệu định lượng (KPI, kết quả dự án) và đối chiếu lại ở mục Phân tích CV (/cv-analysis)."
            )
        return (
            f"{greeting}Để cải thiện CV hiệu quả trên CView:\n"
            "1. Vào mục Phân tích CV (/cv-analysis) và tải lên file CV định dạng .pdf.\n"
            "2. Xem phần điểm mạnh, điểm yếu và danh sách kỹ năng còn thiếu so với từng công việc.\n"
            "3. Đăng nhập tài khoản Ứng viên để lưu lịch sử các lần phân tích và theo dõi tiến độ cải thiện CV."
        )

    if intent == "JOB_SEARCH":
        if suggested_jobs:
            job_lines = "\n".join(
                f"• {j.title} — {j.company_name} ({j.city or 'Toàn quốc'}, {j.salary_text})"
                for j in suggested_jobs[:3]
            )
            personal_note = (
                f" (gợi ý ưu tiên theo hồ sơ của bạn)"
                if user_context.get("personalized") and user_context.get("skills")
                else ""
            )
            return (
                f"{greeting}Hiện trên CView có các việc làm phù hợp{personal_note}:\n"
                f"{job_lines}\n"
                "Bạn có thể nhấn vào từng công việc bên dưới hoặc vào trang Việc làm (/jobs) để lọc chi tiết và ứng tuyển."
            )
        return (
            f"{greeting}Bạn có thể vào mục Việc làm (/jobs) để tìm kiếm theo từ khóa, thành phố, lĩnh vực và mức lương mong muốn."
        )

    return (
        f"{greeting}Tôi là trợ lý AI của CView. Tôi có thể giúp bạn:\n"
        "• Hướng dẫn sử dụng các mục trên trang web (Phân tích CV /cv-analysis, Tìm việc /jobs, Tài khoản).\n"
        "• Giới thiệu các tính năng của CView.\n"
        "• Gợi ý việc làm phù hợp và tư vấn cải thiện CV.\n"
        + (
            "Vì bạn chưa đăng nhập, tôi vẫn hỗ trợ hỏi đáp ngay; nếu đăng nhập, tôi sẽ lưu lịch sử trò chuyện và cá nhân hóa theo CV của bạn."
            if not user_context.get("is_authenticated")
            else "Tôi đã sẵn sàng hỗ trợ cá nhân hóa theo hồ sơ của bạn!"
        )
    )


def _generate_reply_with_llm(
    message: str,
    intent: str,
    user_context: dict[str, Any],
    suggested_jobs: list[ChatbotSuggestedJob],
    history_turns: list[dict[str, str]],
) -> str:
    client = get_llm_client()
    if client is None:
        return _build_fallback_reply(message, intent, user_context, suggested_jobs)

    jobs_context = [
        {
            "title": j.title,
            "company": j.company_name,
            "city": j.city or "Toàn quốc",
            "workplace_type": j.workplace_type,
            "salary": j.salary_text,
        }
        for j in suggested_jobs
    ]
    system_prompt = (
        "Bạn là CView Assistant — trợ lý AI chính thức của website tuyển dụng & phân tích CV thông minh CView.\n"
        "Kiến trúc & Đường dẫn website:\n"
        "- Trang chủ (`/`): Giới thiệu tổng quan CView (Skill Knowledge Graph + GBDT + LLM).\n"
        "- Phân tích CV (`/cv-analysis`): Tải lên CV PDF (<=10MB), chấm điểm phù hợp, chỉ ra điểm mạnh/yếu/kỹ năng còn thiếu và giải thích từng job.\n"
        "- Tìm việc (`/jobs`): Tìm kiếm & lọc tin tuyển dụng đã kiểm duyệt theo từ khóa, địa điểm, lĩnh vực, hình thức, mức lương.\n"
        "- Tài khoản ứng viên (`/candidate/account`): Cập nhật hồ sơ, xem lịch sử phân tích CV & việc làm đã lưu.\n"
        "- Đăng nhập / Đăng ký ứng viên (`/login`, `/register`); Cổng Nhà tuyển dụng (`/recruiter/login`, `/recruiter/register`, `/recruiter/dashboard`, `/recruiter/post-job`).\n\n"
        f"Ngữ cảnh người dùng hiện tại: {user_context}\n"
        f"Việc làm phù hợp đang mở trên hệ thống: {jobs_context}\n\n"
        "Quy tắc trả lời:\n"
        "- Trả lời bằng tiếng Việt rõ ràng, thân thiện, súc tích (tối đa ~180 từ).\n"
        "- Chỉ dùng văn bản thuần (plain text), TUYỆT ĐỐI KHÔNG dùng ký tự Markdown như #, **, *, __ hoặc dấu backtick (`); dùng dấu • hoặc 1., 2., 3. khi liệt kê.\n"
        "- Nếu người dùng đã đăng nhập và có kỹ năng/CV/kết quả phân tích, hãy cá nhân hóa lời khuyên hoặc gợi ý việc làm dựa trên hồ sơ đó.\n"
        "- Nếu người dùng chưa đăng nhập, vẫn trả lời đầy đủ và có thể gợi ý nhẹ việc đăng nhập nếu muốn lưu lịch sử & cá nhân hóa.\n"
        "- Chỉ nêu các đường dẫn và tin tuyển dụng có thật ở trên, không bịa đặt."
    )

    messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]
    for turn in history_turns[-8:]:
        role_name = "user" if turn["role"] == "USER" else "assistant"
        messages.append({"role": role_name, "content": turn["content"]})
    messages.append({"role": "user", "content": message})

    try:
        resp = client.chat.completions.create(
            model=settings.DEEPSEEK_MODEL,
            messages=messages,
            temperature=0.4,
            max_tokens=500,
            timeout=20.0,
        )
        content = _clean_plain_text(resp.choices[0].message.content or "")
        if content:
            return content
    except Exception as exc:
        logger.warning("Chatbot LLM fallback do lỗi gọi DeepSeek: %s", exc)

    return _build_fallback_reply(message, intent, user_context, suggested_jobs)


def ask_chatbot(
    db: Session,
    payload: ChatbotAskRequest,
    account_id: Optional[uuid.UUID] = None,
) -> ChatbotAskResponse:
    """Xử lý câu hỏi chatbot cho cả khách ẩn danh và người dùng đã đăng nhập (lưu lịch sử & cá nhân hóa)."""
    clean_message = payload.message.strip()
    if not clean_message:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Nội dung câu hỏi không được để trống.",
        )

    user_context = _load_user_context(db, account_id)
    is_auth = bool(user_context.get("is_authenticated"))
    personalized = bool(user_context.get("personalized"))

    conversation: Optional[ChatbotConversation] = None
    history_turns: list[dict[str, str]] = []

    if is_auth and account_id is not None:
        if payload.conversation_id is not None:
            conversation = db.get(ChatbotConversation, payload.conversation_id)
            if not conversation or conversation.account_id != account_id:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Không tìm thấy cuộc hội thoại chatbot.",
                )
            prev_msgs = list(
                db.scalars(
                    select(ChatbotMessage)
                    .where(ChatbotMessage.conversation_id == conversation.conversation_id)
                    .order_by(ChatbotMessage.created_at.desc(), ChatbotMessage.message_id.desc())
                    .limit(8)
                ).all()
            )
            prev_msgs.reverse()
            history_turns = [{"role": m.sender, "content": m.content} for m in prev_msgs]
        else:
            title_preview = clean_message[:80] + ("..." if len(clean_message) > 80 else "")
            conversation = ChatbotConversation(
                account_id=account_id,
                title=title_preview,
            )
            db.add(conversation)
            db.flush()
    else:
        history_turns = [
            {"role": turn.role, "content": turn.content}
            for turn in payload.history[-8:]
        ]

    intent = _detect_intent(clean_message)
    suggested_actions = _collect_suggested_actions(clean_message, intent)
    suggested_jobs = (
        _search_relevant_jobs(db, clean_message, user_context, limit=4)
        if intent in ("JOB_SEARCH", "CV_ADVICE", "GENERAL")
        else []
    )
    reply_text = _generate_reply_with_llm(
        message=clean_message,
        intent=intent,
        user_context=user_context,
        suggested_jobs=suggested_jobs,
        history_turns=history_turns,
    )

    now_utc = datetime.now(timezone.utc)
    if conversation is not None:
        user_msg = ChatbotMessage(
            conversation_id=conversation.conversation_id,
            sender="USER",
            content=clean_message,
            intent=intent,
        )
        bot_msg = ChatbotMessage(
            conversation_id=conversation.conversation_id,
            sender="ASSISTANT",
            content=reply_text,
            intent=intent,
            suggested_actions=[a.model_dump() for a in suggested_actions],
            suggested_jobs=[j.model_dump(mode="json") for j in suggested_jobs],
        )
        conversation.updated_at = now_utc
        db.add_all([user_msg, bot_msg])
        db.commit()
        now_utc = bot_msg.created_at or now_utc

    return ChatbotAskResponse(
        conversation_id=conversation.conversation_id if conversation else None,
        is_authenticated=is_auth,
        personalized=personalized,
        intent=intent,
        reply=reply_text,
        suggested_actions=suggested_actions,
        suggested_jobs=suggested_jobs,
        created_at=now_utc,
    )


def list_conversations(
    db: Session,
    account_id: uuid.UUID,
    page: int = 1,
    limit: int = 20,
) -> ChatbotConversationListResponse:
    """Lấy danh sách các cuộc hội thoại chatbot của tài khoản đang đăng nhập."""
    base_q = select(ChatbotConversation).where(ChatbotConversation.account_id == account_id)
    total = db.scalar(select(func.count()).select_from(base_q.subquery())) or 0

    convs = list(
        db.scalars(
            base_q.order_by(ChatbotConversation.updated_at.desc())
            .offset((page - 1) * limit)
            .limit(limit)
        ).all()
    )
    items: list[ChatbotConversationSummary] = []
    for conv in convs:
        last_msg = db.scalar(
            select(ChatbotMessage.content)
            .where(ChatbotMessage.conversation_id == conv.conversation_id)
            .order_by(ChatbotMessage.created_at.desc(), ChatbotMessage.message_id.desc())
            .limit(1)
        )
        items.append(
            ChatbotConversationSummary(
                conversation_id=conv.conversation_id,
                title=conv.title,
                created_at=conv.created_at,
                updated_at=conv.updated_at,
                last_message=last_msg,
            )
        )
    return ChatbotConversationListResponse(items=items, total=total, page=page, limit=limit)


def get_conversation_detail(
    db: Session,
    account_id: uuid.UUID,
    conversation_id: uuid.UUID,
) -> ChatbotConversationDetailResponse:
    """Xem chi tiết toàn bộ tin nhắn trong một cuộc hội thoại (chỉ chủ sở hữu)."""
    conv = db.get(ChatbotConversation, conversation_id)
    if not conv or conv.account_id != account_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy cuộc hội thoại chatbot.",
        )

    msgs = list(
        db.scalars(
            select(ChatbotMessage)
            .where(ChatbotMessage.conversation_id == conversation_id)
            .order_by(ChatbotMessage.created_at.asc(), ChatbotMessage.message_id.asc())
        ).all()
    )
    return ChatbotConversationDetailResponse(
        conversation_id=conv.conversation_id,
        title=conv.title,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        messages=[
            ChatbotMessageResponse(
                message_id=m.message_id,
                sender=m.sender,
                content=m.content,
                intent=m.intent,
                suggested_actions=[ChatbotSuggestedAction(**a) for a in (m.suggested_actions or [])],
                suggested_jobs=[ChatbotSuggestedJob(**j) for j in (m.suggested_jobs or [])],
                created_at=m.created_at,
            )
            for m in msgs
        ],
    )


def delete_conversation(
    db: Session,
    account_id: uuid.UUID,
    conversation_id: uuid.UUID,
) -> dict[str, Any]:
    """Xóa một cuộc hội thoại chatbot của chính tài khoản đang đăng nhập."""
    conv = db.get(ChatbotConversation, conversation_id)
    if not conv or conv.account_id != account_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy cuộc hội thoại chatbot.",
        )
    db.delete(conv)
    db.commit()
    return {"success": True, "message": "Đã xóa cuộc hội thoại chatbot."}
