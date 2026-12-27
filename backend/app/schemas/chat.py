from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ChatSessionCreate(BaseModel):
    title: str = Field(default="新会话", max_length=200)


class ChatSessionOut(BaseModel):
    id: int
    session_id: str
    title: str
    created_at: datetime


class ChatSessionSummary(BaseModel):
    id: int
    session_id: str
    title: str
    message_count: int
    last_message: str | None = None
    created_at: datetime
    updated_at: datetime


class ChatMessageRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=64)
    message: str = Field(min_length=1, max_length=4000)
    stream: bool = True


class ChatMessageOut(BaseModel):
    id: int
    role: str
    content: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class ChatHistoryOut(BaseModel):
    session_id: str
    messages: list[ChatMessageOut]


class ChatResponse(BaseModel):
    session_id: str
    intent: str
    answer: str
    citations: list[dict[str, Any]] = Field(default_factory=list)
    recommendations: dict[str, Any] | None = None
    comparison: dict[str, Any] | None = None
    tool_results: dict[str, Any] = Field(default_factory=dict)
    need_followup: bool = False
    error: str | None = None
