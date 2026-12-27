from __future__ import annotations

from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    session_id: str
    conversation_id: int
    user_id: int
    message: str
    history: list[dict[str, Any]]
    context: dict[str, Any]
    intent: str
    requirements: dict[str, Any]
    missing_slots: list[str]
    follow_up_question: str | None
    next_action: str
    tool_calls: list[dict[str, Any]]
    tool_results: dict[str, Any]
    answer: str
    citations: list[dict[str, Any]]
    recommendation: dict[str, Any] | None
    comparison: dict[str, Any] | None
    need_followup: bool
    error: str | None
