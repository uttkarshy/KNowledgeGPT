from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel

from app.models.enums import MessageRole


class CreateSessionRequest(BaseModel):
    knowledge_base_id: uuid.UUID
    title: str | None = None


class ChatSessionPublic(BaseModel):
    id: uuid.UUID
    knowledge_base_id: uuid.UUID
    title: str
    is_pinned: bool
    is_archived: bool
    is_bookmarked: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CitationPublic(BaseModel):
    document_id: uuid.UUID
    document_name: str
    page_number: int | None = None
    section: str | None = None
    similarity_score: float
    excerpt: str

    model_config = {"from_attributes": True}


class ChatMessagePublic(BaseModel):
    id: uuid.UUID
    role: MessageRole
    content: str
    model_used: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    latency_ms: int | None = None
    confidence_score: float | None = None
    citations: list[CitationPublic] = []
    created_at: datetime

    model_config = {"from_attributes": True}


class AskQuestionRequest(BaseModel):
    question: str
    document_ids: list[uuid.UUID] | None = None
    language: str | None = None
