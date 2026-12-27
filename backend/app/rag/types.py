from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DocumentChunk:
    index: int
    content: str


@dataclass
class RAGHit:
    document_id: int
    chunk_index: int
    title: str
    source: str
    content: str
    score: float = 0.0