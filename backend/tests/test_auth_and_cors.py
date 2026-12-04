import asyncio
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, patch

import pytest
from fastapi import BackgroundTasks, Response
from pydantic import ValidationError

from app.core.auth import (
    AccessTokenData,
    create_access_token,
    get_token_claims,
    verify_password,
)
from app.core.database.models import Agents, Users
from app.internal.auth.router import agent_signup, user_signup
from app.internal.auth.schemas import AgentSignupRequest, UserSignupRequest
from app.internal.auth.service import get_reset_password_link, reset_password
from app.internal.shared.schemas import Role


def test_agent_signup_always_creates_a_junior_agent_and_sets_auth_cookie() -> None:
    async def run() -> None:
        signup = AgentSignupRequest(
            first_name="Demo",
            last_name="Agent",
            email="demo.agent@example.com",
            password="secure-demo-password",
        )
        agent = Agents(
            id=5,
            first_name="Demo",
            last_name="Agent",
            email="demo.agent@example.com",
            password="hashed",
            is_active=True,
            role=Role.JUNIOR_AGENT.value,
            date_created=datetime.now(UTC),
            date_updated=None,
        )
        session = AsyncMock()
        response = Response()
        create_agent = AsyncMock(return_value=agent)

        with patch(
            "app.internal.auth.router.agents_service.create_agent",
            create_agent,
        ):
            result = await agent_signup(signup, response, session)

        created_agent = create_agent.await_args.args[1]
        assert created_agent.role == Role.JUNIOR_AGENT
        assert result.agent.id == agent.id
        assert get_token_claims(result.access_token)["actor_type"] == "agent"
        assert "httponly" in response.headers["set-cookie"].lower()
        session.commit.assert_awaited_once()

    asyncio.run(run())


def test_agent_signup_rejects_client_supplied_role() -> None:
    with pytest.raises(ValidationError):
        AgentSignupRequest.model_validate(
            {
                "first_name": "Demo",
                "last_name": "Agent",
                "email": "demo.agent@example.com",
                "password": "secure-demo-password",
                "role": "SENIOR_AGENT",
            }
        )


def test_user_signup_creates_user_and_sets_auth_cookie() -> None:
    async def run() -> None:
        signup = UserSignupRequest(
            first_name="Demo",
            last_name="User",
            email="demo.user@example.com",
            password="secure-demo-password",
        )
        user = Users(
            id=9,
            first_name="Demo",
            last_name="User",
            email="demo.user@example.com",
            password="hashed",
            department_id=None,
            is_active=True,
            date_created=datetime.now(UTC),
            date_updated=None,
        )
        session = AsyncMock()
        response = Response()
        create_user = AsyncMock(return_value=user)

        with patch(
            "app.internal.auth.router.user_service.create_user",
            create_user,
        ):
            result = await user_signup(signup, response, session)

        created_user = create_user.await_args.args[1]
        assert created_user.department_id is None
        assert result.user.id == user.id
        assert get_token_claims(result.access_token)["actor_type"] == "user"
        assert "httponly" in response.headers["set-cookie"].lower()
        session.commit.assert_awaited_once()

    asyncio.run(run())


def test_user_signup_rejects_client_supplied_department() -> None:
    with pytest.raises(ValidationError):
        UserSignupRequest.model_validate(
            {
                "first_name": "Demo",
                "last_name": "User",
                "email": "demo.user@example.com",
                "password": "secure-demo-password",
                "department_id": 1,
            }
        )


def test_agent_password_reset_queues_email_and_updates_hashed_password() -> None:
    async def run() -> None:
        agent = Agents(
            id=5,
            first_name="Demo",
            last_name="Agent",
            email="demo.agent@example.com",
            password="old-hash",
            is_active=True,
            role=Role.JUNIOR_AGENT.value,
            date_created=datetime.now(UTC),
            date_updated=None,
        )
        session = AsyncMock()
        background_tasks = BackgroundTasks()
        lookup = AsyncMock(return_value=agent)
        with (
            patch.object(Agents, "get_one", lookup),
            patch(
                "app.internal.auth.service.create_access_token",
                return_value="reset-token",
            ),
        ):
            account = await get_reset_password_link(
                "demo.agent@example.com",
                session,
                background_tasks,
                account_type="agent",
            )

        assert account is agent
        assert len(background_tasks.tasks) == 1
        assert background_tasks.tasks[0].kwargs["to_email"] == agent.email

        reset_token = create_access_token(
            AccessTokenData(
                email=agent.email,
                actor_type="agent_password_reset",
            ),
            expires_delta=timedelta(minutes=5),
        )
        update = AsyncMock(return_value=agent)
        with patch.object(Agents, "update_one", update):
            await reset_password(reset_token, "a-new-strong-password", session)

        hashed_password = update.await_args.kwargs["data"]["password"]
        assert verify_password("a-new-strong-password", hashed_password)

    asyncio.run(run())


def test_cors_is_credentialed_and_restricted_to_explicit_origins() -> None:
    from fastapi.middleware.cors import CORSMiddleware

    from app.main import app

    cors = next(
        middleware
        for middleware in app.user_middleware
        if middleware.cls is CORSMiddleware
    )
    assert cors.kwargs["allow_credentials"] is True
    assert "http://localhost:5173" in cors.kwargs["allow_origins"]
    assert "http://127.0.0.1:5173" in cors.kwargs["allow_origins"]
    assert "*" not in cors.kwargs["allow_origins"]
