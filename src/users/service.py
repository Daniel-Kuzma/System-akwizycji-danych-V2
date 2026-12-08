from fastapi import HTTPException
from password_generator import PasswordGenerator
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from auth.service import crypt_context
from core.admin_logger import create_audit_log
from core.email_sender import send_email
from core.server_logger import logger
from database.models import User

from .schemas import (
    ChangeInformationRequest,
    ChangePasswordRequest,
    EmailRequest,
    PasswordRequest,
)


async def instruction():
    return {"message": "soon"}


async def get_user_information(db: AsyncSession, user):
    try:
        user_information_stmt = await db.execute(
            select(User).where(User.id == user.get("private_id")).limit(1)
        )
        user_information_result = user_information_stmt.scalar()

        return user_information_result
    except Exception:
        logger.exception("Critical problem with server")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Critical problem with server:",
        )


async def update_user_information(
    user_request: ChangeInformationRequest, db: AsyncSession, user
):
    user_stmt = await db.execute(
        select(User).where(User.id == user.get("private_id")).limit(1)
    )
    user_result = user_stmt.scalar()
    if user_result.email != user_request.email:
        check_stmt = await db.execute(
            select(User).where(User.email == user_request.email).limit(1)
        )
        check_result = check_stmt.one_or_none()
        if check_result is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="User with this email already exist",
            )

    if user_result.username != user_request.username:
        check_stmt = await db.execute(
            select(User).where(User.username == user_request.username).limit(1)
        )
        check_result = check_stmt.one_or_none()
        if check_result is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="User with this username already exist",
            )
    try:
        await db.execute(
            update(User)
            .values(
                name=user_request.name,
                lastname=user_request.lastname,
                username=user_request.username,
                email=user_request.email,
            )
            .where(User.id == user.get("private_id"))
        )
        await create_audit_log(
            db,
            user_id=user.get("private_id"),
            action="UPDATE USER INFORMATION",
            entity_type="user",
            entity_id=user.get("public_id"),
        )
        await db.commit()
        return {"message": "Successfully changed account information"}
    except Exception:
        await db.rollback()
        logger.exception("Critical problem with server")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Critical problem with server:",
        )


async def update_user_password(
    user_request: ChangePasswordRequest, db: AsyncSession, user
):
    user_password_stmt = await db.execute(
        select(User.password).where(User.id == user.get("private_id")).limit(1)
    )
    user_password_result = user_password_stmt.scalar()

    if not crypt_context.verify(user_request.old_password, user_password_result):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You provide wrong password. Try again",
        )

    new_password = crypt_context.hash(user_request.new_password)

    try:
        await db.execute(
            update(User)
            .values(password=new_password)
            .where(User.id == user.get("private_id"))
        )
        await create_audit_log(
            db,
            user_id=user.get("private_id"),
            action="UPDATE USER PASSWORD",
            entity_type="user",
            entity_id=user.get("public_id"),
        )
        await db.commit()
        return {"message": "Successfully changed password"}
    except Exception:
        await db.rollback()
        logger.exception("Critical problem with server")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Critical problem with server:",
        )


async def reset_password(user_request: EmailRequest, db: AsyncSession):
    password_generator = PasswordGenerator()
    random_password = password_generator.generate()
    user_email = user_request.email
    user_stmt = await db.execute(select(User).where(User.email == user_email).limit(1))
    user_result = user_stmt.scalar()
    if user_result is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email is not exist",
        )
    try:
        await db.execute(
            update(User)
            .where(User.id == user_result.id)
            .values(password=crypt_context.hash(random_password))
        )
        await create_audit_log(
            db,
            user_id=user_result.id,
            action="RESET USER PASSWORD",
            entity_type="user",
            entity_id=str(user_result.public_id),
        )
        await db.commit()
        await send_email(
            user_email,
            "New user password",
            f"This your new password: {random_password}, after login change this password",
        )
    except Exception:
        await db.rollback()
        logger.exception("Critical problem with server")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Critical problem with server:",
        )


async def delete_user(user_request: PasswordRequest, db: AsyncSession, user):
    user_password_stmt = await db.execute(
        select(User.password).where(User.id == user.get("private_id")).limit(1)
    )
    user_password_result = user_password_stmt.scalar()
    if not crypt_context.verify(user_request.password, user_password_result):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You provide wrong password. Try again",
        )
    try:
        await create_audit_log(
            db,
            user_id=user.get("private_id"),
            action="DELETE USER ACCOUNT",
            entity_type="user",
            entity_id=user.get("public_id"),
        )
        await db.execute(delete(User).where(User.id == user.get("private_id")))
        await db.commit()
        return {"message": "Successfully deleted account"}
    except Exception:
        await db.rollback()
        logger.exception("Critical problem with server")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Critical problem with server:",
        )
