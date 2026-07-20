from typing import List
from langchain_community.embeddings import HuggingFaceEmbeddings
from app.config.settings import settings
from app.utils.logging_config import logger

_embedder_instance = None


def get_embedding_model() -> HuggingFaceEmbeddings:
    global _embedder_instance
    if _embedder_instance is None:
        logger.info(f"Loading local embedding model: {settings.EMBEDDING_MODEL} on device: {settings.EMBEDDING_DEVICE}")
        model_kwargs = {"device": settings.EMBEDDING_DEVICE}
        encode_kwargs = {"normalize_embeddings": True}
        _embedder_instance = HuggingFaceEmbeddings(
            model_name=settings.EMBEDDING_MODEL,
            model_kwargs=model_kwargs,
            encode_kwargs=encode_kwargs
        )
    return _embedder_instance
