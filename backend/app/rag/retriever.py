from __future__ import annotations

import logging

from pymilvus import MilvusClient

from app.core.config import get_settings
from app.rag.types import DocumentChunk, RAGHit

logger = logging.getLogger(__name__)


class MilvusVectorStore:
    def __init__(self) -> None:
        self.settings = get_settings()
        self._client: MilvusClient | None = None

    @property
    def uri(self) -> str:
        return self.settings.vector_store_uri or self.settings.milvus_uri

    @property
    def available(self) -> bool:
        return bool(self.uri)

    def _get_client(self) -> MilvusClient:
        if not self.available:
            raise RuntimeError("Milvus 配置未填写")
        if self._client is None:
            uri = self.uri
            kwargs = {"uri": uri}
            if uri.startswith("http") and self.settings.milvus_token:
                kwargs["token"] = self.settings.milvus_token
            self._client = MilvusClient(**kwargs)
        return self._client

    def _ensure_collection(self) -> MilvusClient:
        client = self._get_client()
        name = self.settings.milvus_collection
        if not client.has_collection(collection_name=name):
            client.create_collection(
                collection_name=name,
                dimension=self.settings.embedding_dim,
                metric_type="COSINE",
                auto_id=False,
            )
        client.load_collection(collection_name=name)
        return client

    def recreate_collection(self) -> None:
        client = self._get_client()
        name = self.settings.milvus_collection
        if client.has_collection(collection_name=name):
            client.drop_collection(collection_name=name)
        client.create_collection(
            collection_name=name,
            dimension=self.settings.embedding_dim,
            metric_type="COSINE",
            auto_id=False,
        )

    def upsert_document(
        self,
        *,
        document_id: int,
        title: str,
        source: str,
        chunks: list[DocumentChunk],
        vectors: list[list[float]],
    ) -> int:
        client = self._ensure_collection()
        rows = []
        for chunk, vector in zip(chunks, vectors, strict=True):
            rows.append(
                {
                    "id": int(document_id) * 1_000_000 + int(chunk.index),
                    "vector": vector,
                    "document_id": document_id,
                    "chunk_index": chunk.index,
                    "title": title,
                    "source": source,
                    "content": chunk.content,
                }
            )
        if rows:
            client.insert(collection_name=self.settings.milvus_collection, data=rows)
            client.flush(collection_name=self.settings.milvus_collection)
        return len(rows)

    def search(self, vector: list[float], top_k: int) -> list[RAGHit]:
        client = self._ensure_collection()
        results = client.search(
            collection_name=self.settings.milvus_collection,
            data=[vector],
            limit=top_k,
            output_fields=["document_id", "chunk_index", "title", "source", "content"],
        )
        hits: list[RAGHit] = []
        for row in (results[0] if results else []):
            entity = row.get("entity", row)
            content = entity.get("content")
            if not content:
                continue
            hits.append(
                RAGHit(
                    document_id=int(entity.get("document_id", 0)),
                    chunk_index=int(entity.get("chunk_index", 0)),
                    title=str(entity.get("title", "")),
                    source=str(entity.get("source", "")),
                    content=str(content),
                    score=float(row.get("distance", row.get("score", 0.0))),
                )
            )
        return hits