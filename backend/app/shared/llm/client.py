"""Shared Gemini LLM Client Wrapper (google-genai SDK).

Cung cấp giao diện thống nhất cho các module gọi Gemini API với:
- Structured Outputs (JSON Mode ép theo Pydantic Schema).
- Thiết lập temperature (mặc định 0.0 để đảm bảo tính ổn định điểm số).
- Cấu hình timeout rõ ràng (mặc định 30s) từ Settings.
- Cơ chế retry tự động (mặc định tối đa 1 lần retry) khi gặp lỗi tạm thời,
  timeout hoặc phản hồi từ LLM không khớp Pydantic schema.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import Any, Generic, TypeVar

import httpx
from google import genai
from google.genai import types
from pydantic import BaseModel, ValidationError
from starlette.exceptions import HTTPException

from app.core.config import settings

logger = logging.getLogger(__name__)

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class LLMError(HTTPException):
    """Base exception cho các lỗi từ tầng LLM Provider."""

    def __init__(
        self,
        status_code: int,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(status_code=status_code, detail=message)
        self.error_details = details


class LLMTimeoutError(LLMError):
    """Lỗi gọi LLM vượt quá thời gian timeout cấu hình (HTTP 504)."""

    def __init__(
        self,
        message: str = "Yêu cầu tới LLM Provider vượt quá thời gian chờ (timeout).",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(status_code=504, message=message, details=details)


class LLMProviderError(LLMError):
    """Lỗi kết nối hoặc phản hồi không đúng schema từ LLM Provider (HTTP 502)."""

    def __init__(
        self,
        message: str = "Lỗi kết nối hoặc phản hồi không hợp lệ từ LLM Provider.",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(status_code=502, message=message, details=details)


class LLMConfigurationError(LLMProviderError):
    """Thiếu hoặc sai `GEMINI_API_KEY` - lỗi cấu hình, không phải lỗi output (HTTP 503).

    Kế thừa `LLMProviderError` để code cũ vẫn bắt được, nhưng status 503 giúp
    phân biệt "chưa cấu hình key" với "model trả JSON sai".
    """

    def __init__(
        self,
        message: str = "Chưa cấu hình GEMINI_API_KEY cho LLM Provider.",
        details: dict[str, Any] | None = None,
    ) -> None:
        LLMError.__init__(self, status_code=503, message=message, details=details)


PLACEHOLDER_API_KEYS = frozenset(
    {
        "",
        "your-gemini-api-key",
        "your-gemini-api-key-here",
    }
)

_AUTH_ERROR_MARKERS = (
    "api_key_invalid",
    "api key not valid",
    "api key invalid",
    "invalid api key",
    "api key is invalid",
    "api key expired",
    "api key missing",
    "unauthenticated",
    "unauthorized",
    "permission_denied",
)
_AUTH_ERROR_STATUSES = frozenset({"UNAUTHENTICATED", "PERMISSION_DENIED"})

_RATE_LIMIT_MARKERS = (
    "resource_exhausted",
    "resource exhausted",
    "rate limit",
    "rate_limit",
    "quota exceeded",
    "too many requests",
)


@dataclass
class StructuredLLMResponse(Generic[SchemaT]):
    """Kết quả trả về từ LLM đã được parse theo Pydantic schema kèm raw response để audit."""

    parsed: SchemaT
    raw_response: dict[str, Any]
    model_used: str
    attempts: int


class GeminiLLMClient:
    """Client dùng chung để tương tác với Gemini API."""

    def __init__(
        self,
        api_key: str | None = None,
        model_name: str | None = None,
        timeout_seconds: float | None = None,
        temperature: float | None = None,
        max_retries: int | None = None,
    ) -> None:
        self.api_key = api_key if api_key is not None else settings.GEMINI_API_KEY
        self.model_name = model_name or settings.GEMINI_MODEL
        self.timeout_seconds = (
            timeout_seconds if timeout_seconds is not None else settings.LLM_TIMEOUT_SECONDS
        )
        self.temperature = (
            temperature if temperature is not None else settings.LLM_TEMPERATURE
        )
        self.max_retries = (
            max_retries if max_retries is not None else settings.LLM_MAX_RETRIES
        )

    def _create_sdk_client(self, timeout_seconds: float) -> genai.Client:
        if not self.api_key or self.api_key.strip() in PLACEHOLDER_API_KEYS:
            raise LLMConfigurationError(
                details={"reason": "GEMINI_API_KEY_MISSING"},
            )
        timeout_ms = int(timeout_seconds * 1000)
        return genai.Client(
            api_key=self.api_key,
            http_options=types.HttpOptions(
                api_version=settings.GEMINI_API_VERSION,
                timeout=timeout_ms,
            ),
        )

    @staticmethod
    def _is_auth_error(exc: Exception) -> bool:
        """True nếu lỗi là do thiếu/sai API key hoặc thiếu quyền truy cập."""
        status = str(getattr(exc, "status", "") or "").upper()
        if status in _AUTH_ERROR_STATUSES:
            return True
        msg = str(exc).lower()
        return any(marker in msg for marker in _AUTH_ERROR_MARKERS)

    @staticmethod
    def _is_rate_limit_error(exc: Exception) -> bool:
        """True nếu provider báo giới hạn tần suất / hết quota (429)."""
        status = str(getattr(exc, "status", "") or "").upper()
        if status == "RESOURCE_EXHAUSTED":
            return True
        msg = str(exc).lower()
        return any(marker in msg for marker in _RATE_LIMIT_MARKERS)

    @staticmethod
    def _auth_error(exc: Exception) -> LLMConfigurationError:
        """Chuyển lỗi xác thực của SDK thành LLMConfigurationError (HTTP 503)."""
        return LLMConfigurationError(
            message="GEMINI_API_KEY không hợp lệ hoặc đã hết hạn.",
            details={
                "reason": "GEMINI_API_KEY_INVALID",
                "provider_error": str(exc)[:500],
            },
        )

    @staticmethod
    def _is_timeout_exception(exc: Exception) -> bool:
        if isinstance(exc, (TimeoutError, httpx.TimeoutException)):
            return True
        msg = str(exc).lower()
        return (
            "timeout" in msg
            or "timed out" in msg
            or "deadline exceeded" in msg
            or "deadline_exceeded" in msg
            or "deadline expired" in msg
        )

    @staticmethod
    def _build_schema_instruction(
        system_instruction: str | None,
        response_schema: type[SchemaT],
    ) -> str:
        schema_json = json.dumps(
            response_schema.model_json_schema(),
            ensure_ascii=False,
        )
        schema_directive = (
            "\n\n[JSON SCHEMA BẮT BUỘC]:\n"
            "Chỉ trả về một JSON object hợp lệ khớp chính xác với JSON Schema sau "
            "(không bọc trong markdown code block):\n"
            f"{schema_json}"
        )
        if system_instruction:
            return f"{system_instruction.strip()}{schema_directive}"
        return schema_directive.strip()

    def generate_structured(
        self,
        prompt: str,
        response_schema: type[SchemaT],
        *,
        system_instruction: str | None = None,
        model_name: str | None = None,
        temperature: float | None = None,
        timeout_seconds: float | None = None,
        max_retries: int | None = None,
    ) -> StructuredLLMResponse[SchemaT]:
        """Gọi Gemini ở chế độ JSON Mode / Structured Output và validate bằng Pydantic.

        Thực hiện retry tối đa `max_retries` lần nếu gặp timeout hoặc lỗi schema/kết nối.
        """
        target_model = model_name or self.model_name
        target_temp = self.temperature if temperature is None else temperature
        target_timeout = (
            self.timeout_seconds if timeout_seconds is None else timeout_seconds
        )
        retries = self.max_retries if max_retries is None else max_retries

        sdk_client = self._create_sdk_client(target_timeout)
        full_system_instruction = self._build_schema_instruction(
            system_instruction,
            response_schema,
        )
        config = types.GenerateContentConfig(
            system_instruction=full_system_instruction,
            response_mime_type="application/json",
            temperature=target_temp,
        )

        last_exception: Exception | None = None
        last_raw_text: str | None = None
        total_attempts = retries + 1

        for attempt in range(1, total_attempts + 1):
            try:
                response = sdk_client.models.generate_content(
                    model=target_model,
                    contents=prompt,
                    config=config,
                )
                raw_text = getattr(response, "text", None)
                last_raw_text = raw_text
                if not raw_text or not raw_text.strip():
                    raise ValueError("LLM trả về phản hồi rỗng.")

                parsed_obj = response_schema.model_validate_json(raw_text)

                try:
                    raw_payload: Any = json.loads(raw_text)
                except json.JSONDecodeError:
                    raw_payload = raw_text

                raw_record: dict[str, Any] = {
                    "model": target_model,
                    "attempt": attempt,
                    "output": raw_payload,
                }
                return StructuredLLMResponse(
                    parsed=parsed_obj,
                    raw_response=raw_record,
                    model_used=target_model,
                    attempts=attempt,
                )
            except LLMError:
                raise
            except Exception as exc:
                if self._is_auth_error(exc):
                    logger.error(
                        "LLM authentication failed (%s): %s",
                        type(exc).__name__,
                        exc,
                    )
                    raise self._auth_error(exc) from exc
                last_exception = exc
                if attempt < total_attempts:
                    logger.warning(
                        "LLM call failed on attempt %d/%d (%s). Retrying...",
                        attempt,
                        total_attempts,
                        type(exc).__name__,
                    )
                else:
                    logger.error(
                        "LLM call failed after %d attempt(s): %s",
                        total_attempts,
                        exc,
                        exc_info=True,
                    )

        assert last_exception is not None
        if self._is_timeout_exception(last_exception):
            raise LLMTimeoutError(
                message=f"Gọi LLM vượt quá thời gian chờ ({target_timeout}s) sau khi đã thử lại."
            ) from last_exception

        if isinstance(last_exception, (ValidationError, ValueError, json.JSONDecodeError)):
            schema_details: dict[str, Any] = {"reason": "INVALID_SCHEMA"}
            if last_raw_text:
                schema_details["raw_text"] = last_raw_text[:2000]
            raise LLMProviderError(
                message="Phản hồi từ LLM Provider không đúng định dạng JSON Schema yêu cầu.",
                details=schema_details,
            ) from last_exception

        error_details: dict[str, Any] = {
            "reason": (
                "RATE_LIMITED"
                if self._is_rate_limit_error(last_exception)
                else type(last_exception).__name__
            ),
            "provider_error": str(last_exception)[:500],
        }
        if last_raw_text:
            error_details["raw_text"] = last_raw_text[:2000]
        raise LLMProviderError(
            message="Không thể nhận phản hồi hợp lệ từ LLM Provider.",
            details=error_details,
        ) from last_exception


llm_client = GeminiLLMClient()
