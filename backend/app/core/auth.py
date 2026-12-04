import secrets
import string
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel

from app.core.exceptions.exceptions import ExternalServiceError, InvalidTokenError
from app.core.logging.logger import get_logger
from app.core.settings import app_settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
logger = get_logger(__name__)


def generate_random_password(password_length: int = 8) -> str:
    if password_length < 5:
        raise ValueError("password_length must be at least 5")
    characters = string.ascii_letters + string.digits

    while True:
        password = "".join(secrets.choice(characters) for _ in range(password_length))
        if (
            any(c.islower() for c in password)
            and any(c.isupper() for c in password)
            and sum(c.isdigit() for c in password) >= 3
        ):
            break

    return password


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


class AccessTokenData(BaseModel):
    email: str
    actor_type: Literal[
        "user", "agent", "password_reset", "agent_password_reset"
    ] = "user"


def create_access_token(
    data: AccessTokenData,
    expires_delta: timedelta | None = None,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    payload = data.model_dump()
    payload.update(extra_claims or {})
    now = datetime.now(UTC)
    expire = now + (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=app_settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    payload.update({"exp": expire, "iat": now, "sub": data.email})

    try:
        return jwt.encode(
            claims=payload,
            key=app_settings.JWT_SECRET_KEY.get_secret_value(),
            algorithm=app_settings.JWT_ALGORITHM,
        )
    except JWTError as exc:
        logger.error("token_creation_failed", error=str(exc))
        raise ExternalServiceError() from exc


def get_token_claims(token: str) -> dict[str, Any]:
    try:
        return jwt.decode(
            token,
            app_settings.JWT_SECRET_KEY.get_secret_value(),
            algorithms=[app_settings.JWT_ALGORITHM],
        )
    except JWTError as exc:
        logger.warning("token_validation_failed", error=str(exc))
        raise InvalidTokenError("Could not validate credentials") from exc


def get_email_from_token(token: str) -> str:
    email = get_token_claims(token).get("sub")
    if not isinstance(email, str) or not email.strip():
        raise InvalidTokenError("Token subject is missing or invalid")
    return email
