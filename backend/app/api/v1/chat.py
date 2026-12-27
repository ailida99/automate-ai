from __future__ import annotations

import asyncio
import json
import time
import uuid
from typing import AsyncIterator

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sse_starlette.sse import EventSourceResponse

from app.agents.graph import get_agent_graph
from app.api.v1.deps import get_current_user
from app.core.response import ApiResponse, success
from app.db.session import get_db, get_session_factory
from app.models.chat import Conversation
from app.models.user import SysUser
from app.repositories import chat_repository
from app.schemas.chat import ChatHistoryOut, ChatMessageOut, ChatMessageRequest, ChatResponse, ChatSessionCreate, ChatSessionOut, ChatSessionSummary

router = APIRouter(prefix="/chat", tags=["chat"])


def _event(event: str, payload: dict) -> dict:
    return {"event": event, "data": json.dumps(payload, ensure_ascii=False)}


def _history(conversation: Conversation) -> list[dict]:
    return [{"role": item.role, "content": item.content} for item in conversation.messages[-20:]]


def _execute_agent(db: Session, conversation: Conversation, user: SysUser, message: str, request_id: str) -> ChatResponse:
    started = time.perf_counter()
    history = _history(conversation)
    state = {
        "session_id": conversation.session_id,
        "conversation_id": conversation.id,
        "user_id": user.id,
        "message": message,
        "history": history,
        "context": conversation.context_json or {},
    }
    error: str | None = None
    result = {}
    try:
        result = get_agent_graph().invoke(state)
        answer = str(result.get("answer", "")).strip() or "暂时无法完成这个请求。"
    except Exception as exc:
        error = str(exc)
        answer = "Agent 处理失败，请稍后重试。"
        result = {"intent": "general", "tool_calls": [], "tool_results": {}, "error": error}

    chat_repository.add_message(db, conversation, role="user", content=message)
    chat_repository.add_message(
        db,
        conversation,
        role="assistant",
        content=answer,
        metadata={
            "intent": result.get("intent"),
            "tool_calls": result.get("tool_calls", []),
            "recommendation_id": (result.get("recommendation") or {}).get("id"),
        },
    )
    title = conversation.title
    if title in {"新会话", "新的选车对话"}:
        title = message[:60]
    chat_repository.update_context(
        db,
        conversation,
        result.get("context") or {"pending_intent": None, "requirements": {}},
        title=title,
    )
    latency_ms = int((time.perf_counter() - started) * 1000)
    chat_repository.log_execution(
        db,
        conversation_id=conversation.id,
        request_id=request_id,
        intent=result.get("intent"),
        status="error" if error else "ok",
        tool_calls=result.get("tool_calls", []),
        error_message=error,
        latency_ms=latency_ms,
    )
    return ChatResponse(
        session_id=conversation.session_id,
        intent=str(result.get("intent", "general")),
        answer=answer,
        citations=result.get("citations", []) or [],
        recommendations=result.get("recommendation"),
        comparison=result.get("comparison"),
        tool_results=result.get("tool_results", {}) or {},
        need_followup=bool(result.get("need_followup", False)),
        error=error or result.get("error"),
    )


async def _stream_chat(user_id: int, session_id: str, message: str) -> AsyncIterator[dict]:
    request_id = uuid.uuid4().hex
    with get_session_factory()() as db:
        conversation = chat_repository.get_conversation(db, session_id, user_id=user_id)
        if not conversation:
            yield _event("error", {"message": "会话不存在或无权限访问"})
            return
        yield _event("status", {"stage": "routing", "message": "正在理解问题并选择工具"})
        try:
            result = await asyncio.to_thread(_execute_agent, db, conversation, db.get(SysUser, user_id), message, request_id)
            for call in result.tool_results.keys():
                yield _event("tool_result", {"tool": call, "status": "ok"})
            for index in range(0, len(result.answer), 8):
                yield _event("token", {"content": result.answer[index : index + 8]})
                await asyncio.sleep(0.018)
            yield _event(
                "done",
                result.model_dump(mode="json"),
            )
        except Exception as exc:
            yield _event("error", {"message": f"Agent 处理失败：{exc}"})


@router.post("/sessions", response_model=ApiResponse[ChatSessionOut], summary="创建对话会话")
def create_session(
    payload: ChatSessionCreate,
    current_user: SysUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    conversation = chat_repository.create_conversation(db, current_user.id, payload.title)
    return success(
        ChatSessionOut(
            id=conversation.id,
            session_id=conversation.session_id,
            title=conversation.title,
            created_at=conversation.created_at,
        ).model_dump(mode="json")
    )


@router.get("/sessions", response_model=ApiResponse[list[ChatSessionSummary]], summary="历史会话列表")
def list_sessions(
    current_user: SysUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    conversations = chat_repository.list_conversations(db, current_user.id)
    items = []
    for conversation in conversations:
        last_message = conversation.messages[-1].content if conversation.messages else None
        items.append(
            ChatSessionSummary(
                id=conversation.id,
                session_id=conversation.session_id,
                title=conversation.title,
                message_count=len(conversation.messages),
                last_message=last_message[:160] if last_message else None,
                created_at=conversation.created_at,
                updated_at=conversation.updated_at,
            ).model_dump(mode="json")
        )
    return success(items)


@router.post("/messages", summary="发送消息，默认返回 SSE")
def send_message(
    payload: ChatMessageRequest,
    current_user: SysUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conversation = chat_repository.get_conversation(db, payload.session_id, user_id=current_user.id)
    if not conversation:
        from app.core.exceptions import AppException

        raise AppException("会话不存在或无权限访问", status_code=404)
    if payload.stream:
        return EventSourceResponse(_stream_chat(current_user.id, payload.session_id, payload.message))
    result = _execute_agent(db, conversation, current_user, payload.message, uuid.uuid4().hex)
    return success(result.model_dump(mode="json"))


@router.delete("/sessions/{session_id}", summary="删除会话")
def delete_session(
    session_id: str,
    current_user: SysUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    from app.core.exceptions import AppException

    if not chat_repository.delete_conversation(db, session_id, current_user.id):
        raise AppException("会话不存在或无权限访问", status_code=404)
    return success({"session_id": session_id, "deleted": True})


@router.get("/sessions/{session_id}/messages", response_model=ApiResponse[ChatHistoryOut], summary="查询会话消息")
def get_messages(
    session_id: str,
    current_user: SysUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    conversation = chat_repository.get_conversation(db, session_id, user_id=current_user.id)
    if not conversation:
        from app.core.exceptions import AppException

        raise AppException("会话不存在或无权限访问", status_code=404)
    messages = [
        ChatMessageOut(
            id=item.id,
            role=item.role,
            content=item.content,
            metadata=item.metadata_json,
            created_at=item.created_at,
        ).model_dump(mode="json")
        for item in conversation.messages
    ]
    return success(ChatHistoryOut(session_id=session_id, messages=messages).model_dump(mode="json"))



