import uuid

from fastapi import APIRouter, Request
from starlette import status

from auth.service import user_dependency
from core.limiter import limiter
from database.core import database_dependency

from .schemas import AnalizeRespons, TelemeterRespond
from .service import (
    analyze_the_humidity_result,
    analyze_the_temperature_result,
    get_telemeter_based_on_time,
)

router = APIRouter()


@router.get(
    "/get-data-based-on-selected-time-period/{device_public_id}",
    response_model=list[TelemeterRespond],
    status_code=status.HTTP_200_OK,
)
@limiter.limit("50/minute")
async def get_data_based_on_selected_time_period(
    device_public_id: uuid.UUID,
    db: database_dependency,
    user: user_dependency,
    request: Request,
    time: str | None = None,
):
    return await get_telemeter_based_on_time(device_public_id, time, db, user)


@router.get(
    "/get-cultivation-temperature-analyses/{device_public_id}",
    response_model=AnalizeRespons,
    status_code=status.HTTP_200_OK,
)
@limiter.limit("50/minute")
async def get_cultivation_temperature_analyses(
    device_public_id: uuid.UUID,
    db: database_dependency,
    user: user_dependency,
    request: Request,
):
    return await analyze_the_temperature_result(device_public_id, db, user)


@router.get(
    "/get-cultivation-humidity-analyses/{device_public_id}",
    response_model=AnalizeRespons,
    status_code=status.HTTP_200_OK,
)
@limiter.limit("50/minute")
async def get_cultivation_humidity_analyses(
    device_public_id: uuid.UUID,
    db: database_dependency,
    user: user_dependency,
    request: Request,
):
    return await analyze_the_humidity_result(device_public_id, db, user)
