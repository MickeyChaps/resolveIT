from unittest.mock import patch

import pytest
from resend.exceptions import ResendError

from app.core.exceptions.exceptions import ExternalServiceError
from app.core.services import email as email_service
from app.core.settings import app_settings


def test_password_reset_email_uses_configured_sender_and_reset_url() -> None:
    response = {"id": "test-email-id"}
    with patch.object(
        email_service.resend.Emails, "send", return_value=response
    ) as send:
        result = email_service.send_password_reset_email(
            "recipient@example.test", "reset-token"
        )

    frontend_url = app_settings.FRONTEND_URL
    assert frontend_url is not None
    assert result is None
    params = send.call_args.args[0]
    assert params["from"] == app_settings.EMAIL_FROM
    assert params["to"] == ["recipient@example.test"]
    assert params["subject"] == "Reset your password"
    assert params["text"].endswith(
        f"{frontend_url.rstrip('/')}/reset-password?token=reset-token"
    )


def test_provider_rejection_raises_service_error() -> None:
    provider_error = ResendError(
        code=422,
        error_type="validation_error",
        message="sender is not verified",
        suggested_action="verify the sender",
    )
    with (
        patch.object(email_service.resend.Emails, "send", side_effect=provider_error),
        pytest.raises(ExternalServiceError, match="email provider"),
    ):
        email_service.send_email(
            "recipient@example.test", "Reset your password", "reset link"
        )


def test_background_password_reset_failure_is_logged_without_escaping() -> None:
    with (
        patch.object(
            email_service,
            "send_email",
            side_effect=ExternalServiceError("provider rejected message"),
        ),
        patch.object(email_service.logger, "error") as log_error,
    ):
        email_service.send_password_reset_email(
            "recipient@example.test", "reset-token"
        )

    log_error.assert_called_once()
    assert log_error.call_args.args[0] == "password_reset_email_failed"
