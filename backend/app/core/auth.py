from datetime import datetime, timedelta, timezone
from typing import Any

from jose import JWTError, jwt
from jwt.exceptions import PyJWTError
from pydantic import BaseModel

from app.core.logging import logger
from app.core.settings import app_settings
from app.core.exceptions.exceptions import InvalidTokenError, ExternalServiceError


class AccessTokenData(BaseModel):
  email: str

def create_access_token(
    data: AccessTokenData,
    expires_delta: timedelta | None = None,
    extra_claims: dict[str, Any] | None = None,
) -> str:

  payload = data.model_dump()
  now = datetime.now(timezone.utc)
  expire = now + (
      expires_delta
      if expires_delta is not None
      else timedelta(minutes=app_settings.access_token_expire_minutes)
  )

  try:
    payload.update({"exp": expire, "iat": now, "sub": data.email})
    encoded_jwt = jwt.encode(claims=payload, key=app_settings.jwt_secret_key.get_secret_value(), algorithm=app_settings.jwt_algorithm)
    return encoded_jwt

  except JWTError as e:
    logger.error("Token creation failed: %s", e)
    raise ExternalServiceError()
  

def get_email_from_token(token: str) -> str:
  secret = app_settings.jwt_secret_key if hasattr(app_settings, "jwt_secret_key") else app_settings.jwt_secret_key.get_secret_value()
  try:
    payload = jwt.decode(
        token,
        secret,
        algorithms=[app_settings.jwt_algorithm],
    )
  except PyJWTError as exc:
    logger.error("Token validation failed: %s", exc)
    raise InvalidTokenError("Could not validate credentials") from exc

  email = payload.get("sub")
  if not isinstance(email, str) or not email.strip():
    raise InvalidTokenError("Token subject is missing or invalid")

  return email