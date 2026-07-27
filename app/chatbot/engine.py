import time
from typing import AsyncGenerator, Tuple, List
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.llm.ollama_client import LocalLLMClient
from app.rag.retriever import HRMSRetriever
from app.memory.manager import ConversationMemoryManager
from app.prompts.hrms_prompts import build_rag_prompt
from app.models.schemas import SourceCitation, ChatMessageResponse
from app.utils.sanitizer import sanitize_input_text, check_prompt_injection
from app.utils.logging_config import logger


class ChatEngine:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.llm_client = LocalLLMClient()
        self.retriever = HRMSRetriever()
        self.memory_manager = ConversationMemoryManager(db)

    async def answer_question(
        self,
        session_id: str,
        question: str,
        company: str = None,
        department: str = None
    ) -> ChatMessageResponse:
        """Standard non-streaming question answering."""
        clean_q = sanitize_input_text(question)
        if check_prompt_injection(clean_q):
            raise HTTPException(status_code=400, detail="Potential security threat detected in prompt.")

        start_time = time.time()

        # 1. Save user message
        await self.memory_manager.save_message(session_id=session_id, sender="user", content=clean_q)

        # 2. Retrieve context
        retrieved_context, citations = self.retriever.retrieve(query=clean_q, company=company, department=department)

        # 3. History & Prompt
        history_text = await self.memory_manager.get_recent_messages_history(session_id=session_id)
        formatted_prompt = build_rag_prompt(retrieved_context, history_text, clean_q)
        langchain_messages = await self.memory_manager.build_langchain_messages(session_id, formatted_prompt)

        # 4. Generate LLM response
        answer = await self.llm_client.generate_response(langchain_messages)
        latency = round((time.time() - start_time) * 1000, 2)

        # 5. Save assistant message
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
            yield {"type": "chunk", "content": "[Error: Potential prompt injection security violation.]"}
            return

        start_time = time.time()
        await self.memory_manager.save_message(session_id=session_id, sender="user", content=clean_q)

        retrieved_context, citations = self.retriever.retrieve(query=clean_q, company=company, department=department)
        yield {"type": "sources", "sources": [c.model_dump() for c in citations]}

        history_text = await self.memory_manager.get_recent_messages_history(session_id=session_id)
        formatted_prompt = build_rag_prompt(retrieved_context, history_text, clean_q)
        langchain_messages = await self.memory_manager.build_langchain_messages(session_id, formatted_prompt)

        full_response_chunks = []
        async for chunk in self.llm_client.stream_response(langchain_messages):
            full_response_chunks.append(chunk)
            yield {"type": "chunk", "content": chunk}

        complete_answer = "".join(full_response_chunks)
        latency = round((time.time() - start_time) * 1000, 2)

        await self.memory_manager.save_message(
            session_id=session_id,
            sender="assistant",
            content=complete_answer,
            sources=citations,
            latency_ms=latency
        )
