"""Integration test HTTP + DB cho Module 1 (SRS 3.1.1).

Tầng sinh fanout được stub hoàn toàn để không gọi LLM/embedding ra bên ngoài.
"""

from uuid import UUID, uuid4

import pytest

from app.modules.fanout.models import FanoutGeneration
from app.modules.fanout.prompts import FANOUT_PROMPT_VERSION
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

PAYLOAD = {
    "prompt": "Viết fanout cho kem chống nắng",
    "topic": "kem chống nắng cho da dầu",
}


def make_queries(count: int, start: int = 0) -> list:
    return [
        {
            "query": f"truy vấn số {index}",
            "intent": INTENTS[(index + start) % len(INTENTS)],
        }
        for index in range(start, start + count)
    ]


def success(queries: list, model: str = "gemini-test") -> dict:
    return {
        "queries": queries,
        "raw_response": {"model": model, "attempt": 1, "output": {"queries": queries}},
        "model_used": model,
    }


class StubAgent:
    """Stub `FanoutAgent` theo danh sách kết quả (Exception = raise)."""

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


def test_generate_success_returns_200_and_persists(api, db_session):
    stub = StubAgent([success(make_queries(8))])
    client = api(stub)

    response = client.post("/api/v1/fanout/generate", json=PAYLOAD)

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {
        "id",
        "topic",
        "fanout_queries",
        "generated_at",
        "model_used",
        "prompt_version",
        "status",
    }
    assert body["topic"] == PAYLOAD["topic"]
    assert body["status"] == "success"
    assert body["model_used"] == "gemini-test"
    assert body["prompt_version"] == FANOUT_PROMPT_VERSION
    assert len(body["fanout_queries"]) == 8
    assert all(set(item) == {"query", "intent"} for item in body["fanout_queries"])

    record = db_session.get(FanoutGeneration, UUID(body["id"]))
    assert record is not None
    assert record.topic == PAYLOAD["topic"]
    assert record.prompt == PAYLOAD["prompt"]
    assert record.status == "success"
    assert len(record.fanout_queries) == 8
    assert record.raw_llm_response["output"]["queries"] == make_queries(8)
    assert record.model_used == "gemini-test"
    assert record.prompt_version == FANOUT_PROMPT_VERSION


def test_generate_trims_result_over_max(api):
    stub = StubAgent([success(make_queries(20))])
    client = api(stub)

    response = client.post("/api/v1/fanout/generate", json=PAYLOAD)

    assert response.status_code == 200
    body = response.json()
    assert len(body["fanout_queries"]) == 15
    assert body["status"] == "success"


def test_duplicate_queries_are_removed_before_counting(api):
    queries = make_queries(8) + [dict(make_queries(2)[0]), dict(make_queries(2)[1])]
    stub = StubAgent([success(queries)])
    client = api(stub)

    response = client.post("/api/v1/fanout/generate", json=PAYLOAD)

    assert response.status_code == 200
    assert len(response.json()["fanout_queries"]) == 8


@pytest.mark.parametrize(
    "payload",
    [
        {"prompt": "chỉ có prompt"},
        {"topic": "chỉ có topic"},
        {"prompt": "   ", "topic": "kem chống nắng"},
        {"prompt": "Viết fanout", "topic": "   "},
        {"prompt": "x" * 1001, "topic": "kem chống nắng"},
        {"prompt": "Viết fanout", "topic": "x" * 201},
    ],
    ids=[
        "missing-topic",
        "missing-prompt",
        "blank-prompt",
        "blank-topic",
        "prompt-too-long",
        "topic-too-long",
    ],
)
def test_invalid_input_returns_422_without_calling_agent(api, payload):
    stub = StubAgent([])
    client = api(stub)

    response = client.post("/api/v1/fanout/generate", json=payload)

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"]
    assert stub.calls == []


def test_persisted_result_can_be_fetched_by_id(api):
    stub = StubAgent([success(make_queries(8))])
    client = api(stub)

    created = client.post("/api/v1/fanout/generate", json=PAYLOAD).json()

    response = client.get(f"/api/v1/fanout/{created['id']}")

    assert response.status_code == 200
    fetched = response.json()
    assert fetched["id"] == created["id"]
    assert fetched["status"] == created["status"]
    assert fetched["fanout_queries"] == created["fanout_queries"]


