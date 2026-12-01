"""SQLAlchemy ORM model cho Module 1 – Fanout Query Generation.

Bảng `fanout_generations` lưu mỗi lần sinh fanout: input, kết quả đã hậu xử lý,
raw response của LLM và trạng thái (kể cả `failed` để truy vết).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import (
    JSON,
    DateTime,
    String,
    Text,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.modules.fanout.prompts import FANOUT_PROMPT_VERSION

JsonbType = JSON().with_variant(JSONB(), "postgresql")


class FanoutGeneration(Base):
    """Một lần sinh fanout: input, kết quả đã lọc và raw LLM response."""

    __tablename__ = "fanout_generations"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    topic: Mapped[str] = mapped_column(String(255), nullable=False)
    optimize_prompt: Mapped[str | None] = mapped_column(Text, nullable=True)
    fanout_queries: Mapped[list[dict[str, Any]]] = mapped_column(
        JsonbType,
        nullable=False,
        default=list,
    )
    raw_llm_response: Mapped[dict[str, Any] | None] = mapped_column(
        JsonbType,
        nullable=True,
    )
    model_used: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    prompt_version: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=FANOUT_PROMPT_VERSION,
        server_default=FANOUT_PROMPT_VERSION,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )
