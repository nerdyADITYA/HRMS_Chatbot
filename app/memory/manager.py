from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from langchain_core.messages import BaseMessage, SystemMessage, HumanMessage, AIMessage

from app.models.db_models import ChatMessage, ChatSession
from app.prompts.hrms_prompts import HRMS_SYSTEM_PROMPT


class ConversationMemoryManager:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_recent_messages_history(self, session_id: str, limit: int = 6) -> str:
        """Fetch last N messages formatted as text history."""
        stmt = (
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at.desc())
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        messages = list(result.scalars().all())
        messages.reverse()

        history_lines = []
        for msg in messages:
            role = "User" if msg.sender == "user" else "Assistant"
            history_lines.append(f"{role}: {msg.content}")

        return "\n".join(history_lines)

    async def build_langchain_messages(
        self,
        session_id: str,
        formatted_prompt: str,
        limit: int = 6
    ) -> List[BaseMessage]:
        """Build LangChain message list with SystemPrompt and sliding history."""
        messages: List[BaseMessage] = [SystemMessage(content=HRMS_SYSTEM_PROMPT)]

        if session_id:
            stmt = (
                select(ChatMessage)
                .where(ChatMessage.session_id == session_id)
                .order_by(ChatMessage.created_at.desc())
                .limit(limit)
            )
            result = await self.db.execute(stmt)
            db_msgs = list(result.scalars().all())
            db_msgs.reverse()

            for msg in db_msgs:
                if msg.sender == "user":
                    messages.append(HumanMessage(content=msg.content))
                else:
                    messages.append(AIMessage(content=msg.content))

        messages.append(HumanMessage(content=formatted_prompt))
        return messages

    async def save_message(
        self,
        session_id: str,
        sender: str,
        content: str,
        sources: list = None,
        latency_ms: float = None
    ) -> ChatMessage:
        """Save a message into SQLite/PostgreSQL database."""
        msg = ChatMessage(
            session_id=session_id,
            sender=sender,
            content=content,
            sources=[s.model_dump() for s in sources] if sources else None,
            latency_ms=latency_ms
        )
        self.db.add(msg)
        await self.db.commit()
        await self.db.refresh(msg)
        return msg
