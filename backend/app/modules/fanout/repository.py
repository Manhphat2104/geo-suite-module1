"""Lớp truy cập DB cho Module 1 (bảng `fanout_generations`)."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.fanout.models import FanoutGeneration


class FanoutRepository:
    """Chỉ gồm các thao tác CRUD tối thiểu mà service cần."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, fanout: FanoutGeneration) -> FanoutGeneration:
        """Thêm record, commit và refresh để lấy id/created_at do DB sinh."""
        self.db.add(fanout)
        self.db.commit()
        self.db.refresh(fanout)
        return fanout

    def get_by_id(self, fanout_id: UUID) -> FanoutGeneration | None:
        """Trả record theo id hoặc None nếu không tồn tại."""
        stmt = select(FanoutGeneration).where(FanoutGeneration.id == fanout_id)
        return self.db.execute(stmt).scalars().first()
