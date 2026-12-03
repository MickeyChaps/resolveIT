import contextlib
from typing import ClassVar

from sqlalchemy import URL, MetaData
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.exceptions.exceptions import DatabaseConnectionError, ExternalServiceError
from app.core.logging.logger import get_logger
from app.core.settings import db_settings

logger = get_logger(__name__)

database_url = URL.create(
    "postgresql+psycopg",
    username=db_settings.DB_USERNAME,
    password=db_settings.DB_PASSWORD,
    host=db_settings.DB_HOSTNAME,
    port=db_settings.DB_PORT,
    database=db_settings.DB_NAME,
)


class DatabaseSessionManager:
    def __init__(self, db_url: str | URL):
        self.engine: AsyncEngine | None = create_async_engine(
            db_url,
            pool_pre_ping=True,  # Test connections before use
            pool_recycle=300,  # Recycle every 5 minutes
            pool_size=1,  # Single connection for Lambda
            max_overflow=0,  # No overflow connections
        )
        self.session_maker: async_sessionmaker[AsyncSession] | None = (
            async_sessionmaker(
                autocommit=False,
                autoflush=False,
                expire_on_commit=False,
                bind=self.engine,
            )
        )

    async def close(self):
        if not self.engine:
            logger.error("Engine is not available")
            raise DatabaseConnectionError()

        await self.engine.dispose()
        self.engine = None
        self.session_maker = None

    @contextlib.asynccontextmanager
    async def connect(self):
        if not self.engine:
            logger.error("Engine is not available")
            raise DatabaseConnectionError()

        async with self.engine.begin() as conn:
            try:
                yield conn

            except SQLAlchemyError as e:
                await conn.rollback()
                logger.error("failed to connect", error=str(e))
                raise DatabaseConnectionError() from e

    @contextlib.asynccontextmanager
    async def session(self):
        if not self.session_maker:
            logger.error("Sessionmaker is not available")
            raise ExternalServiceError()

        session = self.session_maker()
        try:
            yield session

        except SQLAlchemyError as e:
            await session.rollback()
            logger.error("failed to get session", error=str(e))
            raise ExternalServiceError() from e

        finally:
            await session.close()


session_manager = DatabaseSessionManager(database_url)


async def get_db():
    async with session_manager.session() as session:
        yield session


async def close_db():
    await session_manager.close()


class Base(DeclarativeBase):
    metadata: ClassVar[MetaData] = MetaData(schema=db_settings.DB_SCHEMA)
