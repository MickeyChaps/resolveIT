import resend

from app.core.exceptions.exceptions import ExternalServiceError
from app.core.settings import app_settings

resend.api_key = app_settings.RESEND_API_KEY


def send_email(to_email: str, subject: str, text: str) -> dict:
    params: resend.Emails.SendParams = {
        "from": app_settings.EMAIL_FROM,
        "to": [to_email],
        "subject": subject,
        "text": text,
    }
    return resend.Emails.send(params)


def send_password_reset_email(to_email: str, token: str) -> dict:
    if not app_settings.FRONTEND_URL:
        raise ExternalServiceError("Frontend URL is not configured.")
    reset_url = f"{app_settings.FRONTEND_URL.rstrip('/')}/reset-password?token={token}"
    return send_email(
        to_email=to_email,
        subject="Reset your password",
        text=f"Use the following link to reset your password: {reset_url}",
    )
