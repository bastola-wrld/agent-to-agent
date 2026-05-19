"""
Inventory Agent — checks stock levels, flags low/out-of-stock items,
suggests reorder quantities, and can update stock in the DB.
"""

from agents.base_agent import BaseAgent
from database import Product, AsyncSessionLocal
from sqlalchemy import select


class InventoryAgent(BaseAgent):
    agent_name = "inventory_agent"
    system_prompt = (
        "You check product stock levels, identify items at or below their reorder point, "
        "and recommend restocking actions based on current inventory data."
    )

    async def _get_db_context(self, task: str, order_id: int | None) -> str:
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(select(Product))
                products = result.scalars().all()
                lines = ["Current inventory snapshot:"]
                for p in products:
                    status = "OK"
                    if p.stock == 0:
                        status = "OUT OF STOCK"
                    elif p.stock <= p.reorder_point:
                        status = f"LOW (reorder point: {p.reorder_point})"
                    lines.append(
                        f"  [{status}] {p.name} (SKU: {p.sku}) — "
                        f"Stock: {p.stock}, Price: £{p.price:.2f}, Warehouse: {p.warehouse}"
                    )
                return "\n".join(lines)
            except Exception as e:
                return f"DB error: {e}"

    def _build_prompt(self, task: str, rag_context: str, db_context: str) -> str:
        base = super()._build_prompt(task, rag_context, db_context)
        # Override response format for inventory-specific fields
        return base.replace(
            '"confidence": 0.0\n}}',
            '"confidence": 0.0,\n  "product_sku": "SKU or null",\n  "stock_level": 0,\n  "recommendation": "reorder amount or action"\n}}',
        )
