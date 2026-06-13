from typing import Optional, Any

from pydantic import BaseModel, Field


class TokenResponse(BaseModel):
    """JWT token response."""

    access_token: str
    token_type: str = "bearer"
    user_id: str
    username: str
    role: str


class ChatResponse(BaseModel):
    """Non-stream chat response."""

    content: str
    thread_id: str


class SSETokenData(BaseModel):
    """SSE token data."""

    type: str = "token"
    content: str


class SSEDoneData(BaseModel):
    """SSE done data."""

    type: str = "done"
    thread_id: str


class SSEErrorData(BaseModel):
    """SSE error data."""

    type: str = "error"
    message: str


class QuestionResponse(BaseModel):
    """Question generation response."""

    questions: list[dict]
    subject: str
    topic: str
    thread_id: Optional[str] = None
    question_set_id: Optional[str] = None


class GradeResponse(BaseModel):
    """Homework grading response."""

    total_score: int = Field(ge=0, le=100)
    rubric_items: list[dict]
    overall_feedback: str
    confidence: float = Field(ge=0, le=1)
    suggestions: list[str]
    thread_id: Optional[str] = None
    submission_id: Optional[str] = None
    review_task_id: Optional[str] = None


class ExamGradeResponse(BaseModel):
    """Exam grading response."""

    total_score: int = Field(ge=0, le=100)
    question_scores: list[dict]
    overall_feedback: str
    confidence: float = Field(ge=0, le=1)
    thread_id: Optional[str] = None


class CourseDesignResponse(BaseModel):
    """Course design response."""

    content: str
    subject: str
    topic: str
    status: str = Field(default="completed", description="completed/collecting")
    missing_fields: list[str] = Field(default_factory=list, description="missing fields")
    thread_id: Optional[str] = None
    course_plan_id: Optional[str] = None


class ReviewResponse(BaseModel):
    """Review response."""

    status: str = Field(description="pending/approved/modified/rejected")
    message: str
    thread_id: str
    score: Optional[dict[str, Any]] = None


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    version: str


class ErrorResponse(BaseModel):
    """Error response."""

    error_code: str
    detail: str


class ConversationItem(BaseModel):
    """Conversation item."""

    thread_id: str
    title: str
    created_at: str
    updated_at: str


class ConversationListResponse(BaseModel):
    """Conversation list response."""

    items: list[ConversationItem]


class MessageItem(BaseModel):
    """Conversation message item."""

    role: str
    content: str
    type: str


class MessageListResponse(BaseModel):
    """Conversation messages response."""

    thread_id: str
    messages: list[MessageItem]
