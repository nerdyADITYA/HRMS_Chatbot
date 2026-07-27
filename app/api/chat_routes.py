import json
from typing import List
# pyrefly: ignore [missing-import]
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database.session import get_db
from app.models.db_models import User, ChatSession, ChatMessage
from app.models.schemas import (
    ChatMessageRequest, ChatMessageResponse, ChatSessionCreate, ChatSessionResponse
)
from app.authentication.security import get_current_user
from app.chatbot.engine import ChatEngine
from app.utils.logging_config import logger

router = APIRouter(prefix="/chat", tags=["Chat & Conversations"])


@router.post("/sessions", response_model=ChatSessionResponse, status_code=status.HTTP_201_CREATED)
async def create_chat_session(
    session_in: ChatSessionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    session = ChatSession(
        user_id=current_user.id,
        title=session_in.title or "New HR Query"
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return session


@router.get("/sessions", response_model=List[ChatSessionResponse])
async def list_user_sessions(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(
        select(ChatSession)
        .where(ChatSession.user_id == current_user.id)
        .order_by(ChatSession.updated_at.desc())
    )
    return result.scalars().all()


@router.post("/message", response_model=ChatMessageResponse)
async def send_chat_message(
    req: ChatMessageRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Ensure or create session
    session_id = req.session_id
    if not session_id:
        new_session = ChatSession(user_id=current_user.id, title=req.question[:30])
        db.add(new_session)
        await db.commit()
        await db.refresh(new_session)
        session_id = new_session.id

    engine = ChatEngine(db)
    response = await engine.answer_question(
        session_id=session_id,
        question=req.question,
        company=req.company,
        department=req.department
    )
    return response


@router.post("/stream")
async def stream_chat_message(
    req: ChatMessageRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    session_id = req.session_id
    if not session_id:
        new_session = ChatSession(user_id=current_user.id, title=req.question[:30])
        db.add(new_session)
        await db.commit()
        await db.refresh(new_session)
        session_id = new_session.id

    engine = ChatEngine(db)

    async def sse_generator():
        yield f'data: {json.dumps({"type": "init", "session_id": session_id})}\n\n'
        async for item in engine.stream_answer_question(
            session_id=session_id,
            question=req.question,
            company=req.company,
            department=req.department
        ):
            yield f"data: {json.dumps(item)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(sse_generator(), media_type="text/event-stream")
