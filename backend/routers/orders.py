"""
Orders Router — GET /orders and GET /orders/{id}
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from fastapi_cache.decorator import cache

from database import Order, get_db

router = APIRouter(prefix="/orders", tags=["orders"])


@router.get("")
@cache(expire=60)
async def list_orders(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Order)
        .options(selectinload(Order.customer))
        .order_by(Order.created_at.desc())
    )
    orders = result.scalars().all()

    response = []
    for o in orders:
        response.append(
            {
                "id": o.id,
                "customer": o.customer.name if o.customer else "Unknown",
                "customer_email": o.customer.email if o.customer else None,
                "status": o.status,
                "total": o.total,
                "created_at": o.created_at.isoformat() if o.created_at else None,
                "updated_at": o.updated_at.isoformat() if o.updated_at else None,
            }
        )
    return response


@router.get("/{order_id}")
async def get_order(order_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Order)
        .options(
            selectinload(Order.customer),
            selectinload(Order.items).selectinload(
                Order.items.property.mapper.class_.product
            ),  # Load items and their products
            selectinload(Order.payment),
            selectinload(Order.shipment),
        )
        .filter(Order.id == order_id)
    )
    order = result.scalar_one_or_none()

    if not order:
        raise HTTPException(status_code=404, detail=f"Order {order_id} not found")

    items = []
    for item in order.items:
        items.append(
            {
                "id": item.id,
                "product_name": item.product.name if item.product else "Unknown",
                "product_sku": item.product.sku if item.product else None,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "subtotal": item.quantity * item.unit_price,
            }
        )

    payment = None
    if order.payment:
        p = order.payment
        payment = {
            "id": p.id,
            "status": p.status,
            "gateway": p.gateway,
            "transaction_id": p.transaction_id,
            "amount": p.amount,
            "attempted_at": p.attempted_at.isoformat() if p.attempted_at else None,
            "paid_at": p.paid_at.isoformat() if p.paid_at else None,
        }

    shipment = None
    if order.shipment:
        s = order.shipment
        shipment = {
            "id": s.id,
            "carrier": s.carrier,
            "tracking_number": s.tracking_number,
            "status": s.status,
            "dispatched_at": s.dispatched_at.isoformat() if s.dispatched_at else None,
            "estimated_at": s.estimated_at.isoformat() if s.estimated_at else None,
            "delivered_at": s.delivered_at.isoformat() if s.delivered_at else None,
        }

    return {
        "id": order.id,
        "customer": {
            "id": order.customer.id if order.customer else None,
            "name": order.customer.name if order.customer else "Unknown",
            "email": order.customer.email if order.customer else None,
            "phone": order.customer.phone if order.customer else None,
        },
        "status": order.status,
        "total": order.total,
        "created_at": order.created_at.isoformat() if order.created_at else None,
        "updated_at": order.updated_at.isoformat() if order.updated_at else None,
        "items": items,
        "payment": payment,
        "shipment": shipment,
    }
