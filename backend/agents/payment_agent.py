"""
Payment Agent — checks payment status for orders, handles failed payment
retry logic, initiates refund flows, and logs all transaction actions.
"""

from agents.base_agent import BaseAgent
from database import Order, Payment, AsyncSessionLocal
from sqlalchemy import select
from sqlalchemy.orm import selectinload


class PaymentAgent(BaseAgent):
    agent_name = "payment_agent"
    system_prompt = (
        "You handle payment processing issues including failed payments, refunds, "
        "and retry logic. You analyse payment records and recommend next steps based on policy."
    )

    async def _get_db_context(self, task: str, order_id: int | None) -> str:
        async with AsyncSessionLocal() as db:
            try:
                lines = []

                if order_id:
                    # Targeted order lookup
                    result = await db.execute(
                        select(Order)
                        .options(
                            selectinload(Order.customer), selectinload(Order.payment)
                        )
                        .filter(Order.id == order_id)
                    )
                    order = result.scalar_one_or_none()
                    if order:
                        lines.append(
                            f"Order {order.id}: status={order.status}, total=£{order.total:.2f}, customer={order.customer.name if order.customer else 'N/A'}"
                        )
                        pay = order.payment
                        if pay:
                            lines.append(
                                f"Payment: status={pay.status}, gateway={pay.gateway}, "
                                f"txn_id={pay.transaction_id or 'N/A'}, amount=£{pay.amount:.2f}, "
                                f"attempted={pay.attempted_at}, paid_at={pay.paid_at or 'Not paid'}"
                            )
                        else:
                            lines.append("Payment: No payment record found.")
                else:
                    # Show all failed/pending payments
                    result = await db.execute(
                        select(Payment)
                        .options(
                            selectinload(Payment.order).selectinload(Order.customer)
                        )
                        .filter(Payment.status.in_(["failed", "pending", "refunded"]))
                        .limit(10)
                    )
                    payments = result.scalars().all()

                    lines.append("Payments requiring attention:")
                    for pay in payments:
                        order = pay.order
                        customer = (
                            order.customer.name
                            if order and order.customer
                            else "Unknown"
                        )
                        lines.append(
                            f"  Order {pay.order_id} ({customer}): payment_status={pay.status}, "
                            f"gateway={pay.gateway}, amount=£{pay.amount:.2f}, txn={pay.transaction_id or 'N/A'}"
                        )

                return "\n".join(lines) if lines else "No relevant payment data found."
            except Exception as e:
                return f"DB error: {e}"

    def _build_prompt(self, task: str, rag_context: str, db_context: str) -> str:
        base = super()._build_prompt(task, rag_context, db_context)
        return base.replace(
            '"confidence": 0.0\n}}',
            '"confidence": 0.0,\n  "transaction_id": "TXN or null",\n  "amount": 0.0,\n  "next_step": "retry|refund|escalate|resolved"\n}}',
        )
