from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database.models import Users
from app.core.database.session import get_db
from app.core.exceptions.exceptions import (
    EntityDoesNotExistError,
    IntegrityError,
    InvalidCredentialsError,
    UserAlreadyExistsError,
)
from app.internal.auth.service import get_current_user, only_admins
from app.internal.users.schemas import (
    PasswordChange,
    UserCreate,
    UserResponse,
    UserUpdate,
)
from app.internal.users.services import UserService

router = APIRouter(prefix="/users", tags=["Users"])
user_service = UserService()


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register_user(
    user_in: UserCreate,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> UserResponse:
    try:
        user = await user_service.create_user(session, user_in)
        await session.commit()
        return UserResponse.model_validate(user)
    except (UserAlreadyExistsError, IntegrityError) as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc


@router.get("/me", response_model=UserResponse)
async def get_my_profile(
    current_user: Annotated[Users, Depends(get_current_user)],
) -> UserResponse:
    return UserResponse.model_validate(current_user)


@router.patch("/me", response_model=UserResponse)
async def update_my_profile(
    profile_in: UserUpdate,
    current_user: Annotated[Users, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> UserResponse:
    try:
        user = await user_service.update_profile(session, current_user.id, profile_in)
        await session.commit()
        return UserResponse.model_validate(user)
    except EntityDoesNotExistError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        ) from exc


@router.put("/me/password", status_code=status.HTTP_204_NO_CONTENT)
async def change_my_password(
    change: PasswordChange,
    current_user: Annotated[Users, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> Response:
    try:
        await user_service.change_password(session, current_user.id, change)
        await session.commit()
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except InvalidCredentialsError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc


@router.get(
    "",
    response_model=list[UserResponse],
    dependencies=[Depends(only_admins)],
)
async def list_users(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> list[UserResponse]:
    users = await Users.get_many(session, order_by=Users.last_name.asc())
    return [UserResponse.model_validate(user) for user in users]


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    dependencies=[Depends(only_admins)],
)
async def get_user(
    user_id: int,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> UserResponse:
    try:
        user = await user_service.get_user_by_id(session, user_id)
        return UserResponse.model_validate(user)
    except EntityDoesNotExistError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        ) from exc


@router.patch(
    "/{user_id}/active",
    response_model=UserResponse,
    dependencies=[Depends(only_admins)],
)
async def set_user_active_status(
    user_id: int,
    is_active: bool,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> UserResponse:
    try:
        user = await user_service.set_active_status(session, user_id, is_active)
        await session.commit()
        return UserResponse.model_validate(user)
    except EntityDoesNotExistError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        ) from exc
