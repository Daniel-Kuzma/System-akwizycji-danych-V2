from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from auth.service import crypt_context
from core.email_sender import send_email
from core.server_logger import logger
from database.models import Device, DeviceApiKey, TelemetryData, TypeOfCultivation, User


async def device_check(device_public_id: str, db: AsyncSession):
    stmt = await db.execute(
        select(Device).where(Device.public_id == device_public_id).limit(1)
    )
    result = stmt.scalar()
    if not result:
        return False
    return result


async def token_verification(key_token: str, device_id: int, db: AsyncSession):
    stmt = await db.execute(
        select(DeviceApiKey.token)
        .where(DeviceApiKey.device_id == device_id, DeviceApiKey.is_active == True)
        .order_by(desc(DeviceApiKey.created_at))
        .limit(1)
    )
    result = stmt.scalar()
    if not result:
        return False

    if not crypt_context.verify(key_token, result):
        return False

    return True


async def send_email_if_conditions_are_critical(
    device_id, temperature: float, humidity: float, db: AsyncSession
):
    stmt = await db.execute(select(Device).where(Device.id == device_id).limit(1))
    result = stmt.scalar()
    if result.is_email_alert_enable:
        cultivation_stmt = await db.execute(
            select(TypeOfCultivation)
            .where(TypeOfCultivation.id == result.type_of_cultivation_id)
            .limit(1)
        )
        cultivation_result = cultivation_stmt.scalar()
        user_email_stmt = await db.execute(
            select(User.email).where(User.id == result.owner_id).limit(1)
        )
        user_email_result = user_email_stmt.scalar()
        if not cultivation_result or not user_email_result:
            return
        if (
            cultivation_result.max_temperature < temperature
            or cultivation_result.min_temperature > temperature
        ):
            await send_email(
                user_email_result,
                "Poor temperature conditions",
                f"{result.device_name} in the {result.device_location} recorded unfavorable temperature conditions: {temperature} °C",
            )
        if (
            cultivation_result.max_humidity < humidity
            or cultivation_result.min_humidity > humidity
        ):
            await send_email(
                user_email_result,
                "Poor humidity conditions",
                f"{result.device_name} in the {result.device_location} recorded unfavorable humidity conditions: {humidity} %",
            )


async def save_telemeter_in_database(
    token: str, temperature: float, humidity: float, db: AsyncSession
):
    verification_token = token.split(".")
    device_result = await device_check(verification_token[0], db)
    if not device_result:
        return False
    device_id = device_result.id
    if await token_verification(token, device_id, db):
        try:
            temperature_to_save = round(temperature, 1)
            humidity_to_save = round(humidity, 1)
            new_telemetry = TelemetryData(
                device_id=device_id,
                temperature_reading=temperature_to_save,
                humidity_reading=humidity_to_save,
            )
            db.add(new_telemetry)
            await db.commit()
        except Exception:
            await db.rollback()
            logger.exception("Problem with saving telemetry data from device")
            return False

        try:
            await send_email_if_conditions_are_critical(
                device_id, temperature, humidity, db
            )
        except Exception:
            logger.exception("Problem with sending email to user")

        return f"Added data for device: {verification_token[0]}"
    return False
