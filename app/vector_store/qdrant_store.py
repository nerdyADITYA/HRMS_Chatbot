import uuid
from typing import List, Dict, Any, Tuple
from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels

from app.config.settings import settings
from app.embeddings.bge_embedder import get_embedding_model
from app.chunking.splitter import ProcessedChunk
from app.vector_store.base import BaseVectorStore
from app.utils.logging_config import logger


class QdrantVectorStore(BaseVectorStore):
    def __init__(self):
        self.client = QdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT)
        self.collection_name = settings.QDRANT_COLLECTION_NAME
        self.embedder = get_embedding_model()
        
        # Ensure collection exists
        collections = [c.name for c in self.client.get_collections().collections]
        if self.collection_name not in collections:
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=qmodels.VectorParams(
                    size=384,  # bge-small-en-v1.5 embedding dimension
                    distance=qmodels.Distance.COSINE
                )
            )
        logger.info(f"Initialized QdrantVectorStore at {settings.QDRANT_HOST}:{settings.QDRANT_PORT}")

    def add_chunks(self, chunks: List[ProcessedChunk]) -> int:
        if not chunks:
            return 0

        texts = [c.text for c in chunks]
        embeddings = self.embedder.embed_documents(texts)
        points = []

        for i, (text, emb, chunk) in enumerate(zip(texts, embeddings, chunks)):
            payload = chunk.metadata.copy()
            payload["chunk_text"] = text
            point_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{payload.get('doc_id')}_{i}"))
            points.append(qmodels.PointStruct(id=point_id, vector=emb, payload=payload))

        self.client.upsert(collection_name=self.collection_name, points=points)
        return len(chunks)

    def similarity_search(
        self,
        query: str,
        k: int = 5,
        metadata_filter: Dict[str, Any] = None
    ) -> List[Tuple[str, Dict[str, Any], float]]:
        query_embedding = self.embedder.embed_query(query)

        filter_obj = None
        if metadata_filter:
            must_conditions = []
            for field, val in metadata_filter.items():
                if val is not None:
                    must_conditions.append(
                        qmodels.FieldCondition(key=field, match=qmodels.MatchValue(value=val))
                    )
            if must_conditions:
                filter_obj = qmodels.Filter(must=must_conditions)

        search_result = self.client.search(
            collection_name=self.collection_name,
            query_vector=query_embedding,
            limit=k,
            query_filter=filter_obj
        )

        formatted = []
        for hit in search_result:
            payload = hit.payload or {}
            text = payload.pop("chunk_text", "")
            score = float(hit.score)
            formatted.append((text, payload, score))

        return formatted

    def delete_by_document_id(self, doc_id: str) -> bool:
        try:
            self.client.delete(
                collection_name=self.collection_name,
                points_selector=qmodels.FilterSelector(
                    filter=qmodels.Filter(
                        must=[qmodels.FieldCondition(key="doc_id", match=qmodels.MatchValue(value=doc_id))]
                    )
                )
            )
            return True
        except Exception as e:
            logger.error(f"Qdrant deletion failed for doc_id {doc_id}: {e}")
            return False

    def get_total_chunks(self) -> int:
        res = self.client.count(collection_name=self.collection_name)
        return res.count
