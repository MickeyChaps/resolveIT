from collections.abc import Awaitable, Callable
from functools import wraps
from typing import ParamSpec, TypeVar

from sqlalchemy.exc import (
    IntegrityError as DBIntegrityError,
)
from sqlalchemy.exc import (
    NoResultFound,
    SQLAlchemyError,
)

from app.core.exceptions.exceptions import (
    DatabaseConnectionError,
    EntityDoesNotExistError,
    IntegrityError,
    format_db_integrity_error,
)
from app.core.logging.logger import get_logger

logger = get_logger(__name__)

P = ParamSpec("P")
R = TypeVar("R")


def handle_sqlalchemy_errors(
    operation: str,
) -> Callable[[Callable[P, Awaitable[R]]], Callable[P, Awaitable[R]]]:
    """Convert SQLAlchemy errors into their corresponding application errors."""

    def decorator(function: Callable[P, Awaitable[R]]) -> Callable[P, Awaitable[R]]:
        @wraps(function)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            entity = args[0].__name__ if args and isinstance(args[0], type) else None
            try:
                return await function(*args, **kwargs)

            except DBIntegrityError as exc:
                logger.warning(
                    "database_integrity_error",
                    operation=operation,
                    entity=entity,
                    error_type=type(exc).__name__,
                    error=str(exc),
                )
                raise IntegrityError(format_db_integrity_error(exc)) from exc

            except NoResultFound as exc:
                logger.info(
                    "database_entity_not_found",
                    operation=operation,
                    entity=entity,
                    error_type=type(exc).__name__,
                )
                detail = f"{entity} not found" if entity else "entity not found"
                raise EntityDoesNotExistError(detail) from exc

            except SQLAlchemyError as exc:
                log_context = {
                    "operation": operation,
                    "error_type": type(exc).__name__,
                    "error": str(exc),
                }

                if entity:
                    log_context["entity"] = entity

                logger.error("database_operation_failed", **log_context)
                raise DatabaseConnectionError() from exc

        return wrapper

    return decorator
