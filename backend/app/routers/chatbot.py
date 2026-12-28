"""Router for CView AI Chatbot (supports both anonymous and authenticated users)."""

from typing import Optional
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import (
    bearer_scheme,
    get_current_token_payload,
    get_optional_token_payload,
)
from app.schemas.chatbot import (
    ChatbotAskRequest,
    ChatbotAskResponse,
    ChatbotConversationDetailResponse,
    ChatbotConversationListResponse,
)
from app.services import chatbot_service

router = APIRouter(
    prefix="/chatbot",
    tags=["Chatbot (Hỏi đáp hướng dẫn, tìm việc & tư vấn CV)"],
)


@router.post("/ask", response_model=ChatbotAskResponse, status_code=status.HTTP_200_OK)
def ask_chatbot(
    payload: ChatbotAskRequest,
    token_payload: Optional[dict] = Depends(get_optional_token_payload),
    db: Session = Depends(get_db),
):
    """Gửi câu hỏi tới chatbot (hỗ trợ cả khách chưa đăng nhập và cá nhân hóa/lưu lịch sử khi đã đăng nhập)."""
    account_id: Optional[uuid.UUID] = None
    if token_payload and token_payload.get("sub"):
        try:
            account_id = uuid.UUID(str(token_payload.get("sub")))
        except ValueError:
            account_id = None

    return chatbot_service.ask_chatbot(db=db, payload=payload, account_id=account_id)


@router.get(
    "/conversations",
    response_model=ChatbotConversationListResponse,
    dependencies=[Depends(bearer_scheme)],
)
def list_chatbot_conversations(
    page: int = Query(1, ge=1, description="Số trang hiện tại"),
    limit: int = Query(20, ge=1, le=100, description="Số cuộc hội thoại mỗi trang"),
    token_payload: dict = Depends(get_current_token_payload),
    db: Session = Depends(get_db),
):
    """Lấy danh sách lịch sử hội thoại chatbot của tài khoản đang đăng nhập."""
    account_id = uuid.UUID(str(token_payload.get("sub")))
    return chatbot_service.list_conversations(
        db=db, account_id=account_id, page=page, limit=limit
    )


@router.get(
    "/conversations/{conversation_id}",
    response_model=ChatbotConversationDetailResponse,
    dependencies=[Depends(bearer_scheme)],
)
def get_chatbot_conversation_detail(
    conversation_id: uuid.UUID,
    token_payload: dict = Depends(get_current_token_payload),
    db: Session = Depends(get_db),
):
    """Xem chi tiết toàn bộ tin nhắn trong một cuộc hội thoại chatbot."""
    account_id = uuid.UUID(str(token_payload.get("sub")))
    return chatbot_service.get_conversation_detail(
        db=db, account_id=account_id, conversation_id=conversation_id
    )


@router.delete(
    "/conversations/{conversation_id}",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme)],
)
def delete_chatbot_conversation(
    conversation_id: uuid.UUID,
    token_payload: dict = Depends(get_current_token_payload),
    db: Session = Depends(get_db),
):
    """Xóa một cuộc hội thoại chatbot của tài khoản đang đăng nhập."""
    account_id = uuid.UUID(str(token_payload.get("sub")))
    return chatbot_service.delete_conversation(
        db=db, account_id=account_id, conversation_id=conversation_id
    )
