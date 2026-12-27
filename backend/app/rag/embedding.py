from __future__ import annotations

import logging

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import get_settings
from app.core.exceptions import AppException
from fastapi import status

logger = logging.getLogger(__name__)


class EmbeddingProvider:
    def __init__(self) -> None:
        self.settings = get_settings()

    @property
    def available(self) -> bool:
        return bool(self.settings.embedding_api_key and self.settings.embedding_base_url)

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=6), reraise=True)
    def _request(self, texts: list[str]) -> list[list[float]]:
        base = self.settings.embedding_base_url.rstrip("/")
        url = base if base.endswith("/embeddings") else f"{base}/embeddings"
        with httpx.Client(timeout=90) as client:
            response = client.post(
                url,
                headers={
                    "Authorization": f"Bearer {self.settings.embedding_api_key}",
                    "Content-Type": "application/json",
                },
                json={"model": self.settings.embedding_model, "input": texts},
            )
            response.raise_for_status()
            data = response.json()
        rows = sorted(data.get("data", []), key=lambda item: item.get("index", 0))
        vectors = [item["embedding"] for item in rows]
        if len(vectors) != len(texts):
            raise ValueError("Embedding 返回数量与输入数量不一致")
        for vector in vectors:
            if len(vector) != self.settings.embedding_dim:
                raise ValueError(
                    f"Embedding 维度不匹配: expected {self.settings.embedding_dim}, got {len(vector)}"
                )
        return vectors

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not self.available:
            raise AppException("Embedding 配置未填写", status_code=status.HTTP_503_SERVICE_UNAVAILABLE)
        vectors: list[list[float]] = []
        batch_size = max(1, self.settings.embedding_batch_size)
        for start in range(0, len(texts), batch_size):
            vectors.extend(self._request(texts[start : start + batch_size]))
        return vectors

    def embed_query(self, query: str) -> list[float]:
        return self.embed_texts([query])[0]