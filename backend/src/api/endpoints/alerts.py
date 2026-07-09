from fastapi import APIRouter

from src.api.dependencies import DBSession
from src.domain.schemas import AlertItem
from src.services.alert_service import AlertService

router = APIRouter()


@router.get("/alerts", response_model=list[AlertItem])
async def list_alerts_view(db: DBSession):
    alert_service = AlertService(db)
    return await alert_service.list_alerts()