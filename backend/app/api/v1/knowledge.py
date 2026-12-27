from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from sqlalchemy.orm import Session

from app.api.v1.deps import get_current_user
from app.core.response import ApiResponse, success
from app.db.session import get_db
from app.models.user import SysUser
from app.schemas.knowledge import (
    KnowledgeAnswerResponse,
    KnowledgeDocumentOut,
    KnowledgeQueryRequest,
    KnowledgeRebuildResult,
    KnowledgeSearchResponse,
    KnowledgeUploadResult,
)
from app.services.knowledge_service import get_knowledge_service

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


@router.post("/documents", response_model=ApiResponse[KnowledgeUploadResult], summary="上传知识文档")
async def upload_document(
    file: UploadFile = File(...),
    title: str | None = Form(default=None),
    source: str | None = Form(default=None),
    current_user: SysUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    raw = await file.read()
    result = get_knowledge_service().upload_document(
        db,
        current_user,
        filename=file.filename or "knowledge.md",
        raw=raw,
        title=title,
        source=source,
    )
    return success(result.model_dump(mode="json"))


@router.get("/documents", response_model=ApiResponse[list[KnowledgeDocumentOut]], summary="知识文档列表")
def list_documents(
    _: SysUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    documents = get_knowledge_service().list_documents(db)
    return success([item.model_dump(mode="json") for item in documents])


@router.post("/rebuild", response_model=ApiResponse[KnowledgeRebuildResult], summary="重建知识库向量索引")
def rebuild(
    _: SysUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    result = get_knowledge_service().rebuild(db)
    return success(result.model_dump(mode="json"))


@router.get("/search", response_model=ApiResponse[KnowledgeSearchResponse], summary="知识库向量检索")
def search(
    q: str = Query(min_length=1, max_length=1000),
    top_k: int = Query(default=6, ge=1, le=20),
    _: SysUser = Depends(get_current_user),
) -> dict:
    hits = get_knowledge_service().search(q, top_k=top_k)
    return success({"query": q, "hits": [hit.__dict__ for hit in hits]})


@router.post("/ask", response_model=ApiResponse[KnowledgeAnswerResponse], summary="汽车知识问答")
def ask(
    payload: KnowledgeQueryRequest,
    _: SysUser = Depends(get_current_user),
) -> dict:
    result = get_knowledge_service().ask(payload.query, top_k=payload.top_k)
    return success(result.model_dump(mode="json"))
