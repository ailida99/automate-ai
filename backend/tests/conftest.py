from __future__ import annotations

import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./data/test_automate_ai.db")
os.environ.setdefault("LOG_LEVEL", "WARNING")

import pytest
from fastapi.testclient import TestClient

from app.db.base import Base
from app.db.session import get_engine
from app.main import app
from scripts.seed_demo_data import seed


@pytest.fixture(scope="function", autouse=True)
def prepare_database():
    Base.metadata.drop_all(bind=get_engine())
    Base.metadata.create_all(bind=get_engine())
    seed(verbose=False)
    yield


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app)
