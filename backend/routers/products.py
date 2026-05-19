"""
Products Router — GET /products
"""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi_cache.decorator import cache

from database import Product, get_db

router = APIRouter(prefix="/products", tags=["products"])


@router.get("")
@cache(expire=60)
async def list_products(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Product).order_by(Product.name))
    products = result.scalars().all()
    return [
        {
            "id": p.id,
            "sku": p.sku,
            "name": p.name,
            "price": p.price,
            "stock": p.stock,
            "warehouse": p.warehouse,
            "category": p.category,
            "reorder_point": p.reorder_point,
            "stock_status": (
                "out_of_stock"
                if p.stock == 0
                else "low_stock"
                if p.stock <= p.reorder_point
                else "in_stock"
            ),
        }
        for p in products
    ]
