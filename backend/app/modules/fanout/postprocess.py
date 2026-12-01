"""Hậu xử lý fanout query (AC-1.5, AC-1.6).

Các hàm thuần túy: chuẩn hóa/so trùng, cắt số lượng theo intent và lọc ngữ nghĩa
(loại trùng nghĩa + loại query lạc đề so với topic/prompt).
"""

import math
from collections.abc import Iterable, Sequence

from app.modules.fanout.schemas import FanoutQueryItem, FanoutStatus
from app.shared.utils.text_cleaner import normalize_text


def dedupe_exact(items: Iterable[FanoutQueryItem]) -> list[FanoutQueryItem]:
    """Loại trùng khớp sau chuẩn hóa chữ, giữ lần xuất hiện đầu tiên và thứ tự."""
    seen = set()
    result: list[FanoutQueryItem] = []
    for item in items:
        key = normalize_text(item.query)
        if key in seen:
            continue
        seen.add(key)
        result.append(item)
    return result


def _select_diverse(
    items: list[FanoutQueryItem],
    max_count: int,
) -> list[FanoutQueryItem]:
    """Cắt còn `max_count` query, ưu tiên giữ ít nhất một query cho mỗi intent.

    Lượt 1: duyệt theo thứ tự, giữ query đầu tiên của mỗi intent.
    Lượt 2: lấp các chỗ còn lại theo thứ tự gốc.
    """
    if max_count <= 0:
        return []
    if len(items) <= max_count:
        return list(items)

    selected: set[int] = set()
    seen_intents: set[str] = set()
    for index, item in enumerate(items):
        if len(selected) >= max_count:
            break
        if item.intent not in seen_intents:
            selected.add(index)
            seen_intents.add(item.intent)

    for index in range(len(items)):
        if len(selected) >= max_count:
            break
        if index not in selected:
            selected.add(index)

    return [item for index, item in enumerate(items) if index in selected]


def enforce_count(
    items: Iterable[FanoutQueryItem],
    min_count: int,
    max_count: int,
) -> tuple[list[FanoutQueryItem], FanoutStatus]:
    """Cắt về tối đa `max_count` và xác định success/partial theo `min_count`."""
    selected = _select_diverse(list(items), max_count)
    status = FanoutStatus.SUCCESS if len(selected) >= min_count else FanoutStatus.PARTIAL
    return selected, status


def cosine_similarity(vec_a: Sequence[float], vec_b: Sequence[float]) -> float:
    """Cosine similarity giữa 2 vector; trả 0.0 nếu có vector rỗng (norm = 0)."""
    if len(vec_a) != len(vec_b):
        raise ValueError("vectors must have the same dimension")

    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0

    return max(-1.0, min(1.0, dot / (norm_a * norm_b)))


def _dedupe_semantic_indices(
    vectors: Sequence[Sequence[float]],
    threshold: float,
) -> list[int]:
    """Trả về index của các vector được giữ.

    Duyệt theo thứ tự gốc; một vector bị loại nếu cosine với BẤT KỲ vector
    đã giữ nào >= threshold. Nhờ vậy giữ được câu xuất hiện đầu tiên.
    """
    kept: list[int] = []
    for index, vector in enumerate(vectors):
        if all(
            cosine_similarity(vector, vectors[other]) < threshold
            for other in kept
        ):
            kept.append(index)
    return kept


def dedupe_semantic(
    items: Sequence[FanoutQueryItem],
    vectors: Sequence[Sequence[float]],
    threshold: float,
) -> list[FanoutQueryItem]:
    """Loại trùng ngữ nghĩa: bỏ query có cosine >= threshold với query đã giữ."""
    if len(items) != len(vectors):
        raise ValueError("items and vectors must have the same length")

    indices = _dedupe_semantic_indices(vectors, threshold)
    return [items[index] for index in indices]


def filter_off_topic(
    items: Sequence[FanoutQueryItem],
    vectors: Sequence[Sequence[float]],
    reference_vectors: Sequence[Sequence[float]],
    threshold: float,
) -> list[FanoutQueryItem]:
    """Loại query lạc đề.

    Một query được giữ nếu cosine cao nhất với topic/prompt >= threshold.
    Dùng "cao nhất" thay vì trung bình để một query bám sát topic vẫn được giữ
    dù prompt chứa thêm yêu cầu phụ.
    """
    if len(items) != len(vectors):
        raise ValueError("items and vectors must have the same length")
    if not reference_vectors:
        raise ValueError("reference_vectors must not be empty")

    kept: list[FanoutQueryItem] = []
    for item, vector in zip(items, vectors):
        best_score = max(
            cosine_similarity(vector, reference) for reference in reference_vectors
        )
        if best_score >= threshold:
            kept.append(item)
    return kept


def filter_semantic(
    items: Sequence[FanoutQueryItem],
    vectors: Sequence[Sequence[float]],
    reference_vectors: Sequence[Sequence[float]],
    dedup_threshold: float,
    relevance_threshold: float,
) -> list[FanoutQueryItem]:
    """Lọc ngữ nghĩa hoàn chỉnh: loại trùng nghĩa rồi loại query lạc đề.

    Thứ tự quan trọng: dedupe trước để không lọc lạc đề trên các câu trùng nhau,
    sau đó mới so relevance với topic/prompt.
    """
    if len(items) != len(vectors):
        raise ValueError("items and vectors must have the same length")

    dedup_indices = _dedupe_semantic_indices(vectors, dedup_threshold)
    deduped_items = [items[index] for index in dedup_indices]
    deduped_vectors = [vectors[index] for index in dedup_indices]

    return filter_off_topic(
        deduped_items,
        deduped_vectors,
        reference_vectors,
        relevance_threshold,
    )
