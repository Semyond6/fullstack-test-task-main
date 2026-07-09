from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.models import Alert
from src.repositories.alert_repository import AlertRepository


class AlertService:
    def __init__(self, db_session: AsyncSession) -> None:
        self._db_session = db_session
        self._alert_repository = AlertRepository(db_session)

    async def create_alert(self, file_id: str, level: str, message: str) -> Alert:
        async with self._db_session.begin():
            return await self._alert_repository.create_alert(
                Alert(
                    file_id=file_id, level=level, message=message
                )
            )

    async def list_alerts(self) -> list[Alert]:
        return await self._alert_repository.get_list_all()
