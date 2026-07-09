import mimetypes
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.config import settings
from src.domain.models import StoredFile
from src.repositories.file_repository import FileRepository


class FileService:
    def __init__(self, db_session: AsyncSession):
        self._db_session = db_session
        self._file_repository = FileRepository(db_session)

    async def create_file(self, title: str, upload_file: UploadFile) -> StoredFile:
        content = await upload_file.read()
        if not content:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File is empty")

        file_id = str(uuid4())
        suffix = Path(upload_file.filename or "").suffix
        stored_name = f"{file_id}{suffix}"
        stored_path = settings.STORAGE_DIR / stored_name
        stored_path.write_bytes(content)

        async with self._db_session.begin():
            file_item = StoredFile(
                id=file_id,
                title=title,
                original_name=upload_file.filename or stored_name,
                stored_name=stored_name,
                mime_type=upload_file.content_type or mimetypes.guess_type(stored_name)[0] or "application/octet-stream",
                size=len(content),
                processing_status="uploaded",
            )

            await self._file_repository.create_file(file_item)

        return file_item

    async def update_file(self, file_id: str, title: str) -> StoredFile:
        async with self._db_session.begin():
            return await self._file_repository.update_file_by_id(file_id, title)

    async def get_file(self, file_id: str) -> StoredFile:
        return await self._file_repository.get_file_by_id(file_id)

    async def get_file_path(self, file_id: str) -> tuple[StoredFile, Path]:
        file_item = await self.get_file(file_id)
        stored_path = settings.STORAGE_DIR / file_item.stored_name
        if not stored_path.exists():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored file not found")
        return file_item, stored_path

    async def list_files(self) -> list[StoredFile]:
        return await self._file_repository.get_list_all()

    async def delete_file(self, file_id: str) -> None:
        async with self._db_session.begin():
            file_item = await self._file_repository.get_file_by_id(file_id)
            stored_path = settings.STORAGE_DIR / file_item.stored_name
            if stored_path.exists():
                stored_path.unlink()
            await self._file_repository.delete_file_item(file_item)
