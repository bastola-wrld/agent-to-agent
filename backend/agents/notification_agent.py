"""
Notification Agent — decides if a notification should be sent and which channel.
Integrates with SendGrid for email delivery.
"""

from datetime import datetime, timezone

from agents.base_agent import BaseAgent
from database import AsyncSessionLocal, Customer, Notification
from integrations.sendgrid import send_email_async


class NotificationAgent(BaseAgent):
    agent_name = "notification_agent"
    system_prompt = """You are the Notification Agent. Your job is to decide if a customer notification
is needed based on agent results, and if so, what type (email, push, in_app) and what message.
Always respond with structured JSON containing notify, type, customer_id, subject, and message fields."""

    async def run(
        self, task: str, order_id: int | None = None, agent_results: list = None
    ) -> dict:
        """
        Override run to handle notification decisions.
        agent_results: list of results from other agents to decide if notification needed.
        """
        if not agent_results:
            agent_results = []

        # Build context from agent results
        results_summary = "\n".join(
            [
                f"Agent {r.get('_agent', 'unknown')}: {r.get('details', 'no details')}"
                for r in agent_results
            ]
        )

        full_task = f"""{task}

Previous agent results:
{results_summary}

Decide if a notification should be sent. If yes, specify type (email/push/in_app) and message."""

        result = await super().run(full_task, order_id)

        # If notification is decided, queue it
        if result.get("notify") or result.get("status") == "success":
            await self._queue_notification(
                customer_id=result.get("customer_id"),
                notification_type=result.get("type", "email"),
                subject=result.get("subject", "Order Update"),
                message=result.get("message", ""),
            )

        return result

    async def _queue_notification(
        self,
        customer_id: int,
        notification_type: str,
        subject: str,
        message: str,
    ) -> int | None:
        """Queue a notification in the database."""
        async with AsyncSessionLocal() as db:
            try:
                customer = await db.get(Customer, customer_id)
                if not customer:
                    return None

                notification = Notification(
                    customer_id=customer_id,
                    type=notification_type,
                    subject=subject,
                    body=message,
                    status="pending",
                    created_at=datetime.now(timezone.utc).replace(tzinfo=None),
                )
                db.add(notification)
                await db.commit()
                await db.refresh(notification)

                # If email, try to send immediately
                if notification_type == "email":
                    success = await send_email_async(
                        recipient_email=customer.email,
                        subject=subject,
                        body=message,
                    )
                    if success:
                        notification.status = "sent"
                        notification.sent_at = datetime.now(timezone.utc).replace(
                            tzinfo=None
                        )
                        await db.commit()

                return notification.id
            except Exception as e:
                print(f"⚠️  Failed to queue notification: {e}")
                await db.rollback()
                return None
