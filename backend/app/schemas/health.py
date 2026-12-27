from __future__ import annotations

from pydantic import BaseModel


class LiveStatus(BaseModel):
    status: str
    app: str
    environment: str
    version: str


class ReadyStatus(BaseModel):
    status: str
    database: str
    milvus_configured: bool
    llm_configured: bool
    embedding_configured: bool