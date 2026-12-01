"""REST API Router cho Module 1 – Fanout Query Generation.

- POST /generate: sinh fanout query mới.
- GET  /{fanout_id}: lấy lại kết quả đã lưu (kể cả trạng thái failed).
"""

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.fanout.schemas import FanoutGenerateRequest, FanoutResponse
from app.modules.fanout.service import FanoutService
from app.shared.llm.embedding import GeminiEmbedder

router = APIRouter(prefix="/api/v1/fanout", tags=["Fanout"])


@router.get("/ping")
def ping() -> dict[str, str]:
    return {"module": "fanout", "status": "ok"}


def get_fanout_service(db: Session = Depends(get_db)) -> FanoutService:
    """Dependency factory: mỗi request có session DB riêng và embedder Gemini thật."""
    return FanoutService(db=db, embedder=GeminiEmbedder())


@router.post("/generate", response_model=FanoutResponse)
def generate_fanout(
    payload: FanoutGenerateRequest,
    fanout_service: FanoutService = Depends(get_fanout_service),
) -> FanoutResponse:
    """Sinh fanout query. Lỗi được handler toàn cục đổi sang format `{"error": ...}`."""
    return fanout_service.generate(payload)


@router.get("/{fanout_id}", response_model=FanoutResponse)
def get_fanout(
    fanout_id: UUID,
    fanout_service: FanoutService = Depends(get_fanout_service),
) -> FanoutResponse:
    """Lấy kết quả theo id; 404 nếu không tồn tại."""
    return fanout_service.get_by_id(fanout_id)
