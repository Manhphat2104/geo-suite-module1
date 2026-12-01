"""Pydantic schemas cho Module 1 – Fanout Query Generation (SRS 3.1.1).

Gồm 2 nhóm:
- Contract API: `FanoutGenerateRequest`, `FanoutResponse`, `FanoutQueryItem`.
- Contract nội bộ cho tầng LLM: `FanoutContext` (input dựng prompt) và
  `FanoutOutput` (schema JSON mà model bắt buộc trả về).
"""

from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class FanoutStatus(str, Enum):
    """Trạng thái kết quả: đủ min (success), thiếu min (partial), LLM lỗi (failed)."""

    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"


class FanoutIntent(str, Enum):
    """Tập intent cố định mà LLM phải gán cho mỗi query."""

    DEFINITION = "definition"
    HOW_TO = "how_to"
    COMPARISON = "comparison"
    PRICE_COST = "price_cost"
    ALTERNATIVES = "alternatives"
    PROS_CONS_REVIEW = "pros_cons_review"
    LOCAL_CONTEXT = "local_context"
    TREND_LATEST = "trend_latest"
    OTHER = "other"


class FanoutGenerateRequest(BaseModel):
    """Body của POST /generate.

    - prompt: yêu cầu người dùng (1..1000 ký tự, không chỉ khoảng trắng).
    - topic: chủ đề chính (1..200 ký tự, không chỉ khoảng trắng).
    - optimize_prompt: chỉ dẫn bổ sung tùy chọn; chuỗi rỗng được coi là None.
    """

    prompt: str = Field(min_length=1, max_length=1000)
    topic: str = Field(min_length=1, max_length=200)
    optimize_prompt: str | None = None

    @field_validator("prompt", "topic")
    @classmethod
    def reject_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("must not be blank")
        return value

    @field_validator("optimize_prompt")
    @classmethod
    def blank_optimize_prompt_as_none(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            return None
        return value


class FanoutQueryItem(BaseModel):
    """Một fanout query đã validate: câu truy vấn + intent."""

    query: str = Field(min_length=1, max_length=200)
    intent: FanoutIntent

    @field_validator("query")
    @classmethod
    def reject_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("must not be blank")
        return value


class FanoutResponse(BaseModel):
    """Response cho cả POST /generate và GET /{id}.

    `generated_at` map từ cột `created_at` của ORM; `prompt_version` dùng để
    truy vết phiên bản prompt đã sinh ra record (SRS mục 4).
    """

    id: UUID
    topic: str
    fanout_queries: list[FanoutQueryItem]
    generated_at: datetime = Field(validation_alias="created_at")
    model_used: str | None = None
    prompt_version: str
    status: FanoutStatus

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class FanoutContext(BaseModel):
    """Dữ liệu backend truyền cho tầng sinh fanout.

    - topic: chủ đề bắt buộc (1..200 ký tự).
    - min_queries/max_queries: ràng buộc số lượng (min <= max).
    - optimize_prompt: chỉ dẫn bổ sung tùy chọn.
    - feedback: phản hồi cho lần retry khi thiếu query (AC-1.7).
    """

    topic: str = Field(min_length=1, max_length=200)
    optimize_prompt: str | None = None
    min_queries: int = Field(default=8, ge=1)
    max_queries: int = Field(default=15, ge=1)
    feedback: str | None = None

    @field_validator("topic")
    @classmethod
    def reject_blank_topic(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("must not be blank")
        return value

    @field_validator("optimize_prompt", "feedback")
    @classmethod
    def blank_as_none(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            return None
        return value

    @model_validator(mode="after")
    def validate_query_range(self) -> "FanoutContext":
        if self.min_queries > self.max_queries:
            raise ValueError("min_queries must be less than or equal to max_queries")
        return self

    def to_agent_dict(self) -> dict[str, Any]:
        """Chuyển context sang dict để log/ghi vết khi cần."""
        return self.model_dump(exclude_none=True)


class FanoutOutput(BaseModel):
    """Schema JSON bắt buộc cho output của LLM."""

    queries: list[FanoutQueryItem]
