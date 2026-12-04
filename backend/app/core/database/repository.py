from collections.abc import Sequence
from datetime import datetime
from enum import StrEnum
from typing import Any, Protocol, Self, cast, runtime_checkable

from pydantic import BaseModel
from sqlalchemy import (
    Column,
    ColumnElement,
    FromClause,
    Select,
    UnaryExpression,
    case,
    delete,
    func,
    inspect,
    not_,
    select,
    update,
)
from sqlalchemy.exc import NoResultFound
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute, Mapper
from sqlalchemy.orm.interfaces import ORMOption

from app.core.database.exceptions import handle_sqlalchemy_errors
from app.core.exceptions.exceptions import DataError, EntityDoesNotExistError
from app.core.logging.logger import get_logger

logger = get_logger(__name__)


class SortType(StrEnum):
    DESC = "desc"
    ASC = "asc"


class Sort(BaseModel):
    sort: SortType = SortType.DESC
    field: str = "date_created"


@runtime_checkable
class SoftDeleteable(Protocol):
    is_deleted: bool


@runtime_checkable
class Countable(Protocol):
    id: object


class Repository:
    @classmethod
    @handle_sqlalchemy_errors("repository.create_one")
    async def create_one(cls, session: AsyncSession, data: dict[str, object]) -> Self:
        instance = cls(**data)
        session.add(instance)
        await session.flush()
        await session.refresh(instance)
        return instance

    @classmethod
    @handle_sqlalchemy_errors("repository.create_many")
    async def create_many(
        cls, session: AsyncSession, data: list[dict[str, object]]
    ) -> list[Self]:
        instances = [cls(**row) for row in data]
        session.add_all(instances)
        await session.flush()
        return instances

    @classmethod
    @handle_sqlalchemy_errors("repository.update_one")
    async def update_one(
        cls,
        session: AsyncSession,
        data: dict[str, object],
        **filters: object,
    ) -> Self:
        instance = await cls.get_one(session=session, include=None, **filters)
        for key, value in data.items():
            setattr(instance, key, value)

        await session.flush()
        await session.refresh(instance)
        return instance

    @classmethod
    @handle_sqlalchemy_errors("repository.update_many")
    async def update_many(
        cls,
        session: AsyncSession,
        data: dict[str, object],
        pks: list[str] | list[int],
    ) -> list[Self]:
        mapper = cast(Mapper[Self], inspect(cls))

        if len(mapper.primary_key) != 1:
            raise DataError(f"{cls.__name__} has a composite primary key")

        pk = mapper.primary_key[0]
        objs = cast(
            list[Self],
            (
                (
                    await session.execute(
                        update(cls).where(pk.in_(pks)).values(**data).returning()
                    )
                )
                .scalars()
                .all()
            ),
        )

        await session.flush()
        for obj in objs:
            await session.refresh(obj)

        return objs

    @classmethod
    @handle_sqlalchemy_errors("repository.delete_one")
    async def delete_one(cls, session: AsyncSession, **filters: object) -> None:
        try:
            mapper = cast(Mapper[Self], inspect(cls))
            for key in filters:
                if key not in mapper.columns:
                    raise DataError(f"column '{key}' not found in {cls.__name__}")

            stmt = select(cls)
            for key, value in filters.items():
                stmt = stmt.where(getattr(cls, key) == value)

            instance = (await session.execute(stmt)).scalar_one()

            if isinstance(instance, SoftDeleteable):
                instance.is_deleted = True
            else:
                await session.delete(instance)

            await session.flush()

        except NoResultFound as e:
            raise EntityDoesNotExistError(f"{cls.__name__} not found") from e

    @classmethod
    @handle_sqlalchemy_errors("repository.delete_many")
    async def delete_many(cls, session: AsyncSession, pks: Sequence[str | int]) -> None:
        mapper = cast(Mapper[Self], inspect(cls))

        if len(mapper.primary_key) != 1:
            raise DataError(f"{cls.__name__} has a composite primary key")

        pk = mapper.primary_key[0]
        if "is_deleted" in mapper.columns:
            logger.info(
                "repository_soft_delete_many",
                entity=cls.__name__,
                primary_key=str(pk),
            )

            stmt = (
                update(cls)
                .where(pk.in_(pks), not_(mapper.columns["is_deleted"]))
                .values(is_deleted=True)
            )

            if "is_active" in mapper.columns:
                stmt = stmt.values(is_active=False)

            if "deleted_at" in mapper.columns:
                stmt = stmt.values(deleted_at=func.now())

            _ = await session.execute(stmt)

        else:
            logger.info(
                "repository_hard_delete_many",
                entity=cls.__name__,
                primary_key=str(pk),
            )
            _ = await session.execute(delete(cls).where(pk.in_(pks)))

    @classmethod
    @handle_sqlalchemy_errors("repository.get_one")
    async def get_one(
        cls,
        session: AsyncSession,
        include: list[ORMOption] | None = None,
        **filters: object,
    ) -> Self:
        if not filters:
            raise EntityDoesNotExistError("no filter parameters provided")

        stmt = select(cls)
        for key, value in filters.items():
            stmt = stmt.where(
                cast(InstrumentedAttribute[object], getattr(cls, key)) == value
            )

        if include:
            stmt = stmt.options(*include)

        instance = await session.scalar(stmt)

        if instance is None:
            raise EntityDoesNotExistError(f"{cls.__name__} not found")

        return instance

    @classmethod
    @handle_sqlalchemy_errors("repository.get_many")
    async def get_many(
        cls,
        session: AsyncSession,
        *,
        load_options: list[ORMOption] | None = None,
        order_by: UnaryExpression[object] | None = None,
        **filters: object,
    ) -> list[Self]:
        stmt = select(cls)

        for key, value in filters.items():
            stmt = stmt.where(
                cast(InstrumentedAttribute[object], getattr(cls, key)) == value
            )

        if load_options:
            stmt = stmt.options(*load_options)

        if order_by is not None:
            stmt = stmt.order_by(order_by)

        result = await session.execute(stmt)
        return list(result.scalars().all())

    @classmethod
    @handle_sqlalchemy_errors("repository.get_many_by_attr")
    async def get_many_by_attr(
        cls,
        session: AsyncSession,
        key: str,
        attrs: list[str] | list[int],
        *,
        load_options: list[ORMOption] | None = None,
        order_by: UnaryExpression[object] | None = None,
        **params: object,
    ) -> Sequence[Self]:
        mapper = cast(Mapper[Self], inspect(cls))
        stmt = select(cls)

        if key not in mapper.columns:
            raise DataError(f"no column '{key}' on {cls.__name__}")

        if attrs:
            stmt = stmt.where(
                cast(InstrumentedAttribute[object], getattr(cls, key)).in_(attrs)
            )

        for key, value in params.items():
            stmt = stmt.where(
                cast(InstrumentedAttribute[object], getattr(cls, key)) == value
            )

        if load_options:
            stmt = stmt.options(*load_options)

        if order_by is not None:
            stmt = stmt.order_by(order_by)

        return list((await session.scalars(stmt)).all())

    @classmethod
    @handle_sqlalchemy_errors("repository.exists")
    async def is_exists(cls, session: AsyncSession, **kwargs: object) -> bool:
        stmt = select(cls).where(
            *[
                cast(InstrumentedAttribute[object], getattr(cls, key)) == value
                for key, value in kwargs.items()
            ]
        )

        return bool(await session.scalar(stmt))

    @classmethod
    @handle_sqlalchemy_errors("repository.count")
    async def count(cls, session: AsyncSession, **filters: object) -> int:
        if isinstance(cls, Countable):
            stmt = select(func.count(cast(Column[object], cls.id)))

        else:
            stmt = select(func.count())

        for key, value in filters.items():
            attr = cast(InstrumentedAttribute[object], getattr(cls, key))
            stmt = stmt.where(attr == value)

        return int(await session.scalar(stmt) or 0)

    @classmethod
    @handle_sqlalchemy_errors("repository.aggregate_grouped")
    async def aggregate_grouped(
        cls,
        session: AsyncSession,
        *,
        group_by_exprs: list[ColumnElement[Any]],
        metrics: dict[str, ColumnElement[Any]],
        from_clause: FromClause | None = None,
        where_clauses: list[ColumnElement[bool]] | None = None,
        order_by_exprs: list[ColumnElement[Any] | UnaryExpression[Any]] | None = None,
    ) -> list[dict[str, Any]]:
        columns: list[ColumnElement[Any]] = [
            *group_by_exprs,
            *[expr.label(alias) for alias, expr in metrics.items()],
        ]

        stmt: Select[Any] = (
            select(*columns)
            if from_clause is None
            else select(*columns).select_from(from_clause)
        )

        if where_clauses:
            stmt = stmt.where(*where_clauses)

        stmt = stmt.group_by(*group_by_exprs)

        if order_by_exprs:
            stmt = stmt.order_by(*order_by_exprs)

        result = await session.execute(stmt)
        return [dict(row._mapping) for row in result.all()]

    @classmethod
    @handle_sqlalchemy_errors("repository.ticket_report_data")
    async def get_ticket_report_data(
        cls,
        session: AsyncSession,
        *,
        start_at: datetime | None = None,
        end_before: datetime | None = None,
        include_tickets: bool = True,
    ) -> dict[str, Any]:
        from app.core.database.models import Agents, Users

        filters: list[ColumnElement[bool]] = []
        if start_at is not None:
            filters.append(cls.date_created >= start_at)
        if end_before is not None:
            filters.append(cls.date_created < end_before)

        total = func.count(cls.id)
        summary_stmt = select(
            total.label("total_tickets"),
            func.count(case((cls.status == "OPEN", 1))).label("open_tickets"),
            func.count(case((cls.status == "RESOLVED", 1))).label("resolved_tickets"),
            func.count(case((cls.assigned_agent_id.is_(None), 1))).label(
                "unassigned_tickets"
            ),
        ).where(*filters)
        summary = dict((await session.execute(summary_stmt)).mappings().one())

        status_stmt = (
            select(cls.status.label("label"), total.label("count"))
            .where(*filters)
            .group_by(cls.status)
            .order_by(cls.status)
        )
        category_stmt = (
            select(cls.category.label("label"), total.label("count"))
            .where(*filters)
            .group_by(cls.category)
            .order_by(cls.category)
        )
        agent_stmt = (
            select(
                Agents.id.label("id"),
                Agents.first_name.label("first_name"),
                Agents.last_name.label("last_name"),
                total.label("count"),
            )
            .select_from(cls)
            .join(Agents, cls.assigned_agent_id == Agents.id)
            .where(*filters)
            .group_by(Agents.id, Agents.first_name, Agents.last_name)
            .order_by(total.desc(), Agents.last_name, Agents.first_name)
        )

        created_month = func.date_trunc("month", cls.date_created)
        created_activity_stmt = (
            select(
                created_month.label("month"),
                total.label("created"),
            )
            .where(*filters)
            .group_by(created_month)
            .order_by(created_month)
        )
        resolved_filters: list[ColumnElement[bool]] = [cls.resolved_date.is_not(None)]
        if start_at is not None:
            resolved_filters.append(cls.resolved_date >= start_at)
        if end_before is not None:
            resolved_filters.append(cls.resolved_date < end_before)
        resolved_month = func.date_trunc("month", cls.resolved_date)
        resolved_activity_stmt = (
            select(
                resolved_month.label("month"),
                total.label("resolved"),
            )
            .where(*resolved_filters)
            .group_by(resolved_month)
            .order_by(resolved_month)
        )

        tickets_stmt = (
            select(
                cls.id.label("id"),
                cls.title.label("title"),
                cls.status.label("status"),
                cls.category.label("category"),
                cls.priority.label("priority"),
                cls.date_created.label("date_created"),
                cls.date_updated.label("date_updated"),
                cls.resolved_date.label("resolved_date"),
                Users.first_name.label("requester_first_name"),
                Users.last_name.label("requester_last_name"),
                Agents.first_name.label("agent_first_name"),
                Agents.last_name.label("agent_last_name"),
            )
            .select_from(cls)
            .join(Users, cls.requester_id == Users.id)
            .outerjoin(Agents, cls.assigned_agent_id == Agents.id)
            .where(*filters)
            .order_by(cls.date_created.desc(), cls.id.desc())
        )

        status_rows = (await session.execute(status_stmt)).mappings().all()
        category_rows = (await session.execute(category_stmt)).mappings().all()
        agent_rows = (await session.execute(agent_stmt)).mappings().all()
        created_activity_rows = (
            (await session.execute(created_activity_stmt)).mappings().all()
        )
        resolved_activity_rows = (
            (await session.execute(resolved_activity_stmt)).mappings().all()
        )
        activity_by_month: dict[datetime, dict[str, int]] = {}
        for row in created_activity_rows:
            activity_by_month[row["month"]] = {
                "created": int(row["created"]),
                "resolved": 0,
            }
        for row in resolved_activity_rows:
            activity_by_month.setdefault(row["month"], {"created": 0, "resolved": 0})[
                "resolved"
            ] = int(row["resolved"])
        ticket_rows = (
            (await session.execute(tickets_stmt)).mappings().all()
            if include_tickets
            else []
        )

        return {
            "summary": {key: int(value or 0) for key, value in summary.items()},
            "by_status": [
                {"label": str(row["label"]), "count": int(row["count"])}
                for row in status_rows
            ],
            "by_category": [
                {"label": str(row["label"]), "count": int(row["count"])}
                for row in category_rows
            ],
            "by_agent": [
                {
                    "label": f"{row['first_name']} {row['last_name']}",
                    "count": int(row["count"]),
                }
                for row in agent_rows
            ],
            "activity": [
                {
                    "month": month,
                    **counts,
                }
                for month, counts in sorted(activity_by_month.items())
            ],
            "tickets": [
                {
                    "id": row["id"],
                    "title": row["title"],
                    "status": row["status"],
                    "category": row["category"],
                    "priority": row["priority"],
                    "requester_name": (
                        f"{row['requester_first_name']} {row['requester_last_name']}"
                    ),
                    "assigned_agent_name": (
                        f"{row['agent_first_name']} {row['agent_last_name']}"
                        if row["agent_first_name"] is not None
                        else None
                    ),
                    "date_created": row["date_created"],
                    "date_updated": row["date_updated"],
                    "resolved_date": row["resolved_date"],
                }
                for row in ticket_rows
            ],
        }

    @classmethod
    @handle_sqlalchemy_errors("repository.claim_ticket")
    async def claim_ticket(
        cls,
        session: AsyncSession,
        *,
        ticket_id: int,
        agent_id: int,
    ) -> Self | None:
        stmt = (
            update(cls)
            .where(cls.id == ticket_id, cls.assigned_agent_id.is_(None))
            .values(assigned_agent_id=agent_id)
            .returning(cls)
        )
        ticket = (await session.execute(stmt)).scalar_one_or_none()
        if ticket is not None:
            await session.refresh(ticket)
        return ticket
