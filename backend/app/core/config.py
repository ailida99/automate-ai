from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"


class Settings(BaseSettings):
    app_name: str = "AutoMate AI"
    app_env: str = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    host: str = "127.0.0.1"
    port: int = 8000
    log_level: str = "INFO"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    database_url: str = "sqlite:///./data/automate_ai_dev.db"
    database_echo: bool = False

    jwt_secret: str = "CHANGE_ME_TO_A_LONG_RANDOM_SECRET"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 120
    jwt_issuer: str = "automate-ai"

    llm_api_key: str = ""
    llm_base_url: str = "https://api.deepseek.com/v1"
    llm_model: str = "deepseek-chat"
    llm_timeout_seconds: int = 60
    llm_max_retries: int = 2

    embedding_api_key: str = ""
    embedding_base_url: str = ""
    embedding_model: str = "BAAI/bge-m3"
    embedding_dim: int = 1024
    embedding_batch_size: int = 32

    reranker_model: str = "BAAI/bge-reranker-v2-m3"
    reranker_api_key: str = ""
    reranker_base_url: str = ""
    reranker_top_n: int = 5

    milvus_uri: str = "http://127.0.0.1:19530"
    milvus_token: str = ""
    milvus_collection: str = "automate_ai_knowledge"
    milvus_timeout_seconds: int = 10
    # 本地开发可填 Milvus Lite 文件路径，例如 ./data/milvus_lite.db；生产环境留空使用 MILVUS_URI
    vector_store_uri: str = ""

    knowledge_storage_dir: str = "data/knowledge"
    rag_chunk_size: int = 800
    rag_chunk_overlap: int = 120
    rag_top_k: int = 6
    rag_rerank_top_n: int = 4

    recommendation_default_top_k: int = 5
    recommendation_max_candidates: int = 500
    recommendation_algorithm_version: str = "weighted-v1"
    recommendation_weights_json: str = '{"budget":0.30,"energy":0.20,"space":0.20,"economy":0.15,"preference":0.15}'

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @property
    def database_is_placeholder(self) -> bool:
        return "CHANGE_ME" in self.database_url

    @property
    def knowledge_storage_path(self) -> Path:
        path = Path(self.knowledge_storage_dir)
        return path if path.is_absolute() else BASE_DIR / path


@lru_cache
def get_settings() -> Settings:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return Settings()

