import resend
from app.core.settings import app_settings

from pathlib import Path
from jinja2 import Environment, FileSystemLoader

resend.api_key = app_settings.RESEND_API_KEY


def send_email(to_email: str, subject: str, text: str) -> dict:
    params: resend.Emails.SendParams = {
        "from": app_settings.EMAIL_FROM,
        "to": [to_email],
        "subject": subject,
        "text": text,
    }
    return resend.Emails.send(params)

templates_dir = Path(__file__).resolve().parent.parent / "templates"
jinja_env = Environment(loader=FileSystemLoader(templates_dir))


def send_password_reset_email(to_email: str, token: str) -> dict:
    reset_url = f"{app_settings.FRONTEND_URL}/reset-password?token={token}"
    
    template = jinja_env.get_template("reset_password.html")
    html_content = template.render(reset_url=reset_url)
    
    params: resend.Emails.SendParams = {
        "from": app_settings.EMAIL_FROM,
        "to": [to_email],
        "subject": "Reset your password",
        "html": html_content,
    }
    return resend.Emails.send(params)
