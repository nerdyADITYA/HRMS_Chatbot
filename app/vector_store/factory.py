from app.config.settings import settings
from app.vector_store.base import BaseVectorStore
from app.vector_store.chroma_store import ChromaVectorStore
from app.utils.logging_config import logger

_vector_store_instance = None


def get_vector_store() -> BaseVectorStore:
    global _vector_store_instance
    if _vector_store_instance is None:
        db_type = settings.VECTOR_DB.lower()
        if db_type == "chromadb":
            _vector_store_instance = ChromaVectorStore()
        elif db_type == "qdrant":
            from app.vector_store.qdrant_store import QdrantVectorStore
            _vector_store_instance = QdrantVectorStore()
        else:
            logger.warning(f"Unknown VECTOR_DB setting '{db_type}'. Falling back to ChromaDB.")
            _vector_store_instance = ChromaVectorStore()
    return _vector_store_instance
