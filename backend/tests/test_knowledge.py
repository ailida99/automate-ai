from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.api.v1 import knowledge as knowledge_api
from app.rag.ingestion import chunk_text
from app.rag.types import DocumentChunk, RAGHit
from app.services.knowledge_service import KnowledgeService


class FakeEmbedding:
    available = True

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [[float(len(text) % 17), 0.2, 0.3] for text in texts]

    def embed_query(self, query: str) -> list[float]:
        return [float(len(query)), 0.2, 0.3]


class FakeVectorStore:
    available = True

    def __init__(self) -> None:
        self.rows: list[tuple[int, str, str, DocumentChunk]] = []

    def recreate_collection(self) -> None:
        self.rows = []

    def upsert_document(self, *, document_id, title, source, chunks, vectors) -> int:
        self.rows.extend((document_id, title, source, chunk) for chunk in chunks)
        return len(chunks)

    def search(self, vector, top_k):
        return [
            RAGHit(
                document_id=document_id,
                chunk_index=chunk.index,
                title=title,
                source=source,
                content=chunk.content,
                score=round(0.95 - index * 0.05, 4),
            )
            for index, (document_id, title, source, chunk) in enumerate(self.rows[:top_k])
        ]


class FakeReranker:
    available = True

    def rerank(self, query, hits, top_n):
        return hits[:top_n]


class FakeLLM:
    available = True

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        return "汽车续航主要受电池容量、能耗和驾驶环境影响。"


def _demo_headers(client: TestClient) -> dict[str, str]:
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "demo", "password": "Demo@123456"},
    )
    return {"Authorization": f"Bearer {login.json()['data']['access_token']}"}


def test_chunk_text_has_size_and_overlap() -> None:
    text = "# 纯电汽车\n\n" + "纯电汽车续航与电池容量和能耗有关。" * 120
    chunks = chunk_text(text, chunk_size=220, overlap=40)
    assert len(chunks) > 1
    assert all(len(chunk.content) <= 221 for chunk in chunks)
    assert all(chunk.content for chunk in chunks)


def test_knowledge_upload_search_ask_and_rebuild(client: TestClient, monkeypatch, tmp_path: Path) -> None:
    vector_store = FakeVectorStore()
    service = KnowledgeService(
        storage_dir=tmp_path,
        embedding=FakeEmbedding(),
        vector_store=vector_store,
        reranker=FakeReranker(),
        llm=FakeLLM(),
    )
    monkeypatch.setattr(knowledge_api, "get_knowledge_service", lambda: service)
    headers = _demo_headers(client)

    upload = client.post(
        "/api/v1/knowledge/documents",
        headers=headers,
        files={
            "file": (
                "ev-guide.md",
                "# 纯电汽车\n\n纯电汽车续航与电池容量、能耗和驾驶环境有关。".encode("utf-8"),
                "text/markdown",
            )
        },
        data={"title": "DEMO 纯电汽车知识", "source": "DEMO 测试文档"},
    )
    assert upload.status_code == 200
    upload_data = upload.json()["data"]
    assert upload_data["vector_indexed"] is True
    assert upload_data["document"]["status"] == "ready"
    assert upload_data["chunks"] >= 1

    documents = client.get("/api/v1/knowledge/documents", headers=headers)
    assert documents.status_code == 200
    assert len(documents.json()["data"]) == 1

    search = client.get(
        "/api/v1/knowledge/search",
        headers=headers,
        params={"q": "纯电汽车续航", "top_k": 3},
    )
    assert search.status_code == 200
    assert search.json()["data"]["hits"]
    assert search.json()["data"]["hits"][0]["content"]

    ask = client.post(
        "/api/v1/knowledge/ask",
        headers=headers,
        json={"query": "纯电汽车续航受什么影响？", "top_k": 3},
    )
    assert ask.status_code == 200
    assert "续航" in ask.json()["data"]["answer"]
    assert ask.json()["data"]["citations"]

    rebuild = client.post("/api/v1/knowledge/rebuild", headers=headers)
    assert rebuild.status_code == 200
    assert rebuild.json()["data"]["status"] == "ok"
    assert rebuild.json()["data"]["documents"] == 1
