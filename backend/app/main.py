from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.router import router_handler
from app.core.database.session import close_db
from app.core.exceptions.exceptions import (
    AgentAlreadyExistsError,
    DatabaseConnectionError,
    DataError,
    EntityDoesNotExistError,
    ExternalServiceError,
    InactiveAgentError,
    InactiveUserError,
    IntegrityError,
    InvalidAgentCredentialsError,
    InvalidCredentialsError,
    InvalidOperationError,
    InvalidTokenError,
    ResolveITError,
    TicketAccessDeniedError,
    TicketNotFoundError,
    UnAuthorizedError,
    UserAlreadyExistsError,
    UserNotFoundError,
)
from app.core.logging.logger import configure_logging
from app.core.settings import app_settings

_ERROR_STATUS_CODES = {
    AgentAlreadyExistsError: 409,
    DataError: 422,
    EntityDoesNotExistError: 404,
    ExternalServiceError: 503,
    DatabaseConnectionError: 503,
    InactiveAgentError: 403,
    InactiveUserError: 403,
    IntegrityError: 409,
    InvalidAgentCredentialsError: 401,
    InvalidCredentialsError: 401,
    InvalidOperationError: 400,
    InvalidTokenError: 401,
    TicketAccessDeniedError: 403,
    TicketNotFoundError: 404,
    UnAuthorizedError: 401,
    UserAlreadyExistsError: 409,
    UserNotFoundError: 404,
}


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    configure_logging()
    try:
        yield
    finally:
        await close_db()


app = FastAPI(title="ResolveIT API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=app_settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router_handler)


@app.get("/health", tags=["Health"])
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.exception_handler(ResolveITError)
async def handle_application_error(_: Request, exc: ResolveITError) -> JSONResponse:
    status_code = _ERROR_STATUS_CODES.get(type(exc), 500)
    return JSONResponse(
        status_code=status_code,
        content={"detail": exc.message},
    )
