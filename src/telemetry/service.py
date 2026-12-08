import uuid
from datetime import datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from core.server_logger import logger
from database.models import (
    CultivationAnalysis,
    Device,
    TelemetryData,
    TypeOfCultivation,
)

TIME_MAPPING = {
    "LAST_HOUR": timedelta(hours=1),
    "LAST_HALF_DAY": timedelta(hours=12),
    "LAST_DAY": timedelta(days=1),
    "LAST_WEEK": timedelta(weeks=1),
    "LAST_15_DAYS": timedelta(days=15),
    "LAST_MONTH": timedelta(days=30),
    "LAST_90_DAYS": timedelta(days=90),
}


async def check_user(user):
    if user.get("role") != "user":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="You do not have access to this page",
        )


async def device_check(device_public_id: str, db: AsyncSession):
    stmt = await db.execute(
        select(Device).where(Device.public_id == device_public_id).limit(1)
    )
    result = stmt.scalar()
    if not result:
        return False
    return result


async def get_telemeter_based_on_time(
    public_device_id: uuid.UUID, time: str, db: AsyncSession, user
):
    await check_user(user)
    device_result = await device_check(public_device_id, db)
    if not device_result:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="This device does not exist",
        )
    try:
        if time is None:
            stmt = await db.execute(
                select(TelemetryData).where(TelemetryData.device_id == device_result.id)
            )
            return stmt.scalars().all()
        data_flag = datetime.now() - TIME_MAPPING[time]
        stmt = await db.execute(
            select(TelemetryData)
            .where(TelemetryData.device_id == device_result.id)
            .where(TelemetryData.created_at >= data_flag)
        )
        return stmt.scalars().all()
    except Exception:
        logger.exception("Critical problem with server")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Critical problem with server",
        )


async def analyze_the_temperature_result(
    public_device_id: uuid.UUID, db: AsyncSession, user
):
    await check_user(user)
    device_result = await device_check(public_device_id, db)
    if not device_result:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="This device does not exist",
        )
    try:
        cultivation_stmt = await db.execute(
            select(*CultivationAnalysis.__table__.c, *TypeOfCultivation.__table__.c)
            .join(
                TypeOfCultivation,
                CultivationAnalysis.type_of_cultivation_id == TypeOfCultivation.id,
            )
            .where(CultivationAnalysis.device_id == device_result.id)
            .order_by(desc(CultivationAnalysis.analysis_start_date))
        )
        cultivation_result = cultivation_stmt.mappings().all()
        if not cultivation_result:
            return {"percentage": 0.0}
        end_date_flag = (
            datetime.now()
            if cultivation_result[0]["analysis_end_date"] == None
            else cultivation_result[0]["analysis_end_date"]
        )
        stmt = await db.execute(
            select(func.count())
            .select_from(TelemetryData)
            .where(TelemetryData.device_id == device_result.id)
            .where(
                TelemetryData.temperature_reading
                >= cultivation_result[0]["min_temperature"]
            )
            .where(
                TelemetryData.temperature_reading
                <= cultivation_result[0]["max_temperature"]
            )
            .where(
                TelemetryData.created_at >= cultivation_result[0]["analysis_start_date"]
            )
            .where(TelemetryData.created_at <= end_date_flag)
        )
        result_of_good_data = stmt.scalar()
        count_stmt = await db.execute(
            select(func.count())
            .select_from(TelemetryData)
            .where(TelemetryData.device_id == device_result.id)
            .where(
                TelemetryData.created_at >= cultivation_result[0]["analysis_start_date"]
            )
            .where(TelemetryData.created_at <= end_date_flag)
        )
        result_of_all_data = count_stmt.scalar()

        if result_of_all_data == 0:
            return {"percentage": 0.0}

        percentage_result = round(result_of_good_data / result_of_all_data * 100, 1)
        return {"percentage": percentage_result}
    except Exception:
        logger.exception("Critical problem with server")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Critical problem with server",
        )


async def analyze_the_humidity_result(
    public_device_id: uuid.UUID, db: AsyncSession, user
):
    await check_user(user)
    device_result = await device_check(public_device_id, db)
    if not device_result:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="This device does not exist",
        )
    try:
        cultivation_stmt = await db.execute(
            select(*CultivationAnalysis.__table__.c, *TypeOfCultivation.__table__.c)
            .join(
                TypeOfCultivation,
                CultivationAnalysis.type_of_cultivation_id == TypeOfCultivation.id,
            )
            .where(CultivationAnalysis.device_id == device_result.id)
            .order_by(desc(CultivationAnalysis.analysis_start_date))
        )
        cultivation_result = cultivation_stmt.mappings().all()
        if not cultivation_result:
            return {"percentage": 0.0}
        end_date_flag = (
            datetime.now()
            if cultivation_result[0]["analysis_end_date"] == None
            else cultivation_result[0]["analysis_end_date"]
        )
        stmt = await db.execute(
            select(func.count())
            .select_from(TelemetryData)
            .where(TelemetryData.device_id == device_result.id)
            .where(
                TelemetryData.humidity_reading >= cultivation_result[0]["min_humidity"]
            )
            .where(
                TelemetryData.humidity_reading <= cultivation_result[0]["max_humidity"]
            )
            .where(
                TelemetryData.created_at >= cultivation_result[0]["analysis_start_date"]
            )
            .where(TelemetryData.created_at <= end_date_flag)
        )
        result_of_good_data = stmt.scalar()
        count_stmt = await db.execute(
            select(func.count())
            .select_from(TelemetryData)
            .where(TelemetryData.device_id == device_result.id)
            .where(
                TelemetryData.created_at >= cultivation_result[0]["analysis_start_date"]
            )
            .where(TelemetryData.created_at <= end_date_flag)
        )
        result_of_all_data = count_stmt.scalar()

        if result_of_all_data == 0:
            return {"percentage": 0.0}

        percentage_result = round(result_of_good_data / result_of_all_data * 100, 1)
        return {"percentage": percentage_result}
    except Exception:
        logger.exception("Critical problem with server")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Critical problem with server",
        )
