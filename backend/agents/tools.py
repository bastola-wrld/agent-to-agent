"""
Agent Tools Registry — callable functions that agents can invoke.
Tools are LLM-aware: agents can decide to call them and provide parameters.
"""

from datetime import datetime, timezone
from typing import Callable, Optional

from pydantic import BaseModel

from database import (
    AsyncSessionLocal,
    Customer,
    Order,
    Product,
)


class ToolParam(BaseModel):
    """Parameter definition for a tool."""

    name: str
    type: str  # "string", "integer", "float", "boolean"
    description: str
    required: bool = True


class ToolDef(BaseModel):
    """Tool definition for agents to reference."""

    name: str
    description: str
    params: list[ToolParam]
    func: Callable = None  # Will be set at runtime, not serialized


class ToolRegistry:
    """Registry of all available tools agents can invoke."""

    def __init__(self):
        self.tools: dict[str, ToolDef] = {}
        self._register_builtin_tools()

    def _register_builtin_tools(self):
        """Register all built-in tools."""

        # Tool: lookup_order
        self.register(
            ToolDef(
                name="lookup_order",
                description="Get full details of an order including items, payment, and shipment status.",
                params=[
                    ToolParam(
                        name="order_id",
                        type="integer",
                        description="The order ID to look up.",
                        required=True,
                    )
                ],
                func=lookup_order,
            )
        )

        # Tool: lookup_product
        self.register(
            ToolDef(
                name="lookup_product",
                description="Get current inventory and pricing for a product.",
                params=[
                    ToolParam(
                        name="sku",
                        type="string",
                        description="Product SKU (e.g., 'LAPTOP-PRO-X').",
                        required=True,
                    )
                ],
                func=lookup_product,
            )
        )

        # Tool: lookup_customer
        self.register(
            ToolDef(
                name="lookup_customer",
                description="Get customer profile and recent order history.",
                params=[
                    ToolParam(
                        name="customer_id",
                        type="integer",
                        description="The customer ID to look up.",
                        required=True,
                    )
                ],
                func=lookup_customer,
            )
        )

        # Tool: update_stock
        self.register(
            ToolDef(
                name="update_stock",
                description="Increment or decrement product stock quantity.",
                params=[
                    ToolParam(
                        name="sku",
                        type="string",
                        description="Product SKU.",
                        required=True,
                    ),
                    ToolParam(
                        name="quantity_delta",
                        type="integer",
                        description="Change in quantity (positive to add, negative to subtract).",
                        required=True,
                    ),
                    ToolParam(
                        name="reason",
                        type="string",
                        description="Reason for stock adjustment (e.g., 'reorder', 'damage', 'return').",
                        required=False,
                    ),
                ],
                func=update_stock,
            )
        )

        # Tool: flag_order_for_review
        self.register(
            ToolDef(
                name="flag_order_for_review",
                description="Mark an order for human escalation review.",
                params=[
                    ToolParam(
                        name="order_id",
                        type="integer",
                        description="The order ID to escalate.",
                        required=True,
                    ),
                    ToolParam(
                        name="reason",
                        type="string",
                        description="Reason for escalation.",
                        required=True,
                    ),
                ],
                func=flag_order_for_review,
            )
        )

        # Tool: send_notification
        self.register(
            ToolDef(
                name="send_notification",
                description="Queue a notification to be sent to a customer.",
                params=[
                    ToolParam(
                        name="customer_id",
                        type="integer",
                        description="The customer to notify.",
                        required=True,
                    ),
                    ToolParam(
                        name="notification_type",
                        type="string",
                        description="Type: 'email', 'push', or 'in_app'.",
                        required=True,
                    ),
                    ToolParam(
                        name="subject",
                        type="string",
                        description="Subject line (for email) or title.",
                        required=True,
                    ),
                    ToolParam(
                        name="message",
                        type="string",
                        description="Message body.",
                        required=True,
                    ),
                ],
                func=send_notification,
            )
        )

    def register(self, tool: ToolDef):
        """Register a tool in the registry."""
        self.tools[tool.name] = tool

    def get_tool(self, name: str) -> Optional[ToolDef]:
        """Get a tool by name."""
        return self.tools.get(name)

    def list_tools(self) -> list[ToolDef]:
        """Get all registered tools."""
        return list(self.tools.values())

    def tool_specs(self) -> str:
        """Generate tool specifications for LLM prompt."""
        specs = "Available tools:\n"
        for tool in self.list_tools():
            specs += f"\n- **{tool.name}**: {tool.description}\n"
            specs += "  Parameters:\n"
            for param in tool.params:
                required = "required" if param.required else "optional"
                specs += f"    - {param.name} ({param.type}, {required}): {param.description}\n"
        return specs

    async def invoke(self, tool_name: str, params: dict) -> dict:
        """Invoke a tool with the given parameters."""
        tool = self.get_tool(tool_name)
        if not tool:
            return {"success": False, "error": f"Tool '{tool_name}' not found."}

        try:
            result = await tool.func(**params)
            return {"success": True, "result": result}
        except Exception as e:
            return {"success": False, "error": str(e)}


