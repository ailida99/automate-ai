from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.chat import AgentExecutionLog, Conversation, ConversationMessage


def create_conversation(db: Session, user_id: int, title: str) -> Conversation:
    conversation = Conversation(
        session_id=uuid.uuid4().hex,
        user_id=user_id,
        title=title[:200] or "新会话",
        context_json={},
    )
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation


def get_conversation(db: Session, session_id: str, user_id: int | None = None) -> Conversation | None:
    stmt = (
        select(Conversation)
        .options(selectinload(Conversation.messages))
        .where(Conversation.session_id == session_id)
    )
    if user_id is not None:
        stmt = stmt.where(Conversation.user_id == user_id)
    return db.scalar(stmt)


def update_context(db: Session, conversation: Conversation, context: dict, title: str | None = None) -> Conversation:
    conversation.context_json = context
    if title:
        conversation.title = title[:200]
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation


def add_message(
    db: Session,
    conversation: Conversation,
    *,
    role: str,
    content: str,
    metadata: dict | None = None,
) -> ConversationMessage:
    message = ConversationMessage(
        conversation_id=conversation.id,
        role=role,
        content=content,
        metadata_json=metadata or {},
    )
    db.add(message)
    db.commit()
    db.refresh(message)
    return message


def list_messages(db: Session, conversation_id: int) -> list[ConversationMessage]:
    return list(
        db.scalars(
            select(ConversationMessage)
            .where(ConversationMessage.conversation_id == conversation_id)
            .order_by(ConversationMessage.id)
        ).all()
    )


def log_execution(
    db: Session,
    *,
    conversation_id: int,
    request_id: str,
    intent: str | None,
    status: str,
    tool_calls: list[dict],
    error_message: str | None,
    latency_ms: int,
) -> None:
    log = AgentExecutionLog(
        conversation_id=conversation_id,
        request_id=request_id,
        intent=intent,
        status=status,
        tool_calls=tool_calls,
        error_message=error_message,
        latency_ms=latency_ms,
    )
    db.add(log)
    db.commit()
def delete_conversation(db: Session, session_id: str, user_id: int) -> bool:
    conversation = get_conversation(db, session_id, user_id=user_id)
    if not conversation:
        return False
    db.delete(conversation)
    db.commit()
    return True


def list_conversations(db: Session, user_id: int, limit: int = 50) -> list[Conversation]:
    return list(
        db.scalars(
            select(Conversation)
            .options(selectinload(Conversation.messages))
            .where(Conversation.user_id == user_id)
            .order_by(Conversation.updated_at.desc(), Conversation.id.desc())
            .limit(limit)
        ).all()
    )

