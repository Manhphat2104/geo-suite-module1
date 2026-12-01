"""Unit tests cho FanoutService (AC-1.5, AC-1.7, AC-1.8)."""

import logging
from datetime import datetime, timezone
from uuid import uuid4

import pytest

from app.core.exceptions import ApiError
from app.modules.fanout.prompts import FANOUT_PROMPT_VERSION
from app.modules.fanout.schemas import FanoutGenerateRequest
from app.modules.fanout.service import FanoutService
from app.shared.llm.client import (
    LLMConfigurationError,
    LLMProviderError,
    LLMTimeoutError,
)

INTENTS = [
    "definition",
    "how_to",
    "comparison",
    "price_cost",
    "alternatives",
    "pros_cons_review",
    "local_context",
    "trend_latest",
    "other",
]


def make_payload(**overrides) -> FanoutGenerateRequest:
    data = {
        "prompt": "Viết fanout cho kem chống nắng",
        "topic": "kem chống nắng cho da dầu",
    }
    data.update(overrides)
    return FanoutGenerateRequest(**data)


def make_queries(count: int, start: int = 0) -> list:
    return [
        {
            "query": f"truy vấn số {index}",
            "intent": INTENTS[(index + start) % len(INTENTS)],
        }
        for index in range(start, start + count)
    ]


def success(
    queries: list,
    raw: dict | None = None,
    model: str = "gemini-test",
) -> dict:
    return {
        "queries": queries,
        "raw_response": raw
        if raw is not None
        else {"model": model, "attempt": 1, "output": {"queries": queries}},
        "model_used": model,
    }


class FakeAgent:
    """Stub `FanoutAgent`: trả kết quả theo danh sách, hoặc raise nếu là Exception."""

    model = "gemini-test"

    def __init__(self, results: list):
        self.results = list(results)
        self.calls: list[dict] = []

    def run(self, prompt: str, context) -> dict:
        self.calls.append({"prompt": prompt, "context": context})
        result = self.results.pop(0)
        if isinstance(result, Exception):
            raise result
        return result


class FakeFanoutRepository:
    def __init__(self):
        self.created = []
        self.records = {}

    def create(self, fanout):
        if fanout.id is None:
            fanout.id = uuid4()
        if fanout.created_at is None:
            fanout.created_at = datetime.now(timezone.utc)
        self.created.append(fanout)
        self.records[fanout.id] = fanout
        return fanout

    def get_by_id(self, fanout_id):
        return self.records.get(fanout_id)


def make_service(results, embedder=None):
    repository = FakeFanoutRepository()
    agent = FakeAgent(results)
    service = FanoutService(repository=repository, agent=agent, embedder=embedder)
    return service, repository, agent


def test_generate_success_saves_record():
    service, repository, agent = make_service([success(make_queries(8))])
    payload = make_payload()

    record = service.generate(payload)

    assert record.status == "success"
    assert len(record.fanout_queries) == 8
    assert record.raw_llm_response["output"]["queries"] == make_queries(8)
    assert record.model_used == "gemini-test"
    assert record.prompt_version == FANOUT_PROMPT_VERSION
    assert record.prompt == payload.prompt
    assert record.topic == payload.topic
    assert record.optimize_prompt is None
    assert repository.created == [record]
    assert len(agent.calls) == 1
    context = agent.calls[0]["context"]
    assert context.topic == payload.topic
    assert context.min_queries == 8
    assert context.max_queries == 15


def test_generate_passes_optimize_prompt_to_agent():
    service, _, agent = make_service([success(make_queries(8))])

    service.generate(make_payload(optimize_prompt="Ngành mỹ phẩm"))

    assert agent.calls[0]["context"].optimize_prompt == "Ngành mỹ phẩm"


def test_generate_trims_queries_over_max():
    service, _, _ = make_service([success(make_queries(20))])

    record = service.generate(make_payload())

    assert len(record.fanout_queries) == 15
    assert record.status == "success"


def test_generate_dedupes_exact_duplicates():
    queries = make_queries(8) + [dict(make_queries(2)[0]), dict(make_queries(2)[1])]
    service, _, _ = make_service([success(queries)])

    record = service.generate(make_payload())

    assert len(record.fanout_queries) == 8
    assert record.status == "success"


