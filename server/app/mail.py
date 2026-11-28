"""Sending the sign-in code by email, through Gmail or any other SMTP server.

In .env: SMTP_USER (the Gmail address) and SMTP_PASSWORD (a Google app password, not the
account password: Google Account > Security > 2-Step Verification > App passwords). Optional:
SMTP_HOST (default smtp.gmail.com), SMTP_PORT (default 587) and MAIL_FROM.

Without SMTP_USER the code is written to the server's terminal instead, so sign-in can be
tried on this Mac before email is set up.
"""
import logging
import smtplib
import ssl
from email.message import EmailMessage

from .config import MAIL_FROM, SMTP_HOST, SMTP_PASSWORD, SMTP_PORT, SMTP_USER
from .sign_in import CODE_MINUTES

log = logging.getLogger("uvicorn.error")


def code_message(to: str, code: str) -> EmailMessage:
    msg = EmailMessage()
    msg["Subject"] = f"Your PuzzlePeak code: {code}"
    msg["From"] = f"PuzzlePeak <{MAIL_FROM or SMTP_USER}>"
    msg["To"] = to
    msg.set_content(f"Your PuzzlePeak sign-in code is {code}\n\n"
                    f"It works once, for the next {CODE_MINUTES} minutes.\n"
                    "If you didn't ask for it, you can ignore this email.\n")
    return msg


def send_code(to: str, code: str) -> None:
    if not SMTP_USER:
        log.warning("Sign-in code for %s: %s (set SMTP_USER and SMTP_PASSWORD in .env to email it)", to, code)
        return
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=20) as s:
        s.starttls(context=ssl.create_default_context())
        s.login(SMTP_USER, SMTP_PASSWORD)
        s.send_message(code_message(to, code))
