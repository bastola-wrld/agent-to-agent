"""
Customer Service Agent — reads complaints/queries, applies policy context
from RAG, generates a customer response draft, and decides on escalation.
"""

from agents.base_agent import BaseAgent
from database import Order, AsyncSessionLocal
from sqlalchemy import select
from sqlalchemy.orm import selectinload


class CustomerAgent(BaseAgent):
    agent_name = "customer_service_agent"
    system_prompt = (
        "You handle customer complaints and queries by applying company policy, "
        "generating empathetic response drafts, and deciding when escalation to a human is needed."
    )

    async def _get_db_context(self, task: str, order_id: int | None) -> str:
        async with AsyncSessionLocal() as db:
            try:
                lines = []

                if order_id:
                    result = await db.execute(
                        select(Order)
                        .options(
                            selectinload(Order.customer),
                            selectinload(Order.payment),
                            selectinload(Order.shipment),
                            selectinload(Order.items).selectinload(
                                Order.items.property.mapper.class_.product
                            ),
                        )
                        .filter(Order.id == order_id)
                    )
                    order = result.scalar_one_or_none()
                    if order:
                        customer = order.customer
                        lines.append(
                            f"Customer: {customer.name} ({customer.email})"
                            if customer
                            else "Customer: Unknown"
                        )
                        lines.append(
                            f"Order {order.id}: status={order.status}, total=£{order.total:.2f}, created={order.created_at}"
                        )

                        if order.payment:
                            pay = order.payment
                            lines.append(
                                f"Payment: {pay.status} via {pay.gateway}, £{pay.amount:.2f}"
                            )
                        if order.shipment:
                            ship = order.shipment
                            lines.append(
                                f"Shipment: {ship.status}, {ship.carrier}, tracking={ship.tracking_number}"
                            )

                        # Items
                        for item in order.items:
                            lines.append(
                                f"  Item: {item.product.name if item.product else 'Unknown'} x{item.quantity} @ £{item.unit_price:.2f}"
                            )
                else:
                    # Recent orders with issues
                    result = await db.execute(
                        select(Order)
                        .options(selectinload(Order.customer))
                        .filter(Order.status.in_(["pending", "failed", "shipped"]))
                        .order_by(Order.created_at.desc())
                        .limit(5)
                    )
                    recent_orders = result.scalars().all()

                    lines.append("Recent orders with potential issues:")
                    for o in recent_orders:
                        lines.append(
                            f"  Order {o.id}: {o.status}, £{o.total:.2f}, customer={o.customer.name if o.customer else 'N/A'}"
                        )

                return "\n".join(lines) if lines else "No relevant customer data found."
            except Exception as e:
                return f"DB error: {e}"

    def _build_prompt(self, task: str, rag_context: str, db_context: str) -> str:
        base = super()._build_prompt(task, rag_context, db_context)
        return base.replace(
            '"confidence": 0.0\n}}',
            '"confidence": 0.0,\n  "resolution": "what will be done",\n  "response_draft": "the message to send to the customer",\n  "escalate_flag": false\n}}',
        )
