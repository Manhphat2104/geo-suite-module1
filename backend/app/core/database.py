"""Kết nối database theo SQLAlchemy 2.0.

- engine       : Engine dùng chung (connection pool).
- SessionLocal : Factory tạo Session.
- Base         : Declarative base cho ORM models của mọi module.
- get_db()     : FastAPI dependency cấp 1 session/request và tự đóng.
"""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from app.core.config import settings

engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,  # tự phát hiện kết nối chết trước khi dùng
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """Cấp DB session cho route, luôn đóng session sau khi request kết thúc.

    Ví dụ:
        @router.get("/items")
        def list_items(db: Session = Depends(get_db)): ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