# ─── Tool Implementations ──────────────────────────────────


async def lookup_order(order_id: int) -> dict:
    """Get full order details."""
    async with AsyncSessionLocal() as db:
        order = await db.get(Order, order_id)
        if not order:
            return {"error": f"Order {order_id} not found."}

        # Lazy-load relationships
        await db.refresh(order, ["customer", "items", "payment", "shipment"])

        items = []
        for item in order.items:
            await db.refresh(item, ["product"])
            items.append(
                {
                    "product_sku": item.product.sku,
                    "product_name": item.product.name,
                    "quantity": item.quantity,
                    "unit_price": item.unit_price,
                    "subtotal": item.quantity * item.unit_price,
                }
            )

        payment_info = None
        if order.payment:
            payment_info = {
                "status": order.payment.status,
                "amount": order.payment.amount,
                "gateway": order.payment.gateway,
                "transaction_id": order.payment.transaction_id,
            }

        shipment_info = None
        if order.shipment:
            shipment_info = {
                "status": order.shipment.status,
                "carrier": order.shipment.carrier,
                "tracking_number": order.shipment.tracking_number,
                "estimated_at": order.shipment.estimated_at.isoformat()
                if order.shipment.estimated_at
                else None,
            }

        return {
            "id": order.id,
            "customer_id": order.customer_id,
            "customer_name": order.customer.name,
            "customer_email": order.customer.email,
            "status": order.status,
            "total": order.total,
            "created_at": order.created_at.isoformat(),
            "updated_at": order.updated_at.isoformat(),
            "items": items,
            "payment": payment_info,
            "shipment": shipment_info,
        }


async def lookup_product(sku: str) -> dict:
    """Get product inventory and pricing."""
    async with AsyncSessionLocal() as db:
        from sqlalchemy import select

        result = await db.execute(select(Product).where(Product.sku == sku))
        product = result.scalar_one_or_none()

        if not product:
            return {"error": f"Product with SKU '{sku}' not found."}

        return {
            "sku": product.sku,
            "name": product.name,
            "price": product.price,
            "stock": product.stock,
            "warehouse": product.warehouse,
            "category": product.category,
            "reorder_point": product.reorder_point,
            "status": "in_stock"
            if product.stock > product.reorder_point
            else "low_stock"
            if product.stock > 0
            else "out_of_stock",
        }


async def lookup_customer(customer_id: int) -> dict:
    """Get customer profile and recent orders."""
    async with AsyncSessionLocal() as db:
        customer = await db.get(Customer, customer_id)
        if not customer:
            return {"error": f"Customer {customer_id} not found."}

        await db.refresh(customer, ["orders"])

        recent_orders = [
            {
                "id": o.id,
                "status": o.status,
                "total": o.total,
                "created_at": o.created_at.isoformat(),
            }
            for o in sorted(customer.orders, key=lambda x: x.created_at, reverse=True)[
                :5
            ]
        ]

        return {
            "id": customer.id,
            "name": customer.name,
            "email": customer.email,
            "phone": customer.phone,
            "created_at": customer.created_at.isoformat(),
            "total_orders": len(customer.orders),
            "recent_orders": recent_orders,
        }


async def update_stock(
    sku: str, quantity_delta: int, reason: str = "adjustment"
) -> dict:
    """Update product stock."""
    async with AsyncSessionLocal() as db:
        try:
            from sqlalchemy import select

            result = await db.execute(select(Product).where(Product.sku == sku))
            product = result.scalar_one_or_none()

            if not product:
                return {"error": f"Product with SKU '{sku}' not found."}

            old_stock = product.stock
            product.stock = max(0, product.stock + quantity_delta)

            await db.commit()

            return {
                "sku": sku,
                "old_stock": old_stock,
                "new_stock": product.stock,
                "change": quantity_delta,
                "reason": reason,
            }
        except Exception as e:
            await db.rollback()
            raise e


async def flag_order_for_review(order_id: int, reason: str) -> dict:
    """Flag an order for human escalation."""
    async with AsyncSessionLocal() as db:
        try:
            order = await db.get(Order, order_id)
            if not order:
                return {"error": f"Order {order_id} not found."}

            # This will be used later when we add escalation_flag column
            # For now, just return success
            return {
                "order_id": order_id,
                "reason": reason,
                "flagged_at": datetime.now(timezone.utc).isoformat(),
                "status": "flagged_for_review",
            }
        except Exception as e:
            raise e


async def send_notification(
    customer_id: int, notification_type: str, subject: str, message: str
) -> dict:
    """Queue a notification to send."""
    async with AsyncSessionLocal() as db:
        try:
            customer = await db.get(Customer, customer_id)
            if not customer:
                return {"error": f"Customer {customer_id} not found."}

            # This will be fully implemented when we add Notification model
            # For now, just return success
            return {
                "customer_id": customer_id,
                "type": notification_type,
                "recipient": customer.email,
                "subject": subject,
                "message": message,
                "status": "queued",
                "queued_at": datetime.now(timezone.utc).isoformat(),
            }
        except Exception as e:
            raise e


# Global registry instance
tool_registry = ToolRegistry()
