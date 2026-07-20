import uuid
from typing import List, Dict, Any, Tuple
import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config.settings import settings
from app.embeddings.bge_embedder import get_embedding_model
from app.chunking.splitter import ProcessedChunk
from app.vector_store.base import BaseVectorStore
from app.utils.logging_config import logger


class ChromaVectorStore(BaseVectorStore):
    def __init__(self):
        self.persist_dir = settings.CHROMA_PERSIST_DIR
        self.client = chromadb.PersistentClient(path=self.persist_dir)
        self.collection = self.client.get_or_create_collection(
            name=settings.QDRANT_COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"}
        )
        self.embedder = get_embedding_model()
        logger.info(f"Initialized ChromaVectorStore at {self.persist_dir}")

    def add_chunks(self, chunks: List[ProcessedChunk]) -> int:
        if not chunks:
            return 0

        texts = [c.text for c in chunks]
        metadatas = [c.metadata for c in chunks]
        ids = [f"{c.metadata.get('doc_id')}_{i}_{str(uuid.uuid4())[:8]}" for i, c in enumerate(chunks)]

        embeddings = self.embedder.embed_documents(texts)
        self.collection.add(
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=ids
        )
        return len(chunks)

    def similarity_search(
        self,
        query: str,
        k: int = 5,
        metadata_filter: Dict[str, Any] = None
    ) -> List[Tuple[str, Dict[str, Any], float]]:
        query_embedding = self.embedder.embed_query(query)
        
        where_clause = None
        if metadata_filter:
            valid_filters = {k: v for k, v in metadata_filter.items() if v is not None}
            if len(valid_filters) == 1:
                where_clause = valid_filters
            elif len(valid_filters) > 1:
                where_clause = {"$and": [{k: v} for k, v in valid_filters.items()]}

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=k,
            where=where_clause,
            include=["documents", "metadatas", "distances"]
        )

        formatted = []
        if results and results.get("documents"):
            docs = results["documents"][0]
            metas = results["metadatas"][0]
            dists = results["distances"][0]

            for doc, meta, dist in zip(docs, metas, dists):
                score = max(0.0, 1.0 - float(dist))  # Cosine similarity conversion
                formatted.append((doc, meta, score))

        return formatted

    def delete_by_document_id(self, doc_id: str) -> bool:
        try:
            self.collection.delete(where={"doc_id": doc_id})
            return True
        except Exception as e:
            logger.error(f"Failed to delete vectors for doc_id {doc_id}: {e}")
            return False

    def get_total_chunks(self) -> int:
        return self.collection.count()
