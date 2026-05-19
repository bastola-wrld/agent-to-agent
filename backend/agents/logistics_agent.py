"""
Logistics Agent — checks shipment tracking status, flags delayed or
lost shipments, and suggests carrier escalation or rerouting actions.
"""

from datetime import datetime, timezone

from agents.base_agent import BaseAgent
from database import Order, Shipment, AsyncSessionLocal
from sqlalchemy import select
from sqlalchemy.orm import selectinload


class LogisticsAgent(BaseAgent):
    agent_name = "logistics_agent"
    system_prompt = (
        "You track shipments, identify delays and lost packages, "
        "and recommend carrier escalation or customer compensation actions."
    )

    async def _get_db_context(self, task: str, order_id: int | None) -> str:
        async with AsyncSessionLocal() as db:
            try:
                lines = []
                now = datetime.now(timezone.utc).replace(tzinfo=None)

                if order_id:
                    result = await db.execute(
                        select(Order)
                        .options(
                            selectinload(Order.customer), selectinload(Order.shipment)
                        )
                        .filter(Order.id == order_id)
                    )
                    order = result.scalar_one_or_none()
                    if order:
                        lines.append(
                            f"Order {order.id}: status={order.status}, customer={order.customer.name if order.customer else 'N/A'}"
                        )
                        ship = order.shipment
                        if ship:
                            days_in_transit = None
                            if ship.dispatched_at:
                                delta = now - ship.dispatched_at
                                days_in_transit = delta.days

                            overdue = ""
                            if ship.estimated_at and not ship.delivered_at:
                                if now > ship.estimated_at:
                                    overdue = f" *** OVERDUE by {(now - ship.estimated_at).days} day(s) ***"

                            lines.append(
                                f"Shipment: status={ship.status}, carrier={ship.carrier}, "
                                f"tracking={ship.tracking_number or 'N/A'}, "
                                f"dispatched={ship.dispatched_at}, "
                                f"estimated={ship.estimated_at}{overdue}, "
                                f"days_in_transit={days_in_transit}, "
                                f"delivered={ship.delivered_at or 'Not delivered'}"
                            )
                        else:
                            lines.append("Shipment: No shipment record found.")
                else:
                    # Show all in-transit and delayed shipments
                    result = await db.execute(
                        select(Shipment)
                        .options(
                            selectinload(Shipment.order).selectinload(Order.customer)
                        )
                        .filter(
                            Shipment.status.in_(["in_transit", "lost", "processing"])
                        )
                        .limit(10)
                    )
                    shipments = result.scalars().all()

                    lines.append("Active shipments requiring attention:")
                    for ship in shipments:
                        order = ship.order
                        customer = (
                            order.customer.name
                            if order and order.customer
                            else "Unknown"
                        )
                        overdue = ""
                        if ship.estimated_at and not ship.delivered_at:
                            if now > ship.estimated_at:
                                overdue = f" OVERDUE {(now - ship.estimated_at).days}d"
                        lines.append(
                            f"  Order {ship.order_id} ({customer}): {ship.carrier} {ship.tracking_number} "
                            f"status={ship.status}{overdue}"
                        )

                return "\n".join(lines) if lines else "No relevant shipment data found."
            except Exception as e:
                return f"DB error: {e}"

    def _build_prompt(self, task: str, rag_context: str, db_context: str) -> str:
        base = super()._build_prompt(task, rag_context, db_context)
        return base.replace(
            '"confidence": 0.0\n}}',
            '"confidence": 0.0,\n  "tracking_number": "tracking or null",\n  "carrier": "carrier or null",\n  "eta": "estimated resolution date or null"\n}}',
        )
