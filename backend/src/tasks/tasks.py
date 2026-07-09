import asyncio
from pathlib import Path
from celery import Celery

from src.core.config import settings
from src.core.database import db as db_instance
from src.domain.models import Alert
from src.repositories.alert_repository import AlertRepository
from src.repositories.file_repository import FileRepository


celery_app = Celery("file_tasks", broker=settings.REDIS_URL, backend=settings.REDIS_URL)


def run_async(coro):
    try:
        loop = asyncio.get_event_loop()
        if loop.is_closed():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

    return loop.run_until_complete(coro)


async def _scan_file_for_threats(file_id: str) -> None:
    async with db_instance.get_manager_session() as session:
        file_repo = FileRepository(session)

        file_item = await file_repo.get_file_by_id(file_id)
        file_item.processing_status = "processing"

        reasons: list[str] = []
        extension = Path(file_item.original_name).suffix.lower()

        if extension in {".exe", ".bat", ".cmd", ".sh", ".js"}:
            reasons.append(f"suspicious extension {extension}")

        if file_item.size > 10 * 1024 * 1024:
            reasons.append("file is larger than 10 MB")

        if extension == ".pdf" and file_item.mime_type not in {"application/pdf", "application/octet-stream"}:
            reasons.append("pdf extension does not match mime type")

        file_item.scan_status = "suspicious" if reasons else "clean"
        file_item.scan_details = ", ".join(reasons) if reasons else "no threats found"
        file_item.requires_attention = bool(reasons)

    extract_file_metadata.delay(file_id)


async def _extract_file_metadata(file_id: str) -> None:
    async with db_instance.get_manager_session() as session:
        file_repo = FileRepository(session)
        file_item = await file_repo.get_file_by_id(file_id)

        stored_path = settings.STORAGE_DIR / file_item.stored_name
        if not stored_path.exists():
            file_item.processing_status = "failed"
            file_item.scan_status = file_item.scan_status or "failed"
            file_item.scan_details = "stored file not found during metadata extraction"
            return

        metadata = {
            "extension": Path(file_item.original_name).suffix.lower(),
            "size_bytes": file_item.size,
            "mime_type": file_item.mime_type,
        }

        if file_item.mime_type.startswith("text/"):
            content = stored_path.read_text(encoding="utf-8", errors="ignore")
            metadata["line_count"] = len(content.splitlines())
            metadata["char_count"] = len(content)
        elif file_item.mime_type == "application/pdf":
            content = stored_path.read_bytes()
            metadata["approx_page_count"] = max(content.count(b"/Type /Page"), 1)

        file_item.metadata_json = metadata
        file_item.processing_status = "processed"

    send_file_alert.delay(file_id)


async def _send_file_alert(file_id: str) -> None:
    async with db_instance.get_manager_session() as session:
        file_repo = FileRepository(session)
        alert_repo = AlertRepository(session)

        file_item = await file_repo.get_file_by_id(file_id)

        if file_item.processing_status == "failed":
            level, message = "critical", "File processing failed"
        elif file_item.requires_attention:
            level, message = "warning", f"File requires attention: {file_item.scan_details}"
        else:
            level, message = "info", "File processed successfully"

        alert = Alert(file_id=file_id, level=level, message=message)
        await alert_repo.create_alert(alert)


@celery_app.task
def scan_file_for_threats(file_id: str) -> None:
    run_async(_scan_file_for_threats(file_id))


@celery_app.task
def extract_file_metadata(file_id: str) -> None:
    run_async(_extract_file_metadata(file_id))


@celery_app.task
def send_file_alert(file_id: str) -> None:
    run_async(_send_file_alert(file_id))