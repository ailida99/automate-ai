from __future__ import annotations

import logging

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import get_settings
from app.rag.types import RAGHit

logger = logging.getLogger(__name__)


class Reranker:
    def __init__(self) -> None:
        self.settings = get_settings()

    @property
    def available(self) -> bool:
        return bool(
            self.settings.reranker_api_key
            and self.settings.reranker_base_url
            and self.settings.reranker_model
        )

    @retry(stop=stop_after_attempt(2), wait=wait_exponential(min=1, max=4), reraise=True)
    def _request(self, query: str, hits: list[RAGHit], top_n: int) -> list[RAGHit]:
        base = self.settings.reranker_base_url.rstrip("/")
        url = base if base.endswith("/rerank") else f"{base}/rerank"
        with httpx.Client(timeout=60) as client:
            response = client.post(
                url,
                headers={
                    "Authorization": f"Bearer {self.settings.reranker_api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.settings.reranker_model,
                    "query": query,
                    "documents": [hit.content for hit in hits],
                    "top_n": top_n,
                },
            )
            response.raise_for_status()
            data = response.json()
        results = data.get("results") or data.get("data") or []
        reranked: list[RAGHit] = []
        for item in results:
            index = item.get("index")
            if not isinstance(index, int) or index < 0 or index >= len(hits):
                continue
            hit = RAGHit(
                document_id=hits[index].document_id,
                chunk_index=hits[index].chunk_index,
                title=hits[index].title,
                source=hits[index].source,
                content=hits[index].content,
                score=float(item.get("relevance_score", item.get("score", 0.0))),
            )
            reranked.append(hit)
        return reranked[:top_n]

    def rerank(self, query: str, hits: list[RAGHit], top_n: int) -> list[RAGHit]:
        if not self.available or not hits:
            return hits[:top_n]
        try:
            return self._request(query, hits, top_n)
        except Exception:
            logger.exception("Reranker request failed; falling back to vector order")
            return hits[:top_n]