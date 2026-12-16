from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr

from app.models.enums import UserRole


class AdminUserPublic(BaseModel):
    id: uuid.UUID
    email: EmailStr
    full_name: str | None = None
    role: UserRole
    is_active: bool
    is_verified: bool
    is_suspended: bool
    last_login_at: datetime | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class UserDetailPublic(AdminUserPublic):
    knowledge_base_count: int
    document_count: int
    total_storage_bytes: int


class AnalyticsSummary(BaseModel):
    total_users: int
    total_knowledge_bases: int
    total_documents: int
    total_chunks: int
    total_chat_sessions: int
    total_storage_bytes: int
    api_calls_last_24h: int
    api_errors_last_24h: int
    documents_by_status: dict[str, int]


class ApiUsageLogPublic(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    endpoint: str
    model: str | None = None
    input_tokens: int
    output_tokens: int
    latency_ms: int | None = None
    status_code: int
    created_at: datetime

    model_config = {"from_attributes": True}


class AuditLogPublic(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID | None = None
    action: str
    resource_type: str | None = None
    resource_id: str | None = None
    ip_address: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
