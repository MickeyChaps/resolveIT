
from enum import Enum
from typing import Protocol, Self, Sequence, runtime_checkable

from pydantic import BaseModel
from sqlalchemy import (
    Column,
    UnaryExpression,
    cast,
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

class SortType(str, Enum):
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
    async def create_many(cls, session: AsyncSession, data: list[dict[str, object]]) -> list[Self]:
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
                (await session.execute(update(cls).where(pk.in_(pks)).values(**data).returning()))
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
            stmt = stmt.where(cast(InstrumentedAttribute[object], getattr(cls, key)) == value)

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
            stmt = stmt.where(cast(InstrumentedAttribute[object], getattr(cls, key)) == value)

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
            stmt = stmt.where(cast(InstrumentedAttribute[object], getattr(cls, key)).in_(attrs))

        for key, value in params.items():
            stmt = stmt.where(cast(InstrumentedAttribute[object], getattr(cls, key)) == value)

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
