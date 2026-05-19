"""
Celery Worker — Background task processing for agents and scheduled jobs.
"""

from celery import Celery
from celery.schedules import crontab
from config import settings
import asyncio

app = Celery(
    "a2a_worker",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
)

app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    # Configure maxmemory-policy allkeys-lru on Redis for Celery via Broker Transport options if needed
    # but that's a Redis server config, usually done on Redis itself.
)

# Scheduled tasks (Celery Beat)
app.conf.beat_schedule = {
    "check-low-stock-hourly": {
        "task": "worker.check_low_stock",
        "schedule": crontab(minute=0),  # every hour
    },
    "flag-stale-shipments-6h": {
        "task": "worker.flag_stale_shipments",
        "schedule": crontab(minute=0, hour="*/6"),  # every 6 hours
    },
    "reindex-rag-nightly": {
        "task": "worker.reindex_rag",
        "schedule": crontab(minute=0, hour=2),  # every night at 2am
    },
}


# Wrapper to run async tasks synchronously in Celery
def run_async(coro):
    return asyncio.run(coro)


@app.task(name="worker.run_inventory_agent")
def run_inventory_agent(task: str, order_id: int | None = None):
    from agents.inventory_agent import InventoryAgent

    agent = InventoryAgent()
    return run_async(agent.run(task, order_id))


@app.task(name="worker.run_payment_agent")
def run_payment_agent(task: str, order_id: int | None = None):
    from agents.payment_agent import PaymentAgent

    agent = PaymentAgent()
    return run_async(agent.run(task, order_id))


@app.task(name="worker.run_logistics_agent")
def run_logistics_agent(task: str, order_id: int | None = None):
    from agents.logistics_agent import LogisticsAgent

    agent = LogisticsAgent()
    return run_async(agent.run(task, order_id))


@app.task(name="worker.run_customer_service_agent")
def run_customer_service_agent(task: str, order_id: int | None = None):
    from agents.customer_agent import CustomerAgent

    agent = CustomerAgent()
    return run_async(agent.run(task, order_id))


@app.task(name="worker.run_analytics_agent")
def run_analytics_agent(task: str, order_id: int | None = None):
    from agents.analytics_agent import AnalyticsAgent

    agent = AnalyticsAgent()
    return run_async(agent.run(task, order_id))


@app.task(name="worker.run_notification_agent")
def run_notification_agent(
    task: str, order_id: int | None = None, agent_results: list = None
):
    from agents.notification_agent import NotificationAgent

    agent = NotificationAgent()
    return run_async(agent.run(task, order_id, agent_results))


@app.task(name="worker.deliver_webhook")
def deliver_webhook(webhook_id: int, payload: dict, attempt: int = 1):
    """Deliver webhook with exponential backoff retry."""
    import json
    import hmac
    import hashlib
    import requests
    from database import AsyncSessionLocal, Webhook

    def _deliver():
        loop = asyncio.get_event_loop()
        webhook = loop.run_until_complete(AsyncSessionLocal().get(Webhook, webhook_id))
        if not webhook:
            return {"success": False, "error": "Webhook not found"}

        # Sign payload with HMAC-SHA256
        payload_json = json.dumps(payload)
        signature = hmac.new(
            webhook.secret_key.encode(), payload_json.encode(), hashlib.sha256
        ).hexdigest()

        try:
            response = requests.post(
                webhook.url,
                json=payload,
                headers={
                    "X-Webhook-Signature": signature,
                    "X-Webhook-ID": str(webhook_id),
                    "Content-Type": "application/json",
                },
                timeout=10,
            )

            if response.status_code >= 400:
                # Retry with exponential backoff: 1m, 5m, 15m, 30m max
                if attempt < 5:
                    retry_delays = [60, 300, 900, 1800]
                    delay = retry_delays[attempt - 1]
                    deliver_webhook.apply_async(
                        args=(webhook_id, payload, attempt + 1),
                        countdown=delay,
                    )
                return {
                    "success": False,
                    "status": response.status_code,
                    "retry_attempt": attempt + 1,
                }

            return {"success": True, "status": response.status_code}
        except Exception as e:
            if attempt < 5:
                retry_delays = [60, 300, 900, 1800]
                delay = retry_delays[attempt - 1]
                deliver_webhook.apply_async(
                    args=(webhook_id, payload, attempt + 1),
                    countdown=delay,
                )
            return {"success": False, "error": str(e), "retry_attempt": attempt + 1}

    return _deliver()


# Scheduled tasks implementations
@app.task(name="worker.check_low_stock")
def check_low_stock():
    return run_async(
        run_inventory_agent("Check for low stock across all products", None)
    )


@app.task(name="worker.flag_stale_shipments")
def flag_stale_shipments():
    return run_async(
        run_logistics_agent("Check for stale shipments across all orders", None)
    )


@app.task(name="worker.reindex_rag")
def reindex_rag():
    from rag.indexer import rebuild_index
    from rag.retriever import invalidate_query_engine
    from rag.loader import load_all_documents

    docs = run_async(load_all_documents())
    rebuild_index(docs)
    invalidate_query_engine()
    return f"Reindexed {len(docs)} documents."
