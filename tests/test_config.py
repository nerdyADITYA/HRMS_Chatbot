from app.config.settings import settings


def test_settings_defaults():
    assert settings.PROJECT_NAME == "HRMS RAG AI Assistant"
    assert settings.MODEL == "qwen3:8b"
    assert settings.CHUNK_SIZE == 800
    assert settings.CHUNK_OVERLAP == 200
    assert settings.VECTOR_DB in ("chromadb", "qdrant")
