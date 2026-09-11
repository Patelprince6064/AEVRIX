"""API routes for Phase 19 Artifact Generation System."""
import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.security import HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.auth.middleware import get_current_user
from backend.app.auth.jwt import decode_access_token
from backend.app.auth.models import User
from backend.app.db.database import get_db
from backend.app.services.artifact_service import ArtifactService
from backend.app.schemas.artifacts import (
    ArtifactGenerateRequest,
    ArtifactResponse,
    ArtifactListResponse,
    ArtifactValidationResponse,
    ArtifactVerificationResponse,
    ArtifactGenerateResponse,
    TemplateResponse,
)
from backend.app.artifacts.templates import list_templates
from backend.app.artifacts.security import ArtifactSecurity

router = APIRouter(prefix="/artifacts", tags=["Artifacts"])


@router.post("/generate", response_model=ArtifactGenerateResponse)
async def generate_artifact(
    body: ArtifactGenerateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Generate a new document artifact."""
    try:
        service = ArtifactService(db)
        user_id = current_user["user_id"]

        request_data = body.model_dump()
        result = await service.generate_artifact(user_id, request_data)

        if result.get("error") and not result.get("metadata"):
            raise HTTPException(status_code=400, detail=result["error"])

        metadata = result["metadata"]

        # Idempotent hit: artifact already exists
        if result.get("idempotent"):
            from backend.app.db.models import ArtifactDB
            query = select(ArtifactDB).where(ArtifactDB.id == metadata.id)
            db_result = await db.execute(query)
            existing_db = db_result.scalar_one_or_none()
            if existing_db:
                return ArtifactGenerateResponse(
                    artifact=ArtifactResponse(**service._row_to_response(existing_db)),
                    validation=ArtifactValidationResponse(**result.get("validation", {})),
                    verification=ArtifactVerificationResponse(**result.get("verification", {})),
                    message="Artifact reused (idempotent)",
                )

        # Store to DB
        from backend.app.db.models import ArtifactDB
        artifact_db = ArtifactDB(
            id=metadata.id,
            user_id=metadata.user_id,
            filename=metadata.filename,
            format=metadata.format.value,
            mime_type=metadata.mime_type,
            size_bytes=metadata.size_bytes,
            status=metadata.status.value,
            title=metadata.title,
            description=metadata.description or "",
            source=metadata.source or "manual",
            sources_json=json.dumps(metadata.sources or []),
            checksum=metadata.checksum or "",
            page_count=metadata.page_count,
            sheet_count=metadata.sheet_count,
            slide_count=metadata.slide_count,
            metadata_json=json.dumps(metadata.metadata_json or {}),
            expires_at=metadata.expires_at,
        )
        db.add(artifact_db)
        await db.flush()
        await db.refresh(artifact_db)

        validation = result.get("validation")
        verification = result.get("verification")

        return ArtifactGenerateResponse(
            artifact=ArtifactResponse(**service._row_to_response(artifact_db)),
            validation=ArtifactValidationResponse(**validation) if validation else None,
            verification=ArtifactVerificationResponse(**verification) if verification else None,
            message="Artifact generated successfully" if metadata.status.value == "ready" else result.get("error", "Generation failed"),
        )
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        from backend.app.core.logging import logger
        logger.error("generate_artifact failed: %s\n%s", e, traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Failed to generate artifact: {e}")


@router.get("", response_model=ArtifactListResponse)
async def list_artifacts(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """List all artifacts for the current user."""
    service = ArtifactService(db)
    result = await service.list_artifacts(current_user["user_id"], limit, offset)
    return ArtifactListResponse(**result)


@router.get("/templates", response_model=list[TemplateResponse])
async def get_templates():
    """List available document templates."""
    templates = list_templates()
    return [
        TemplateResponse(
            id=t.id,
            name=t.name,
            description=t.description,
            format=t.format,
            sections=t.sections,
            default_options=t.default_options,
        )
        for t in templates
    ]


@router.get("/{artifact_id}", response_model=ArtifactResponse)
async def get_artifact(
    artifact_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get a specific artifact."""
    service = ArtifactService(db)
    result = await service.get_artifact(current_user["user_id"], artifact_id)
    if not result:
        raise HTTPException(status_code=404, detail="Artifact not found")
    return ArtifactResponse(**result)


@router.get("/{artifact_id}/download")
async def download_artifact(
    artifact_id: str,
    request: Request,
    token: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """Download an artifact file.

    Auth: Authorization header (standard API) or ?token= query param (browser <a> downloads).
    """
    from backend.app.core.config import get_settings
    from backend.app.auth.middleware import get_current_user
    settings = get_settings()

    current_user = None

    # 1. Try Authorization header
    try:
        credentials = await HTTPBearer(auto_error=False).__call__(request)
        if credentials and credentials.credentials:
            current_user = await get_current_user(credentials=credentials, db=db)
    except Exception:
        pass

    # 2. Try ?token= query param (for browser <a href> downloads)
    if not current_user and token:
        payload = decode_access_token(token)
        if payload:
            user_id = payload.get("sub")
            if user_id:
                result = await db.execute(
                    select(User).where(User.id == user_id, User.is_active == True)
                )
                user = result.scalar_one_or_none()
                if user:
                    current_user = {
                        "user_id": user.id,
                        "email": user.email,
                        "username": user.username,
                        "role": payload.get("role", "user"),
                        "token_jti": payload.get("jti"),
                    }

    # 3. Dev mode fallback
    if not current_user and settings.APP_ENV == "development":
        try:
            current_user = await get_current_user(credentials=None, db=db)
        except Exception:
            pass

    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    service = ArtifactService(db)
    path = await service.get_artifact_path(current_user["user_id"], artifact_id)
    if not path:
        raise HTTPException(status_code=404, detail="Artifact not found or not ready")

    artifact = await service.get_artifact(current_user["user_id"], artifact_id)
    if not artifact:
        raise HTTPException(status_code=404, detail="Artifact metadata not found")

    return FileResponse(
        path=path,
        filename=artifact["filename"],
        media_type=artifact["mime_type"],
    )


@router.delete("/{artifact_id}")
async def delete_artifact(
    artifact_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Delete an artifact."""
    service = ArtifactService(db)
    deleted = await service.delete_artifact(current_user["user_id"], artifact_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Artifact not found")
    return {"message": "Artifact deleted successfully"}


@router.post("/{artifact_id}/validate", response_model=ArtifactValidationResponse)
async def validate_artifact(
    artifact_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Validate an existing artifact."""
    service = ArtifactService(db)
    result = await service.validate_artifact(current_user["user_id"], artifact_id)
    if not result:
        raise HTTPException(status_code=404, detail="Artifact not found")
    return ArtifactValidationResponse(**result)


@router.post("/generate-stream")
async def generate_artifact_stream(
    body: ArtifactGenerateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Generate an artifact with SSE streaming progress."""
    service = ArtifactService(db)
    user_id = current_user["user_id"]
    request_data = body.model_dump()

    async def event_generator():
        async for event in service.stream_generation_events(user_id, request_data):
            yield event

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
