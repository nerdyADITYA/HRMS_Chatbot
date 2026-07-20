from abc import ABC, abstractmethod
from typing import List, Dict, Any, Tuple
from app.chunking.splitter import ProcessedChunk


class BaseVectorStore(ABC):
    @abstractmethod
    def add_chunks(self, chunks: List[ProcessedChunk]) -> int:
        """Add processed chunks to vector store. Returns count added."""
        pass

    @abstractmethod
    def similarity_search(
        self,
        query: str,
        k: int = 5,
        metadata_filter: Dict[str, Any] = None
    ) -> List[Tuple[str, Dict[str, Any], float]]:
        """Search similar chunks. Returns List of (chunk_text, metadata, score)."""
        pass

    @abstractmethod
    def delete_by_document_id(self, doc_id: str) -> bool:
        """Delete all vectors associated with doc_id."""
        pass

    @abstractmethod
    def get_total_chunks(self) -> int:
        """Get total number of vectors/chunks stored."""
        pass
