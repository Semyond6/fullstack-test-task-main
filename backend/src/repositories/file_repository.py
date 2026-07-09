from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from src.domain.models import StoredFile

class FileRepository:
    def __init__(self, db_session: AsyncSession) -> None:
        self._db_session = db_session

    async def create_file(self, file_item: StoredFile) -> StoredFile:
        self._db_session.add(file_item)
        await self._db_session.flush()
        return file_item

    async def update_file_by_id(self, file_id: str, title: str) -> StoredFile:
        db_item = await self.get_file_by_id(file_id)
        db_item.title = title

        await self._db_session.flush()
        await self._db_session.refresh(db_item)

        return db_item

    async def get_file_by_id(self, file_id: str) -> StoredFile:
        db_item = await self._db_session.get(StoredFile, file_id)

        if not db_item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
        return db_item

    async def get_list_all(self) -> list[StoredFile]:
        result_list = await self._db_session.execute(
            select(StoredFile).order_by(StoredFile.created_at.desc())
        )
        return list(result_list.scalars().all())

    async def delete_file_item(self, file_item: StoredFile) -> None:
        await self._db_session.delete(file_item)
        await self._db_session.flush()