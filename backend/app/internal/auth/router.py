from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import AccessTokenData, create_access_token
from app.core.database.models import Agents, Users
from app.core.database.session import get_db
from app.core.exceptions.exceptions import (
    AgentAlreadyExistsError,
    EntityDoesNotExistError,
    InactiveAgentError,
    InactiveUserError,
    IntegrityError,
    InvalidTokenError,
    UnAuthorizedError,
    UserAlreadyExistsError,
)
from app.core.settings import app_settings
from app.internal.agents.schemas import AgentCreate, AgentLoginRequest, AgentResponse
from app.internal.agents.service import AgentsService
from app.internal.auth.schemas import (
    AgentAuthResponse,
    AgentSignupRequest,
    CurrentPrincipalResponse,
    ForgotPasswordRequest,
    LoginRequest,
    LoginResponse,
    ResetPasswordRequest,
    UserSignupRequest,
)
from app.internal.auth.service import (
    authenticate_agent,
    authenticate_user,
    get_current_principal,
    get_reset_password_link,
    reset_password,
)
from app.internal.shared.schemas import Role
from app.internal.users.schemas import UserCreate, UserResponse
from app.internal.users.services import UserService

router = APIRouter(prefix="/auth", tags=["Authentication"])
agents_service = AgentsService()
user_service = UserService()


def _set_auth_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key="auth_session",
        value=token,
        httponly=True,
        secure=app_settings.environment == "prod",
        samesite="none" if app_settings.environment == "prod" else "lax",
        max_age=app_settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )


@router.post("/login", response_model=LoginResponse)
async def login(
    credentials: LoginRequest,
    response: Response,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> LoginResponse:
    try:
        user = await authenticate_user(
            session, str(credentials.email), credentials.password
        )
    except UnAuthorizedError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except InactiveUserError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)
        ) from exc

    token = create_access_token(
        AccessTokenData(email=user.email, actor_type="user"),
        expires_delta=timedelta(minutes=app_settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    _set_auth_cookie(response, token)
    return LoginResponse(
        access_token=token,
        user=UserResponse.model_validate(user),
    )


@router.post("/agent/login", response_model=AgentAuthResponse)
async def agent_login(
    credentials: AgentLoginRequest,
    response: Response,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> AgentAuthResponse:
    try:
        agent = await authenticate_agent(
            session, str(credentials.email), credentials.password
        )
    except UnAuthorizedError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except InactiveAgentError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)
        ) from exc

    token = create_access_token(
        AccessTokenData(email=agent.email, actor_type="agent"),
        expires_delta=timedelta(minutes=app_settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    _set_auth_cookie(response, token)
    return AgentAuthResponse(
        access_token=token,
        agent=AgentResponse.model_validate(agent),
    )


@router.post(
    "/signup",
    response_model=LoginResponse,
    status_code=status.HTTP_201_CREATED,
)
async def user_signup(
    signup: UserSignupRequest,
    response: Response,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> LoginResponse:
    try:
        user = await user_service.create_user(
            session,
            UserCreate(**signup.model_dump()),
        )
        await session.commit()
    except (UserAlreadyExistsError, IntegrityError) as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc

    token = create_access_token(
        AccessTokenData(email=user.email, actor_type="user"),
        expires_delta=timedelta(minutes=app_settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    _set_auth_cookie(response, token)
    return LoginResponse(
        access_token=token,
        user=UserResponse.model_validate(user),
    )


@router.post(
    "/agent/signup",
    response_model=AgentAuthResponse,
    status_code=status.HTTP_201_CREATED,
)
async def agent_signup(
    signup: AgentSignupRequest,
    response: Response,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> AgentAuthResponse:
    try:
        agent = await agents_service.create_agent(
            session,
            AgentCreate(**signup.model_dump(), role=Role.JUNIOR_AGENT),
        )
        await session.commit()
    except (AgentAlreadyExistsError, IntegrityError) as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc

    token = create_access_token(
        AccessTokenData(email=agent.email, actor_type="agent"),
        expires_delta=timedelta(minutes=app_settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    _set_auth_cookie(response, token)
    return AgentAuthResponse(
        access_token=token,
        agent=AgentResponse.model_validate(agent),
    )


@router.get("/me", response_model=CurrentPrincipalResponse)
async def get_my_session(
    principal: Annotated[Users | Agents, Depends(get_current_principal)],
) -> CurrentPrincipalResponse:
    if isinstance(principal, Agents):
        return CurrentPrincipalResponse(
            actor_type="agent",
            agent=AgentResponse.model_validate(principal),
        )
    return CurrentPrincipalResponse(
        actor_type="user",
        user=UserResponse.model_validate(principal),
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(response: Response) -> Response:
    response.delete_cookie(key="auth_session", path="/", httponly=True, samesite="lax")
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.post("/forgot-password", status_code=status.HTTP_202_ACCEPTED)
async def forgot_password(
    request: ForgotPasswordRequest,
    background_tasks: BackgroundTasks,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, str]:
    await get_reset_password_link(
        request.email,
        session,
        background_tasks,
        account_type=request.account_type,
    )
    return {"message": "If the account exists, password reset instructions were sent."}


@router.post("/reset-password", status_code=status.HTTP_204_NO_CONTENT)
async def reset_user_password(
    request: ResetPasswordRequest,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> Response:
    try:
        await reset_password(request.token, request.new_password, session)
        await session.commit()
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except (InvalidTokenError, EntityDoesNotExistError) as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc
