from fastapi import HTTPException, APIRouter
from fastapi import File, Form, UploadFile
from fastapi.responses import FileResponse

from starlette import status

from src.api.dependencies import DBSession
from src.core.config import settings
from src.domain.schemas import FileItem, FileUpdate
from src.services.file_service import FileService
from src.tasks.tasks import scan_file_for_threats


router = APIRouter()

@router.get("/files", response_model=list[FileItem])
async def list_files_view(db: DBSession):
    file_service = FileService(db)
    return await file_service.list_files()


@router.post("/files", response_model=FileItem, status_code=201)
async def create_file_view(
    db: DBSession,
    title: str = Form(...),
    file: UploadFile = File(...),
):
    file_service = FileService(db)
    file_item = await file_service.create_file(title=title, upload_file=file)
    scan_file_for_threats.delay(file_item.id)
    return file_item


@router.get("/files/{file_id}", response_model=FileItem)
async def get_file_view(file_id: str, db: DBSession):
    file_service = FileService(db)
    return await file_service.get_file(file_id)


@router.patch("/files/{file_id}", response_model=FileItem)
async def update_file_view(
    file_id: str,
    payload: FileUpdate,
    db: DBSession
):
    file_service = FileService(db)
    return await file_service.update_file(file_id=file_id, title=payload.title)


@router.get("/files/{file_id}/download")
async def download_file(file_id: str, db: DBSession):
    file_service = FileService(db)
    file_item = await file_service.get_file(file_id)
    stored_path = settings.STORAGE_DIR / file_item.stored_name
    if not stored_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored file not found")
    return FileResponse(
        path=stored_path,
        media_type=file_item.mime_type,
        filename=file_item.original_name,
    )


@router.delete("/files/{file_id}", status_code=204)
async def delete_file_view(file_id: str, db: DBSession):
    file_service = FileService(db)
    await file_service.delete_file(file_id)