def test_unknown_id_returns_404(api):
    client = api(StubAgent([]))

    response = client.get(f"/api/v1/fanout/{uuid4()}")

    assert response.status_code == 404
    error = response.json()["error"]
    assert error["code"] == "FANOUT_NOT_FOUND"


def test_shortfall_retry_returns_partial_200(api):
    stub = StubAgent(
        [success(make_queries(5)), success(make_queries(5, start=5))]
    )
    client = api(stub)

    response = client.post("/api/v1/fanout/generate", json=PAYLOAD)

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "partial"
    assert len(body["fanout_queries"]) == 5
    assert len(stub.calls) == 2
    assert stub.calls[1]["context"].feedback is not None


def test_semantic_filter_removes_duplicates_and_off_topic_queries(api):
    queries = [
        {"query": f"q{index}", "intent": INTENTS[index % len(INTENTS)]}
        for index in range(9)
    ]
    queries.append({"query": "q0 semantic duplicate", "intent": "other"})
    queries.append({"query": "off-topic", "intent": "other"})
    stub = StubAgent([success(queries)])

    dim = 10
    reference = [1.0] + [0.0] * (dim - 1)

    def on_topic(index: int) -> list:
        vector = [0.0] * dim
        vector[0] = 0.9
        vector[1 + index] = 0.19 ** 0.5
        return vector

    vector_by_text = {f"q{index}": on_topic(index) for index in range(9)}
    vector_by_text["q0 semantic duplicate"] = on_topic(0)
    vector_by_text["off-topic"] = [-1.0] + [0.0] * (dim - 1)

    def fake_embedder(texts):
        return [
            reference if text in (PAYLOAD["topic"], PAYLOAD["prompt"])
            else vector_by_text[text]
            for text in texts
        ]

    client = api(stub, embedder=fake_embedder)

    response = client.post("/api/v1/fanout/generate", json=PAYLOAD)

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"
    assert len(body["fanout_queries"]) == 9
    saved = {item["query"] for item in body["fanout_queries"]}
    assert "q0 semantic duplicate" not in saved
    assert "off-topic" not in saved
    assert {f"q{index}" for index in range(9)} == saved


def test_invalid_output_after_retry_returns_502_and_saves_failed_record(api, db_session):
    stub = StubAgent([LLMProviderError("Phản hồi không đúng JSON Schema")])
    client = api(stub)

    response = client.post("/api/v1/fanout/generate", json=PAYLOAD)

    assert response.status_code == 502
    error = response.json()["error"]
    assert error["code"] == "LLM_OUTPUT_INVALID"
    assert "fanout_id" in error["details"]
    assert len(stub.calls) == 1

    record = db_session.get(
        FanoutGeneration, UUID(error["details"]["fanout_id"])
    )
    assert record is not None
    assert record.status == "failed"
    assert record.fanout_queries == []
    assert "error" in record.raw_llm_response

    fetched = client.get(f"/api/v1/fanout/{record.id}")
    assert fetched.status_code == 200
    assert fetched.json()["status"] == "failed"


@pytest.mark.parametrize(
    ("agent_error", "expected_status", "expected_code"),
    [
        (LLMTimeoutError(), 504, "LLM_TIMEOUT"),
        (
            LLMProviderError("Chưa cấu hình GEMINI_API_KEY cho LLM Provider."),
            503,
            "LLM_UNAVAILABLE",
        ),
        (
            LLMConfigurationError(
                details={"reason": "GEMINI_API_KEY_INVALID"}
            ),
            503,
            "LLM_UNAVAILABLE",
        ),
        (
            LLMProviderError(
                message="Không thể nhận phản hồi hợp lệ từ LLM Provider.",
                details={"reason": "RATE_LIMITED"},
            ),
            503,
            "LLM_UNAVAILABLE",
        ),
        (LLMProviderError("Không thể nhận phản hồi hợp lệ"), 502, "LLM_OUTPUT_INVALID"),
    ],
    ids=["timeout", "missing-key", "invalid-key", "rate-limited", "provider-error"],
)
def test_llm_errors_return_structured_errors(
    api, db_session, agent_error, expected_status, expected_code
):
    stub = StubAgent([agent_error])
    client = api(stub)

    response = client.post("/api/v1/fanout/generate", json=PAYLOAD)

    assert response.status_code == expected_status
    error = response.json()["error"]
    assert error["code"] == expected_code
    assert error["message"]
