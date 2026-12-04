import pytest

from app.core.auth import (
    AccessTokenData,
    create_access_token,
    get_token_claims,
    hash_password,
    verify_password,
)
from app.core.exceptions.exceptions import InvalidTokenError


def test_access_token_preserves_actor_type() -> None:
    token = create_access_token(
        AccessTokenData(email="agent@example.com", actor_type="agent")
    )

    claims = get_token_claims(token)

    assert claims["sub"] == "agent@example.com"
    assert claims["actor_type"] == "agent"


def test_password_hash_verifies_only_the_original_password() -> None:
    hashed_password = hash_password("CorrectHorseBattery9")

    assert verify_password("CorrectHorseBattery9", hashed_password)
    assert not verify_password("incorrect", hashed_password)


def test_invalid_access_token_raises_domain_error() -> None:
    with pytest.raises(InvalidTokenError):
        get_token_claims("invalid")
