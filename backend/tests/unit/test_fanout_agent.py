"""Unit tests cho FanoutAgent: dựng prompt và gọi LLM structured output."""

from app.core.config import settings
from app.modules.fanout.agent import FanoutAgent
from app.modules.fanout.schemas import FanoutContext, FanoutIntent, FanoutOutput
from app.shared.llm.client import LLMProviderError, StructuredLLMResponse

RAW_OUTPUT = {
    "queries": [
        {"query": "Kem chống nắng là gì?", "intent": "definition"},
        {"query": "Cách chọn kem chống nắng cho da dầu?", "intent": "how_to"},
    ]
}
PARSED_OUTPUT = FanoutOutput.model_validate(RAW_OUTPUT)


class FakeLLMClient:
    """Stub `GeminiLLMClient` để không gọi API thật."""

    def __init__(self, parsed: FanoutOutput | None = None, error: Exception | None = None):
        self.parsed = parsed or PARSED_OUTPUT
        self.error = error
        self.calls: list[dict] = []

    def generate_structured(
        self,
        prompt: str,
        response_schema,
        *,
        system_instruction: str | None = None,
        model_name: str | None = None,
        temperature: float | None = None,
        **kwargs,
    ) -> StructuredLLMResponse:
        self.calls.append(
            {
                "prompt": prompt,
                "response_schema": response_schema,
                "system_instruction": system_instruction,
                "model_name": model_name,
                "temperature": temperature,
            }
        )
        if self.error is not None:
            raise self.error
        return StructuredLLMResponse(
            parsed=self.parsed,
            raw_response={
                "model": model_name,
                "attempt": 1,
                "output": self.parsed.model_dump(mode="json"),
            },
            model_used=model_name or "",
            attempts=1,
        )


def make_context() -> FanoutContext:
    return FanoutContext(
        topic="kem chống nắng cho da dầu",
        min_queries=8,
        max_queries=15,
    )


def test_run_returns_queries_raw_response_and_model():
    llm_client = FakeLLMClient()
    agent = FanoutAgent(llm_client=llm_client, model="gemini-test")

    result = agent.run(prompt="Viết fanout cho kem chống nắng", context=make_context())

    assert result["queries"] == RAW_OUTPUT["queries"]
    assert result["raw_response"]["output"] == RAW_OUTPUT
    assert result["model_used"] == "gemini-test"
    assert set(result) == {"queries", "raw_response", "model_used"}


def test_run_sends_prompt_with_delimited_data():
    llm_client = FakeLLMClient()
    agent = FanoutAgent(llm_client=llm_client, model="gemini-test")

    agent.run(prompt="Viết fanout cho kem chống nắng", context=make_context())

    assert len(llm_client.calls) == 1
    call = llm_client.calls[0]
    assert "QUY TẮC" in call["system_instruction"]
    assert "<prompt>" in call["prompt"]
    assert "<topic>" in call["prompt"]
    assert call["response_schema"] is FanoutOutput


def test_run_uses_fanout_temperature_and_model():
    llm_client = FakeLLMClient()
    agent = FanoutAgent(llm_client=llm_client, model="gemini-test")

    agent.run(prompt="Viết fanout", context=make_context())

    call = llm_client.calls[0]
    assert call["temperature"] == settings.FANOUT_LLM_TEMPERATURE
    assert call["model_name"] == "gemini-test"


def test_run_propagates_llm_errors():
    llm_client = FakeLLMClient(error=LLMProviderError("schema mismatch"))
    agent = FanoutAgent(llm_client=llm_client, model="gemini-test")

    try:
        agent.run(prompt="Viết fanout", context=make_context())
    except LLMProviderError:
        pass
    else:  # pragma: no cover - chỉ chạy khi hành vi sai
        raise AssertionError("LLMProviderError phải được lan truyền lên service")


def test_intent_enum_is_used_in_output_schema():
    assert set(FanoutOutput.model_json_schema()["$defs"]) >= {"FanoutIntent", "FanoutQueryItem"}
    assert len(list(FanoutIntent)) == 9
