import asyncio
from datetime import UTC, datetime
from typing import Any
from unittest.mock import AsyncMock, patch

from sqlalchemy.dialects import postgresql

from app.core.database.models import Tickets, Users
from app.internal.shared.schemas import Status
from app.internal.tickets.router import list_tickets
from app.internal.tickets.service import TicketService


def _ticket() -> Tickets:
    return Tickets(
        id=7,
        title="Network access",
        description="Cannot connect to VPN",
        category="NETWORK",
        priority="MEDIUM",
        status="OPEN",
        requester_id=3,
        assigned_agent_id=5,
        date_created=datetime.now(UTC),
        date_updated=None,
        resolved_date=None,
    )


def test_list_tickets_returns_assigned_agent_name() -> None:
    async def run() -> None:
        requester = Users(
            id=3,
            first_name="Sam",
            last_name="User",
            email="sam@example.test",
            password="hashed",
            is_active=True,
        )
        session = AsyncMock()
        list_tickets_with_names = AsyncMock(return_value=[(_ticket(), "Alex Agent")])

        with patch(
            "app.internal.tickets.router.ticket_service.list_tickets_with_assigned_agent_names",
            list_tickets_with_names,
        ):
            result = await list_tickets(
                session=session,
                current_user=requester,
                ticket_status=None,
                category=None,
            )

        assert result[0].assigned_agent_name == "Alex Agent"
        list_tickets_with_names.assert_awaited_once_with(
            session,
            requester_id=requester.id,
            assigned_agent_id=None,
            status=None,
            category=None,
        )

    asyncio.run(run())


def test_ticket_listing_query_joins_agent_names_and_keeps_unassigned_tickets() -> None:
    async def run() -> None:
        class FakeResult:
            def all(self) -> list[tuple[Tickets, str | None, str | None]]:
                return [(_ticket(), "Alex", "Agent"), (_ticket(), None, None)]

        class FakeSession:
            statement: Any

            async def execute(self, statement: Any) -> FakeResult:
                self.statement = statement
                return FakeResult()

        session = FakeSession()
        result = await TicketService().list_tickets_with_assigned_agent_names(
            session, requester_id=3, status=Status.OPEN
        )

        sql = str(session.statement.compile(dialect=postgresql.dialect()))
        assert "LEFT OUTER JOIN public.agents" in sql
        assert "tickets.requester_id =" in sql
        assert len(result) == 2
        assert result[0][1] == "Alex Agent"
        assert result[1][1] is None

    asyncio.run(run())
