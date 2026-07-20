import uuid
from typing import List
from pathlib import Path
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.config.settings import settings
from app.database.session import get_db
from app.models.db_models import User, DocumentMetadata
from app.models.schemas import DocumentUploadResponse, DocumentMetadataResponse
from app.authentication.security import get_current_user, require_admin_role
from app.document_loader.loaders import load_document_bytes
from app.chunking.splitter import IntelligentChunker
from app.vector_store.factory import get_vector_store
from app.utils.sanitizer import validate_uploaded_file
from app.utils.logging_config import logger

router = APIRouter(prefix="/documents", tags=["Documents Management"])


@router.post("/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    company: str = Form("Global"),
    department: str = Form("HR"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin_role)
):
    content_bytes = await file.read()
    filename, file_type = validate_uploaded_file(file, len(content_bytes))

    # Save raw file to uploads directory
    doc_id = str(uuid.uuid4())
    save_path = Path(settings.UPLOADS_DIR) / f"{doc_id}_{filename}"
    with open(save_path, "wb") as f:
        f.write(content_bytes)

    try:
        # Load and chunk document
        raw_chunks, total_pages = load_document_bytes(content_bytes, file_type)
        chunker = IntelligentChunker()
        processed_chunks = chunker.split_raw_chunks(
            raw_chunks=raw_chunks,
            doc_id=doc_id,
            filename=filename,
            company=company,
            department=department
        )

        # Vector Store Ingestion
        vector_store = get_vector_store()
        total_chunks = vector_store.add_chunks(processed_chunks)

        # Relational DB Metadata Entry
        doc_meta = DocumentMetadata(
            id=doc_id,
            filename=filename,
            file_path=str(save_path),
            file_size_bytes=len(content_bytes),
            file_type=file_type,
            company=company,
            department=department,
            total_pages=total_pages,
            total_chunks=total_chunks,
            uploaded_by_id=current_user.id
        )
        db.add(doc_meta)
        await db.commit()
        await db.refresh(doc_meta)

        logger.info(f"Ingested document '{filename}' with {total_chunks} chunks.")
        return DocumentUploadResponse(
            id=doc_meta.id,
            filename=doc_meta.filename,
            file_size_bytes=doc_meta.file_size_bytes,
            file_type=doc_meta.file_type,
            company=doc_meta.company,
            department=doc_meta.department,
            total_pages=doc_meta.total_pages,
            total_chunks=doc_meta.total_chunks,
            created_at=doc_meta.created_at
        )

    except Exception as e:
        logger.error(f"Error ingesting document {filename}: {e}")
        if save_path.exists():
            save_path.unlink()
        raise HTTPException(status_code=500, detail=f"Failed to ingest document: {str(e)}")


@router.get("/list", response_model=List[DocumentMetadataResponse])
async def list_documents(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(DocumentMetadata).order_by(DocumentMetadata.created_at.desc()))
    docs = result.scalars().all()
    return docs


@router.delete("/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    doc_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin_role)
):
    result = await db.execute(select(DocumentMetadata).where(DocumentMetadata.id == doc_id))
    doc_meta = result.scalars().first()
    if not doc_meta:
        raise HTTPException(status_code=404, detail="Document not found.")

    # Delete from vector store
    vector_store = get_vector_store()
    vector_store.delete_by_document_id(doc_id)

    # Delete raw file if exists
    path = Path(doc_meta.file_path)
    if path.exists():
        path.unlink()

    # Delete DB entry
    await db.delete(doc_meta)
    await db.commit()
    logger.info(f"Deleted document {doc_id} ({doc_meta.filename})")
    return None
