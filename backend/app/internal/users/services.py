from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import hash_password, verify_password
from app.core.database.models import Agents, Users
from app.core.exceptions.exceptions import (
    EntityDoesNotExistError,
    InactiveUserError,
    InvalidCredentialsError,
    UserAlreadyExistsError,
)
from app.core.logging.logger import get_logger
from app.internal.users.schemas import PasswordChange, UserCreate, UserUpdate

logger = get_logger(__name__)


class UserService:
    @staticmethod
    def _normalize_email(email: str) -> str:
        return email.lower().strip()

    async def create_user(self, session: AsyncSession, user_in: UserCreate) -> Users:
        normalized_email = self._normalize_email(str(user_in.email))
        if await Users.is_exists(
            session, email=normalized_email
        ) or await Agents.is_exists(session, email=normalized_email):
            raise UserAlreadyExistsError(
                f"User with email '{normalized_email}' already exists"
            )

        user = await Users.create_one(
            session,
            data={
                "email": normalized_email,
                "first_name": user_in.first_name.strip(),
                "last_name": user_in.last_name.strip(),
                "department_id": user_in.department_id,
                "password": hash_password(user_in.password),
                "is_active": True,
            },
        )
        logger.info("user_created", user_id=str(user.id), email=normalized_email)
        return user

    async def get_user_by_id(self, session: AsyncSession, user_id: int) -> Users:
        return await Users.get_one(session, id=user_id)

    async def get_user_by_email(self, session: AsyncSession, email: str) -> Users:
        return await Users.get_one(session, email=self._normalize_email(email))

    async def authenticate_user(
        self, session: AsyncSession, email: str, password: str
    ) -> Users:
        try:
            user = await self.get_user_by_email(session, email)
        except EntityDoesNotExistError as exc:
            raise InvalidCredentialsError("Invalid email or password") from exc

        if not verify_password(password, user.password):
            raise InvalidCredentialsError("Invalid email or password")
        if not user.is_active:
            raise InactiveUserError("User account is inactive")
        return user

    async def update_profile(
        self, session: AsyncSession, user_id: int, profile_in: UserUpdate
    ) -> Users:
        updates = profile_in.model_dump(exclude_unset=True)
        if "first_name" in updates and updates["first_name"] is not None:
            updates["first_name"] = updates["first_name"].strip()
        if "last_name" in updates and updates["last_name"] is not None:
            updates["last_name"] = updates["last_name"].strip()
        return await Users.update_one(session, data=updates, id=user_id)

    async def change_password(
        self, session: AsyncSession, user_id: int, change: PasswordChange
    ) -> None:
        user = await self.get_user_by_id(session, user_id)
        if not verify_password(change.old_password, user.password):
            raise InvalidCredentialsError("Current password is incorrect")
        await Users.update_one(
            session,
            data={"password": hash_password(change.new_password)},
            id=user_id,
        )

    async def set_active_status(
        self, session: AsyncSession, user_id: int, is_active: bool
    ) -> Users:
        return await Users.update_one(
            session, data={"is_active": is_active}, id=user_id
        )
