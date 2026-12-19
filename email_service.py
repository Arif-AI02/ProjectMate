# Sends project reports by email.
# Uses SMTP and credentials from environment variables.

"""SMTP delivery using TLS and environment credentials."""
import os
import ssl
import smtplib
from email.message import EmailMessage


def send(subject, body):
    # Send an email using the configured SMTP account.
    names = ['PM_SMTP_HOST', 'PM_SMTP_USER', 'PM_SMTP_PASSWORD', 'PM_EMAIL_TO']
    host, user, password, to = [os.environ.get(n) for n in names]
    if not all((host, user, password, to)):
        raise ValueError('Set SMTP environment variables before enabling email')
    msg = EmailMessage()
    msg['From'] = user
    msg['To'] = to
    msg['Subject'] = subject
    msg.set_content(body)
    with smtplib.SMTP_SSL(host, int(os.getenv('PM_SMTP_PORT', '465')), context=ssl.create_default_context(), timeout=30) as client:
        client.login(user, password)
        if client.send_message(msg):
            raise RuntimeError('Recipient rejected')
