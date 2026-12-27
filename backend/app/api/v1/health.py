from __future__ import annotations

from fastapi import APIRouter, Response, status

from app.core.config import get_settings
from app.core.response import ApiResponse, success
from app.db.health import check_database
from app.schemas.health import LiveStatus, ReadyStatus

router = APIRouter()


@router.get("/live", response_model=ApiResponse[LiveStatus], summary="进程存活检查")
def live() -> dict:
    settings = get_settings()
    return success(
        LiveStatus(
            status="ok",
            app=settings.app_name,
            environment=settings.app_env,
            version="0.1.0",
        ).model_dump()
    )


@router.get("/ready", response_model=ApiResponse[ReadyStatus], summary="依赖就绪检查")
def ready(response: Response) -> dict:
    settings = get_settings()
    database = check_database()
    milvus_configured = bool(settings.milvus_uri)
    llm_configured = bool(settings.llm_api_key)
    embedding_configured = bool(settings.embedding_api_key and settings.embedding_base_url)

    is_ready = database.ok
    if not is_ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    payload = ReadyStatus(
        status="ok" if is_ready else "degraded",
        database=database.backend if database.ok else f"{database.backend}:unavailable",
        milvus_configured=milvus_configured,
        llm_configured=llm_configured,
        embedding_configured=embedding_configured,
    )
    return success(payload.model_dump(), message="success" if is_ready else "database unavailable")