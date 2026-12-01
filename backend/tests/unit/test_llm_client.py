"""Unit tests cho phân loại lỗi của GeminiLLMClient.

Trọng tâm: key placeholder / key bị Google từ chối phải được báo là lỗi cấu hình
(LLMConfigurationError - HTTP 503), không phải lỗi output (502), và không retry.
"""

from types import SimpleNamespace

import pytest
from pydantic import BaseModel

from app.shared.llm.client import (
    GeminiLLMClient,
    LLMConfigurationError,
    LLMProviderError,
)


class SampleOutput(BaseModel):
    queries: list[str]


class FakeAuthError(Exception):
    """Mô phỏng google.genai.errors.ClientError khi key sai."""

    status = "INVALID_ARGUMENT"

    def __str__(self) -> str:
        return (
            "400 INVALID_ARGUMENT. {'error': {'code': 400, 'message': "
            "'API key not valid. Please pass a valid API key.', 'status': "
            "'INVALID_ARGUMENT', 'details': [{'reason': 'API_KEY_INVALID'}]}}"
        )


class RaisingModels:
    def __init__(self, error: Exception) -> None:
        self.error = error
        self.calls = 0

    def generate_content(self, **kwargs):
        self.calls += 1
        raise self.error


class FakeSDKClient:
    def __init__(self, models) -> None:
        self.models = models


class TextModels:
    """Trả về text cố định để test parse lỗi."""

    def __init__(self, text: str) -> None:
        self.text = text
        self.calls = 0

    def generate_content(self, **kwargs):
        self.calls += 1
        return SimpleNamespace(text=self.text)


class FakeRateLimitError(Exception):
    status = "RESOURCE_EXHAUSTED"

    def __str__(self) -> str:
        return (
            "429 RESOURCE_EXHAUSTED. Quota exceeded for metric: "
            "generate_content_free_tier_requests"
        )


@pytest.mark.parametrize(
    "api_key",
    ["", "   ", "your-gemini-api-key-here", "your-gemini-api-key"],
)
def test_placeholder_or_empty_key_raises_configuration_error(api_key: str) -> None:
    client = GeminiLLMClient(api_key=api_key, max_retries=1)

    with pytest.raises(LLMConfigurationError) as exc_info:
        client.generate_structured(prompt="hi", response_schema=SampleOutput)

    assert exc_info.value.status_code == 503
    assert exc_info.value.error_details == {"reason": "GEMINI_API_KEY_MISSING"}
    assert "GEMINI_API_KEY" in str(exc_info.value)


def test_invalid_key_is_not_retried_and_maps_to_503(monkeypatch) -> None:
    models = RaisingModels(FakeAuthError())
    client = GeminiLLMClient(api_key="AIza-not-a-real-key", max_retries=3)
    monkeypatch.setattr(
        client, "_create_sdk_client", lambda timeout: FakeSDKClient(models)
    )

    with pytest.raises(LLMConfigurationError) as exc_info:
        client.generate_structured(prompt="hi", response_schema=SampleOutput)

    error = exc_info.value
    assert error.status_code == 503
    assert error.error_details["reason"] == "GEMINI_API_KEY_INVALID"
    assert "API key not valid" in error.error_details["provider_error"]
    assert models.calls == 1


def test_configuration_error_is_still_a_provider_error() -> None:
    assert issubclass(LLMConfigurationError, LLMProviderError)


def test_non_auth_error_still_returns_502(monkeypatch) -> None:
    models = RaisingModels(RuntimeError("connection reset by peer"))
    client = GeminiLLMClient(api_key="AIza-not-a-real-key", max_retries=0)
    monkeypatch.setattr(
        client, "_create_sdk_client", lambda timeout: FakeSDKClient(models)
    )

    with pytest.raises(LLMProviderError) as exc_info:
        client.generate_structured(prompt="hi", response_schema=SampleOutput)

    error = exc_info.value
    assert not isinstance(error, LLMConfigurationError)
    assert error.status_code == 502
    assert error.error_details["reason"] == "RuntimeError"
    assert "connection reset" in error.error_details["provider_error"]


def test_sdk_client_uses_v1beta_for_system_instruction(monkeypatch) -> None:
    """`v1` không hỗ trợ system_instruction nên client phải gọi `v1beta`."""
    captured: dict = {}

    class CapturingModels:
        def generate_content(self, **kwargs):
            raise RuntimeError("stop after capture")

    class CapturingClient:
        def __init__(self, **kwargs):
            captured.update(kwargs)
            self.models = CapturingModels()

    monkeypatch.setattr("app.shared.llm.client.genai.Client", CapturingClient)
    client = GeminiLLMClient(api_key="AIza-not-a-real-key", max_retries=0)

    with pytest.raises(LLMProviderError):
        client.generate_structured(
            prompt="hi",
            response_schema=SampleOutput,
            system_instruction="You are a helpful assistant.",
        )

    http_options = captured["http_options"]
    assert http_options.api_version == "v1beta"
    assert http_options.timeout == int(client.timeout_seconds * 1000)


def test_schema_error_details_include_raw_text(monkeypatch) -> None:
    """AC-1.8: khi parse lỗi phải giữ lại output gốc để lưu raw_llm_response."""
    models = TextModels('{"queries": [oops')
    client = GeminiLLMClient(api_key="AIza-not-a-real-key", max_retries=0)
    monkeypatch.setattr(
        client, "_create_sdk_client", lambda timeout: FakeSDKClient(models)
    )

    with pytest.raises(LLMProviderError) as exc_info:
        client.generate_structured(prompt="hi", response_schema=SampleOutput)

    details = exc_info.value.error_details
    assert details["reason"] == "INVALID_SCHEMA"
    assert details["raw_text"] == '{"queries": [oops'
    assert exc_info.value.status_code == 502


def test_rate_limit_is_marked_in_details_but_status_stays_502(monkeypatch) -> None:
    """Client chỉ gắn reason; status 502 giữ nguyên để Module 2 không đổi hành vi."""
    models = RaisingModels(FakeRateLimitError())
    client = GeminiLLMClient(api_key="AIza-not-a-real-key", max_retries=1)
    monkeypatch.setattr(
        client, "_create_sdk_client", lambda timeout: FakeSDKClient(models)
    )

    with pytest.raises(LLMProviderError) as exc_info:
        client.generate_structured(prompt="hi", response_schema=SampleOutput)

    error = exc_info.value
    assert error.status_code == 502
    assert error.error_details["reason"] == "RATE_LIMITED"
    assert "Quota exceeded" in error.error_details["provider_error"]
    assert models.calls == 2

