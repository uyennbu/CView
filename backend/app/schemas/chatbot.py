"""Pydantic schemas for CView AI Chatbot endpoints."""

from datetime import datetime
from typing import Literal, Optional
import uuid

from pydantic import BaseModel, Field


class ChatbotHistoryTurn(BaseModel):
    """Một lượt hội thoại gần đây (dùng cho khách chưa đăng nhập truyền ngữ cảnh)."""

    role: Literal["USER", "ASSISTANT"]
    content: str = Field(..., min_length=1, max_length=4000)


class ChatbotAskRequest(BaseModel):
    """Payload gửi câu hỏi tới Chatbot."""

    message: str = Field(..., min_length=1, max_length=2000, description="Nội dung câu hỏi của người dùng")
    conversation_id: Optional[uuid.UUID] = Field(
        None, description="ID cuộc hội thoại (chỉ áp dụng khi đã đăng nhập)"
    )
    history: list[ChatbotHistoryTurn] = Field(
        default_factory=list,
        max_length=20,
        description="Lịch sử hội thoại tạm thời phía client cho người dùng chưa đăng nhập",
    )


class ChatbotSuggestedAction(BaseModel):
    """Nút điều hướng nhanh tới tính năng trên website CView."""

    label: str
    path: str


class ChatbotSuggestedJob(BaseModel):
    """Tin tuyển dụng gợi ý đi kèm câu trả lời của chatbot."""

    job_post_id: uuid.UUID
    title: str
    company_name: str
    city: Optional[str] = None
    workplace_type: str
    salary_text: str


class ChatbotAskResponse(BaseModel):
    """Phản hồi của Chatbot cho cả khách và người dùng đã đăng nhập."""

    conversation_id: Optional[uuid.UUID] = None
    is_authenticated: bool
    personalized: bool
    intent: str
    reply: str
    suggested_actions: list[ChatbotSuggestedAction] = Field(default_factory=list)
    suggested_jobs: list[ChatbotSuggestedJob] = Field(default_factory=list)
    created_at: datetime


class ChatbotMessageResponse(BaseModel):
    """Một tin nhắn trong lịch sử hội thoại đã lưu."""

    message_id: int
    sender: str
    content: str
    intent: Optional[str] = None
    suggested_actions: list[ChatbotSuggestedAction] = Field(default_factory=list)
    suggested_jobs: list[ChatbotSuggestedJob] = Field(default_factory=list)
    created_at: datetime


class ChatbotConversationSummary(BaseModel):
    """Tóm tắt một cuộc hội thoại chatbot của người dùng."""

    conversation_id: uuid.UUID
    title: str
    created_at: datetime
    updated_at: datetime
    last_message: Optional[str] = None


class ChatbotConversationListResponse(BaseModel):
    """Danh sách các cuộc hội thoại chatbot đã lưu."""

    items: list[ChatbotConversationSummary]
    total: int
    page: int
    limit: int


class ChatbotConversationDetailResponse(BaseModel):
    """Chi tiết cuộc hội thoại kèm toàn bộ tin nhắn."""

    conversation_id: uuid.UUID
    title: str
    created_at: datetime
    updated_at: datetime
    messages: list[ChatbotMessageResponse]
