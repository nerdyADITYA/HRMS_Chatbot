from typing import List, Dict, Any, Tuple
from app.config.settings import settings
from app.vector_store.factory import get_vector_store
from app.models.schemas import SourceCitation
from app.utils.logging_config import logger


class HRMSRetriever:
    def __init__(self, top_k: int = settings.TOP_K):
        self.top_k = top_k
        self.vector_store = get_vector_store()

    def retrieve(
        self,
        query: str,
        company: str = None,
        department: str = None,
        k: int = None,
        doc_id: str = None
    ) -> Tuple[str, List[SourceCitation]]:
        """Retrieve relevant context chunks and source citations for prompt construction."""
        limit = k if k is not None else self.top_k
        
        metadata_filter = {}
        if company:
            metadata_filter["company"] = company
        if department:
            metadata_filter["department"] = department
        if doc_id:
            metadata_filter["doc_id"] = doc_id

        results = self.vector_store.similarity_search(query=query, k=limit, metadata_filter=metadata_filter)

        context_blocks = []
        citations: List[SourceCitation] = []

        for idx, (chunk_text, meta, score) in enumerate(results):
            orig_filename = meta.get("filename", "HR Document")
            doc_id_meta = meta.get("doc_id")
            if doc_id_meta and not orig_filename.startswith(doc_id_meta):
                doc_name = f"{doc_id_meta}_{orig_filename}"
            else:
                doc_name = orig_filename
            comp = meta.get("company", "Global")
            dept = meta.get("department", "HR")
            page = meta.get("page_number")
            section = meta.get("section", "General")

            context_blocks.append(
                f"[Source #{idx+1} | Doc: {doc_name} | Page: {page} | Section: {section}]\n{chunk_text}"
            )

            citations.append(
                SourceCitation(
                    document_name=doc_name,
                    company=comp,
                    department=dept,
                    page_number=page,
                    section=section,
                    snippet=chunk_text[:200] + "...",
                    score=round(score, 4)
                )
            )

        combined_context = "\n\n".join(context_blocks)
        return combined_context, citations
