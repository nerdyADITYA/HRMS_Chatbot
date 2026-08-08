import os
from pathlib import Path
# pyrefly: ignore [missing-import]
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    PROJECT_NAME: str = "HRMS RAG AI Assistant"
    ENV: str = "development"
    DEBUG: bool = True
    API_V1_STR: str = "/api/v1"

    # Ollama LLM Config
    MODEL: str = "qwen3:8b"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    LLM_TIMEOUT: int = 300
    LLM_NUM_CTX: int = 3000
    LLM_NUM_PREDICT: int = 300
    LLM_NUM_THREAD: int = 14

    # Embeddings Config
    EMBEDDING_MODEL: str = "BAAI/bge-small-en-v1.5"
    EMBEDDING_DEVICE: str = "cpu"

    # Vector Store Config
    VECTOR_DB: str = "chromadb"  # "chromadb" or "qdrant"
    CHROMA_PERSIST_DIR: str = "./chroma_db"
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333
    QDRANT_COLLECTION_NAME: str = "hrms_knowledge"

    # Retrieval & Chunking Settings
    TOP_K: int = 5
    MIN_RELEVANCE_SCORE: float = 0.40
    CHUNK_SIZE: int = 800
    CHUNK_OVERLAP: int = 200

    # Relational Database Config
    DATABASE_URL: str = "sqlite+aiosqlite:///./hrms_db.sqlite"

    # Security & Auth
    JWT_SECRET_KEY: str = "local_hrms_rag_secret_key_super_secure_2026"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480
    MAX_FILE_SIZE_MB: int = 25

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_DIR: str = "./logs"
    UPLOADS_DIR: str = "./uploads"

    @property
    def max_file_size_bytes(self) -> int:
        return self.MAX_FILE_SIZE_MB * 1024 * 1024


settings = Settings()

# Ensure directories exist
Path(settings.LOG_DIR).mkdir(parents=True, exist_ok=True)
Path(settings.UPLOADS_DIR).mkdir(parents=True, exist_ok=True)
Path(settings.CHROMA_PERSIST_DIR).mkdir(parents=True, exist_ok=True)
