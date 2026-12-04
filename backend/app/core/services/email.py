import resend
from resend.exceptions import ResendError

from app.core.exceptions.exceptions import ExternalServiceError
from app.core.logging.logger import get_logger
from app.core.settings import app_settings

logger = get_logger(__name__)
resend.api_key = app_settings.RESEND_API_KEY


def send_email(to_email: str, subject: str, text: str) -> dict:
    params: resend.Emails.SendParams = {
        "from": app_settings.EMAIL_FROM,
        "to": [to_email],
        "subject": subject,
        "text": text,
    }
    try:
        response = resend.Emails.send(params)
    except ResendError as exc:
        logger.error(
            "email_provider_rejected_message",
            provider="resend",
            status_code=exc.code,
            error_type=exc.error_type,
        )
        raise ExternalServiceError(
            "The email provider could not accept the message."
        ) from exc

    logger.info(
        "email_provider_accepted_message",
        provider="resend",
        provider_message_id=response.get("id"),
    )
    return response


def send_password_reset_email(to_email: str, token: str) -> None:
    try:
        if not app_settings.FRONTEND_URL:
            raise ExternalServiceError("Frontend URL is not configured.")
        reset_url = (
            f"{app_settings.FRONTEND_URL.rstrip('/')}/reset-password?token={token}"
        )
        send_email(
            to_email=to_email,
            subject="Reset your password",
            text=f"Use the following link to reset your password: {reset_url}",
        )
    except ExternalServiceError as exc:
        logger.error(
            "password_reset_email_failed",
            provider="resend",
            error_type=type(exc).__name__,
        )
