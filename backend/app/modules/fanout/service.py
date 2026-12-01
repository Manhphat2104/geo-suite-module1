"""Business logic cho Module 1 – Fanout Query Generation (SRS 3.1.1).

Trách nhiệm:
1. Gọi tầng sinh fanout (Gemini structured output).
2. Hậu xử lý: loại trùng khớp, loại trùng ngữ nghĩa, lọc lạc đề (AC-1.5).
3. Retry 1 lần kèm feedback nếu số query hợp lệ < mức tối thiểu (AC-1.7).
4. Áp min/max và lưu kết quả (kể cả trạng thái `failed`) vào DB.

Service không tự tạo session/DB; nhận `repository`/`agent`/`embedder` từ ngoài
để dễ test mà không gọi LLM hay embedding thật.
"""

import logging
from collections.abc import Callable, Sequence
from typing import Any
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import ApiError
from app.modules.fanout.agent import FanoutAgent
from app.modules.fanout.models import FanoutGeneration
from app.modules.fanout.postprocess import dedupe_exact, enforce_count, filter_semantic
from app.modules.fanout.prompts import FANOUT_PROMPT_VERSION
from app.modules.fanout.repository import FanoutRepository
from app.modules.fanout.schemas import (
    FanoutContext,
    FanoutGenerateRequest,
    FanoutQueryItem,
    FanoutStatus,
)
from app.shared.llm.client import (
    LLMConfigurationError,
    LLMError,
    LLMProviderError,
    LLMTimeoutError,
)

logger = logging.getLogger(__name__)

Embedder = Callable[[Sequence[str]], Sequence[Sequence[float]]]

AgentOutput = dict[str, Any]


