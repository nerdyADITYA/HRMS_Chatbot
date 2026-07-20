from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.config.settings import settings
from app.database.session import get_db
from app.models.db_models import User, DocumentMetadata, ChatSession, ChatMessage
from app.models.schemas import SystemStatsResponse, UserResponse
from app.authentication.security import require_admin_role
from app.vector_store.factory import get_vector_store

router = APIRouter(prefix="/admin", tags=["Admin & System Monitoring"])


@router.get("/stats", response_model=SystemStatsResponse)
async def get_system_stats(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(require_admin_role)
):
    total_users = (await db.execute(select(func.count(User.id)))).scalar() or 0
    total_documents = (await db.execute(select(func.count(DocumentMetadata.id)))).scalar() or 0
    total_chunks_db = (await db.execute(select(func.sum(DocumentMetadata.total_chunks)))).scalar() or 0
    total_sessions = (await db.execute(select(func.count(ChatSession.id)))).scalar() or 0
    total_messages = (await db.execute(select(func.count(ChatMessage.id)))).scalar() or 0

    vector_store = get_vector_store()
    vector_chunks = vector_store.get_total_chunks()

    return SystemStatsResponse(
        total_users=total_users,
        total_documents=total_documents,
        total_chunks=max(total_chunks_db, vector_chunks),
        total_chat_sessions=total_sessions,
        total_messages=total_messages,
        vector_store_type=settings.VECTOR_DB,
        llm_model=settings.MODEL
    )


@router.get("/users", response_model=List[UserResponse])
async def list_users(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(require_admin_role)
):
    result = await db.execute(select(User).order_by(User.created_at.desc()))
    return result.scalars().all()
