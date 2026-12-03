from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions.exceptions import (
    UserNotFoundError,
    InvalidCredentialsError,
    InactiveUserError,
    UserAlreadyExistsError,
)
from app.core.logging.logger import get_logger
from app.core.auth import hash_password, verify_password
from app.core.database.models import Users

logger = get_logger(__name__)

class UserService:

  @staticmethod
  def _normalize_email(email: str) -> str:
    return email.lower().strip()

  async def create_user(self, session: AsyncSession, user_in) -> Users:
    normalized_email = self._normalize_email(user_in.email)

    if await Users.is_exists(session, email=normalized_email):
      raise UserAlreadyExistsError(
          f"User with email '{normalized_email}' already exists"
      )

    user_data: dict[str, object] = {
        "email": normalized_email,
        "first_name": user_in.first_name,
        "last_name": user_in.last_name,
        "department": user_in.department,
        "hashed_password": hash_password(user_in.password),
        "is_active": True,
    }
    user = await Users.create_one(session, data=user_data)
    logger.info("user_created", user_id=str(user.id), email=normalized_email)
    return user

  async def get_user_by_id(self, session: AsyncSession, user_id: UUID) -> Users:
    return await Users.get_one(session, id=user_id)

  async def get_user_by_email(self, session: AsyncSession, email: str) -> Users:
    return await Users.get_one(session, email=self._normalize_email(email))

  async def authenticate_user(
      self,
      session: AsyncSession,
      email: str,
      password: str,
  ) -> Users:
    normalized_email = self._normalize_email(email)

    try:
      user = await Users.get_one(session, email=normalized_email)

    except UserNotFoundError as exc:
      raise InvalidCredentialsError("Invalid email or password") from exc

    if not verify_password(password, user.hashed_password):
      raise InvalidCredentialsError("Invalid email or password")

    if not getattr(user, "is_active", True):
      raise InactiveUserError("User account is inactive")

    return user

  async def update_profile(
      self,
      session: AsyncSession,
      user_id: int,
      profile_in,
  ) -> Users:
    updates: dict[str, object] = profile_in.model_dump(exclude_unset=True)

    if "email" in updates and isinstance(updates["email"], str):
      normalized_email = self._normalize_email(updates["email"])
      if await Users.is_exists(session, email=normalized_email):
        existing = await Users.get_one(session, email=normalized_email)
        if existing.id != user_id:
          raise UserAlreadyExistsError(
              f"Email '{normalized_email}' is already in use"
          )
      updates["email"] = normalized_email

    return await Users.update_one(session, data=updates, id=user_id)

  async def change_password(
      self,
      session: AsyncSession,
      user_id: int,
      current_password: str,
      new_password: str,
  ) -> Users:
    user = await Users.get_one(session, id=user_id)
    if not verify_password(current_password, user.hashed_password):
      raise InvalidCredentialsError("Current password is incorrect")

    return await Users.update_one(
        session,
        data={"hashed_password": hash_password(new_password)},
        id=user_id,
    )

  async def set_active_status(
      self,
      session: AsyncSession,
      user_id: int,
      is_active: bool,
  ) -> Users:
    return await Users.update_one(
        session,
        data={"is_active": is_active},
        id=user_id,
    )