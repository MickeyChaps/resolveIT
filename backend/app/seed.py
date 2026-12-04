import asyncio
import selectors

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database.models import Agents, Tickets, Users
from app.core.database.session import session_manager
from app.core.settings import ENV_FILE, app_settings
from app.internal.agents.schemas import AgentCreate
from app.internal.agents.service import AgentsService
from app.internal.shared.schemas import Category, Priority, Role, Status
from app.internal.tickets.schema import TicketCreate, TicketUpdate
from app.internal.tickets.service import TicketService
from app.internal.users.schemas import UserCreate
from app.internal.users.services import UserService


class SeedSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    SEED_USER_1_PASSWORD: SecretStr = Field(min_length=12, max_length=128)
    SEED_USER_2_PASSWORD: SecretStr = Field(min_length=12, max_length=128)
    SEED_AGENT_1_PASSWORD: SecretStr = Field(min_length=12, max_length=128)
    SEED_AGENT_2_PASSWORD: SecretStr = Field(min_length=12, max_length=128)


async def seed_demo_accounts(
    session: AsyncSession,
    credentials: SeedSettings,
) -> tuple[int, int]:
    users = UserService()
    agents = AgentsService()
    created_users = 0
    created_agents = 0

    user_data = (
        (
            "Alex",
            "Morgan",
            "alex.morgan@example.com",
            credentials.SEED_USER_1_PASSWORD,
        ),
        (
            "Jamie",
            "Patel",
            "jamie.patel@example.com",
            credentials.SEED_USER_2_PASSWORD,
        ),
    )
    for first_name, last_name, email, password in user_data:
        if await Users.is_exists(session, email=email):
            continue
        await users.create_user(
            session,
            UserCreate(
                first_name=first_name,
                last_name=last_name,
                email=email,
                password=password.get_secret_value(),
            ),
        )
        created_users += 1

    agent_data = (
        (
            "Casey",
            "Lee",
            "casey.lee@example.com",
            credentials.SEED_AGENT_1_PASSWORD,
            Role.SENIOR_AGENT,
        ),
        (
            "Taylor",
            "Brooks",
            "taylor.brooks@example.com",
            credentials.SEED_AGENT_2_PASSWORD,
            Role.JUNIOR_AGENT,
        ),
    )
    for first_name, last_name, email, password, role in agent_data:
        if await Agents.is_exists(session, email=email):
            continue
        await agents.create_agent(
            session,
            AgentCreate(
                first_name=first_name,
                last_name=last_name,
                email=email,
                password=password.get_secret_value(),
                role=role,
            ),
        )
        created_agents += 1

    return created_users, created_agents


async def seed_demo_tickets(session: AsyncSession) -> int:
    users = {
        email: await Users.get_one(session, email=email)
        for email in (
            "alex.morgan@example.com",
            "jamie.patel@example.com",
        )
    }
    agents = {
        email: await Agents.get_one(session, email=email)
        for email in (
            "casey.lee@example.com",
            "taylor.brooks@example.com",
        )
    }
    tickets = (
        (
            "alex.morgan@example.com",
            "casey.lee@example.com",
            "Demo: VPN access unavailable",
            "The demo user cannot connect to the company VPN.",
            Category.NETWORK,
            Priority.HIGH,
            Status.OPEN,
        ),
        (
            "alex.morgan@example.com",
            "taylor.brooks@example.com",
            "Demo: Laptop will not start",
            "The demo user's laptop powers off before startup.",
            Category.HARDWARE,
            Priority.MEDIUM,
            Status.IN_PROGRESS,
        ),
        (
            "jamie.patel@example.com",
            "casey.lee@example.com",
            "Demo: Suspicious email received",
            "The demo user received an email that may be phishing.",
            Category.CYBER,
            Priority.HIGH,
            Status.RESOLVED,
        ),
    )
    ticket_service = TicketService()
    created = 0
    for (
        user_email,
        agent_email,
        title,
        description,
        category,
        priority,
        status,
    ) in tickets:
        requester = users[user_email]
        if await Tickets.is_exists(
            session, title=title, requester_id=requester.id
        ):
            continue
        ticket = await ticket_service.create_ticket(
            session,
            requester_id=requester.id,
            ticket_in=TicketCreate(
                title=title,
                description=description,
                category=category,
                priority=priority,
            ),
        )
        await ticket_service.update_ticket(
            session,
            ticket.id,
            TicketUpdate(
                status=status,
                assigned_agent_id=agents[agent_email].id,
            ),
        )
        created += 1
    return created


async def main() -> None:
    if app_settings.environment != "dev":
        raise RuntimeError("Demo account seeding is only allowed in development")

    credentials = SeedSettings()
    async with session_manager.session() as session:
        async with session.begin():
            users_created, agents_created = await seed_demo_accounts(
                session, credentials
            )
            tickets_created = await seed_demo_tickets(session)

    print(
        f"Seeded {users_created} users, {agents_created} agents, "
        f"and {tickets_created} tickets."
    )


if __name__ == "__main__":
    asyncio.run(
        main(),
        loop_factory=lambda: asyncio.SelectorEventLoop(selectors.SelectSelector()),
    )
