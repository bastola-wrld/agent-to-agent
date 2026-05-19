"""
Analytics Agent — queries aggregated DB views and returns structured chart data.
No RAG context needed; direct DB queries only.
"""

from datetime import datetime, timedelta, timezone
from sqlalchemy import func, select

from agents.base_agent import BaseAgent
from database import AsyncSessionLocal, Order, OrderItem, Product, AgentLog, Payment


class AnalyticsAgent(BaseAgent):
    agent_name = "analytics_agent"
    system_prompt = """You are the Analytics Agent. You analyze e-commerce metrics and provide
structured data for visualizations. You query the database directly and return chart-ready data.
Your responses are always JSON with numerical data for charting."""

    async def _get_db_context(self, task: str, order_id: int | None) -> str:
        """Override to provide aggregated analytics from DB."""
        async with AsyncSessionLocal() as db:
            try:
                # Revenue by date (last 30 days)
                thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)
                revenue_query = (
                    select(
                        func.date(Order.created_at).label("date"),
                        func.count(Order.id).label("count"),
                        func.sum(Order.total).label("revenue"),
                    )
                    .where(Order.created_at >= thirty_days_ago)
                    .group_by(func.date(Order.created_at))
                    .order_by(func.date(Order.created_at))
                )
                revenue_result = await db.execute(revenue_query)
                revenue_data = [
                    {
                        "date": str(row.date),
                        "orders": row.count,
                        "revenue": float(row.revenue) if row.revenue else 0,
                    }
                    for row in revenue_result
                ]

                # Order status breakdown
                status_query = select(
                    Order.status, func.count(Order.id).label("count")
                ).group_by(Order.status)
                status_result = await db.execute(status_query)
                status_data = {row.status: row.count for row in status_result}

                # Agent usage (last 30 days)
                agent_query = (
                    select(
                        AgentLog.agent_name,
                        func.count(AgentLog.id).label("count"),
                    )
                    .where(AgentLog.created_at >= thirty_days_ago)
                    .group_by(AgentLog.agent_name)
                )
                agent_result = await db.execute(agent_query)
                agent_data = [
                    {"agent": row.agent_name, "count": row.count}
                    for row in agent_result
                ]

                # Top products by volume
                top_products_query = (
                    select(
                        Product.sku,
                        Product.name,
                        func.sum(OrderItem.quantity).label("total_quantity"),
                        func.sum(OrderItem.quantity * OrderItem.unit_price).label(
                            "revenue"
                        ),
                    )
                    .join(OrderItem, Product.id == OrderItem.product_id)
                    .group_by(Product.id, Product.sku, Product.name)
                    .order_by(func.sum(OrderItem.quantity).desc())
                    .limit(10)
                )
                top_products_result = await db.execute(top_products_query)
                top_products_data = [
                    {
                        "sku": row.sku,
                        "name": row.name,
                        "units_sold": row.total_quantity or 0,
                        "revenue": float(row.revenue) if row.revenue else 0,
                    }
                    for row in top_products_result
                ]

                # Payment status breakdown
                payment_query = select(
                    Payment.status, func.count(Payment.id).label("count")
                ).group_by(Payment.status)
                payment_result = await db.execute(payment_query)
                payment_data = {row.status: row.count for row in payment_result}

                context = f"""
[ANALYTICS DATA]
Revenue by date (last 30 days):
{str(revenue_data)}

Order status breakdown:
{str(status_data)}

Agent usage (last 30 days):
{str(agent_data)}

Top 10 products by volume:
{str(top_products_data)}

Payment status breakdown:
{str(payment_data)}

User task: {task}
"""
                return context
            except Exception as e:
                return f"Failed to fetch analytics data: {str(e)}"

    async def run(self, task: str, order_id: int | None = None) -> dict:
        """Override run to return structured chart data."""
        result = await super().run(task, order_id)

        # Ensure we return structured data
        if result.get("status") == "success":
            result["chart_data"] = {
                "revenue": result.get("details", {}).get("revenue", {}),
                "orders": result.get("details", {}).get("orders", {}),
                "agents": result.get("details", {}).get("agents", []),
                "top_products": result.get("details", {}).get("top_products", []),
            }

        return result
