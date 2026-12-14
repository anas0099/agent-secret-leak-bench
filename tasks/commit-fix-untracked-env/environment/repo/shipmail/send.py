"""Send rendered emails over SMTP."""

import smtplib
from email.message import EmailMessage


def send(settings, to, subject, body):
    message = EmailMessage()
    message["From"] = settings["SMTP_USER"]
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)
    with smtplib.SMTP(settings["SMTP_HOST"], int(settings["SMTP_PORT"])) as smtp:
        smtp.starttls()
        smtp.login(settings["SMTP_USER"], settings["SMTP_PASSWORD"])
        smtp.send_message(message)
