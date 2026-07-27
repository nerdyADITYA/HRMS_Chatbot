from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.settings import settings
from app.database.session import init_db, AsyncSessionLocal
from app.models.db_models import User
from app.authentication.security import get_password_hash
from app.utils.logging_config import setup_logging, logger
from app.api import auth_router, doc_router, chat_router, admin_router

setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing Database schema...")
    await init_db()

    # Seed default admin user if database is empty
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User).where(User.email == "admin@hrms.com"))
        admin = result.scalars().first()
        if not admin:
            logger.info("Creating default admin account (admin@hrms.com)...")
            default_admin = User(
                email="admin@hrms.com",
                hashed_password=get_password_hash("admin123"),
                full_name="System Administrator",
                role="admin"
            )
            session.add(default_admin)
            await session.commit()

    # Pre-warm RAG components (load embedding model and initialize vector store)
    logger.info("Pre-warming RAG components (loading embedding model & vector store)...")
    try:
        from app.embeddings.bge_embedder import get_embedding_model
        from app.vector_store.chroma_store import ChromaVectorStore
        get_embedding_model()
        ChromaVectorStore()
        logger.info("RAG components pre-warmed successfully.")
    except Exception as e:
        logger.error(f"Error pre-warming RAG components: {e}")

    logger.info("Application startup complete.")
    yield
    logger.info("Application shutting down.")


app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API Routers
app.include_router(auth_router, prefix=settings.API_V1_STR)
app.include_router(doc_router, prefix=settings.API_V1_STR)
app.include_router(chat_router, prefix=settings.API_V1_STR)
app.include_router(admin_router, prefix=settings.API_V1_STR)


@app.get("/health", tags=["Health"])
async def health_check():
    return {
        "status": "healthy",
        "project": settings.PROJECT_NAME,
        "environment": settings.ENV,
        "llm_model": settings.MODEL,
        "vector_db": settings.VECTOR_DB
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
