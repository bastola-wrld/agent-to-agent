"""
RAG Loader — pulls rows from the database and policy docs,
converts them into LlamaIndex Document objects.
"""

import os
from datetime import datetime

from llama_index.core import Document
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from config import POLICY_DOCS_DIR
from database import Order, Product, AsyncSessionLocal


def _fmt_date(dt: datetime | None) -> str:
    if dt is None:
        return "N/A"
    return dt.strftime("%Y-%m-%d")


async def load_product_documents(db: AsyncSession) -> list[Document]:
    """Convert every product row into a plain-English Document."""
    docs = []
    result = await db.execute(select(Product))
    products = result.scalars().all()

    for p in products:
        stock_status = (
            "IN STOCK"
            if p.stock > p.reorder_point
            else ("LOW STOCK" if p.stock > 0 else "OUT OF STOCK")
        )
        text = (
            f"Product: {p.name}. "
            f"SKU: {p.sku}. "
            f"Category: {p.category}. "
            f"Price: £{p.price:.2f}. "
            f"Stock: {p.stock} units. "
            f"Reorder point: {p.reorder_point} units. "
            f"Stock status: {stock_status}. "
            f"Warehouse: {p.warehouse}."
        )
        docs.append(
            Document(
                text=text,
                metadata={"doc_type": "product", "source_id": p.id, "sku": p.sku},
            )
        )
    return docs


async def load_order_documents(db: AsyncSession) -> list[Document]:
    """Convert every order (joined with customer, payment, shipment) into a Document."""
    docs = []
    result = await db.execute(
        select(Order).options(
            selectinload(Order.customer),
            selectinload(Order.payment),
            selectinload(Order.shipment),
            selectinload(Order.items).selectinload(
                Order.items.property.mapper.class_.product
            ),
        )
    )
    orders = result.scalars().all()

    for o in orders:
        customer_name = o.customer.name if o.customer else "Unknown"

        # Items summary
        items_text = ""
        for item in o.items:
            product_name = item.product.name if item.product else "Unknown"
            items_text += f"{item.quantity}x {product_name} (£{item.unit_price:.2f}), "
        items_text = items_text.rstrip(", ") or "No items"

        # Payment summary
        pay = o.payment
        if pay:
            pay_text = (
                f"Payment status: {pay.status}. "
                f"Gateway: {pay.gateway}. "
                f"Transaction ID: {pay.transaction_id or 'N/A'}. "
                f"Amount: £{pay.amount:.2f}."
            )
        else:
            pay_text = "Payment: No payment record."

        # Shipment summary
        ship = o.shipment
        if ship:
            ship_text = (
                f"Shipment status: {ship.status}. "
                f"Carrier: {ship.carrier}. "
                f"Tracking: {ship.tracking_number or 'N/A'}. "
                f"Dispatched: {_fmt_date(ship.dispatched_at)}. "
                f"Estimated delivery: {_fmt_date(ship.estimated_at)}. "
                f"Delivered: {_fmt_date(ship.delivered_at)}."
            )
        else:
            ship_text = "Shipment: No shipment record."

        text = (
            f"Order ID: {o.id}. "
            f"Customer: {customer_name} ({o.customer.email if o.customer else 'N/A'}). "
            f"Order status: {o.status}. "
            f"Total: £{o.total:.2f}. "
            f"Created: {_fmt_date(o.created_at)}. "
            f"Items: {items_text}. "
            f"{pay_text} "
            f"{ship_text}"
        )
        docs.append(
            Document(
                text=text,
                metadata={
                    "doc_type": "order",
                    "source_id": o.id,
                    "customer": customer_name,
                },
            )
        )
    return docs


def load_policy_documents() -> list[Document]:
    """Load all .txt policy files from the docs directory."""
    docs: list[Document] = []
    if not os.path.isdir(POLICY_DOCS_DIR):
        print(f"⚠️  Policy docs directory not found: {POLICY_DOCS_DIR}")
        return docs

    for filename in os.listdir(POLICY_DOCS_DIR):
        if not filename.endswith(".txt"):
            continue
        filepath = os.path.join(POLICY_DOCS_DIR, filename)
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read().strip()
        doc_name = filename.replace(".txt", "").replace("_", " ").title()
        docs.append(
            Document(
                text=content,
                metadata={"doc_type": "policy", "source": filename, "name": doc_name},
            )
        )
        print(f"  📄 Loaded policy: {filename}")
    return docs


async def load_all_documents() -> list[Document]:
    """Load all documents from DB + policy files."""
    async with AsyncSessionLocal() as db:
        try:
            product_docs = await load_product_documents(db)
            order_docs = await load_order_documents(db)
            policy_docs = load_policy_documents()

            total = len(product_docs) + len(order_docs) + len(policy_docs)
            print(
                f"📚 Loaded {len(product_docs)} product docs, {len(order_docs)} order docs, {len(policy_docs)} policy docs = {total} total"
            )
            return product_docs + order_docs + policy_docs
        except Exception as e:
            print(f"⚠️  Failed to load documents: {e}")
            return []
