"""Fixtures cho integration test Module 1.

Dùng SQLite in-memory (StaticPool) để test chạy được ở mọi máy mà không cần
PostgreSQL; dependency `get_fanout_service` được override bằng stub agent.
"""

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base
from app.main import app
from app.modules.fanout.repository import FanoutRepository
from app.modules.fanout.router import get_fanout_service
from app.modules.fanout.service import FanoutService


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    """Tạo database in-memory độc lập cho từng test case."""
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def api(db_session: Session):
    """Factory tạo TestClient với service dùng stub agent và session test."""

    def factory(agent, embedder=None) -> TestClient:
        def override() -> FanoutService:
            return FanoutService(
                repository=FanoutRepository(db_session),
                agent=agent,
                embedder=embedder,
            )

        app.dependency_overrides[get_fanout_service] = override
        return TestClient(app)

    yield factory

    app.dependency_overrides.pop(get_fanout_service, None)
