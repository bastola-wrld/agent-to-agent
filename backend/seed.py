"""
A2A E-Commerce Platform — Seed Data
Populates the database with realistic sample data for testing.
Idempotent: skips if data already exists.
"""

import asyncio
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from database import (
    Customer,
    Order,
    OrderItem,
    Payment,
    Product,
    Shipment,
    AsyncSessionLocal,
)


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


async def seed():
    async with AsyncSessionLocal() as db:
        # ── Skip if already seeded ─────────────────────────────
        result = await db.execute(select(Customer))
        if len(result.scalars().all()) > 0:
            print("⏭️  Database already seeded. Skipping.")
            return

        # ── Customers (15) ─────────────────────────────────────
        customers = [
            Customer(
                name="Alice Johnson", email="alice@example.com", phone="+44 7700 100001"
            ),
            Customer(
                name="Bob Williams", email="bob@example.com", phone="+44 7700 100002"
            ),
            Customer(
                name="Carol Smith", email="carol@example.com", phone="+44 7700 100003"
            ),
            Customer(
                name="David Brown", email="david@example.com", phone="+44 7700 100004"
            ),
            Customer(
                name="Eve Davis", email="eve@example.com", phone="+44 7700 100005"
            ),
            Customer(
                name="Frank Miller", email="frank@example.com", phone="+44 7700 100006"
            ),
            Customer(
                name="Grace Wilson", email="grace@example.com", phone="+44 7700 100007"
            ),
            Customer(
                name="Harry Moore", email="harry@example.com", phone="+44 7700 100008"
            ),
            Customer(
                name="Isla Taylor", email="isla@example.com", phone="+44 7700 100009"
            ),
            Customer(
                name="Jack Anderson", email="jack@example.com", phone="+44 7700 100010"
            ),
            Customer(
                name="Karen Thomas", email="karen@example.com", phone="+44 7700 100011"
            ),
            Customer(
                name="Leo Jackson", email="leo@example.com", phone="+44 7700 100012"
            ),
            Customer(
                name="Mia White", email="mia@example.com", phone="+44 7700 100013"
            ),
            Customer(
                name="Noah Harris", email="noah@example.com", phone="+44 7700 100014"
            ),
            Customer(
                name="Olivia Martin",
                email="olivia@example.com",
                phone="+44 7700 100015",
            ),
        ]
        db.add_all(customers)
        await db.flush()
        print(f"👤 Added {len(customers)} customers")

        # ── Products (20) ──────────────────────────────────────
        products = [
            Product(
                sku="LP-001",
                name="Laptop Pro X",
                price=1299.99,
                stock=14,
                warehouse="London-A3",
                category="Electronics",
                reorder_point=5,
            ),
            Product(
                sku="SP-002",
                name="Smartphone Ultra",
                price=899.99,
                stock=0,
                warehouse="London-A3",
                category="Electronics",
                reorder_point=10,
            ),
            Product(
                sku="WH-003",
                name="Wireless Headphones",
                price=149.99,
                stock=3,
                warehouse="Manchester-B1",
                category="Audio",
                reorder_point=8,
            ),
            Product(
                sku="TB-004",
                name="Tablet Air",
                price=599.99,
                stock=25,
                warehouse="London-A3",
                category="Electronics",
                reorder_point=5,
            ),
            Product(
                sku="MW-005",
                name="Mechanical Keyboard",
                price=129.99,
                stock=42,
                warehouse="Manchester-B1",
                category="Peripherals",
                reorder_point=10,
            ),
            Product(
                sku="GM-006",
                name="Gaming Mouse",
                price=79.99,
                stock=38,
                warehouse="Manchester-B1",
                category="Peripherals",
                reorder_point=10,
            ),
            Product(
                sku="MN-007",
                name="4K Monitor",
                price=449.99,
                stock=7,
                warehouse="Birmingham-C2",
                category="Displays",
                reorder_point=3,
            ),
            Product(
                sku="PS-008",
                name="Power Supply 850W",
                price=119.99,
                stock=2,
                warehouse="Birmingham-C2",
                category="Components",
                reorder_point=5,
            ),
            Product(
                sku="SS-009",
                name="SSD 2TB",
                price=179.99,
                stock=19,
                warehouse="London-A3",
                category="Storage",
                reorder_point=8,
            ),
            Product(
                sku="WC-010",
                name="Webcam HD Pro",
                price=89.99,
                stock=11,
                warehouse="Manchester-B1",
                category="Peripherals",
                reorder_point=5,
            ),
            Product(
                sku="MC-011",
                name="Microphone Streamer",
                price=199.99,
                stock=5,
                warehouse="Manchester-B1",
                category="Audio",
                reorder_point=10,
            ),
            Product(
                sku="DS-012",
                name="Desk Stand Setup",
                price=299.99,
                stock=1,
                warehouse="Birmingham-C2",
                category="Furniture",
                reorder_point=5,
            ),
            Product(
                sku="GC-013",
                name="Gaming Chair Ergonomic",
                price=349.99,
                stock=4,
                warehouse="Birmingham-C2",
                category="Furniture",
                reorder_point=10,
            ),
            Product(
                sku="SW-014",
                name="Smart Watch Gen 5",
                price=249.99,
                stock=0,
                warehouse="London-A3",
                category="Wearables",
                reorder_point=15,
            ),
            Product(
                sku="EB-015",
                name="Earbuds Mini",
                price=99.99,
                stock=50,
                warehouse="London-A3",
                category="Audio",
                reorder_point=20,
            ),
            Product(
                sku="CP-016",
                name="CPU Ryzen 9",
                price=499.99,
                stock=12,
                warehouse="Manchester-B1",
                category="Components",
                reorder_point=10,
            ),
            Product(
                sku="GP-017",
                name="GPU RTX 4080",
                price=1199.99,
                stock=3,
                warehouse="Manchester-B1",
                category="Components",
                reorder_point=5,
            ),
            Product(
                sku="MB-018",
                name="Motherboard Z690",
                price=249.99,
                stock=15,
                warehouse="Birmingham-C2",
                category="Components",
                reorder_point=10,
            ),
            Product(
                sku="RM-019",
                name="RAM 32GB DDR5",
                price=159.99,
                stock=22,
                warehouse="Birmingham-C2",
                category="Components",
                reorder_point=15,
            ),
            Product(
                sku="CS-020",
                name="PC Case ATX",
                price=139.99,
                stock=8,
                warehouse="London-A3",
                category="Components",
                reorder_point=10,
            ),
        ]
        db.add_all(products)
        await db.flush()
        print(f"📦 Added {len(products)} products")

        now = utcnow()

        # ── Orders (30) ────────────────────────────────────────
        orders = []
        for i in range(1, 31):
            customer_id = (i % 15) + 1
            if i % 5 == 1:
                status = "shipped"
            elif i % 5 == 2:
                status = "processing"
            elif i % 5 == 3:
                status = "delivered"
            elif i % 5 == 4:
                status = "pending"
            else:
                status = "cancelled" if i % 10 == 0 else "failed"

            total = 100.0 + (i * 25.5)
            orders.append(
                Order(
                    id=i,
                    customer_id=customer_id,
                    status=status,
                    total=total,
                    created_at=now - timedelta(days=31 - i),
                    updated_at=now - timedelta(days=30 - i),
                )
            )

        # Overwrite first 8 orders with our specific edge case scenarios
        orders[0].status = "shipped"
        orders[0].created_at = now - timedelta(days=7)
        orders[0].updated_at = now - timedelta(days=5)

        orders[1].status = "processing"
        orders[1].created_at = now - timedelta(days=2)

        orders[2].status = "delivered"
        orders[2].created_at = now - timedelta(days=14)

        orders[3].status = "pending"
        orders[3].created_at = now - timedelta(days=3)

        orders[4].status = "shipped"

        orders[5].status = "delivered"

        orders[6].status = "cancelled"

        orders[7].status = "pending"
        orders[7].created_at = now - timedelta(hours=2)

        db.add_all(orders)
        await db.flush()
        print(f"🛒 Added {len(orders)} orders")

        # ── Order Items ────────────────────────────────────────
        order_items = []
        for i in range(1, 31):
            product_id = (i % 20) + 1
            order_items.append(
                OrderItem(
                    order_id=i,
                    product_id=product_id,
                    quantity=1,
                    unit_price=orders[i - 1].total,
                )
            )
            if i % 3 == 0:  # Add a second item to some orders
                order_items.append(
                    OrderItem(
                        order_id=i,
                        product_id=(product_id % 20) + 1,
                        quantity=2,
                        unit_price=49.99,
                    )
                )

        db.add_all(order_items)
        await db.flush()
        print(f"📋 Added {len(order_items)} order items")

        # ── Payments ───────────────────────────────────────────
        payments = []
        for i in range(1, 31):
            o = orders[i - 1]
            if o.status in ["shipped", "processing", "delivered"]:
                p_status = "paid"
                paid_at = o.created_at
            elif o.status == "cancelled":
                p_status = "refunded"
                paid_at = o.created_at + timedelta(days=1)
            elif o.status == "failed":
                p_status = "failed"
                paid_at = None
            else:
                p_status = "pending"
                paid_at = None

            payments.append(
                Payment(
                    order_id=i,
                    status=p_status,
                    gateway="stripe" if i % 2 == 0 else "paypal",
                    transaction_id=f"TXN-{i:03d}" if p_status != "pending" else None,
                    amount=o.total,
                    attempted_at=o.created_at,
                    paid_at=paid_at,
                )
            )

        # Force scenario 2: Order 4 failed twice
        payments[3].status = "failed"
        payments[3].transaction_id = "TXN-004-FAIL"
        payments[3].paid_at = None

        db.add_all(payments)
        await db.flush()
        print(f"💳 Added {len(payments)} payments")

        # ── Shipments ──────────────────────────────────────────
        shipments = []
        for i in range(1, 31):
            o = orders[i - 1]
            if o.status in ["shipped", "delivered"]:
                carrier = "DHL" if i % 2 == 0 else "UPS"
                s_status = "in_transit" if o.status == "shipped" else "delivered"

                shipments.append(
                    Shipment(
                        order_id=i,
                        carrier=carrier,
                        tracking_number=f"{carrier}-{10000+i}",
                        status=s_status,
                        dispatched_at=o.created_at + timedelta(days=1),
                        estimated_at=o.created_at + timedelta(days=3),
                        delivered_at=o.created_at + timedelta(days=3)
                        if s_status == "delivered"
                        else None,
                    )
                )
            elif o.status == "processing":
                shipments.append(
                    Shipment(
                        order_id=i,
                        carrier="Royal Mail",
                        tracking_number=f"RM-{90000+i}",
                        status="processing",
                    )
                )
            elif i == 12:  # Add a lost shipment scenario
                shipments.append(
                    Shipment(
                        order_id=i,
                        carrier="UPS",
                        tracking_number=f"UPS-LOST-{i}",
                        status="lost",
                        dispatched_at=o.created_at + timedelta(days=1),
                        estimated_at=o.created_at + timedelta(days=4),
                    )
                )

        # Scenario 1: Order 1 in transit for 5 days
        shipments[0].status = "in_transit"
        shipments[0].dispatched_at = now - timedelta(days=5)
        shipments[0].estimated_at = now - timedelta(days=2)

        db.add_all(shipments)
        await db.flush()
        print(f"🚚 Added {len(shipments)} shipments")

        await db.commit()
        print("\n✅ Database seeded successfully!")


async def main():
    await seed()


if __name__ == "__main__":
    asyncio.run(main())
