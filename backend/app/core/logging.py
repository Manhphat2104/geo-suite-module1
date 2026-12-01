"""Cấu hình logging dùng chung cho toàn bộ backend.

Gọi `setup_logging()` một lần trong `app/main.py` trước khi tạo FastAPI app.
Các module chỉ cần `logger = logging.getLogger(__name__)` như bình thường.
"""

import logging
import sys


def setup_logging(level: int = logging.INFO) -> None:
    """Cấu hình root logger ghi ra stdout với format thống nhất."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )

    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpx2").setLevel(logging.WARNING)


logger = logging.getLogger("app")
