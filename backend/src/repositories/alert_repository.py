from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.models import Alert


class AlertRepository:
    def __init__(self, db_session: AsyncSession):
        self._db_session = db_session

    async def create_alert(self, alert: Alert) -> Alert:
        self._db_session.add(alert)
        await self._db_session.flush()
        return alert

    async def get_list_all(self) -> list[Alert]:
        result_list = await self._db_session.execute(
            select(Alert).order_by(Alert.created_at.desc())
        )
        return list(result_list.scalars().all())