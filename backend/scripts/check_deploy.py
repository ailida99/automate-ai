from __future__ import annotations

import sys
from pathlib import Path

import yaml


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    compose_path = root / "docker-compose.yml"
    dockerfile_path = root / "Dockerfile"
    env_example_path = root / ".env.example"

    compose = yaml.safe_load(compose_path.read_text(encoding="utf-8"))
    services = compose.get("services", {})
    required = {"mysql", "etcd", "minio", "milvus", "api", "frontend"}
    missing = required - set(services)
    assert not missing, f"Compose missing services: {sorted(missing)}"
    assert "redis" not in services, "Redis must not be present in this phase"

    api = services["api"]
    assert "8001:8000" in api.get("ports", []), "api port mapping must be 8001:8000"
    assert any("knowledge_data" in item for item in api.get("volumes", [])), "knowledge volume missing"
    assert "alembic upgrade head" in " ".join(api.get("command", [])), "migration command missing"
    assert api.get("healthcheck"), "api healthcheck missing"
    assert api.get("depends_on", {}).get("mysql", {}).get("condition") == "service_healthy"
    assert "5175:80" in services["frontend"].get("ports", []), "frontend port mapping missing"

    dockerfile = dockerfile_path.read_text(encoding="utf-8")
    assert "python:3.12-slim" in dockerfile
    assert "uvicorn" in dockerfile
    assert "/app/data/knowledge" in dockerfile
    assert "COPY scripts" in dockerfile

    env_example = env_example_path.read_text(encoding="utf-8")
    for key in (
        "DATABASE_URL",
        "MYSQL_PASSWORD",
        "JWT_SECRET",
        "LLM_API_KEY",
        "EMBEDDING_API_KEY",
        "RERANKER_API_KEY",
        "MILVUS_URI",
        "RECOMMENDATION_WEIGHTS_JSON",
    ):
        assert key in env_example, f"missing env placeholder: {key}"

    print("Deployment configuration check: OK")
    print("services:", ", ".join(sorted(services)))
    print("api mapping:", api["ports"])
    print("knowledge volume:", "enabled")
    print("migration on startup:", "enabled")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        print(f"Deployment configuration check FAILED: {exc}", file=sys.stderr)
        raise


