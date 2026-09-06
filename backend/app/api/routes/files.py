"""File Upload, Document Inspection, Preview, and Artifact API Endpoints."""
import json
import logging
import os
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from agent.documents.factory import DocumentProcessorFactory
from backend.app.auth.middleware import get_current_user
from backend.app.core.config import get_settings
from backend.app.db.database import get_db
from backend.app.db.repositories.file_repo import CodeExecutionRepository, FileRepository
from backend.app.files.service import FileService
from backend.app.files.validation import FileValidationError
from backend.app.memory.factory import create_embedding_provider
from backend.app.memory.knowledge import KnowledgeIndexer
from backend.app.schemas.files import (
    FileListResponse,
    FileMetadataResponse,
    FilePreviewResponse,
    FileUploadResponse,
    GeneratedFileResponse,
)

logger = logging.getLogger("nova.api.files")
router = APIRouter(prefix="/files", tags=["Files & Documents"])


@router.post("/upload", response_model=FileUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_file(
    file: UploadFile = File(...),
    conversation_id: Optional[str] = Form(None),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Upload a document or dataset with validation and secure storage."""
    file_repo = FileRepository(db)
    file_service = FileService(repo=file_repo)

    try:
        content_bytes = await file.read()
        file_obj = await file_service.upload_file(
            file_bytes=content_bytes,
            filename=file.filename or "uploaded_file",
            declared_mime=file.content_type,
            conversation_id=conversation_id,
            user_id=current_user["user_id"],
        )

        # Asynchronously extract document metadata on upload
        try:
            extracted = DocumentProcessorFactory.extract_document(file_obj.storage_path, max_chars=5000)
            meta_dict = extracted.to_dict()["metadata"]
            if extracted.row_count:
                meta_dict["row_count"] = extracted.row_count
            if extracted.page_count:
                meta_dict["page_count"] = extracted.page_count
            if extracted.column_names:
                meta_dict["columns"] = extracted.column_names
            await file_repo.update_file_metadata(file_obj.id, meta_dict)
        except Exception as e:
            logger.warning(f"Error during post-upload metadata extraction: {str(e)}")

        # Index document for RAG knowledge retrieval
        try:
            settings = get_settings()
            embedder = create_embedding_provider(settings)
            knowledge_indexer = KnowledgeIndexer(
                session=db,
                embedder=embedder,
                chunk_size=settings.DOCUMENT_CHUNK_SIZE,
                chunk_overlap=settings.DOCUMENT_CHUNK_OVERLAP,
            )
            full_extracted = DocumentProcessorFactory.extract_document(
                file_obj.storage_path, max_chars=settings.MAX_DOCUMENT_CHARS
            )
            if full_extracted.content:
                chunk_count = await knowledge_indexer.index_file(
                    file_id=file_obj.id,
                    content=full_extracted.content,
                    filename=file_obj.original_filename,
                )
                await file_repo.update_file_metadata(
                    file_obj.id, {"chunk_count": chunk_count, "indexed": True}
                )
                logger.info(f"Knowledge-indexed {chunk_count} chunks for file {file_obj.original_filename}")
        except Exception as e:
            logger.warning(f"Knowledge indexing failed (non-fatal): {str(e)}")

        return FileUploadResponse(
            id=file_obj.id,
            filename=file_obj.original_filename,
            original_filename=file_obj.original_filename,
            mime_type=file_obj.mime_type,
            file_type=file_obj.file_type,
            size_bytes=file_obj.size_bytes,
            sha256=file_obj.sha256,
            status=file_obj.status,
            conversation_id=file_obj.conversation_id,
            created_at=file_obj.created_at,
        )

    except FileValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": e.code, "message": e.message},
        )
    except Exception as e:
        logger.error(f"File upload error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": "UPLOAD_FAILED", "message": str(e)},
        )


@router.get("", response_model=FileListResponse)
async def list_files(
    conversation_id: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List uploaded files."""
    file_repo = FileRepository(db)
    files = await file_repo.list_files(conversation_id=conversation_id, user_id=current_user["user_id"])
    stats = await file_repo.count_files_and_storage(user_id=current_user["user_id"])

    meta_list = []
    for f in files:
        meta_info = json.loads(f.meta_info) if f.meta_info else {}
        meta_list.append(
            FileMetadataResponse(
                id=f.id,
                original_filename=f.original_filename,
                mime_type=f.mime_type,
                file_type=f.file_type,
                size_bytes=f.size_bytes,
                sha256=f.sha256,
                status=f.status,
                meta_info=meta_info,
                conversation_id=f.conversation_id,
                created_at=f.created_at,
                updated_at=f.updated_at,
            )
        )

    return FileListResponse(
        files=meta_list,
        total_count=stats["total_count"],
        total_bytes=stats["total_bytes"],
    )


@router.get("/{file_id}", response_model=FileMetadataResponse)
async def get_file_info(file_id: str, current_user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Get metadata for a specific file."""
    file_repo = FileRepository(db)
    f = await file_repo.get_file_by_id(file_id, user_id=current_user["user_id"])
    if not f:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")

    meta_info = json.loads(f.meta_info) if f.meta_info else {}
    return FileMetadataResponse(
        id=f.id,
        original_filename=f.original_filename,
        mime_type=f.mime_type,
        file_type=f.file_type,
        size_bytes=f.size_bytes,
        sha256=f.sha256,
        status=f.status,
        meta_info=meta_info,
        conversation_id=f.conversation_id,
        created_at=f.created_at,
        updated_at=f.updated_at,
    )


@router.get("/{file_id}/preview", response_model=FilePreviewResponse)
async def preview_file(file_id: str, current_user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Generate structured preview of file contents."""
    file_repo = FileRepository(db)
    f = await file_repo.get_file_by_id(file_id, user_id=current_user["user_id"])
    if not f or not os.path.exists(f.storage_path):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found on storage")

    extracted = DocumentProcessorFactory.extract_document(f.storage_path, max_chars=10000)

    preview_type = "text"
    if f.file_type in ("csv", "tsv", "xlsx", "xls"):
        preview_type = "table"
    elif f.file_type == "json":
        preview_type = "json"
    elif f.file_type == "pdf":
        preview_type = "pdf"

    return FilePreviewResponse(
        id=f.id,
        filename=f.original_filename,
        file_type=f.file_type,
        preview_type=preview_type,
        data=extracted.content,
        total_rows=extracted.row_count,
        total_pages=extracted.page_count,
        columns=extracted.column_names,
    )


@router.get("/{file_id}/search")
async def search_file(
    file_id: str,
    query: str = Query(..., min_length=1),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Search within file chunks for keywords."""
    file_repo = FileRepository(db)
    f = await file_repo.get_file_by_id(file_id, user_id=current_user["user_id"])
    if not f or not os.path.exists(f.storage_path):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")

    extracted = DocumentProcessorFactory.extract_document(f.storage_path, max_chars=50000)
    results = extracted.search_chunks(query=query, max_results=10)

    return {
        "file_id": f.id,
        "filename": f.original_filename,
        "query": query,
        "results_count": len(results),
        "matches": results,
    }


@router.get("/{file_id}/download")
async def download_file(file_id: str, current_user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Download stored uploaded file."""
    file_repo = FileRepository(db)
    f = await file_repo.get_file_by_id(file_id, user_id=current_user["user_id"])
    if not f or not os.path.exists(f.storage_path):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")

    return FileResponse(
        path=f.storage_path,
        filename=f.original_filename,
        media_type=f.mime_type,
    )


@router.get("/generated/{generated_id}/download")
async def download_generated_artifact(generated_id: str, db: AsyncSession = Depends(get_db)):
    """Download an artifact generated during Python code execution (e.g. chart image, CSV)."""
    code_repo = CodeExecutionRepository(db)
    gen = await code_repo.get_generated_file_by_id(generated_id)
    if not gen or not os.path.exists(gen.storage_path):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Generated artifact not found")

    return FileResponse(
        path=gen.storage_path,
        filename=gen.filename,
        media_type=gen.mime_type,
    )


@router.delete("/{file_id}", status_code=status.HTTP_200_OK)
async def delete_file(file_id: str, current_user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Delete an uploaded file."""
    file_repo = FileRepository(db)
    file_service = FileService(repo=file_repo)
    success = await file_service.delete_file(file_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
    return {"success": True, "message": f"File {file_id} deleted successfully."}
