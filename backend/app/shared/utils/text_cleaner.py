"""Tiện ích chuẩn hóa văn bản dùng chung giữa các module.

Hiện Module 1 dùng `normalize_text()` để so trùng truy vấn sau khi bỏ dấu câu
và gộp khoảng trắng; các module khác có thể tái sử dụng cho mục đích tương tự.
"""

import re
import unicodedata

_WHITESPACE_RE = re.compile(r"\s+")
_NON_WORD_RE = re.compile(r"[^\w\s]", re.UNICODE)
_UNDERSCORE_RE = re.compile(r"_+")


def normalize_text(text: str) -> str:
    """Chuẩn hóa chữ: Unicode NFKC, chữ thường, bỏ dấu câu thừa, gộp khoảng trắng.

    Giữ nguyên dấu tiếng Việt để tránh gộp nhầm các từ khác nghĩa.
    """
    normalized = unicodedata.normalize("NFKC", text or "").lower()
    normalized = _NON_WORD_RE.sub(" ", normalized)
    normalized = _UNDERSCORE_RE.sub(" ", normalized)
    return _WHITESPACE_RE.sub(" ", normalized).strip()
