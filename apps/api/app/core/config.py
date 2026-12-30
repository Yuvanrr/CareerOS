from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="CAREEROS_",
        env_file=".env",
        extra="ignore",
    )

    app_name: str = "CareerOS API"
    environment: str = "development"
    api_v1_prefix: str = "/api/v1"
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    database_url: Optional[str] = None
    auto_create_tables: bool = True

    data_dir: Path = Path(__file__).resolve().parents[4] / "data"
    upload_dir: Optional[Path] = None
    max_upload_mb: int = 10
    allowed_resume_extensions: str = "pdf,docx,txt,md"

    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = ""
    ollama_embedding_model: str = ""
    ollama_timeout_seconds: int = 60
    ollama_temperature: float = 0.2
    ollama_num_ctx: int = 8192
    ollama_num_predict: int = 1024
    ollama_enabled: bool = True
    ai_prompt_version: str = "careeros-v1"
    ai_cache_size: int = 128
    ai_max_prompt_chars: int = 32000

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def resolved_upload_dir(self) -> Path:
        return self.upload_dir or (self.data_dir / "uploads")

    @property
    def allowed_extensions_set(self) -> set[str]:
        return {ext.strip().lower().lstrip(".") for ext in self.allowed_resume_extensions.split(",") if ext.strip()}

    def get_database_url(self) -> str:
        if self.database_url:
            return self.database_url
        db_path = self.data_dir / "careeros.db"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{db_path.as_posix()}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
