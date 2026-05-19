"""
SendGrid email integration for sending customer notifications.
"""

import asyncio

from config import settings


async def send_email_async(
    recipient_email: str,
    subject: str,
    body: str,
    html_template: str = None,
) -> bool:
    """Send email via SendGrid asynchronously."""
    if not settings.SENDGRID_API_KEY:
        print("⚠️  SendGrid API key not configured")
        return False

    try:
        # Import here to avoid dependency if not configured
        from sendgrid import SendGridAPIClient
        from sendgrid.helpers.mail import Mail, Content, Email, To

        sg = SendGridAPIClient(settings.SENDGRID_API_KEY)

        message = Mail(
            from_email=settings.SENDGRID_FROM_EMAIL or "noreply@a2a.local",
            to_emails=recipient_email,
            subject=subject,
            plain_text_content=body,
            html_content=html_template or body,
        )

        # Send in thread pool to avoid blocking
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(None, lambda: sg.send(message))

        return 200 <= response.status_code < 300
    except ImportError:
        print("⚠️  sendgrid package not installed")
        return False
    except Exception as e:
        print(f"⚠️  Failed to send email: {e}")
        return False


def send_email_sync(
    recipient_email: str,
    subject: str,
    body: str,
    html_template: str = None,
) -> bool:
    """Send email via SendGrid synchronously (for Celery tasks)."""
    if not settings.SENDGRID_API_KEY:
        print("⚠️  SendGrid API key not configured")
        return False

    try:
        from sendgrid import SendGridAPIClient
        from sendgrid.helpers.mail import Mail

        sg = SendGridAPIClient(settings.SENDGRID_API_KEY)

        message = Mail(
            from_email=settings.SENDGRID_FROM_EMAIL or "noreply@a2a.local",
            to_emails=recipient_email,
            subject=subject,
            plain_text_content=body,
            html_content=html_template or body,
        )

        response = sg.send(message)
        return 200 <= response.status_code < 300
    except ImportError:
        print("⚠️  sendgrid package not installed")
        return False
    except Exception as e:
        print(f"⚠️  Failed to send email: {e}")
        return False
