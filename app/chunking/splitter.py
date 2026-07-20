from datetime import datetime, timezone
from typing import List, Dict, Any
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config.settings import settings
from app.document_loader.loaders import DocumentChunkRaw


class ProcessedChunk:
    def __init__(self, text: str, metadata: Dict[str, Any]):
        self.text = text
        self.metadata = metadata


class IntelligentChunker:
    def __init__(self, chunk_size: int = settings.CHUNK_SIZE, chunk_overlap: int = settings.CHUNK_OVERLAP):
        # Approximate 1 token ~= 4 characters for bge-small tokenizer proxy
        self.char_chunk_size = chunk_size * 4
        self.char_chunk_overlap = chunk_overlap * 4
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.char_chunk_size,
            chunk_overlap=self.char_chunk_overlap,
            separators=["\n\n", "\n", " ", ""]
        )

    def split_raw_chunks(
        self,
        raw_chunks: List[DocumentChunkRaw],
        doc_id: str,
        filename: str,
        company: str,
        department: str,
        date_uploaded: str = None
    ) -> List[ProcessedChunk]:
        if not date_uploaded:
            date_uploaded = datetime.now(timezone.utc).isoformat()

        processed_chunks: List[ProcessedChunk] = []
        chunk_counter = 0

        for raw in raw_chunks:
            sub_texts = self.splitter.split_text(raw.text)
            for sub_text in sub_texts:
                if not sub_text.strip():
                    continue
                chunk_counter += 1
                metadata = {
                    "doc_id": doc_id,
                    "filename": filename,
                    "company": company,
                    "department": department,
                    "page_number": raw.page_number,
                    "section": raw.section,
                    "chunk_index": chunk_counter,
                    "date_uploaded": date_uploaded
                }
                processed_chunks.append(ProcessedChunk(text=sub_text.strip(), metadata=metadata))

        return processed_chunks
