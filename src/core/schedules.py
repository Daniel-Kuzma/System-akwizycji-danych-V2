from datetime import datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from database.models import Device, TelemetryData

from .server_logger import logger


async def change_device_status(db: AsyncSession):
    time_flag = datetime.now() - timedelta(minutes=20)
    try:
        active_devices_subq = (
            select(TelemetryData.device_id)
            .where(TelemetryData.created_at > time_flag)
            .distinct()
        )

        stmt = (
            update(Device)
            .where(Device.id.not_in(active_devices_subq))
            .where(Device.device_status != "OFFLINE")
            .values(device_status="OFFLINE")
        )
        stmt_2 = (
            update(Device)
            .where(Device.id.in_(active_devices_subq))
            .values(device_status="ONLINE")
        )

        await db.execute(stmt)
        await db.execute(stmt_2)
        await db.commit()
    except Exception:
        await db.rollback()
        await logger.exception("Critical problem with server")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Critical problem with server",
        )
