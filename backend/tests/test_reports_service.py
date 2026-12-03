import asyncio
import csv
from datetime import UTC, date, datetime
from io import StringIO
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from httpx import ASGITransport, AsyncClient
from sqlalchemy.dialects import postgresql

from app.core.database.models import Agents, Tickets
from app.core.database.session import get_db
from app.internal.auth.service import get_current_agent
from app.internal.reports.schemas import ReportFilters
from app.internal.reports.service import ReportsService


def _report_data(title: str = "Laptop issue") -> dict[str, object]:
    return {
        "summary": {
            "total_tickets": 1,
            "open_tickets": 1,
            "resolved_tickets": 0,
            "unassigned_tickets": 1,
        },
        "by_status": [{"label": "OPEN", "count": 1}],
        "by_category": [{"label": "HARDWARE", "count": 1}],
        "by_agent": [],
        "activity": [],
        "tickets": [
            {
                "id": 7,
                "title": title,
                "status": "OPEN",
                "category": "HARDWARE",
                "priority": "MEDIUM",
                "requester_name": "A User",
                "assigned_agent_name": None,
                "date_created": datetime(2026, 12, 1, tzinfo=UTC),
                "date_updated": None,
                "resolved_date": None,
            }
        ],
    }


def test_get_report_uses_inclusive_date_bounds_and_validates_response() -> None:
    async def run() -> None:
        session = AsyncMock()
        repository_call = AsyncMock(return_value=_report_data())
        with patch.object(Tickets, "get_ticket_report_data", repository_call):
            report = await ReportsService().get_report(
                session,
                ReportFilters(
                    start_date=date(2026, 12, 1),
                    end_date=date(2026, 12, 31),
                ),
            )

        assert report.summary.total_tickets == 1
        assert report.tickets[0].id == 7
        repository_call.assert_awaited_once_with(
            session,
            start_at=datetime(2026, 12, 1, tzinfo=UTC),
            end_before=datetime(2027, 1, 1, tzinfo=UTC),
        )

    asyncio.run(run())


def test_export_csv_escapes_formula_values_and_returns_no_data_as_none() -> None:
    async def run() -> None:
        session = AsyncMock()
        repository_call = AsyncMock(return_value=_report_data("=1+1"))
        with patch.object(Tickets, "get_ticket_report_data", repository_call):
            content = await ReportsService().export_csv(session, ReportFilters())

            assert content is not None
            rows = list(csv.reader(StringIO(content)))
            assert rows[1][1] == "'=1+1"

            repository_call.return_value = {
                **_report_data(),
                "tickets": [],
            }
            assert await ReportsService().export_csv(session, ReportFilters()) is None

    asyncio.run(run())


def test_repository_report_queries_compile_for_postgresql() -> None:
    async def run() -> None:
        class Result:
            def __init__(self, value: object, *, single: bool = False) -> None:
                self.value = value
                self.single = single

            def mappings(self) -> "Result":
                return self

            def one(self) -> object:
                return self.value

            def all(self) -> list[object]:
                return self.value

        results = [
            Result(
                {
                    "total_tickets": 0,
                    "open_tickets": 0,
                    "resolved_tickets": 0,
                    "unassigned_tickets": 0,
                },
                single=True,
            ),
            Result([]),
            Result([]),
            Result([]),
            Result([]),
            Result([]),
            Result([]),
        ]
        statements = []

        async def execute(statement: object) -> Result:
            statement.compile(dialect=postgresql.dialect())
            statements.append(statement)
            return results[len(statements) - 1]

        session = SimpleNamespace(execute=execute)
        report_data = await Tickets.get_ticket_report_data(session)

        assert report_data["summary"]["total_tickets"] == 0
        assert len(statements) == 7

    asyncio.run(run())


def test_report_router_validates_date_range_and_returns_report() -> None:
    async def run() -> None:
        from app.main import app

        async def override_db():
            yield AsyncMock()

        app.dependency_overrides[get_db] = override_db
        app.dependency_overrides[get_current_agent] = lambda: Agents(id=1)
        original_data = _report_data()
        repository_call = AsyncMock(return_value=original_data)
        try:
            with patch.object(Tickets, "get_ticket_report_data", repository_call):
                async with AsyncClient(
                    transport=ASGITransport(app=app),
                    base_url="http://test",
                ) as client:
                    response = await client.get(
                        "/api/v1/reports",
                        params={
                            "start_date": "2026-12-01",
                            "end_date": "2026-12-31",
                        },
                    )
                    invalid_response = await client.get(
                        "/api/v1/reports",
                        params={
                            "start_date": "2026-12-31",
                            "end_date": "2026-12-01",
                        },
                    )

            assert response.status_code == 200
            assert response.json()["summary"]["total_tickets"] == 1
            assert invalid_response.status_code == 422
            repository_call.assert_awaited_once()
        finally:
            app.dependency_overrides.clear()

    asyncio.run(run())


def test_ticket_claim_only_updates_unassigned_tickets() -> None:
    async def run() -> None:
        class Result:
            def scalar_one_or_none(self) -> None:
                return None

        class Session:
            statement = None

            async def execute(self, statement: object) -> Result:
                self.statement = statement
                return Result()

        session = Session()
        ticket = await Tickets.claim_ticket(session, ticket_id=3, agent_id=5)

        assert ticket is None
        compiled = session.statement.compile(dialect=postgresql.dialect())
        sql = str(compiled)
        assert "assigned_agent_id IS NULL" in sql
        assert "public.tickets.id =" in sql
        assert 3 in compiled.params.values()

    asyncio.run(run())
