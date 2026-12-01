"""Unit tests cho hậu xử lý fanout (AC-1.5, AC-1.6)."""

import pytest

from app.modules.fanout.postprocess import (
    cosine_similarity,
    dedupe_exact,
    dedupe_semantic,
    enforce_count,
    filter_off_topic,
    filter_semantic,
)
from app.modules.fanout.schemas import FanoutQueryItem, FanoutStatus
from app.shared.utils.text_cleaner import normalize_text


def item(query: str, intent: str = "other") -> FanoutQueryItem:
    return FanoutQueryItem(query=query, intent=intent)


def test_normalize_text_lowercases_and_strips_punctuation():
    assert normalize_text("  KEM   Chống Nắng?! ") == "kem chống nắng"


def test_normalize_text_keeps_vietnamese_diacritics():
    assert normalize_text("Địa phương, giá tốt!") == "địa phương giá tốt"


def test_dedupe_exact_removes_duplicates_after_normalization():
    items = [
        item("Kem chống nắng là gì?"),
        item("kem chống nắng là gì"),
        item("KEM   chống nắng là gì!"),
        item("Kem chống nắng cho da dầu"),
    ]

    result = dedupe_exact(items)

    assert [entry.query for entry in result] == [
        "Kem chống nắng là gì?",
        "Kem chống nắng cho da dầu",
    ]


def test_enforce_count_trims_to_max_and_keeps_one_query_per_intent():
    items = [
        item("q0", "definition"),
        item("q1", "definition"),
        item("q2", "how_to"),
        item("q3", "comparison"),
        item("q4", "how_to"),
    ]

    result, status = enforce_count(items, min_count=3, max_count=3)

    assert [entry.query for entry in result] == ["q0", "q2", "q3"]
    assert status == FanoutStatus.SUCCESS


def test_enforce_count_keeps_all_when_under_max():
    items = [item(f"q{index}") for index in range(5)]

    result, status = enforce_count(items, min_count=8, max_count=15)

    assert len(result) == 5
    assert status == FanoutStatus.PARTIAL


def test_enforce_count_returns_success_when_within_range():
    items = [item(f"q{index}") for index in range(8)]

    result, status = enforce_count(items, min_count=8, max_count=15)

    assert len(result) == 8
    assert status == FanoutStatus.SUCCESS


def test_cosine_similarity_cases():
    assert cosine_similarity([1.0, 0.0], [1.0, 0.0]) == pytest.approx(1.0)
    assert cosine_similarity([1.0, 0.0], [0.0, 1.0]) == pytest.approx(0.0)
    assert cosine_similarity([0.0, 0.0], [1.0, 0.0]) == 0.0


def test_cosine_similarity_rejects_different_dimensions():
    with pytest.raises(ValueError):
        cosine_similarity([1.0, 0.0], [1.0, 0.0, 0.0])


def test_dedupe_semantic_removes_near_duplicates():
    items = [item("q0"), item("q1"), item("q2")]
    vectors = [[1.0, 0.0], [0.99, 0.01], [0.0, 1.0]]

    result = dedupe_semantic(items, vectors, threshold=0.85)

    assert [entry.query for entry in result] == ["q0", "q2"]


def test_filter_off_topic_removes_irrelevant_queries():
    items = [item("q0"), item("q1")]
    vectors = [[1.0, 0.0], [0.0, 1.0]]

    result = filter_off_topic(
        items, vectors, reference_vectors=[[1.0, 0.0]], threshold=0.5
    )

    assert [entry.query for entry in result] == ["q0"]


def test_filter_off_topic_uses_best_reference_vector():
    items = [item("q0")]
    vectors = [[0.0, 1.0]]

    result = filter_off_topic(
        items,
        vectors,
        reference_vectors=[[1.0, 0.0], [0.0, 1.0]],
        threshold=0.5,
    )

    assert [entry.query for entry in result] == ["q0"]


def test_filter_semantic_combines_dedupe_and_relevance_filters():
    items = [item("q0"), item("q1"), item("q2"), item("q3")]
    vectors = [
        [1.0, 0.0],
        [1.0, 0.0],
        [0.0, 1.0],
        [0.6, 0.8],
    ]

    result = filter_semantic(
        items,
        vectors,
        reference_vectors=[[1.0, 0.0]],
        dedup_threshold=0.85,
        relevance_threshold=0.5,
    )

    assert [entry.query for entry in result] == ["q0", "q3"]


def test_filter_semantic_requires_matching_lengths():
    with pytest.raises(ValueError):
        filter_semantic(
            [item("q0")],
            [[1.0, 0.0], [0.0, 1.0]],
            reference_vectors=[[1.0, 0.0]],
            dedup_threshold=0.85,
            relevance_threshold=0.5,
        )
