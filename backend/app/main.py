"""Entry point của GEO Suite Backend API."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging
from app.modules.fanout.router import router as fanout_router

setup_logging()

app = FastAPI(title="GEO Suite Backend API")

# CORS: cho phép repo Frontend (chạy độc lập ở port 3000/5173 hoặc domain riêng) gọi sang Backend API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials="*" not in settings.cors_origins_list,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global exception handlers -> {"error": {"code", "message", "details"}}
register_exception_handlers(app)


@app.get("/", tags=["Root"])
def root() -> dict[str, str]:
    return {
        "service": "GEO Suite Backend API",
        "status": "running",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health", tags=["Health"])
def health() -> dict[str, str]:
    return {"status": "healthy"}


# Feature modules (prefix /api/v1/... đã khai báo trong từng router)
app.include_router(fanout_router)       # /api/v1/fanout