class FanoutService:
    """Điều phối toàn bộ luồng sinh và lưu fanout query."""

    def __init__(
        self,
        db: Session | None = None,
        repository: FanoutRepository | None = None,
        agent: FanoutAgent | None = None,
        embedder: Embedder | None = None,
    ) -> None:
        self.repository = repository or FanoutRepository(db)
        self.agent = agent or FanoutAgent()
        self.embedder = embedder

    def generate(self, payload: FanoutGenerateRequest) -> FanoutGeneration:
        """Sinh fanout query cho một prompt/topic và trả về record đã lưu.

        Raises:
            ApiError: 502 khi LLM trả output không hợp lệ sau retry,
                503 khi chưa cấu hình key, 504 khi LLM timeout.
        """
        logger.info(
            "Fanout generate request: prompt_length=%d topic_length=%d has_optimize_prompt=%s",
            len(payload.prompt),
            len(payload.topic),
            bool(payload.optimize_prompt),
        )

        result = self._run_agent(payload)

        items = self._validate_queries(result.get("queries"))
        items = self._postprocess(items, payload)

        if len(items) < settings.FANOUT_MIN_QUERIES:
            retry = self._retry_for_shortfall(payload, len(items))
            if retry is not None:
                retry_items = self._postprocess(
                    self._validate_queries(retry.get("queries")), payload
                )
                if len(retry_items) >= len(items):
                    items, result = retry_items, retry
                else:
                    logger.warning(
                        "Shortfall retry returned fewer queries (%d < %d); keeping the earlier result",
                        len(retry_items),
                        len(items),
                    )

        items, status = enforce_count(
            items,
            min_count=settings.FANOUT_MIN_QUERIES,
            max_count=settings.FANOUT_MAX_QUERIES,
        )
        record = self._save(
            payload,
            items=items,
            raw_response=result.get("raw_response"),
            model_used=result.get("model_used"),
            status=status,
        )
        logger.info(
            "Fanout generate finished: id=%s status=%s queries=%d",
            record.id,
            status.value,
            len(items),
        )
        return record

    def get_by_id(self, fanout_id: UUID) -> FanoutGeneration:
        """Lấy record theo id; không tồn tại thì trả lỗi 404 FANOUT_NOT_FOUND."""
        record = self.repository.get_by_id(fanout_id)
        if record is None:
            raise ApiError(
                status_code=404,
                code="FANOUT_NOT_FOUND",
                message=f"Không tìm thấy fanout generation {fanout_id}.",
            )
        return record

    def _run_agent(
        self,
        payload: FanoutGenerateRequest,
        feedback: str | None = None,
    ) -> AgentOutput:
        """Gọi tầng sinh fanout và map lỗi LLM sang ApiError tương ứng SRS.

        Mapping: timeout -> 504, thiếu cấu hình -> 503, output sai schema sau
        retry -> 502 (kèm `fanout_id` của bản ghi `failed` để truy vết).
        """
        context = self._build_context(payload, feedback)
        try:
            return self.agent.run(prompt=payload.prompt, context=context)
        except LLMTimeoutError as exc:
            logger.warning("Fanout LLM timeout: %s", exc)
            raise ApiError(
                status_code=504,
                code="LLM_TIMEOUT",
                message="LLM không phản hồi trong thời gian cho phép.",
            ) from exc
        except LLMProviderError as exc:
            error_details = dict(exc.error_details or {})
            if isinstance(exc, LLMConfigurationError) or "GEMINI_API_KEY" in str(exc):
                logger.warning("Fanout LLM is not configured: %s", exc)
                raise ApiError(
                    status_code=503,
                    code="LLM_UNAVAILABLE",
                    message="Chưa cấu hình hoặc GEMINI_API_KEY không hợp lệ.",
                    details=exc.error_details,
                ) from exc

            if error_details.get("reason") == "RATE_LIMITED":
                logger.warning("Fanout LLM rate limited: %s", exc)
                raise ApiError(
                    status_code=503,
                    code="LLM_UNAVAILABLE",
                    message="LLM Provider đang giới hạn tần suất, vui lòng thử lại sau.",
                    details=error_details,
                ) from exc

            logger.warning("Fanout LLM returned invalid output: %s", exc)
            details: dict[str, Any] = dict(error_details)
            if feedback is None:
                raw_error: dict[str, Any] = {
                    "error": str(exc),
                    "model": self._model_name(),
                }
                for key in ("reason", "provider_error", "raw_text"):
                    if error_details.get(key):
                        raw_error[key] = error_details[key]
                record = self._save(
                    payload,
                    items=[],
                    raw_response=raw_error,
                    model_used=self._model_name(),
                    status=FanoutStatus.FAILED,
                )
                details["fanout_id"] = str(record.id)
            raise ApiError(
                status_code=502,
                code="LLM_OUTPUT_INVALID",
                message="LLM không trả về kết quả fanout hợp lệ sau một lần retry.",
                details=details or None,
            ) from exc
        except LLMError as exc:
            logger.warning("Fanout LLM error: %s", exc)
            raise ApiError(
                status_code=502,
                code="LLM_PROVIDER_ERROR",
                message="Không thể nhận kết quả hợp lệ từ LLM Provider.",
            ) from exc

    def _retry_for_shortfall(
        self,
        payload: FanoutGenerateRequest,
        current_count: int,
    ) -> AgentOutput | None:
        """Retry 1 lần khi thiếu query, kèm feedback nêu rõ số lượng còn thiếu.

        Trả về None nếu retry gặp lỗi LLM; khi đó caller giữ kết quả ban đầu
        (có thể là `partial`).
        """
        missing = settings.FANOUT_MIN_QUERIES - current_count
        feedback = (
            f"Lần trước chỉ có {current_count} query hợp lệ sau khi loại trùng/lọc, "
            f"còn thiếu ít nhất {missing} query để đạt tối thiểu "
            f"{settings.FANOUT_MIN_QUERIES}. Hãy sinh thêm query mới, "
            "không lặp lại các query đã có."
        )
        logger.info(
            "Fanout result below min (%d/%d); retrying once with feedback",
            current_count,
            settings.FANOUT_MIN_QUERIES,
        )
        try:
            return self._run_agent(payload, feedback=feedback)
        except ApiError:
            logger.warning("Shortfall retry failed; keeping the current result")
            return None

    def _build_context(
        self,
        payload: FanoutGenerateRequest,
        feedback: str | None = None,
    ) -> FanoutContext:
        """Dựng context gửi tầng sinh fanout; chỉ điền khóa tùy chọn khi có giá trị."""
        return FanoutContext(
            topic=payload.topic,
            min_queries=settings.FANOUT_MIN_QUERIES,
            max_queries=settings.FANOUT_MAX_QUERIES,
            optimize_prompt=payload.optimize_prompt,
            feedback=feedback,
        )

    def _validate_queries(
        self,
        queries: list[dict[str, Any]] | None,
    ) -> list[FanoutQueryItem]:
        """Validate từng query; item sai schema bị bỏ và ghi log, không làm hỏng cả batch."""
        items: list[FanoutQueryItem] = []
        for raw in queries or []:
            try:
                items.append(FanoutQueryItem.model_validate(raw))
            except ValidationError:
                logger.warning("Dropping invalid fanout query item: %r", raw)
        return items

    def _postprocess(
        self,
        items: list[FanoutQueryItem],
        payload: FanoutGenerateRequest,
    ) -> list[FanoutQueryItem]:
        """Hậu xử lý: loại trùng khớp trước, rồi lọc ngữ nghĩa nếu có embedder."""
        items = dedupe_exact(items)
        return self._apply_semantic_filter(items, payload)

    def _apply_semantic_filter(
        self,
        items: list[FanoutQueryItem],
        payload: FanoutGenerateRequest,
    ) -> list[FanoutQueryItem]:
        """Loại trùng ngữ nghĩa + lọc lạc đề bằng embedding (AC-1.5).

        Vector của query được so với 2 vector tham chiếu (topic và prompt).
        Nếu embedding lỗi/thiếu cấu hình, bỏ qua bước này để không chặn luồng chính.
        """
        if not items:
            return items
        if self.embedder is None:
            logger.warning(
                "Embedding chưa được cấu hình; bỏ qua lọc ngữ nghĩa, chỉ loại trùng khớp"
            )
            return items

        try:
            texts = [item.query for item in items] + [payload.topic, payload.prompt]
            vectors = self.embedder(texts)
            if len(vectors) != len(texts):
                raise ValueError("embedding trả về sai số vector")

            query_vectors = vectors[: len(items)]
            reference_vectors = vectors[len(items):]
            return filter_semantic(
                items,
                query_vectors,
                reference_vectors,
                dedup_threshold=settings.DEDUP_SIMILARITY_THRESHOLD,
                relevance_threshold=settings.RELEVANCE_THRESHOLD,
            )
        except Exception as exc:
            logger.warning("Bỏ qua lọc ngữ nghĩa do embedding lỗi: %s", exc)
            return items

    def _save(
        self,
        payload: FanoutGenerateRequest,
        items: list[FanoutQueryItem],
        raw_response: dict[str, Any] | None,
        model_used: str | None,
        status: FanoutStatus,
    ) -> FanoutGeneration:
        """Lưu record vào DB, giữ cả raw LLM response để audit/debug (FR-4)."""
        fanout = FanoutGeneration(
            prompt=payload.prompt,
            topic=payload.topic,
            optimize_prompt=payload.optimize_prompt,
            fanout_queries=[item.model_dump(mode="json") for item in items],
            raw_llm_response=raw_response,
            model_used=model_used,
            status=status.value,
            prompt_version=FANOUT_PROMPT_VERSION,
        )
        return self.repository.create(fanout)

    def _model_name(self) -> str | None:
        """Tên model đang dùng, phục vụ lưu vết khi lỗi."""
        return getattr(self.agent, "model", None)
