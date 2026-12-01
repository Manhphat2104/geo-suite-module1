"""Unit tests cho GeminiEmbedder (AC-1.5)."""

from types import SimpleNamespace

import pytest

from app.shared.llm.embedding import EmbeddingError, GeminiEmbedder


class FakeModels:
    def __init__(self, embeddings=None, error=None):
        self.embeddings = embeddings or []
        self.error = error
        self.calls = []

    def embed_content(self, **kwargs):
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        return SimpleNamespace(embeddings=self.embeddings)


def make_client_factory(models: FakeModels):
    class Client:
        def __init__(self, api_key, **kwargs):
            self.api_key = api_key
            self.http_options = kwargs.get("http_options")
            self.models = models

    return Client


def test_empty_texts_returns_empty_without_client():
    embedder = GeminiEmbedder(api_key="key")

    assert embedder([]) == []


def test_missing_api_key_raises():
    embedder = GeminiEmbedder(api_key="")

    with pytest.raises(EmbeddingError, match="GEMINI_API_KEY"):
        embedder(["kem chống nắng"])


def test_embedding_success_returns_vectors(monkeypatch):
    models = FakeModels(
        embeddings=[
            SimpleNamespace(values=[1.0, 0.0]),
            SimpleNamespace(values=[0.0, 1.0]),
        ]
    )
    monkeypatch.setattr("google.genai.Client", make_client_factory(models))
    embedder = GeminiEmbedder(api_key="key", model="gemini-embedding-001")

    vectors = embedder(["a", "b"])

    assert vectors == [[1.0, 0.0], [0.0, 1.0]]
    assert models.calls[0]["model"] == "gemini-embedding-001"
    assert models.calls[0]["contents"] == ["a", "b"]


def test_api_error_is_wrapped(monkeypatch):
    models = FakeModels(error=RuntimeError("quota exceeded"))
    monkeypatch.setattr("google.genai.Client", make_client_factory(models))
    embedder = GeminiEmbedder(api_key="key")

    with pytest.raises(EmbeddingError, match="Gemini embedding failed"):
        embedder(["a"])


def test_mismatched_vector_count_raises(monkeypatch):
    models = FakeModels(embeddings=[SimpleNamespace(values=[1.0, 0.0])])
    monkeypatch.setattr("google.genai.Client", make_client_factory(models))
    embedder = GeminiEmbedder(api_key="key")

    with pytest.raises(EmbeddingError, match="1 vector"):
        embedder(["a", "b"])