def test_invalid_output_saves_failed_record_and_raises_502():
    service, repository, agent = make_service(
        [LLMProviderError("Phản hồi không đúng JSON Schema")]
    )

    with pytest.raises(ApiError) as exc_info:
        service.generate(make_payload())

    error = exc_info.value
    assert error.status_code == 502
    assert error.code == "LLM_OUTPUT_INVALID"

    assert len(agent.calls) == 1
    assert len(repository.created) == 1
    record = repository.created[0]
    assert record.status == "failed"
    assert record.fanout_queries == []
    assert "error" in record.raw_llm_response
    assert error.details == {"fanout_id": str(record.id)}


def test_llm_timeout_returns_504_without_saving_record():
    service, repository, _ = make_service([LLMTimeoutError()])

    with pytest.raises(ApiError) as exc_info:
        service.generate(make_payload())

    assert exc_info.value.status_code == 504
    assert exc_info.value.code == "LLM_TIMEOUT"
    assert repository.created == []


def test_missing_api_key_returns_503_without_saving_record():
    service, repository, _ = make_service(
        [LLMProviderError("Chưa cấu hình GEMINI_API_KEY cho LLM Provider.")]
    )

    with pytest.raises(ApiError) as exc_info:
        service.generate(make_payload())

    assert exc_info.value.status_code == 503
    assert exc_info.value.code == "LLM_UNAVAILABLE"
    assert repository.created == []


def test_invalid_api_key_returns_503_with_reason_and_no_failed_record():
    service, repository, agent = make_service(
        [
            LLMConfigurationError(
                message="GEMINI_API_KEY không hợp lệ hoặc đã hết hạn.",
                details={"reason": "GEMINI_API_KEY_INVALID"},
            )
        ]
    )

    with pytest.raises(ApiError) as exc_info:
        service.generate(make_payload())

    error = exc_info.value
    assert error.status_code == 503
    assert error.code == "LLM_UNAVAILABLE"
    assert error.details == {"reason": "GEMINI_API_KEY_INVALID"}
    assert repository.created == []
    assert len(agent.calls) == 1


def test_invalid_output_details_include_reason_and_fanout_id():
    service, repository, _ = make_service(
        [
            LLMProviderError(
                message="Phản hồi từ LLM Provider không đúng định dạng JSON Schema yêu cầu.",
                details={"reason": "INVALID_SCHEMA"},
            )
        ]
    )

    with pytest.raises(ApiError) as exc_info:
        service.generate(make_payload())

    error = exc_info.value
    assert error.details["reason"] == "INVALID_SCHEMA"
    assert error.details["fanout_id"] == str(repository.created[0].id)
    assert repository.created[0].raw_llm_response["error"].startswith("502:")


def test_failed_record_keeps_raw_llm_output():
    """AC-1.8: record `failed` phải giữ output gốc để debug vì sao sai schema."""
    service, repository, _ = make_service(
        [
            LLMProviderError(
                message="Phản hồi từ LLM Provider không đúng định dạng JSON Schema yêu cầu.",
                details={
                    "reason": "INVALID_SCHEMA",
                    "raw_text": '{"queries": [oops',
                },
            )
        ]
    )

    with pytest.raises(ApiError):
        service.generate(make_payload())

    record = repository.created[0]
    assert record.status == "failed"
    assert record.raw_llm_response["reason"] == "INVALID_SCHEMA"
    assert record.raw_llm_response["raw_text"] == '{"queries": [oops'
    assert record.raw_llm_response["model"] == "gemini-test"


def test_rate_limit_returns_503_without_failed_record():
    """429 là lỗi tạm thời phía provider -> 503, không lưu record failed."""
    service, repository, agent = make_service(
        [
            LLMProviderError(
                message="Không thể nhận phản hồi hợp lệ từ LLM Provider.",
                details={
                    "reason": "RATE_LIMITED",
                    "provider_error": "429 RESOURCE_EXHAUSTED. Quota exceeded.",
                },
            )
        ]
    )

    with pytest.raises(ApiError) as exc_info:
        service.generate(make_payload())

    error = exc_info.value
    assert error.status_code == 503
    assert error.code == "LLM_UNAVAILABLE"
    assert error.details["reason"] == "RATE_LIMITED"
    assert repository.created == []
    assert len(agent.calls) == 1


