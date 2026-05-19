"""
A2A E-Commerce Platform — Database Models & Engine
SQLAlchemy ORM models for all 8 tables.
"""

from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


from config import DB_URL  # noqa: E402

# ─── Engine & Session ──────────────────────────────────────
engine = create_async_engine(DB_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


# ─── Models ────────────────────────────────────────────────


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String, default="viewer", nullable=False)
    created_at = Column(DateTime, default=utcnow)

    api_keys = relationship("ApiKey", back_populates="user")

    def __repr__(self):
        return f"<User {self.email}>"


class ApiKey(Base):
    __tablename__ = "api_keys"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    key_hash = Column(String, unique=True, index=True, nullable=False)
    created_at = Column(DateTime, default=utcnow)
    expires_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="api_keys")
    rate_limits = relationship("RateLimitLog", back_populates="api_key")

    def __repr__(self):
        return f"<ApiKey {self.id} for User {self.user_id}>"


class RateLimitLog(Base):
    __tablename__ = "rate_limit_logs"

    id = Column(Integer, primary_key=True, index=True)
    api_key_id = Column(Integer, ForeignKey("api_keys.id"), nullable=False)
    endpoint = Column(String, nullable=False)
    timestamp = Column(DateTime, default=utcnow, index=True)

    api_key = relationship("ApiKey", back_populates="rate_limits")

    def __repr__(self):
        return f"<RateLimitLog {self.api_key_id} on {self.endpoint}>"


class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    phone = Column(String, nullable=True)
    created_at = Column(DateTime, default=utcnow)

    orders = relationship("Order", back_populates="customer")

    def __repr__(self):
        return f"<Customer {self.name}>"


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String, unique=True, nullable=False)
    name = Column(String, nullable=False)
    price = Column(Float, nullable=False)
    stock = Column(Integer, nullable=False, default=0)
    warehouse = Column(String, nullable=True)
    category = Column(String, nullable=True)
    reorder_point = Column(Integer, default=5)

    order_items = relationship("OrderItem", back_populates="product")

    def __repr__(self):
        return f"<Product {self.sku}: {self.name}>"


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(
        Integer, ForeignKey("customers.id"), nullable=False, index=True
    )
    status = Column(
        String, default="pending", index=True
    )  # pending/processing/shipped/delivered/cancelled/failed
    total = Column(Float, nullable=False, default=0.0)
    escalation_flag = Column(Integer, default=0, nullable=False)  # boolean
    escalation_reason = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    customer = relationship("Customer", back_populates="orders")
    items = relationship("OrderItem", back_populates="order")
    payment = relationship("Payment", back_populates="order", uselist=False)
    shipment = relationship("Shipment", back_populates="order", uselist=False)

    def __repr__(self):
        return f"<Order {self.id} [{self.status}]>"


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Float, nullable=False)

    order = relationship("Order", back_populates="items")
    product = relationship("Product", back_populates="order_items")


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    status = Column(String, default="pending")  # pending/paid/failed/refunded
    gateway = Column(String, nullable=True)  # stripe/paypal
    transaction_id = Column(String, nullable=True, index=True)
    amount = Column(Float, nullable=False)
    attempted_at = Column(DateTime, default=utcnow)
    paid_at = Column(DateTime, nullable=True)

    order = relationship("Order", back_populates="payment")

    def __repr__(self):
        return f"<Payment {self.id} [{self.status}] £{self.amount}>"


class Shipment(Base):
    __tablename__ = "shipments"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    carrier = Column(String, nullable=True)  # DHL/UPS/Royal Mail
    tracking_number = Column(String, nullable=True, index=True)
    status = Column(
        String, default="processing"
    )  # processing/in_transit/delivered/lost/returned
    dispatched_at = Column(DateTime, nullable=True)
    estimated_at = Column(DateTime, nullable=True)
    delivered_at = Column(DateTime, nullable=True)

    order = relationship("Order", back_populates="shipment")

    def __repr__(self):
        return f"<Shipment {self.id} [{self.status}]>"


class AgentLog(Base):
    __tablename__ = "agent_logs"

    id = Column(Integer, primary_key=True, index=True)
    agent_name = Column(String, nullable=False)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=True)
    task_input = Column(Text, nullable=True)
    action_taken = Column(Text, nullable=True)
    result_json = Column(Text, nullable=True)
    confidence_score = Column(Float, nullable=True)
    reasoning = Column(Text, nullable=True)  # CoT reasoning
    tools_used = Column(Text, nullable=True)  # JSON array of tool calls
    escalated_to_human = Column(Integer, default=False, nullable=False)  # boolean flag
    created_at = Column(DateTime, default=utcnow)

    escalations = relationship("Escalation", back_populates="agent_log")

    def __repr__(self):
        return f"<AgentLog {self.agent_name} @ {self.created_at}>"


class RAGDocument(Base):
    __tablename__ = "rag_documents"

    id = Column(Integer, primary_key=True, index=True)
    doc_type = Column(String, nullable=False)  # product/order/policy
    source_id = Column(Integer, nullable=True)
    content = Column(Text, nullable=False)
    indexed_at = Column(DateTime, default=utcnow)

    def __repr__(self):
        return f"<RAGDocument {self.doc_type}:{self.source_id}>"


class RagEvalLog(Base):
    __tablename__ = "rag_eval_logs"
    id = Column(Integer, primary_key=True, index=True)
    query = Column(String, index=True, nullable=False)
    retrieved_chunks = Column(String, nullable=False)  # JSON array of texts
    confidence_score = Column(Float, nullable=True)  # Agent confidence
    created_at = Column(DateTime, default=utcnow)


class Escalation(Base):
    __tablename__ = "escalations"

    id = Column(Integer, primary_key=True, index=True)
    agent_log_id = Column(Integer, ForeignKey("agent_logs.id"), nullable=False)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False, index=True)
    reason = Column(Text, nullable=False)
    agent_reasoning = Column(Text, nullable=True)
    confidence = Column(Float, nullable=True)
    status = Column(
        String, default="pending", nullable=False, index=True
    )  # pending/approved/rejected
    resolved_by = Column(
        Integer, ForeignKey("users.id"), nullable=True
    )  # user_id who resolved
    resolution_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    agent_log = relationship("AgentLog", back_populates="escalations")
    order = relationship("Order")
    resolver = relationship("User")

    def __repr__(self):
        return f"<Escalation {self.id} [{self.status}] for Order {self.order_id}>"


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(
        Integer, ForeignKey("customers.id"), nullable=False, index=True
    )
    type = Column(String, nullable=False)  # email/push/in_app
    subject = Column(String, nullable=False)
    body = Column(Text, nullable=False)
    status = Column(
        String, default="pending", nullable=False, index=True
    )  # pending/sent/failed
    sent_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utcnow)

    customer = relationship("Customer")

    def __repr__(self):
        return f"<Notification {self.id} [{self.type}] to Customer {self.customer_id}>"


class Webhook(Base):
    __tablename__ = "webhooks"

    id = Column(Integer, primary_key=True, index=True)
    event_type = Column(
        String, nullable=False, index=True
    )  # order.updated, agent.escalated, stock.low, etc.
    url = Column(String, nullable=False)
    secret_key = Column(String, nullable=False)  # for HMAC signing
    active = Column(Integer, default=1, nullable=False)  # boolean
    created_at = Column(DateTime, default=utcnow)

    def __repr__(self):
        return f"<Webhook {self.id} [{self.event_type}]>"


# ─── Init ──────────────────────────────────────────────────
# Database initialization is now handled by Alembic migrations.
