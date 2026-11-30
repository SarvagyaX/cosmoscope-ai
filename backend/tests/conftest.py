"""Pytest fixtures for isolated SQLite test database and FastAPI TestClient."""

import os
import tempfile
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.database import Base, get_db
from app.main import app
from app.utils.cache import archive_cache
from app.utils.rate_limit import research_rate_limiter


@pytest.fixture(scope="session")
def test_db_engine():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    engine = create_engine(f"sqlite:///{path}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    yield engine
    engine.dispose()
    if os.path.exists(path):
        os.remove(path)


@pytest.fixture()
def db_session(test_db_engine) -> Generator[Session, None, None]:
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_db_engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def _override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    archive_cache.clear()
    research_rate_limiter.reset()
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
