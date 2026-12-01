"""Gemini embedding dùng chung (google-genai SDK).

Cung cấp callable đồng bộ `embedder(texts) -> vectors` cho các bước so sánh
ngữ nghĩa (Module 1 dùng để loại trùng và lọc truy vấn lạc đề).

Thiết kế tách khỏi module nghiệp vụ để service chỉ phụ thuộc vào một callable,
nhờ đó unit test có thể inject embedder giả mà không gọi API thật.
"""

from collections.abc import Sequence

from app.core.config import settings

_PLACEHOLDER_KEYS = {
    "",
    "your-gemini-api-key",
    "your-gemini-api-key-here",
}


class EmbeddingError(RuntimeError):
    """Không thể tạo embedding: thiếu key, lỗi mạng/API hoặc sai số vector."""


class GeminiEmbedder:
    """Callable nhận danh sách text và trả về danh sách vector embedding."""

    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        if api_key is not None:
            self.api_key = api_key.strip()
        else:
            self.api_key = (settings.GEMINI_API_KEY or "").strip()
        self.model = model or settings.EMBEDDING_MODEL

    def __call__(self, texts: Sequence[str]) -> list[list[float]]:
        """Embed toàn bộ `texts` trong một request.

        Returns:
            Danh sách vector cùng thứ tự với `texts`; rỗng nếu input rỗng.

        Raises:
            EmbeddingError: thiếu API key, thiếu package, API lỗi,
                hoặc số vector trả về không khớp số văn bản.
        """
        texts = list(texts)
        if not texts:
            return []
        if self.api_key in _PLACEHOLDER_KEYS:
            raise EmbeddingError(
                "GEMINI_API_KEY chưa được cấu hình trong backend/.env"
            )

        try:
            from google import genai
            from google.genai import types
        except ImportError as exc:  # pragma: no cover - phụ thuộc môi trường
            raise EmbeddingError(
                "Thiếu package google-genai. Chạy: pip install google-genai"
            ) from exc

        client = genai.Client(
            api_key=self.api_key,
            http_options=types.HttpOptions(api_version=settings.GEMINI_API_VERSION),
        )
        try:
            response = client.models.embed_content(
                model=self.model,
                contents=texts,
                config=types.EmbedContentConfig(task_type="SEMANTIC_SIMILARITY"),
            )
        except Exception as exc:
            raise EmbeddingError(f"Gemini embedding failed: {exc}") from exc

        embeddings = getattr(response, "embeddings", None) or []
        vectors = [
            list(item.values)
            for item in embeddings
            if getattr(item, "values", None)
        ]
        if len(vectors) != len(texts):
            raise EmbeddingError(
                f"Gemini embedding trả về {len(vectors)} vector cho {len(texts)} văn bản"
            )
        return vectors
