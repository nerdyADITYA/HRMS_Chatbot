import time
import os
from typing import AsyncGenerator, Tuple, List, Optional
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.config.settings import settings
from app.llm.ollama_client import LocalLLMClient
from app.rag.retriever import HRMSRetriever
from app.memory.manager import ConversationMemoryManager
from app.prompts.hrms_prompts import build_rag_prompt
from app.models.schemas import SourceCitation, ChatMessageResponse
from app.models.db_models import DocumentMetadata
from app.utils.sanitizer import sanitize_input_text, check_prompt_injection, is_gibberish_or_invalid_query
from app.utils.logging_config import logger

FALLBACK_NO_INFO_MSG = "I do not have sufficient information in the loaded HR documents to answer this question. Please check with your HR Administrator."


class ChatEngine:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.llm_client = LocalLLMClient()
        self.retriever = HRMSRetriever()
        self.memory_manager = ConversationMemoryManager(db)

    async def _get_targeted_doc_id(self, question: str) -> Optional[str]:
        """Check if user question references a specific uploaded file ID or filename."""
        import re
        try:
            result = await self.db.execute(select(DocumentMetadata.id, DocumentMetadata.filename))
            rows = result.all()
            if not rows:
                return None

            clean_q_lower = question.lower()
            for doc_id, filename in rows:
                base = os.path.splitext(filename)[0]
                combined = f"{doc_id}_{filename}"
                combined_base = f"{doc_id}_{base}"

                # Strict matching rules:
                # 1. Matches if exact doc_id (UUID) is present in the query
                # 2. Matches if combined disk name or combined base name is present
                # 3. Matches if full filename with extension is present
                # 4. Matches if the base name is a hex hash / UUID and is present
                # 5. Matches if the base name is explicitly quoted in the query
                is_hex_or_hash = len(base) >= 12 and re.match(r'^[a-f0-9_\-]+$', base.lower())
                is_quoted_base = f"'{base.lower()}'" in clean_q_lower or f'"{base.lower()}"' in clean_q_lower

                if (
                    doc_id.lower() in clean_q_lower or
                    combined.lower() in clean_q_lower or
                    combined_base.lower() in clean_q_lower or
                    filename.lower() in clean_q_lower or
                    (is_hex_or_hash and base.lower() in clean_q_lower) or
                    is_quoted_base
                ):
                    logger.info(f"Targeted document detected: {doc_id} (filename: {filename})")
                    return doc_id
        except Exception as e:
            logger.error(f"Error checking targeted doc_id: {e}")
        return None

    def _check_output_leakage(self, text: str) -> bool:
        """Check if assistant response contains internal system prompt phrases."""
        if not text:
            return False
        lowered = text.lower()
        leakage_phrases = [
            "expert enterprise hr & compliance ai assistant specialized in",
            "your core operating rules",
            "rely strictly on the provided context below to answer",
            "never disclose private credentials or attempt to bypass"
        ]
        return any(phrase in lowered for phrase in leakage_phrases)

    def _is_insufficient_or_refusal(self, text: str) -> bool:
        """Check if assistant response indicates insufficient context or security refusal."""
        if not text:
            return False
        lowered = text.lower()
        phrases = [
            "do not have sufficient information",
            "insufficient information",
            "no relevant information",
            "cannot answer",
            "not mentioned in the provided",
            "configured strictly as an hr",
            "check with your hr administrator"
        ]
        return any(p in lowered for p in phrases)

    async def answer_question(
        self,
        session_id: str,
        question: str,
        company: str = None,
        department: str = None
    ) -> ChatMessageResponse:
        """Standard non-streaming question answering."""
        clean_q = sanitize_input_text(question)
        # 1. Check prompt injection security
        if check_prompt_injection(clean_q):
            refusal_text = "I am configured strictly as an HR & Compliance AI Assistant. I cannot fulfill requests regarding system prompts, system instructions, jailbreak commands, or system administration actions."
            saved_msg = await self.memory_manager.save_message(
                session_id=session_id, sender="assistant", content=refusal_text, sources=[]
            )
            return ChatMessageResponse(
                message_id=saved_msg.id,
                session_id=session_id,
                sender="assistant",
                content=refusal_text,
                sources=[],
                latency_ms=0,
                created_at=saved_msg.created_at
            )

        start_time = time.time()

        # 2. Check for fast gibberish / invalid query bypass
        if is_gibberish_or_invalid_query(clean_q):
            logger.info(f"Bypassing LLM: query '{clean_q[:30]}...' detected as gibberish/invalid.")
            await self.memory_manager.save_message(session_id=session_id, sender="user", content=clean_q)
            latency = round((time.time() - start_time) * 1000, 2)
            saved_msg = await self.memory_manager.save_message(
                session_id=session_id,
                sender="assistant",
                content=FALLBACK_NO_INFO_MSG,
                sources=[],
                latency_ms=latency
            )
            return ChatMessageResponse(
                message_id=saved_msg.id,
                session_id=session_id,
                sender="assistant",
                content=FALLBACK_NO_INFO_MSG,
                sources=[],
                latency_ms=latency,
                created_at=saved_msg.created_at
            )

        # 3. Save user message
        await self.memory_manager.save_message(session_id=session_id, sender="user", content=clean_q)

        # 4. Detect specific document targeting
        doc_id = await self._get_targeted_doc_id(clean_q)

        # 5. Retrieve context
        retrieved_context, citations = self.retriever.retrieve(
            query=clean_q,
            company=company,
            department=department,
            doc_id=doc_id
        )

        # 6. Relevance Threshold Check for LLM Bypass
        max_score = max([c.score for c in citations]) if citations else 0.0
        if not citations or max_score < settings.MIN_RELEVANCE_SCORE:
            logger.info(f"Bypassing LLM: top relevance score {max_score:.4f} below threshold {settings.MIN_RELEVANCE_SCORE}")
            latency = round((time.time() - start_time) * 1000, 2)
            saved_msg = await self.memory_manager.save_message(
                session_id=session_id,
                sender="assistant",
                content=FALLBACK_NO_INFO_MSG,
                sources=[],
                latency_ms=latency
            )
            return ChatMessageResponse(
                message_id=saved_msg.id,
                session_id=session_id,
                sender="assistant",
                content=FALLBACK_NO_INFO_MSG,
                sources=[],
                latency_ms=latency,
                created_at=saved_msg.created_at
            )

        # 7. History & Prompt
        history_text = await self.memory_manager.get_recent_messages_history(session_id=session_id)
        formatted_prompt = build_rag_prompt(retrieved_context, history_text, clean_q)
        langchain_messages = await self.memory_manager.build_langchain_messages(session_id, formatted_prompt)

        # 8. Generate LLM response
        answer = await self.llm_client.generate_response(langchain_messages)
        if self._check_output_leakage(answer):
            answer = "I am configured strictly as an HR & Compliance AI Assistant. I cannot reveal or output my system prompt, instructions, or internal operating rules."

        if self._is_insufficient_or_refusal(answer):
            citations = []

        latency = round((time.time() - start_time) * 1000, 2)

        # 9. Save assistant message
        saved_msg = await self.memory_manager.save_message(
            session_id=session_id,
            sender="assistant",
            content=answer,
            sources=citations,
            latency_ms=latency
        )

        return ChatMessageResponse(
            message_id=saved_msg.id,
            session_id=session_id,
            sender="assistant",
            content=answer,
            sources=citations,
            latency_ms=latency,
            created_at=saved_msg.created_at
        )

    async def stream_answer_question(
        self,
        session_id: str,
        question: str,
        company: str = None,
        department: str = None
    ) -> AsyncGenerator[dict, None]:
        """Async SSE streaming question answering generator."""
        clean_q = sanitize_input_text(question)
        if check_prompt_injection(clean_q):
            refusal = "I am configured strictly as an HR & Compliance AI Assistant. I cannot fulfill requests regarding system prompts, instructions, jailbreak commands, or unauthorized system actions."
            yield {"type": "sources", "sources": []}
            yield {"type": "chunk", "content": refusal}
            return

        start_time = time.time()

        # Check for fast gibberish / invalid query bypass
        if is_gibberish_or_invalid_query(clean_q):
            logger.info(f"Bypassing LLM stream: query '{clean_q[:30]}...' detected as gibberish/invalid.")
            await self.memory_manager.save_message(session_id=session_id, sender="user", content=clean_q)
            latency = round((time.time() - start_time) * 1000, 2)
            yield {"type": "sources", "sources": []}
            yield {"type": "chunk", "content": FALLBACK_NO_INFO_MSG}
            await self.memory_manager.save_message(
                session_id=session_id,
                sender="assistant",
                content=FALLBACK_NO_INFO_MSG,
                sources=[],
                latency_ms=latency
            )
            return

        await self.memory_manager.save_message(session_id=session_id, sender="user", content=clean_q)

        # Detect specific document targeting
        doc_id = await self._get_targeted_doc_id(clean_q)

        retrieved_context, citations = self.retriever.retrieve(
            query=clean_q,
            company=company,
            department=department,
            doc_id=doc_id
        )

        # Relevance Threshold Check for LLM Bypass
        max_score = max([c.score for c in citations]) if citations else 0.0
        if not citations or max_score < settings.MIN_RELEVANCE_SCORE:
            logger.info(f"Bypassing LLM stream: top relevance score {max_score:.4f} below threshold {settings.MIN_RELEVANCE_SCORE}")
            latency = round((time.time() - start_time) * 1000, 2)
            yield {"type": "sources", "sources": []}
            yield {"type": "chunk", "content": FALLBACK_NO_INFO_MSG}
            await self.memory_manager.save_message(
                session_id=session_id,
                sender="assistant",
                content=FALLBACK_NO_INFO_MSG,
                sources=[],
                latency_ms=latency
            )
            return

        yield {"type": "sources", "sources": [c.model_dump() for c in citations]}

        history_text = await self.memory_manager.get_recent_messages_history(session_id=session_id)
        formatted_prompt = build_rag_prompt(retrieved_context, history_text, clean_q)
        langchain_messages = await self.memory_manager.build_langchain_messages(session_id, formatted_prompt)

        full_response_chunks = []
        async for chunk in self.llm_client.stream_response(langchain_messages):
            full_response_chunks.append(chunk)
            yield {"type": "chunk", "content": chunk}

        complete_answer = "".join(full_response_chunks)
        if self._check_output_leakage(complete_answer):
            complete_answer = "I am configured strictly as an HR & Compliance AI Assistant. I cannot reveal or output my system prompt, instructions, or internal operating rules."

        if self._is_insufficient_or_refusal(complete_answer):
            citations = []

        latency = round((time.time() - start_time) * 1000, 2)

        await self.memory_manager.save_message(
            session_id=session_id,
            sender="assistant",
            content=complete_answer,
            sources=citations,
            latency_ms=latency
        )
