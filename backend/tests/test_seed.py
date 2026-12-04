import asyncio
from unittest.mock import AsyncMock, patch

from app.core.database.models import Agents, Users
from app.internal.agents.schemas import AgentCreate
from app.internal.shared.schemas import Role
from app.internal.users.schemas import UserCreate
from app.seed import SeedSettings, seed_demo_accounts


def test_seed_demo_accounts_is_idempotent_and_creates_senior_agent() -> None:
    async def run() -> None:
        credentials = SeedSettings(
            SEED_USER_1_PASSWORD="UserOnePassword123",
            SEED_USER_2_PASSWORD="UserTwoPassword123",
            SEED_AGENT_1_PASSWORD="AgentOnePassword123",
            SEED_AGENT_2_PASSWORD="AgentTwoPassword123",
        )
        user_emails: set[str] = set()
        agent_emails: set[str] = set()
        user_calls: list[UserCreate] = []
        agent_calls: list[AgentCreate] = []

        async def user_exists(
            _model: object, _session: object, **filters: object
        ) -> bool:
            return filters["email"] in user_emails

        async def agent_exists(
            _model: object, _session: object, **filters: object
        ) -> bool:
            return filters["email"] in agent_emails

        async def create_user(
            _session: object, user_in: UserCreate
        ) -> None:
            user_emails.add(str(user_in.email))
            user_calls.append(user_in)

        async def create_agent(
            _session: object, agent_in: AgentCreate
        ) -> None:
            agent_emails.add(str(agent_in.email))
            agent_calls.append(agent_in)

        with (
            patch("app.seed.UserService") as user_service_factory,
            patch("app.seed.AgentsService") as agent_service_factory,
            patch.object(
                Users, "is_exists", new=classmethod(user_exists)
            ),
            patch.object(
                Agents, "is_exists", new=classmethod(agent_exists)
            ),
        ):
            user_service_factory.return_value.create_user = AsyncMock(
                side_effect=create_user
            )
            agent_service_factory.return_value.create_agent = AsyncMock(
                side_effect=create_agent
            )
            session = object()

            assert await seed_demo_accounts(session, credentials) == (2, 2)
            assert await seed_demo_accounts(session, credentials) == (0, 0)

        assert len(user_calls) == 2
        assert len(agent_calls) == 2
        assert agent_calls[0].role == Role.SENIOR_AGENT
        assert agent_calls[1].role == Role.JUNIOR_AGENT

    asyncio.run(run())
