from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from core.server_logger import logger
from database.models import TypeOfCultivation


async def get_cultivation(db: AsyncSession):
    try:
        cultivation_stmt = await db.execute(select(TypeOfCultivation))
        cultivation_result = cultivation_stmt.scalars()
        return [] if cultivation_result is None else cultivation_result
    except Exception:
        await logger.exception("Critical problem with server")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Critical problem with server",
        )
