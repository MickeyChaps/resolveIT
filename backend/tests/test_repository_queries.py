import asyncio
from typing import Any

from sqlalchemy.dialects import postgresql

from app.core.database.models import Users


def test_repository_exists_and_count_build_queries_without_sql_casts() -> None:
    async def run() -> None:
        class FakeSession:
            statements: list[Any]

            def __init__(self) -> None:
                self.statements = []

            async def scalar(self, statement: Any) -> int:
                self.statements.append(statement)
                return 1

        session = FakeSession()
        assert await Users.is_exists(session, email="demo@example.test")
        assert await Users.count(session) == 1

        exists_sql = str(session.statements[0].compile(dialect=postgresql.dialect()))
        count_sql = str(session.statements[1].compile(dialect=postgresql.dialect()))
        assert "users.email =" in exists_sql
        assert "count(public.users.id)" in count_sql

    asyncio.run(run())
