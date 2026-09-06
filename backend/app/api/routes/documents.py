"""Document Knowledge Management API Endpoints for RAG."""
import json
import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.auth.middleware import get_current_user
from backend.app.core.config import get_settings
from backend.app.db.database import get_db
from backend.app.db.models import DocumentChunkDB, DocumentEmbeddingDB, FileDB
from backend.app.db.repositories.document_chunk_repo import DocumentChunkRepository
from backend.app.db.repositories.file_repo import FileRepository
from backend.app.memory.factory import create_embedding_provider
from backend.app.memory.knowledge import KnowledgeIndexer, RetrievedChunk

logger = logging.getLogger("nova.api.documents")
router = APIRouter(prefix="/documents", tags=["Documents & RAG"])


class DocumentResponse(BaseModel):
    id: str
    filename: str
    file_type: Optional[str] = None
    size_bytes: Optional[int] = None
    chunk_count: int = 0
    status: str = "unknown"
    page_count: Optional[int] = None
    created_at: Optional[str] = None


class DocumentListResponse(BaseModel):
    documents: List[DocumentResponse]
    total_count: int


class DocumentQueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    file_ids: Optional[List[str]] = None
    top_k: int = Field(default=5, ge=1, le=10)


class DocumentChunkResult(BaseModel):
    chunk_id: str
    filename: str
    page_number: Optional[int] = None
    chunk_index: int
    content: str
    similarity_score: float
    citation: str


class DocumentQueryResponse(BaseModel):
    query: str
    total: int
    chunks: List[DocumentChunkResult]


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all indexed documents for the authenticated user."""
    file_repo = FileRepository(db)
    files = await file_repo.list_files(user_id=current_user["user_id"])

    documents = []
    for f in files:
        if f.status == "deleted":
            continue
        meta_info = json.loads(f.meta_info) if f.meta_info else {}
        documents.append(DocumentResponse(
            id=f.id,
            filename=f.original_filename,
            file_type=f.file_type,
            size_bytes=f.size_bytes,
            chunk_count=meta_info.get("chunk_count", 0),
            status="ready" if meta_info.get("indexed") else "processing",
            page_count=meta_info.get("page_count"),
            created_at=f.created_at.isoformat() if f.created_at else None,
        ))

    return DocumentListResponse(
        documents=documents,
        total_count=len(documents),
    )


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get details of a specific indexed document."""
    file_repo = FileRepository(db)
    f = await file_repo.get_file_by_id(document_id, user_id=current_user["user_id"])
    if not f or f.status == "deleted":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    meta_info = json.loads(f.meta_info) if f.meta_info else {}
    return DocumentResponse(
        id=f.id,
        filename=f.original_filename,
        file_type=f.file_type,
        size_bytes=f.size_bytes,
        chunk_count=meta_info.get("chunk_count", 0),
        status="ready" if meta_info.get("indexed") else "processing",
        page_count=meta_info.get("page_count"),
        created_at=f.created_at.isoformat() if f.created_at else None,
    )


@router.delete("/{document_id}", status_code=status.HTTP_200_OK)
async def delete_document(
    document_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete a document and all its chunks, embeddings, and stored file."""
    file_repo = FileRepository(db)
    f = await file_repo.get_file_by_id(document_id, user_id=current_user["user_id"])
    if not f or f.status == "deleted":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    # Delete chunks and embeddings
    chunk_repo = DocumentChunkRepository(db)
    try:
        await chunk_repo.delete_chunks_by_file(document_id)
    except Exception as e:
        logger.warning(f"Error deleting chunks for document {document_id}: {e}")

    # Delete physical file
    from backend.app.files.storage import StorageManager
    settings = get_settings()
    storage = StorageManager(base_storage_path=settings.STORAGE_PATH)
    try:
        storage.delete_file(f.stored_filename)
    except Exception as e:
        logger.warning(f"Error deleting physical file for document {document_id}: {e}")

    # Mark as deleted in DB
    await file_repo.mark_file_deleted(document_id)

    return {"success": True, "message": f"Document {document_id} deleted successfully."}


@router.post("/query", response_model=DocumentQueryResponse)
async def query_documents(
    request: DocumentQueryRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Query indexed documents using semantic search."""
    settings = get_settings()
    embedder = create_embedding_provider(settings)
    knowledge_indexer = KnowledgeIndexer(
        session=db,
        embedder=embedder,
        chunk_size=settings.DOCUMENT_CHUNK_SIZE,
        chunk_overlap=settings.DOCUMENT_CHUNK_OVERLAP,
    )

    chunks = await knowledge_indexer.search_knowledge(
        query=request.query,
        user_id=current_user["user_id"],
        file_ids=request.file_ids,
        top_k=request.top_k,
    )

    results = [
        DocumentChunkResult(
            chunk_id=chunk.chunk_id,
            filename=chunk.filename,
            page_number=chunk.page_number,
            chunk_index=chunk.chunk_index,
            content=chunk.content,
            similarity_score=chunk.similarity_score,
            citation=chunk.to_citation(),
        )
        for chunk in chunks
    ]

    return DocumentQueryResponse(
        query=request.query,
        total=len(results),
        chunks=results,
    )
