from datetime import timedelta
from typing import Annotated, Literal

from fastapi import BackgroundTasks, Depends, Request
from pydantic import EmailStr
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.core.auth import (
    AccessTokenData,
    create_access_token,
    get_email_from_token,
    get_token_claims,
    hash_password,
    verify_password,
)
from app.core.database.models import Agents, Users
from app.core.database.session import get_db
from app.core.exceptions.exceptions import (
    EntityDoesNotExistError,
    InactiveAgentError,
    InactiveUserError,
    InvalidOperationError,
    InvalidTokenError,
    UnAuthorizedError,
)
from app.core.logging.logger import get_logger
from app.core.services.email import send_password_reset_email
from app.internal.shared.schemas import Role

logger = get_logger(__name__)


async def get_user_or_none(db_session: AsyncSession, email: str) -> Users | None:
    try:
        return await Users.get_one(db_session, email=email.lower().strip())
    except EntityDoesNotExistError:
        return None


async def get_agent_or_none(db_session: AsyncSession, email: str) -> Agents | None:
    try:
        return await Agents.get_one(db_session, email=email.lower().strip())
    except EntityDoesNotExistError:
        return None


async def get_user(db_session: AsyncSession, email: str) -> Users:
    user = await Users.get_one(db_session, email=email.lower().strip())
    if not user.is_active:
        raise InactiveUserError("User account is inactive")
    return user


async def authenticate_user(
    db_session: AsyncSession, email: str, password: str
) -> Users:
    user = await get_user_or_none(db_session, email)
    if user is None or not verify_password(password, user.password):
        raise UnAuthorizedError("Invalid email or password")
    if not user.is_active:
        raise InactiveUserError("User account is inactive")

    return user


async def authenticate_agent(
    db_session: AsyncSession, email: str, password: str
) -> Agents:
    try:
        agent = await Agents.get_one(db_session, email=email.lower().strip())
    except EntityDoesNotExistError as exc:
        raise UnAuthorizedError("Invalid email or password") from exc

    if not agent.password or not verify_password(password, agent.password):
        raise UnAuthorizedError("Invalid email or password")
    if not agent.is_active:
        raise InactiveAgentError("Agent account is inactive")
    return agent


async def get_reset_password_link(
    user_email: EmailStr,
    db_session: AsyncSession,
    background_tasks: BackgroundTasks,
    account_type: Literal["user", "agent"] = "user",
) -> Users | Agents | None:
    if account_type == "agent":
        account = await get_agent_or_none(db_session, str(user_email))
        reset_actor_type: Literal["password_reset", "agent_password_reset"] = (
            "agent_password_reset"
        )
    else:
        account = await get_user_or_none(db_session, str(user_email))
        reset_actor_type = "password_reset"
    if account is None or not account.is_active:
        return None

    access_token = create_access_token(
        data=AccessTokenData(email=account.email, actor_type=reset_actor_type),
        expires_delta=timedelta(minutes=5),
    )
    background_tasks.add_task(
        send_password_reset_email,
        to_email=account.email,
        token=access_token,
    )
    return account


async def reset_password(
    access_token: str, password: str, db_session: AsyncSession
) -> Users | Agents:
    claims = get_token_claims(access_token)
    actor_type = claims.get("actor_type")
    if actor_type not in {"password_reset", "agent_password_reset"}:
        raise InvalidTokenError("Invalid password reset token")
    email = get_email_from_token(access_token)
    model = Agents if actor_type == "agent_password_reset" else Users
    return await model.update_one(
        db_session, data={"password": hash_password(password)}, email=email
    )


def _request_token(request: Request) -> str:
    cookie_token = request.cookies.get("auth_session")
    if cookie_token:
        return cookie_token
    authorization = request.headers.get("authorization", "")
    scheme, _, credentials = authorization.partition(" ")
    if scheme.lower() == "bearer" and credentials.strip():
        return credentials.strip()
    raise UnAuthorizedError("Unauthorized")


async def get_current_principal(
    request: Request,
    db_session: Annotated[AsyncSession, Depends(get_db)],
) -> Users | Agents:
    token = _request_token(request)
    claims = get_token_claims(token)
    email = get_email_from_token(token)
    actor_type = claims.get("actor_type", "user")

    try:
        if actor_type == "agent":
            agent = await Agents.get_one(
                db_session, email=email.lower().strip(), is_active=True
            )
            return agent
        if actor_type == "user":
            return await Users.get_one(
                db_session, email=email.lower().strip(), is_active=True
            )
    except EntityDoesNotExistError as exc:
        raise UnAuthorizedError("Unauthorized") from exc

    raise UnAuthorizedError("Unauthorized")


async def get_current_user(
    principal: Annotated[Users | Agents, Depends(get_current_principal)],
) -> Users:
    if not isinstance(principal, Users):
        raise UnAuthorizedError("User account required")
    return principal


async def get_current_agent(
    principal: Annotated[Users | Agents, Depends(get_current_principal)],
) -> Agents:
    if not isinstance(principal, Agents):
        raise UnAuthorizedError("Agent account required")
    return principal


async def only_admins(
    current_agent: Annotated[Agents, Depends(get_current_agent)],
) -> Agents:
    if current_agent.role != Role.SENIOR_AGENT.value:
        raise InvalidOperationError("Senior agent access required")
    return current_agent


async def get_current_user_with_department(
    current_user: Annotated[Users, Depends(get_current_user)],
    db_session: Annotated[AsyncSession, Depends(get_db)],
) -> Users:
    user = await Users.get_one(
        db_session,
        include=[joinedload(Users.department)],
        id=current_user.id,
        is_active=True,
    )
    return user


class UsersDepartmentChecker:
    def __init__(self, department_name: str):
        self.department_name = department_name

    async def __call__(
        self,
        current_user: Annotated[Users, Depends(get_current_user_with_department)],
    ) -> Users:
        department_name = (
            current_user.department.name if current_user.department else ""
        ).lower()
        if department_name != self.department_name.lower():
            raise InvalidOperationError(
                f"User must be in department '{self.department_name}'"
            )
        return current_user
