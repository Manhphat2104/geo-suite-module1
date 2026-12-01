"""Cấu hình ứng dụng đọc từ biến môi trường / file .env (pydantic-settings)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    PROJECT_NAME: str = "GEO Suite Backend"
    ENVIRONMENT: str = "development"
    DATABASE_URL: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/geo_suite_db"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    GEMINI_API_VERSION: str = "v1beta"
    LLM_TIMEOUT_SECONDS: float = 30.0
    LLM_TEMPERATURE: float = 0.0
    LLM_MAX_RETRIES: int = 1

    FANOUT_MIN_QUERIES: int = 8
    FANOUT_MAX_QUERIES: int = 15
    FANOUT_LLM_TEMPERATURE: float = 0.7
    DEDUP_SIMILARITY_THRESHOLD: float = 0.96
    RELEVANCE_THRESHOLD: float = 0.85
    EMBEDDING_MODEL: str = "gemini-embedding-001"

    # Danh sách URL của repo Frontend được phép gọi API (phân tách bằng dấu phẩy, hoặc "*" khi dev)
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5173,*"

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

