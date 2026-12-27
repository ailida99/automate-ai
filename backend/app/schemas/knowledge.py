from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class KnowledgeDocumentOut(BaseModel):
    id: int
    title: str
    source: str | None
    file_name: str
    file_type: str
    file_size: int
    checksum: str
    status: str
    chunk_count: int
    vector_collection: str | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime


class KnowledgeUploadResult(BaseModel):
    document: KnowledgeDocumentOut
    chunks: int
    vector_indexed: bool
    message: str


class KnowledgeSearchHit(BaseModel):
    document_id: int
    chunk_index: int
    title: str
    source: str
    content: str
    score: float


class KnowledgeSearchResponse(BaseModel):
    query: str
    hits: list[KnowledgeSearchHit]


class KnowledgeQueryRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    top_k: int = Field(default=6, ge=1, le=20)


class KnowledgeAnswerResponse(BaseModel):
    query: str
    answer: str
    citations: list[KnowledgeSearchHit]


class KnowledgeRebuildResult(BaseModel):
    status: str
    documents: int
    chunks: int
    message: str | None = None