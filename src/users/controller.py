from fastapi import APIRouter, Request
from starlette import status

from auth.service import user_dependency
from core.limiter import limiter
from database.core import database_dependency

from .schemas import *
from .service import *

router = APIRouter()


@router.get(
    "/instruction", response_model=SuccessfulRespond, status_code=status.HTTP_200_OK
)
@limiter.limit("50/minute")
async def get_instruction(request: Request):
    return await instruction()


@router.get(
    "/get-user-information",
    response_model=UserInformationRespond,
    status_code=status.HTTP_200_OK,
)
@limiter.limit("50/minute")
async def get_login_user_information(
    db: database_dependency, user: user_dependency, request: Request
):
    return await get_user_information(db, user)


@router.put(
    "/change-user-information",
    response_model=SuccessfulRespond,
    status_code=status.HTTP_200_OK,
)
@limiter.limit("50/minute")
async def change_user_information(
    user_request: ChangeInformationRequest,
    db: database_dependency,
    user: user_dependency,
    request: Request,
):
    return await update_user_information(user_request, db, user)


@router.put(
    "/change-user-password",
    response_model=SuccessfulRespond,
    status_code=status.HTTP_200_OK,
)
@limiter.limit("50/minute")
async def change_user_password(
    user_request: ChangePasswordRequest,
    db: database_dependency,
    user: user_dependency,
    request: Request,
):
    return await update_user_password(user_request, db, user)


@router.put(
    "/reset-user-password",
    response_model=SuccessfulRespond,
    status_code=status.HTTP_200_OK,
)
@limiter.limit("50/minute")
async def reset_user_password(
    user_request: EmailRequest, db: database_dependency, request: Request
):
    return await reset_password(user_request, db)


@router.delete(
    "/delete-user-account",
    response_model=SuccessfulRespond,
    status_code=status.HTTP_200_OK,
)
@limiter.limit("50/minute")
async def delete_account(
    user_request: PasswordRequest,
    db: database_dependency,
    user: user_dependency,
    request: Request,
):
    return await delete_user(user_request, db, user)
