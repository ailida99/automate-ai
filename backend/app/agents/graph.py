from __future__ import annotations

from functools import lru_cache

from app.agents.nodes import build_graph
from app.services.llm_service import LLMService


@lru_cache
def get_agent_graph():
    return build_graph(LLMService())
