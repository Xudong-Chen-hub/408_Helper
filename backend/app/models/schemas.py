"""
Pydantic schemas for API request/response validation.
"""
from datetime import datetime
from pydantic import BaseModel, Field


# ── Health ──
class HealthResponse(BaseModel):
    status: str
    app: str


class ErrorResponse(BaseModel):
    detail: str


# ── Documents ──
class DocumentOut(BaseModel):
    id: str
    filename: str
    file_type: str | None = None
    file_path: str | None = None
    chunk_count: int = 0
    status: str = "processing"
    created_at: datetime | None = None
    conversation_count: int = 0
    message_count: int = 0
    sources: list["SourceOut"] = []

    class Config:
        from_attributes = True


class DocumentListOut(BaseModel):
    documents: list[DocumentOut]
    total: int


# ── Sources ──
class TextSourceIn(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=1)
    document_id: str | None = None


class WebSearchIn(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)
    mode: str = Field(default="web")     # web / scholar
    speed: str = Field(default="fast")   # fast / deep
    document_id: str | None = None


class SourceOut(BaseModel):
    id: str
    document_id: str | None = None
    source_type: str
    title: str
    content: str
    chunk_count: int = 0
    created_at: datetime | None = None

    class Config:
        from_attributes = True


class SourceListOut(BaseModel):
    sources: list[SourceOut]


# ── Conversations ──
class ConversationCreate(BaseModel):
    document_id: str
    title: str | None = None


class ConversationOut(BaseModel):
    id: str
    document_id: str
    title: str | None = None
    created_at: datetime | None = None

    class Config:
        from_attributes = True


class ConversationListOut(BaseModel):
    conversations: list[ConversationOut]


# ── Chat ──
class Citation(BaseModel):
    chunk_id: str
    text: str
    source: str


class ChatAskIn(BaseModel):
    conversation_id: str
    question: str = Field(..., min_length=1)


class ChatAskOut(BaseModel):
    answer: str
    citations: list[Citation] = []


class MessageOut(BaseModel):
    id: str
    conversation_id: str
    role: str
    content: str
    citations: str | None = None    # JSON string
    created_at: datetime | None = None

    class Config:
        from_attributes = True


class MessageListOut(BaseModel):
    messages: list[MessageOut]


# ── Studio ──
class StudioGenerateIn(BaseModel):
    conversation_id: str | None = None
    document_id: str | None = None
    task_type: str = Field(..., pattern="^(audio|mindmap|ppt)$")


class StudioTaskOut(BaseModel):
    id: str
    conversation_id: str | None = None
    task_type: str
    status: str
    output_path: str | None = None
    created_at: datetime | None = None

    class Config:
        from_attributes = True


class StudioTaskListOut(BaseModel):
    tasks: list[StudioTaskOut]
