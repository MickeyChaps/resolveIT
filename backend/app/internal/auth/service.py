from datetime import timedelta
from typing import Annotated

from fastapi import BackgroundTasks, Depends, Request
from pydantic import EmailStr
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.core.auth import (
    AccessTokenData,
    create_access_token,
    get_email_from_token,
    hash_password,
    verify_password,
)
from app.core.database.models import Users
from app.core.database.session import get_db
from app.core.exceptions.exceptions import (
    EntityDoesNotExistError,
    ExternalServiceError,
    InvalidOperationError,
    UnAuthorizedError,
)
from app.core.logging.logger import get_logger
from app.core.services.email import send_password_reset_email
from app.internal.auth.schemas import Session

logger = get_logger(__name__)


async def get_user_or_none(db_session: AsyncSession, email: str) -> Users | None:
  try:
    return await Users.get_one(db_session, email=email, is_active=True)
  except EntityDoesNotExistError:
    return None
  except SQLAlchemyError as e:
    logger.error("users_lookup_failed", error=str(e))
    raise ExternalServiceError() from e


async def get_user(db_session: AsyncSession, email: str) -> Users:
  return await Users.get_one(db_session, email=email, is_active=True)


async def authenticate_user(
    db_session: AsyncSession, email: str, password: str
) -> Session:
  user = await get_user_or_none(db_session, email=email)
  # Use user.hashed_password if your Users model names that column hashed_password
  stored_hash = getattr(user, "hashed_password", None) or getattr(
      user, "password", None
  )
  if not user or not stored_hash or not verify_password(password, stored_hash):
    raise UnAuthorizedError("invalid credentials")

  access_token = create_access_token(
      data=AccessTokenData(email=user.email),
      expires_delta=timedelta(hours=24),
  )

  return Session.model_validate({
      "access_token": access_token,
      "token_type": "bearer",
      "user_email": user.email,
  })


async def get_reset_password_link(
    user_email: EmailStr,
    db_session: AsyncSession,
    background_tasks: BackgroundTasks,
) -> Users | None:
  user = await get_user_or_none(db_session, email=user_email)
  if not user:
    return user

  access_token = create_access_token(
      data=AccessTokenData(email=user.email),
      expires_delta=timedelta(minutes=5),
  )

  background_tasks.add_task(
      func=send_password_reset_email,
      to_email=user.email,
      token=access_token,
  )

  return user


async def reset_password(
    access_token: str, password: str, db_session: AsyncSession
) -> Users:
  email = get_email_from_token(access_token)
  try:
    user = await Users.update_one(
        db_session,
        data={"hashed_password": hash_password(password)},
        email=email,
    )
    await db_session.commit()
    await db_session.refresh(user)
    return user
  except EntityDoesNotExistError as e:
    raise UnAuthorizedError("invalid token or user") from e
  except SQLAlchemyError as e:
    logger.error("password_update_failed", error=str(e))
    raise ExternalServiceError() from e


async def get_current_user(
    request: Request, db_session: Annotated[AsyncSession, Depends(get_db)]
) -> Users:
  access_token = request.cookies.get("auth_session")
  if not access_token:
    raise UnAuthorizedError("unauthorized")

  email = get_email_from_token(access_token)
  try:
    return await get_user(db_session, email=email)
  except EntityDoesNotExistError as e:
    raise UnAuthorizedError("unauthorized") from e


async def only_admins(current_user: Annotated[Users, Depends(get_current_user)]):
  if not current_user.is_admin:
    raise InvalidOperationError("admin only")
  return current_user


async def get_current_user_with_department(
    request: Request, db_session: Annotated[AsyncSession, Depends(get_db)]
) -> Users:
  access_token = request.cookies.get("auth_session")
  if not access_token:
    logger.warning("auth session cookie missing")
    raise UnAuthorizedError("unauthorized")

  email = get_email_from_token(access_token)

  try:
    user = await Users.get_one(
        db_session,
        include=[joinedload(Users.department)],
        email=email,
        is_active=True,
    )
    if not user.department:
      logger.error("user has no department", email=user.email)

    logger.info("user authenticated", email=user.email)
    return user

  except EntityDoesNotExistError as e:
    logger.error("user not found", error=str(e))
    raise UnAuthorizedError("unauthorized") from e

  except SQLAlchemyError as e:
    logger.error("database error", error=str(e))
    raise ExternalServiceError() from e


class UsersDepartmentChecker:

  def __init__(self, department_name: str):
    self.department_name = department_name

  def __call__(
      self, current_user: Annotated[Users, Depends(get_current_user)]
  ) -> Users:
    dept_name = (
        current_user.department.name if current_user.department else ""
    ).lower()
    if not current_user.is_admin and dept_name != self.department_name.lower():
      raise InvalidOperationError(
          f"User must be in department '{self.department_name}'"
      )
    return current_user