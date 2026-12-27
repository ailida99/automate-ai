from __future__ import annotations

import hashlib
import logging
import re
import uuid
from functools import lru_cache
from pathlib import Path

from fastapi import status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.models.knowledge import KnowledgeDocument
from app.models.user import SysUser
from app.rag.embedding import EmbeddingProvider
from app.rag.ingestion import chunk_text, parse_bytes
from app.rag.reranker import Reranker
from app.rag.retriever import MilvusVectorStore
from app.rag.types import RAGHit
from app.repositories import knowledge_repository
from app.schemas.knowledge import (
    KnowledgeAnswerResponse,
    KnowledgeDocumentOut,
    KnowledgeRebuildResult,
    KnowledgeSearchHit,
    KnowledgeUploadResult,
)
from app.services.llm_service import LLMService

logger = logging.getLogger(__name__)
ALLOWED_EXTENSIONS = {".md", ".markdown", ".txt", ".pdf", ".docx"}
MAX_UPLOAD_BYTES = 20 * 1024 * 1024


class KnowledgeService:
    def __init__(
        self,
        *,
        storage_dir: Path | None = None,
        embedding: EmbeddingProvider | None = None,
        vector_store: MilvusVectorStore | None = None,
        reranker: Reranker | None = None,
        llm: LLMService | None = None,
    ) -> None:
        self.settings = get_settings()
        self.storage_dir = storage_dir or self.settings.knowledge_storage_path
        self.embedding = embedding or EmbeddingProvider()
        self.vector_store = vector_store or MilvusVectorStore()
        self.reranker = reranker or Reranker()
        self.llm = llm or LLMService()
        self.storage_dir.mkdir(parents=True, exist_ok=True)

    @property
    def vector_ready(self) -> bool:
        return self.embedding.available and self.vector_store.available

    def _safe_name(self, filename: str) -> str:
        name = Path(filename).name
        name = re.sub(r"[^\w.\-\u4e00-\u9fff]", "_", name)
        return name[:180] or "knowledge.md"

    def _document_out(self, document: KnowledgeDocument) -> KnowledgeDocumentOut:
        return KnowledgeDocumentOut(
            id=document.id,
            title=document.title,
            source=document.source,
            file_name=document.file_name,
            file_type=document.file_type,
            file_size=document.file_size,
            checksum=document.checksum,
            status=document.status,
            chunk_count=document.chunk_count,
            vector_collection=document.vector_collection,
            error_message=document.error_message,
            created_at=document.created_at,
            updated_at=document.updated_at,
        )

    def upload_document(
        self,
        db: Session,
        user: SysUser,
        *,
        filename: str,
        raw: bytes,
        title: str | None = None,
        source: str | None = None,
    ) -> KnowledgeUploadResult:
        suffix = Path(filename).suffix.lower()
        if suffix not in ALLOWED_EXTENSIONS:
            raise AppException("仅支持 md、markdown、txt、pdf、docx", status_code=status.HTTP_400_BAD_REQUEST)
        if not raw:
            raise AppException("上传文件为空", status_code=status.HTTP_400_BAD_REQUEST)
        if len(raw) > MAX_UPLOAD_BYTES:
            raise AppException("文件不能超过 20 MB", status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)

        safe_name = self._safe_name(filename)
        stored_name = f"{uuid.uuid4().hex}_{safe_name}"
        stored_path = self.storage_dir / stored_name
        stored_path.write_bytes(raw)
        checksum = hashlib.sha256(raw).hexdigest()

        document = knowledge_repository.create_document(
            db,
            {
                "uploader_id": user.id,
                "title": (title or Path(filename).stem)[:200],
                "source": source or filename,
                "file_name": safe_name,
                "file_path": str(stored_path),
                "file_type": suffix.lstrip("."),
                "file_size": len(raw),
                "checksum": checksum,
                "status": "processing",
                "vector_collection": self.settings.milvus_collection,
                "extra_metadata": {
                    "chunk_size": self.settings.rag_chunk_size,
                    "chunk_overlap": self.settings.rag_chunk_overlap,
                },
            },
        )

        try:
            text = parse_bytes(filename, raw)
            chunks = chunk_text(
                text,
                chunk_size=self.settings.rag_chunk_size,
                overlap=self.settings.rag_chunk_overlap,
            )
            if not chunks:
                raise ValueError("文档没有可用的文本内容")
            document = knowledge_repository.update_document(
                db, document, {"chunk_count": len(chunks)}
            )

            vector_indexed = False
            message = f"文档已保存，切分为 {len(chunks)} 个片段"
            document_status = "stored"
            error_message = None
            if self.vector_ready:
                vectors = self.embedding.embed_texts([chunk.content for chunk in chunks])
                self.vector_store.upsert_document(
                    document_id=document.id,
                    title=document.title,
                    source=document.source or document.file_name,
                    chunks=chunks,
                    vectors=vectors,
                )
                vector_indexed = True
                document_status = "ready"
                message += "，已写入 Milvus 向量库"
            else:
                error_message = "Embedding 或 Milvus 未配置，文档已保存但尚未建立向量索引"

            document = knowledge_repository.update_document(
                db,
                document,
                {
                    "status": document_status,
                    "error_message": error_message,
                },
            )
            return KnowledgeUploadResult(
                document=self._document_out(document),
                chunks=len(chunks),
                vector_indexed=vector_indexed,
                message=message,
            )
        except Exception as exc:
            logger.exception("Knowledge document ingestion failed: %s", exc)
            knowledge_repository.update_document(
                db, document, {"status": "failed", "error_message": str(exc)[:2000]}
            )
            if isinstance(exc, AppException):
                raise
            raise AppException(f"知识文档处理失败：{exc}", status_code=status.HTTP_500_INTERNAL_SERVER_ERROR) from exc

    def rebuild(self, db: Session) -> KnowledgeRebuildResult:
        if not self.vector_ready:
            return KnowledgeRebuildResult(
                status="skipped",
                documents=0,
                chunks=0,
                message="Embedding 或 Milvus 未配置，无法重建向量索引",
            )

        documents = knowledge_repository.list_rebuildable_documents(db)
        self.vector_store.recreate_collection()
        total_chunks = 0
        success = 0
        errors: list[str] = []
        for document in documents:
            path = Path(document.file_path)
            if not path.exists():
                knowledge_repository.update_document(
                    db, document, {"status": "failed", "error_message": "原始文件不存在"}
                )
                errors.append(f"{document.id}: 原始文件不存在")
                continue
            try:
                text = parse_bytes(document.file_name, path.read_bytes())
                chunks = chunk_text(
                    text,
                    chunk_size=self.settings.rag_chunk_size,
                    overlap=self.settings.rag_chunk_overlap,
                )
                vectors = self.embedding.embed_texts([chunk.content for chunk in chunks])
                self.vector_store.upsert_document(
                    document_id=document.id,
                    title=document.title,
                    source=document.source or document.file_name,
                    chunks=chunks,
                    vectors=vectors,
                )
                knowledge_repository.update_document(
                    db,
                    document,
                    {
                        "status": "ready",
                        "chunk_count": len(chunks),
                        "error_message": None,
                        "vector_collection": self.settings.milvus_collection,
                    },
                )
                total_chunks += len(chunks)
                success += 1
            except Exception as exc:
                logger.exception("Rebuild document failed: %s", document.id)
                knowledge_repository.update_document(
                    db, document, {"status": "failed", "error_message": str(exc)[:2000]}
                )
                errors.append(f"{document.id}: {exc}")

        return KnowledgeRebuildResult(
            status="ok" if not errors else "partial",
            documents=success,
            chunks=total_chunks,
            message="; ".join(errors[:5]) if errors else "向量索引已重建",
        )

    def search(self, query: str, top_k: int | None = None) -> list[RAGHit]:
        if not self.vector_ready:
            raise AppException(
                "Embedding 或 Milvus 未配置，暂时无法进行向量检索",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        limit = top_k or self.settings.rag_top_k
        query_vector = self.embedding.embed_query(query)
        hits = self.vector_store.search(query_vector, top_k=max(limit * 3, limit))
        return self.reranker.rerank(query, hits, self.settings.rag_rerank_top_n)

    def ask(self, query: str, top_k: int | None = None) -> KnowledgeAnswerResponse:
        hits = self.search(query, top_k)
        citations = [
            KnowledgeSearchHit(
                document_id=hit.document_id,
                chunk_index=hit.chunk_index,
                title=hit.title,
                source=hit.source,
                content=hit.content,
                score=round(hit.score, 4),
            )
            for hit in hits
        ]
        if not hits:
            return KnowledgeAnswerResponse(query=query, answer="知识库暂未检索到相关内容。", citations=[])

        context = "\n\n".join(
            f"[{index}] 标题：{hit.title}\n来源：{hit.source}\n内容：{hit.content}"
            for index, hit in enumerate(hits, start=1)
        )
        answer = self.llm.generate(
            "你是汽车知识库问答助手。只能根据给定资料回答，资料不足时明确说明，不要编造参数。",
            f"资料：\n{context}\n\n用户问题：{query}",
        )
        if not answer:
            top = hits[0]
            answer = f"根据知识库「{top.title}」：{top.content[:600]}"
        return KnowledgeAnswerResponse(query=query, answer=answer, citations=citations)

    def list_documents(self, db: Session) -> list[KnowledgeDocumentOut]:
        return [self._document_out(document) for document in knowledge_repository.list_documents(db)]


@lru_cache
def get_knowledge_service() -> KnowledgeService:
    return KnowledgeService()
