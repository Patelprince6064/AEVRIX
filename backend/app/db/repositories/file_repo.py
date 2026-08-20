"""Database Repository for Files, Code Executions, and Generated Artifacts."""
import json
import logging
from typing import Any, Dict, List, Optional
from sqlalchemy import delete, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import CodeExecutionDB, FileDB, GeneratedFileDB, utc_now

logger = logging.getLogger("nova.db.file_repo")


class FileRepository:
    """Async repository for managing uploaded files in the database."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_file(
        self,
        original_filename: str,
        stored_filename: str,
        mime_type: str,
        file_type: str,
        size_bytes: int,
        sha256: str,
        storage_path: str,
        user_id: str = "default_user",
        project_id: str = "default_project",
        conversation_id: Optional[str] = None,
        meta_info: Optional[Dict[str, Any]] = None,
    ) -> FileDB:
        """Persist new file record."""
        meta_str = json.dumps(meta_info) if meta_info else "{}"
        file_obj = FileDB(
            user_id=user_id,
            project_id=project_id,
            conversation_id=conversation_id,
            original_filename=original_filename,
            stored_filename=stored_filename,
            mime_type=mime_type,
            file_type=file_type,
            size_bytes=size_bytes,
            sha256=sha256,
            storage_path=storage_path,
            status="ready",
            meta_info=meta_str,
            created_at=utc_now(),
            updated_at=utc_now(),
        )
        self.session.add(file_obj)
        await self.session.commit()
        await self.session.refresh(file_obj)
        return file_obj

    async def get_file_by_id(self, file_id: str) -> Optional[FileDB]:
        """Fetch file by primary key."""
        stmt = select(FileDB).where(FileDB.id == file_id, FileDB.status != "deleted")
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_file_by_sha256(self, sha256: str, user_id: str = "default_user") -> Optional[FileDB]:
        """Look up existing file by content hash."""
        stmt = select(FileDB).where(
            FileDB.sha256 == sha256,
            FileDB.user_id == user_id,
            FileDB.status != "deleted",
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_files(
        self,
        conversation_id: Optional[str] = None,
        user_id: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[FileDB]:
        """List active files with optional conversation filter."""
        stmt = select(FileDB).where(FileDB.status != "deleted")
        if conversation_id:
            stmt = stmt.where(FileDB.conversation_id == conversation_id)
        if user_id:
            stmt = stmt.where(FileDB.user_id == user_id)

        stmt = stmt.order_by(desc(FileDB.created_at)).offset(offset).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def count_files_and_storage(self, user_id: Optional[str] = None) -> Dict[str, int]:
        """Calculate total files count and total storage consumed in bytes."""
        stmt = select(func.count(FileDB.id), func.coalesce(func.sum(FileDB.size_bytes), 0)).where(
            FileDB.status != "deleted"
        )
        if user_id:
            stmt = stmt.where(FileDB.user_id == user_id)
        result = await self.session.execute(stmt)
        count, total_bytes = result.one()
        return {"total_count": count, "total_bytes": total_bytes}

    async def update_file_metadata(self, file_id: str, meta_info: Dict[str, Any]) -> Optional[FileDB]:
        """Update parsed metadata for file."""
        file_obj = await self.get_file_by_id(file_id)
        if file_obj:
            existing_meta = json.loads(file_obj.meta_info) if file_obj.meta_info else {}
            existing_meta.update(meta_info)
            file_obj.meta_info = json.dumps(existing_meta)
            file_obj.updated_at = utc_now()
            await self.session.commit()
            await self.session.refresh(file_obj)
        return file_obj

    async def mark_file_deleted(self, file_id: str) -> bool:
        """Soft delete file record."""
        file_obj = await self.get_file_by_id(file_id)
        if not file_obj:
            return False
        file_obj.status = "deleted"
        file_obj.updated_at = utc_now()
        await self.session.commit()
        return True


class CodeExecutionRepository:
    """Async repository for code execution logs and generated artifacts."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_execution(
        self,
        code: str,
        code_hash: str,
        status: str,
        exit_code: int,
        stdout: str,
        stderr: str,
        duration_ms: float,
        agent_task_id: Optional[str] = None,
    ) -> CodeExecutionDB:
        exec_obj = CodeExecutionDB(
            agent_task_id=agent_task_id,
            status=status,
            code_hash=code_hash,
            code=code,
            exit_code=exit_code,
            stdout=stdout[:50000] if stdout else "",
            stderr=stderr[:20000] if stderr else "",
            duration_ms=duration_ms,
            created_at=utc_now(),
        )
        self.session.add(exec_obj)
        await self.session.commit()
        await self.session.refresh(exec_obj)
        return exec_obj

    async def create_generated_file(
        self,
        filename: str,
        mime_type: str,
        size_bytes: int,
        storage_path: str,
        source_execution_id: Optional[str] = None,
        agent_task_id: Optional[str] = None,
    ) -> GeneratedFileDB:
        gen_file = GeneratedFileDB(
            agent_task_id=agent_task_id,
            source_execution_id=source_execution_id,
            filename=filename,
            mime_type=mime_type,
            size_bytes=size_bytes,
            storage_path=storage_path,
            created_at=utc_now(),
        )
        self.session.add(gen_file)
        await self.session.commit()
        await self.session.refresh(gen_file)
        return gen_file

    async def get_generated_file_by_id(self, file_id: str) -> Optional[GeneratedFileDB]:
        stmt = select(GeneratedFileDB).where(GeneratedFileDB.id == file_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
