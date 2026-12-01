"""Tầng sinh fanout query bằng Gemini (Module 1).

Nhiệm vụ: dựng prompt từ `FanoutContext`, gọi `GeminiLLMClient` ở chế độ
Structured Output (schema `FanoutOutput`) và trả về queries + raw response.

Client dùng chung đã tự retry tối đa `LLM_MAX_RETRIES` lần khi output sai schema
hoặc timeout, nên tầng service không cần retry thêm cho lỗi định dạng (AC-1.8).
"""

import logging
from typing import Any

from app.core.config import settings
from app.modules.fanout.prompts import build_fanout_prompt
from app.modules.fanout.schemas import FanoutContext, FanoutOutput
from app.shared.llm.client import GeminiLLMClient, llm_client as default_llm_client

logger = logging.getLogger(__name__)


class FanoutAgent:
    """Sinh fanout query bằng một lần gọi LLM có structured output."""

    def __init__(
        self,
        llm_client: GeminiLLMClient | None = None,
        model: str | None = None,
    ) -> None:
        self.llm_client = llm_client or default_llm_client
        self.model = model or settings.GEMINI_MODEL

    def run(self, prompt: str, context: FanoutContext) -> dict[str, Any]:
        """Build prompt -> gọi LLM -> trả queries + raw response + model.

        Raises:
            LLMError: lỗi gọi model (kế thừa HTTPException của FastAPI/Starlette).
        """
        system_prompt, user_prompt = build_fanout_prompt(prompt, context)
        logger.info(
            "Generating fanout with model=%s min=%d max=%d",
            self.model,
            context.min_queries,
            context.max_queries,
        )

        response = self.llm_client.generate_structured(
            prompt=user_prompt,
            response_schema=FanoutOutput,
            system_instruction=system_prompt,
            model_name=self.model,
            temperature=settings.FANOUT_LLM_TEMPERATURE,
        )

        return {
            "queries": [item.model_dump(mode="json") for item in response.parsed.queries],
            "raw_response": response.raw_response,
            "model_used": response.model_used,
        }
