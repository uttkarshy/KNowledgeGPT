from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class CreateKnowledgeBaseRequest(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    color: str | None = Field(default=None, max_length=32)
    icon: str | None = Field(default=None, max_length=64)
    tags: list[str] | None = None
    parent_folder_id: uuid.UUID | None = None
    is_folder: bool = False


class UpdateKnowledgeBaseRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    color: str | None = None
    icon: str | None = None
    tags: list[str] | None = None
    is_archived: bool | None = None


class KnowledgeBasePublic(BaseModel):
    id: uuid.UUID
    parent_folder_id: uuid.UUID | None = None
    name: str
    description: str | None = None
    color: str | None = None
    icon: str | None = None
    tags: list[str] | None = None
    is_archived: bool
    is_folder: bool
    document_count: int
    total_chunk_count: int
    storage_bytes_used: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class KnowledgeBaseStats(BaseModel):
    document_count: int
    total_chunk_count: int
    chat_session_count: int
    storage_bytes_used: int
    documents_by_status: dict[str, int]