def test_shortfall_retries_once_with_feedback():
    service, _, agent = make_service(
        [success(make_queries(5)), success(make_queries(8, start=5))]
    )

    record = service.generate(make_payload())

    assert len(agent.calls) == 2
    feedback = agent.calls[1]["context"].feedback
    assert "5" in feedback and "8" in feedback
    assert len(record.fanout_queries) == 8
    assert record.status == "success"


def test_still_below_min_returns_partial():
    service, _, agent = make_service(
        [success(make_queries(5)), success(make_queries(5, start=5))]
    )

    record = service.generate(make_payload())

    assert len(agent.calls) == 2
    assert len(record.fanout_queries) == 5
    assert record.status == "partial"


def test_shortfall_retry_returns_fewer_keeps_earlier_result():
    service, _, _ = make_service(
        [success(make_queries(7)), success(make_queries(3, start=7))]
    )

    record = service.generate(make_payload())

    assert len(record.fanout_queries) == 7
    assert record.status == "partial"


def test_shortfall_retry_error_keeps_earlier_result():
    service, repository, _ = make_service(
        [success(make_queries(5)), LLMTimeoutError()]
    )

    record = service.generate(make_payload())

    assert len(record.fanout_queries) == 5
    assert record.status == "partial"
    assert len(repository.created) == 1


def test_invalid_query_items_are_dropped():
    queries = make_queries(8) + [
        {"query": "", "intent": "other"},
        {"query": "query hợp lệ", "intent": "khong_ton_tai"},
    ]
    service, _, _ = make_service([success(queries)])

    record = service.generate(make_payload())

    assert len(record.fanout_queries) == 8
    assert record.status == "success"


def test_semantic_filter_is_skipped_when_embedder_missing(caplog):
    service, _, _ = make_service([success(make_queries(8))])

    with caplog.at_level(logging.WARNING):
        record = service.generate(make_payload())

    assert record.status == "success"
    assert "Embedding chưa được cấu hình" in caplog.text


def test_semantic_filter_error_is_skipped(caplog):
    def broken_embedder(texts):
        raise RuntimeError("embedding down")

    service, _, _ = make_service([success(make_queries(8))], embedder=broken_embedder)

    with caplog.at_level(logging.WARNING):
        record = service.generate(make_payload())

    assert record.status == "success"
    assert len(record.fanout_queries) == 8
    assert "Bỏ qua lọc ngữ nghĩa" in caplog.text


def semantic_vectors(count: int, dim: int = 10) -> list:
    vectors = []
    for index in range(count):
        vector = [0.0] * dim
        vector[0] = 0.9
        vector[1 + (index % (dim - 1))] = 0.19 ** 0.5
        vectors.append(vector)
    return vectors


def test_semantic_filter_removes_off_topic_query():
    reference = [1.0] + [0.0] * 9

    def embedder(texts):
        assert len(texts) == 11
        vectors = semantic_vectors(9)
        off_topic = [0.0] * 10
        off_topic[0] = -1.0
        off_topic[1] = 0.9
        vectors[-1] = off_topic
        return vectors + [reference, reference]

    service, _, _ = make_service([success(make_queries(9))], embedder=embedder)

    record = service.generate(make_payload())

    saved_queries = [item["query"] for item in record.fanout_queries]
    assert len(saved_queries) == 8
    assert "truy vấn số 8" not in saved_queries
    assert record.status == "success"


def test_get_by_id_returns_record():
    service, repository, _ = make_service([success(make_queries(8))])
    record = service.generate(make_payload())

    found = service.get_by_id(record.id)

    assert found is record
    assert repository.records[record.id] is record


def test_get_by_id_missing_raises_404():
    service, _, _ = make_service([])

    with pytest.raises(ApiError) as exc_info:
        service.get_by_id(uuid4())

    assert exc_info.value.status_code == 404
    assert exc_info.value.code == "FANOUT_NOT_FOUND"
