"""Small SMTP adapter for account verification and password recovery."""
import os
import smtplib
import ssl
from email.message import EmailMessage


def send_account_email(recipient, subject, body):
    """Send a plain-text account email using deployment environment settings."""
    host = os.environ.get('SMTP_HOST')
    sender = os.environ.get('SMTP_FROM')
    if not host or not sender:
        raise RuntimeError('Account email is not configured. Set SMTP_HOST and SMTP_FROM.')
    port = int(os.environ.get('SMTP_PORT', '587'))
    username = os.environ.get('SMTP_USERNAME')
    password = os.environ.get('SMTP_PASSWORD')
    use_ssl = os.environ.get('SMTP_USE_SSL', '').lower() in {'1', 'true', 'yes'}
    use_starttls = os.environ.get('SMTP_USE_STARTTLS', 'true').lower() in {'1', 'true', 'yes'}
    message = EmailMessage()
    message['From'] = sender
    message['To'] = recipient
    message['Subject'] = subject
    message.set_content(body)
    context = ssl.create_default_context()
    client_class = smtplib.SMTP_SSL if use_ssl else smtplib.SMTP
    with client_class(host, port, timeout=15, context=context) if use_ssl else client_class(host, port, timeout=15) as server:
        if use_starttls and not use_ssl:
            server.starttls(context=context)
        if username:
            server.login(username, password or '')
        server.send_message(message)
